"""Session-authenticated JSON workflows for examination operations."""
import json
from decimal import Decimal, InvalidOperation

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.accounts.models import Role
from apps.academics.models import CourseOffering, StudentEnrollment, StudentProfile
from .models import (
    Cutlist, CutlistStudent, FeePayment, MarksEntry, MarksLockControl,
    OfficialDocument, Result, ResultNotification, SystemAuditLog,
)


def _body(request):
    try:
        return json.loads(request.body.decode('utf-8') or '{}')
    except (ValueError, UnicodeDecodeError):
        raise ValueError('Request body must be valid JSON.')


def _roles(request, *roles):
    if request.user.role not in roles:
        raise PermissionDenied


def _audit(request, action, obj, details=None):
    return SystemAuditLog.objects.create(
        actor=request.user, action=action, object_type=obj.__class__.__name__,
        object_id=str(obj.pk), details=details or {},
        ip_address=request.META.get('REMOTE_ADDR'),
    )


def _error(message, status=400):
    return JsonResponse({'success': False, 'error': message}, status=status)


@login_required
@require_http_methods(['GET', 'POST'])
def marks_api(request):
    """Teachers list assigned enrollments and save individual component marks."""
    _roles(request, Role.TEACHER)
    if request.method == 'GET':
        rows = MarksEntry.objects.filter(entered_by=request.user).select_related(
            'enrollment__student__user', 'enrollment__course_offering__course'
        )
        return JsonResponse({'success': True, 'marks': [
            {'id': m.id, 'student': m.enrollment.student.roll_number,
             'student_name': m.enrollment.student.user.get_full_name(),
             'course': m.enrollment.course_offering.course.code,
             'component': m.component, 'assessment': m.assessment,
             'obtained': str(m.obtained_marks), 'maximum': str(m.maximum_marks), 'state': m.state}
            for m in rows
        ]})
    try:
        data = _body(request)
        enrollment = get_object_or_404(
            StudentEnrollment.objects.select_related('course_offering'),
            pk=data.get('enrollment'), is_active=True,
            course_offering__teacher=request.user,
        )
        if not _offering_open(enrollment.course_offering):
            return _error('Marks entry is locked or past its deadline.', 423)
        mark, _ = MarksEntry.objects.get_or_create(
            enrollment=enrollment, component=data['component'], assessment=data.get('assessment', 'Final'),
            defaults={'obtained_marks': Decimal('0'), 'maximum_marks': Decimal(data['maximum']), 'entered_by': request.user},
        )
        if mark.state != MarksEntry.State.DRAFT:
            return _error('Submitted marks cannot be changed until the lock is reopened.', 409)
        mark.obtained_marks = Decimal(str(data['obtained']))
        mark.maximum_marks = Decimal(str(data['maximum']))
        mark.entered_by = request.user
        mark.full_clean()
        mark.save()
        _audit(request, 'MARKS_SAVED', mark)
        return JsonResponse({'success': True, 'id': mark.pk, 'state': mark.state})
    except (KeyError, ValueError, InvalidOperation, ValidationError) as exc:
        return _error(str(exc))


def _offering_open(offering):
    now = timezone.now()
    locks = MarksLockControl.objects.filter(session=offering.session).filter(
        college__isnull=True, course_offering__isnull=True
    ) | MarksLockControl.objects.filter(session=offering.session, college=offering.college).filter(course_offering__isnull=True)
    for lock in locks:
        if lock.is_locked or (lock.deadline and now > lock.deadline):
            return False
    return True


@login_required
@require_http_methods(['POST'])
def submit_marks_api(request, mark_id):
    _roles(request, Role.TEACHER)
    mark = get_object_or_404(MarksEntry, pk=mark_id, entered_by=request.user)
    if mark.state != MarksEntry.State.DRAFT:
        return _error('Only draft marks can be submitted.', 409)
    if not _offering_open(mark.enrollment.course_offering):
        return _error('Marks entry is locked or past its deadline.', 423)
    mark.state = MarksEntry.State.SUBMITTED
    mark.submitted_at = timezone.now()
    mark.save(update_fields=['state', 'submitted_at', 'updated_at'])
    _audit(request, 'MARKS_SUBMITTED', mark)
    return JsonResponse({'success': True, 'state': mark.state})


@login_required
@require_http_methods(['GET', 'POST'])
def locks_api(request):
    _roles(request, Role.UNIVERSITY_ADMIN, Role.COLLEGE_ADMIN)
    qs = MarksLockControl.objects.select_related('session', 'college', 'program', 'course_offering')
    if request.user.role == Role.COLLEGE_ADMIN:
        qs = qs.filter(college__code=request.user.college_code)
    if request.method == 'GET':
        return JsonResponse({'success': True, 'locks': [
            {'id': x.id, 'session': x.session.name, 'college': x.college.code if x.college else None,
             'program': x.program.code if x.program else None, 'locked': x.is_locked,
             'deadline': x.deadline.isoformat() if x.deadline else None,
             'unlock_requested': x.unlock_requested, 'status': str(x.status_label)} for x in qs
        ]})
    try:
        data = _body(request)
        if request.user.role == Role.COLLEGE_ADMIN:
            lock = get_object_or_404(qs, pk=data['id'])
            if not data.get('reason', '').strip():
                return _error('An unlock request reason is required.')
            lock.unlock_requested = True
            lock.unlock_reason = data['reason'].strip()
            lock.requested_by = request.user
            lock.requested_at = timezone.now()
            lock.save()
            _audit(request, 'UNLOCK_REQUESTED', lock)
        else:
            lock = get_object_or_404(qs, pk=data['id']) if data.get('id') else MarksLockControl()
            if not data.get('id'):
                from apps.academics.models import AcademicSession, College, Program
                lock.session = get_object_or_404(AcademicSession, pk=data['session'])
                lock.college = get_object_or_404(College, pk=data['college']) if data.get('college') else None
                lock.program = get_object_or_404(Program, pk=data['program']) if data.get('program') else None
            lock.is_locked = bool(data.get('locked', lock.is_locked))
            lock.deadline = data.get('deadline') or None
            if data.get('resolve_request'):
                lock.unlock_requested = False
            lock.save()
            _audit(request, 'LOCK_UPDATED', lock)
        return JsonResponse({'success': True, 'id': lock.pk, 'locked': lock.is_locked, 'unlock_requested': lock.unlock_requested})
    except (KeyError, ValueError) as exc:
        return _error(str(exc))


@login_required
@require_http_methods(['GET', 'POST'])
def cutlists_api(request):
    _roles(request, Role.UNIVERSITY_ADMIN, Role.COLLEGE_ADMIN)
    qs = Cutlist.objects.select_related('college', 'program', 'session', 'semester').prefetch_related('cutliststudent_set__student')
    if request.user.role == Role.COLLEGE_ADMIN:
        qs = qs.filter(college__code=request.user.college_code)
    if request.method == 'GET':
        return JsonResponse({'success': True, 'cutlists': [
            {'id': c.pk, 'college': c.college.code, 'program': c.program.code,
             'session': c.session.name, 'state': c.state, 'students': c.cutliststudent_set.count()}
            for c in qs
        ]})
    try:
        data = _body(request)
        if request.user.role == Role.COLLEGE_ADMIN:
            from apps.academics.models import College
            college = get_object_or_404(College, code=request.user.college_code)
            cutlist, _ = Cutlist.objects.get_or_create(
                college=college, program_id=data['program'], session_id=data['session'],
                semester_id=data.get('semester') or None,
            )
            if cutlist.state not in (Cutlist.State.DRAFT, Cutlist.State.REJECTED):
                return _error('Only a draft or rejected cutlist can be edited.', 409)
            for student_id in data.get('students', []):
                student = get_object_or_404(StudentProfile, pk=student_id, college=college, program=cutlist.program)
                CutlistStudent.objects.get_or_create(cutlist=cutlist, student=student)
            cutlist.submitted_by = request.user
            cutlist.state = Cutlist.State.SUBMITTED
            cutlist.save()
            action = 'CUTLIST_SUBMITTED'
        else:
            cutlist = get_object_or_404(qs, pk=data['id'])
            cutlist.state = data['state']
            cutlist.reviewed_by = request.user
            cutlist.save(update_fields=['state', 'reviewed_by', 'updated_at'])
            action = 'CUTLIST_REVIEWED'
        _audit(request, action, cutlist)
        return JsonResponse({'success': True, 'id': cutlist.pk, 'state': cutlist.state})
    except (KeyError, ValueError) as exc:
        return _error(str(exc))


@login_required
@require_http_methods(['POST'])
def calculate_results_api(request):
    _roles(request, Role.UNIVERSITY_ADMIN)
    try:
        data = _body(request)
        offering = get_object_or_404(CourseOffering, pk=data['offering'])
    except (KeyError, ValueError) as exc:
        return _error(str(exc))
    if MarksEntry.objects.filter(enrollment__course_offering=offering, state=MarksEntry.State.DRAFT).exists():
        return _error('All marks must be submitted before results can be calculated.', 409)
    created = 0
    with transaction.atomic():
        for enrollment in StudentEnrollment.objects.filter(course_offering=offering, is_active=True).select_related('student'):
            marks = MarksEntry.objects.filter(enrollment=enrollment, state__in=[MarksEntry.State.SUBMITTED, MarksEntry.State.VERIFIED])
            total = sum((m.obtained_marks for m in marks), Decimal('0'))
            maximum = sum((m.maximum_marks for m in marks), Decimal('0'))
            pct = total * 100 / maximum if maximum else Decimal('0')
            grade, points = ('A', Decimal('4.00')) if pct >= 85 else ('B', Decimal('3.00')) if pct >= 70 else ('C', Decimal('2.00')) if pct >= 60 else ('D', Decimal('1.00')) if pct >= 50 else ('F', Decimal('0.00'))
            result, was_created = Result.objects.update_or_create(
                student=enrollment.student, course_offering=offering,
                defaults={'total_marks': total, 'maximum_marks': maximum, 'letter_grade': grade, 'grade_points': points},
            )
            created += int(was_created)
    _audit(request, 'RESULTS_CALCULATED', offering, {'new_results': created})
    return JsonResponse({'success': True, 'new_results': created, 'count': StudentEnrollment.objects.filter(course_offering=offering, is_active=True).count()})


@login_required
@require_http_methods(['GET', 'POST'])
def results_api(request):
    _roles(request, Role.UNIVERSITY_ADMIN, Role.COLLEGE_ADMIN, Role.STUDENT)
    qs = Result.objects.select_related('student', 'course_offering__course', 'course_offering__college')
    if request.user.role == Role.STUDENT:
        qs = qs.filter(student__user=request.user, course_offering__session__result_notifications__state=ResultNotification.State.FINAL)
    elif request.user.role == Role.COLLEGE_ADMIN:
        qs = qs.filter(course_offering__college__code=request.user.college_code)
    if request.method == 'GET':
        return JsonResponse({'success': True, 'results': [
            {'student': r.student.roll_number, 'course': r.course_offering.course.code,
             'total': str(r.total_marks), 'maximum': str(r.maximum_marks), 'grade': r.letter_grade,
             'points': str(r.grade_points) if r.grade_points is not None else None}
            for r in qs
        ]})
    _roles(request, Role.UNIVERSITY_ADMIN)
    try:
        data = _body(request)
        notification = get_object_or_404(ResultNotification, pk=data['notification'])
        notification.state = ResultNotification.State(data['state'])
        notification.published_at = timezone.now() if notification.state != ResultNotification.State.DRAFT else None
        notification.save(update_fields=['state', 'published_at'])
        if notification.state == ResultNotification.State.FINAL:
            Result.objects.filter(course_offering__session=notification.session,
                                  course_offering__course__program=notification.program).update(is_approved=True)
        _audit(request, 'RESULT_NOTIFICATION_UPDATED', notification)
        return JsonResponse({'success': True, 'state': notification.state})
    except (KeyError, ValueError) as exc:
        return _error(str(exc))


@login_required
@require_http_methods(['POST'])
def issue_document_api(request):
    _roles(request, Role.UNIVERSITY_ADMIN)
    try:
        data = _body(request)
        student = get_object_or_404(StudentProfile, pk=data['student'])
        kind = OfficialDocument.Kind(data['kind'])
        document, created = OfficialDocument.objects.get_or_create(
            serial_number=data.get('serial_number') or f"{kind}-{student.roll_number}-{timezone.now():%Y%m%d%H%M%S}",
            defaults={'student': student, 'kind': kind},
        )
        if kind in (OfficialDocument.Kind.DMC, OfficialDocument.Kind.TRANSCRIPT, OfficialDocument.Kind.DEGREE):
            if Result.objects.filter(student=student, is_approved=False).exists():
                return _error('All student results must be approved before issuing this document.', 409)
        document.state = OfficialDocument.State.ISSUED
        document.issued_at = timezone.now()
        document.issued_by = request.user
        document.save()
        _audit(request, 'DOCUMENT_ISSUED', document)
        return JsonResponse({'success': True, 'id': document.pk, 'serial_number': document.serial_number}, status=201 if created else 200)
    except (KeyError, ValueError) as exc:
        return _error(str(exc))


@login_required
@require_http_methods(['GET', 'POST'])
def fee_payments_api(request):
    _roles(request, Role.UNIVERSITY_ADMIN, Role.COLLEGE_ADMIN, Role.STUDENT)
    qs = FeePayment.objects.select_related('student', 'schedule')
    if request.user.role == Role.STUDENT:
        qs = qs.filter(student__user=request.user)
    elif request.user.role == Role.COLLEGE_ADMIN:
        qs = qs.filter(student__college__code=request.user.college_code)
    if request.method == 'GET':
        return JsonResponse({'success': True, 'payments': [
            {'id': p.pk, 'student': p.student.roll_number, 'category': p.schedule.category,
             'amount': str(p.amount), 'reference': p.reference, 'state': p.state}
            for p in qs
        ]})
    if request.user.role == Role.STUDENT:
        try:
            data = _body(request)
            schedule_id = data['schedule']
            from .models import FeeSchedule
            schedule = get_object_or_404(FeeSchedule, pk=schedule_id, is_active=True)
            student = get_object_or_404(StudentProfile, user=request.user)
            if schedule.college_id and schedule.college_id != student.college_id:
                raise PermissionDenied
            reference = data['reference'].strip()
            payment, created = FeePayment.objects.get_or_create(
                reference=reference,
                defaults={'student': student, 'schedule': schedule, 'amount': schedule.amount,
                          'paid_at': timezone.now(), 'state': FeePayment.State.PAID},
            )
            if not created and payment.student_id != student.pk:
                raise PermissionDenied
            _audit(request, 'FEE_PAYMENT_RECORDED', payment)
            return JsonResponse({'success': True, 'id': payment.pk, 'state': payment.state}, status=201 if created else 200)
        except (KeyError, ValueError) as exc:
            return _error(str(exc))
    try:
        data = _body(request)
        payment = get_object_or_404(qs, pk=data['id'])
        if data['state'] not in [FeePayment.State.VERIFIED, FeePayment.State.REJECTED]:
            return _error('Payment review state must be VERIFIED or REJECTED.')
        payment.state = data['state']
        payment.verified_by = request.user
        payment.save(update_fields=['state', 'verified_by'])
        _audit(request, 'FEE_PAYMENT_REVIEWED', payment)
        return JsonResponse({'success': True, 'state': payment.state})
    except (KeyError, ValueError) as exc:
        return _error(str(exc))

