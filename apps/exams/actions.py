"""All write operations. Each action validates role, college isolation and business rules
server-side, writes an audit entry, and returns a short message."""
import secrets
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from apps.academics.models import (
    AcademicSession, College, CollegeProgram, Course, CourseOffering, Program, Semester,
    StudentEnrollment, StudentProfile,
)
from apps.exams import services as S
from apps.exams.models import (
    Cutlist, CutlistEntry, DMC, Degree, FeeDeadline, FeePayment, MarksEntry, MarksSheet, Penalty, ResultRecord,
    RollNumberSlip, StudentChallan, Transcript, TranscriptRequest, ResultModificationRequest,
)

User = get_user_model()
SA, CA, TE, ST = 'UNIVERSITY_ADMIN', 'COLLEGE_ADMIN', 'TEACHER', 'STUDENT'
REGISTRY = {}
TYPE_TO_DB = {'BS': 'BS', 'AD': 'AD', 'B.Ed': 'BED', 'Pharm-D': 'PHARMD', 'MPhil': 'MPHIL', 'PhD': 'PHD'}
SEM_COUNT = {'BS': 8, 'AD': 4, 'BED': 8, 'PHARMD': 10, 'MPHIL': 4, 'PHD': 6}


class ActionError(Exception):
    def __init__(self, msg, status=400):
        super().__init__(msg)
        self.status = status


def action(name, roles):
    def deco(fn):
        REGISTRY[name] = (fn, roles)
        return fn
    return deco


def dispatch(user, name, payload, request=None):
    if name not in REGISTRY:
        raise ActionError(f'Unknown action "{name}".', 404)
    fn, roles = REGISTRY[name]
    if user.role not in roles:
        raise ActionError('Access denied: your role cannot perform this action.', 403)
    with transaction.atomic():
        if name == 'profile_email':
            return fn(user, payload, request=request)
        return fn(user, payload)


# ---- helpers -----------------------------------------------------------------
def req(p, *keys):
    for k in keys:
        if p.get(k) in (None, ''):
            raise ActionError(f'{k} is required.')


def pdate(v, field='Date'):
    try:
        return datetime.strptime(str(v)[:10], '%Y-%m-%d').date()
    except ValueError:
        raise ActionError(f'{field} must be a valid date (YYYY-MM-DD).')


def get(model, **kw):
    """Fetch one object from a model class or queryset, or raise a 404 ActionError."""
    qs = model.objects.all() if hasattr(model, 'objects') else model
    try:
        return qs.get(**kw)
    except qs.model.DoesNotExist:
        raise ActionError(f'{qs.model.__name__} not found.', 404)


def own_college(user, college_code):
    if user.role == CA and user.college_code != college_code:
        raise ActionError('Security violation: you cannot access another college\'s data.', 403)


def get_offering(user, pk):
    off = get(CourseOffering.objects.select_related('college', 'course', 'teacher'), pk=pk)
    own_college(user, off.college.code)
    return off


def get_student(user, pk):
    st = get(StudentProfile.objects.select_related('college', 'program', 'user'), pk=pk)
    own_college(user, st.college.code)
    return st


# ---- University admin: colleges, admins, programs, sessions ----------------------
def _set_programs(college, names):
    wanted = [n.strip() for n in (names or '').split(',') if n.strip()]
    progs = []
    for n in wanted:
        p = Program.objects.filter(name__iexact=n).first() or Program.objects.filter(code__iexact=n).first()
        if not p:
            raise ActionError(f'Unknown program "{n}".')
        progs.append(p)
    ids = {p.id for p in progs}
    CollegeProgram.objects.filter(college=college).exclude(program_id__in=ids).delete()
    for p in progs:
        cp, _ = CollegeProgram.objects.get_or_create(college=college, program=p)
        if not cp.is_active:
            cp.is_active = True
            cp.save()


@action('college_save', (SA,))
def college_save(user, p):
    req(p, 'name', 'code', 'loc')
    code = p['code'].strip().upper()
    if p.get('pk'):
        c = get(College, pk=p['pk'])
    else:
        if College.objects.filter(code__iexact=code).exists():
            raise ActionError(f'A college with code {code} already exists.')
        c = College()
    if College.objects.filter(code__iexact=code).exclude(pk=c.pk).exists():
        raise ActionError(f'A college with code {code} already exists.')
    old_code = c.code
    c.code, c.name, c.location = code, p['name'].strip(), p['loc'].strip()
    c.contact_number, c.address = p.get('contact', ''), p.get('address', '')
    c.save()
    if old_code and old_code != code:
        User.objects.filter(college_code=old_code).update(college_code=code)
    if 'programs' in p:
        _set_programs(c, p['programs'])
    S.audit(user, f'{"Updated" if p.get("pk") else "Added"} college', 'Colleges', code)
    return {'message': 'College saved.'}


@action('college_toggle', (SA,))
def college_toggle(user, p):
    c = get(College, pk=p['pk'])
    c.is_active = not c.is_active
    c.save()
    S.audit(user, f'{"Activated" if c.is_active else "Deactivated"} college', 'Colleges', c.code)
    return {'message': 'College status updated.'}


@action('college_programs', (SA,))
def college_programs(user, p):
    c = get(College, code=p['code'])
    _set_programs(c, p.get('programs', ''))
    session_name = str(p.get('session', '')).strip()
    if session_name:
        session = get(AcademicSession, name=session_name)
        if session.status != AcademicSession.Status.ACTIVE:
            raise ActionError('Choose an active academic session for college assignments.')
        c.academic_session = session
        c.save(update_fields=['academic_session', 'updated_at'])
    S.audit(user, 'Updated college program assignment', 'Administration', c.code)
    return {'message': 'College programs and academic session updated.'}


@action('admin_save', (SA,))
def admin_save(user, p):
    req(p, 'name', 'user', 'email', 'collegeName')
    college = get(College, name=p['collegeName'])
    first, _, last = p['name'].strip().partition(' ')
    password = None
    if p.get('pk'):
        u = get(User, pk=p['pk'], role=CA)
    else:
        if User.objects.filter(username__iexact=p['user']).exists():
            raise ActionError('That username is already taken.')
        u = User(role=CA)
        password = 'upr@12345'
        u.set_password(password)
    if User.objects.filter(username__iexact=p['user']).exclude(pk=u.pk).exists():
        raise ActionError('That username is already taken.')
    u.username, u.first_name, u.last_name = p['user'].strip(), first, last
    u.email, u.college_code = p['email'].strip(), college.code
    if p.get('status'):
        u.is_active = p['status'] == 'Active'
    u.save()
    S.audit(user, 'Saved college admin', 'Colleges', u.username, college.code)
    return {'message': 'College admin saved.' + (f' Temporary password: {password}' if password else '')}


@action('admin_toggle', (SA,))
def admin_toggle(user, p):
    u = get(User, pk=p['pk'], role=CA)
    u.is_active = not u.is_active
    u.save()
    S.audit(user, f'{"Activated" if u.is_active else "Deactivated"} college admin', 'Colleges', u.username, u.college_code)
    return {'message': 'Admin status updated.'}


@action('program_save', (SA,))
def program_save(user, p):
    req(p, 'id', 'name', 'type', 'disc')
    dt = TYPE_TO_DB.get(p['type'])
    if not dt:
        raise ActionError('Invalid program type.')
    try:
        years = int(p.get('years') or 4)
    except ValueError:
        raise ActionError('Duration must be a number.')
    code = p['id'].strip().upper()
    prog = Program.objects.filter(code__iexact=p.get('orig') or code).first() if p.get('orig') else None
    if prog is None:
        if Program.objects.filter(code__iexact=code).exists():
            raise ActionError(f'Program code {code} already exists.')
        prog = Program(total_semesters=SEM_COUNT[dt])
    elif code != prog.code and Program.objects.filter(code__iexact=code).exists():
        raise ActionError(f'Program code {code} already exists.')
    prog.code, prog.name, prog.degree_type = code, p['name'].strip(), dt
    prog.duration_years, prog.discipline = years, p['disc'].strip()
    prog.save()
    for n in range(1, prog.total_semesters + 1):
        Semester.objects.get_or_create(program=prog, number=n, defaults={'title': f'Semester {n}'})
    S.audit(user, 'Saved program', 'Administration', code)
    return {'message': 'Program saved.'}


@action('session_save', (SA,))
def session_save(user, p):
    req(p, 'name', 'start', 'end')
    sd, ed = pdate(p['start'], 'Start date'), pdate(p['end'], 'End date')
    if sd > ed:
        raise ActionError('End date cannot be earlier than start date.')
    status = {'Active': 'ACTIVE', 'Closed': 'CLOSED', 'Upcoming': 'UPCOMING'}.get(p.get('status'), 'ACTIVE')
    if p.get('id'):
        s = get(AcademicSession, pk=p['id'])
    else:
        if AcademicSession.objects.filter(name__iexact=p['name']).exists():
            raise ActionError('A session with that name already exists.')
        s = AcademicSession()
    if AcademicSession.objects.filter(name__iexact=p['name']).exclude(pk=s.pk).exists():
        raise ActionError('A session with that name already exists.')
    s.name, s.start_date, s.end_date, s.status = p['name'].strip(), sd, ed, status
    s.save()
    S.audit(user, 'Saved academic session', 'Administration', s.name)
    return {'message': 'Session saved.'}


# ---- College admin: teachers, courses, assignments ----------------------------------
@action('teacher_save', (CA,))
def teacher_save(user, p):
    req(p, 'name', 'id', 'email', 'dept')
    first, _, last = p['name'].strip().partition(' ')
    password = None
    if p.get('pk'):
        u = get(User, pk=p['pk'], role=TE)
        own_college(user, u.college_code)
    else:
        u = User(role=TE, college_code=user.college_code)
        password = 'upr@12345'
        u.set_password(password)
    if User.objects.filter(username__iexact=p['id']).exclude(pk=u.pk).exists():
        raise ActionError('That teacher ID / username is already taken.')
    u.username, u.first_name, u.last_name = p['id'].strip(), first, last
    u.email, u.department = p['email'].strip(), p['dept'].strip()
    if p.get('status'):
        u.is_active = p['status'] == 'Active'
    u.save()
    S.audit(user, 'Saved teacher', 'Teachers', u.username)
    return {'message': 'Teacher saved.' + (f' Temporary password: {password}' if password else '')}


@action('teacher_toggle', (CA,))
def teacher_toggle(user, p):
    u = get(User, pk=p['pk'], role=TE)
    own_college(user, u.college_code)
    u.is_active = not u.is_active
    u.save()
    S.audit(user, f'{"Activated" if u.is_active else "Deactivated"} teacher', 'Teachers', u.username)
    return {'message': 'Teacher status updated.'}


def _assign(user, off, teacher_username):
    if not teacher_username:
        off.teacher = None
    else:
        t = get(User, username=teacher_username, role=TE)
        if not t.is_active:
            raise ActionError('Inactive teachers cannot be assigned.')
        if t.college_code != off.college.code:
            raise ActionError('Teacher belongs to a different college.', 403)
        off.teacher = t
    off.save()


@action('assign_teacher', (CA,))
def assign_teacher(user, p):
    off = get_offering(user, p['offering'])
    _assign(user, off, p.get('teacher', ''))
    S.audit(user, 'Updated teacher assignment', 'Courses', off.course.code)
    return {'message': 'Teacher assignment updated.'}


@action('assign_courses', (CA,))
def assign_courses(user, p):
    t = get(User, pk=p['teacher_pk'], role=TE)
    own_college(user, t.college_code)
    chosen = set(int(x) for x in p.get('offerings', []))
    for off in CourseOffering.objects.filter(college__code=user.college_code):
        if off.id in chosen:
            _assign(user, off, t.username)
        elif off.teacher_id == t.id:
            _assign(user, off, '')
    S.audit(user, 'Assigned courses to teacher', 'Teachers', t.username)
    return {'message': 'Courses assigned.'}


@action('course_save', (CA,))
def course_save(user, p):
    req(p, 'code', 'title', 'program', 'sem')
    prog = get(Program, name=p['program'])
    college = get(College, code=user.college_code)
    if not CollegeProgram.objects.filter(college=college, program=prog, is_active=True).exists():
        raise ActionError(f'{college.name} is not affiliated to offer {prog.name}.')
    sem = Semester.objects.filter(program=prog, number=int(p['sem'])).first()
    if not sem:
        raise ActionError(f'{prog.name} has no semester {p["sem"]}.')
    ctype = 'PRACTICAL' if p.get('type') == 'Practical' else 'THEORY'
    code = p['code'].strip().upper()
    if p.get('id'):
        off = get_offering(user, p['id'])
        course = off.course
    else:
        off, course = None, Course.objects.filter(code=code).first()
        if course is None:
            course = Course(code=code)
        elif CourseOffering.objects.filter(college=college, course=course).exists():
            raise ActionError('This course is already offered at your college.')
    if Course.objects.filter(code=code).exclude(pk=course.pk).exists():
        raise ActionError(f'Course code {code} already exists.')
    if course.pk and course.course_type != ctype and MarksEntry.objects.filter(
            sheet__offering__course=course, obtained__isnull=False).exists():
        raise ActionError('Course type cannot change after marks have been entered.')
    course.code, course.title, course.program, course.semester = code, p['title'].strip(), prog, sem
    course.credit_hours, course.course_type = int(p.get('cr') or 3), ctype
    course.is_active = p.get('status', 'Active') == 'Active'
    course.save()
    if off is None:
        session = college.academic_session
        session_name = 'Fall 2026' if sem.number % 2 else 'Spring 2026'
        if session is None:
            session = AcademicSession.objects.filter(name__iexact=session_name).first()
        if session is None:
            season = 'Fall' if sem.number % 2 else 'Spring'
            session = AcademicSession.objects.filter(name__istartswith=season).exclude(
                status=AcademicSession.Status.CLOSED
            ).order_by('-start_date').first()
        if session is None:
            session = AcademicSession.objects.filter(is_current=True).first()
        if session is None:
            session = AcademicSession.objects.filter(status=AcademicSession.Status.ACTIVE).order_by(
                '-start_date'
            ).first()
        if session is None:
            raise ActionError('Create an active academic session before adding courses.')
        off = CourseOffering(college=college, course=course, session=session, semester=sem, section='A')
    off.semester, off.is_active = sem, course.is_active
    off.save()
    _assign(user, off, '')
    if p.get('teacherName') and p['teacherName'] != 'Unassigned':
        t = User.objects.filter(role=TE, college_code=college.code).filter(
            first_name__iexact=p['teacherName'].split(' ', 1)[0]).first()
        if t:
            _assign(user, off, t.username)
    S.ensure_sheets(off)
    S.ensure_lock(off)
    S.audit(user, 'Saved course', 'Courses', code)
    return {'message': 'Course saved.'}


# ---- Locking -----------------------------------------------------------------------
@action('lock_set', (SA,))
def lock_set(user, p):
    to_lock = p.get('to') == 'Locked'
    ids = p.get('offerings') or []
    if not ids:
        raise ActionError('Select at least one course.')
    n = 0
    for off in CourseOffering.objects.filter(id__in=ids).select_related('college', 'course'):
        lk = S.ensure_lock(off)
        lk.is_locked, lk.central = to_lock, to_lock
        lk.sched_date, lk.sched_type = None, ''
        lk.save()
        n += 1
    S.audit(user, f'{"Locked" if to_lock else "Unlocked"} courses (central)', 'Locking', f'{n} course(s)')
    return {'message': f'{"Locked" if to_lock else "Unlocked"} {n} course(s).'}


@action('lock_schedule', (SA,))
def lock_schedule(user, p):
    kind = p.get('type')
    if kind not in ('Lock', 'Unlock'):
        raise ActionError('Schedule type must be Lock or Unlock.')
    d = pdate(p.get('date'), 'Schedule date')
    if d < S.today():
        raise ActionError('Choose today or a future date.')
    ids = p.get('offerings') or []
    if not ids:
        raise ActionError('Select at least one course.')
    n = 0
    for off in CourseOffering.objects.filter(id__in=ids):
        lk = S.ensure_lock(off)
        lk.sched_date, lk.sched_type = d, kind
        lk.save()
        n += 1
    S.apply_schedules()
    S.audit(user, f'Scheduled {kind.lower()} ({d})', 'Locking', f'{n} course(s)')
    return {'message': f'{kind} scheduled for {n} course(s).'}


@action('ca_lock', (CA,))
def ca_lock(user, p):
    off = get_offering(user, p['offering'])
    lk = S.ensure_lock(off)
    to_lock = p.get('to') == 'Locked'
    if lk.central and lk.is_locked:
        raise ActionError('Blocked: this course is centrally locked by the University.', 403)
    lk.is_locked = to_lock
    lk.central = False
    lk.save()
    S.audit(user, f'{"Locked" if to_lock else "Unlocked"} course (college)', 'Locking', off.course.code)
    return {'message': f'Course {"locked" if to_lock else "unlocked"}.'}


# ---- Marks ---------------------------------------------------------------------------
@action('marks_save', (TE,))
def marks_save(user, p):
    off = get(CourseOffering.objects.select_related('course', 'college'), course__code=p.get('code'), teacher=user)
    sheet = get(MarksSheet, offering=off, component=p.get('component'))
    lk = S.ensure_lock(off)
    if lk.is_locked:
        raise ActionError('This course is locked. Marks cannot be edited.', 403)
    if sheet.status == 'Submitted':
        raise ActionError('Marks already submitted. Editing is no longer available.', 403)
    vals = p.get('vals') or {}
    studs = {s.roll_number: s for s in S.enrolled_students(off)}
    clean = {}
    for roll, v in vals.items():
        if roll not in studs:
            raise ActionError(f'{roll} is not enrolled in this course.')
        if v in (None, ''):
            continue
        try:
            d = Decimal(str(v))
        except InvalidOperation:
            raise ActionError(f'Invalid marks for {roll}.')
        if d < 0 or d > sheet.total_marks:
            raise ActionError(f'Marks for {roll} must be between 0 and {sheet.total_marks}.')
        clean[roll] = d
    submit = bool(p.get('submit'))
    if submit and len(clean) != len(studs):
        raise ActionError(f'{len(studs) - len(clean)} student(s) have no marks yet. Enter all marks before submitting.')
    for roll, st in studs.items():
        e, _ = MarksEntry.objects.get_or_create(sheet=sheet, student=st)
        e.obtained = clean.get(roll)
        e.save()
    if submit:
        sheet.status, sheet.submitted_at, sheet.submitted_by = 'Submitted', timezone.now(), user
        sheet.save()
    for st in studs.values():
        S.refresh_result(st)
    S.audit(user, 'Submitted marks' if submit else 'Saved marks (draft)', 'Marks',
            f'{off.course.code} / {sheet.component}')
    return {'message': 'Marks submitted.' if submit else 'Draft saved.'}


# ---- Examination cutlists ------------------------------------------------------------
@action('cutlist_submit', (CA,))
def cutlist_submit(user, p):
    """Submit an enrollment-backed cutlist for a course offering in this college."""
    req(p, 'offering')
    off = get_offering(user, p['offering'])
    if not off.is_active or not off.course.is_active:
        raise ActionError('Inactive course offerings cannot be submitted for examination.')
    cutlist, _ = Cutlist.objects.get_or_create(
        offering=off,
        defaults={'college': off.college, 'session': off.session, 'semester': off.semester},
    )
    if cutlist.status not in (Cutlist.Status.DRAFT, Cutlist.Status.REJECTED):
        raise ActionError('Only draft or rejected cutlists can be submitted.', 409)
    students = S.enrolled_students(off)
    if not students:
        raise ActionError('This course offering has no active student enrollments.')
    cutlist.entries.all().delete()
    for student in students:
        reasons = []
        if student.status != StudentProfile.Status.ACTIVE:
            reasons.append('student is not active')
        if S.has_blocking_penalty(student):
            reasons.append('student has an unresolved blocking penalty')
        CutlistEntry.objects.create(cutlist=cutlist, student=student, eligible=not reasons,
                                    reason='; '.join(reasons))
    cutlist.status = Cutlist.Status.SUBMITTED
    cutlist.submitted_by = user
    cutlist.submitted_at = timezone.now()
    cutlist.reviewed_by = None
    cutlist.reviewed_at = None
    cutlist.review_note = ''
    cutlist.save()
    S.audit(user, 'Submitted examination cutlist', 'Cut Lists', off.course.code, off.college.code)
    return {'message': 'Cutlist submitted for university review.', 'id': cutlist.pk,
            'students': cutlist.entries.count(), 'eligible': cutlist.entries.filter(eligible=True).count()}


@action('cutlist_review', (SA,))
def cutlist_review(user, p):
    req(p, 'id', 'status')
    cutlist = get(Cutlist, pk=p['id'])
    if cutlist.status != Cutlist.Status.SUBMITTED:
        raise ActionError('Only submitted cutlists can be reviewed.', 409)
    status = p['status']
    if status not in (Cutlist.Status.APPROVED, Cutlist.Status.REJECTED):
        raise ActionError('Review status must be Approved or Rejected.')
    if status == Cutlist.Status.REJECTED and not str(p.get('note', '')).strip():
        raise ActionError('A reason is required when rejecting a cutlist.')
    cutlist.status = status
    cutlist.review_note = str(p.get('note', '')).strip()
    cutlist.reviewed_by = user
    cutlist.reviewed_at = timezone.now()
    cutlist.save()
    S.audit(user, f'{status} examination cutlist', 'Cut Lists', cutlist.offering.course.code,
            cutlist.college.code)
    return {'message': f'Cutlist {status.lower()}.', 'id': cutlist.pk, 'status': cutlist.status}


# ---- Results ---------------------------------------------------------------------------
RESULT_STATES = ['Passed', 'Promoted', 'Failed', 'Failed-Passed', 'Incomplete']


def _result(user, pk):
    st = get_student(user, pk)
    rr = ResultRecord.objects.get_or_create(student=st)[0]
    return st, rr


@action('result_verify', (SA,))
def result_verify(user, p):
    st, rr = _result(user, p['pk'])
    if rr.mismatch:
        raise ActionError('Resolve the mismatch first.')
    rr.verified = True
    rr.notif_state = ResultRecord.Notif.FINAL
    rr.save()
    S.audit(user, 'Verified and released result', 'Result Verification', st.roll_number, st.college.code)
    return {'message': 'Result verified and released to the student portal.'}


@action('result_resolve', (SA,))
def result_resolve(user, p):
    st, rr = _result(user, p['pk'])
    if not rr.mismatch:
        raise ActionError('No mismatch to resolve.')
    rr.notif_status, rr.verified = '', True
    rr.notif_state = ResultRecord.Notif.FINAL
    rr.save()
    S.audit(user, 'Resolved and released result mismatch', 'Result Verification', st.roll_number, st.college.code)
    return {'message': 'Mismatch resolved and result released to the student portal.'}


@action('result_modify', (SA, CA))
def result_modify(user, p):
    st, rr = _result(user, p['pk'])
    if p.get('notif') not in RESULT_STATES:
        raise ActionError('Invalid result status.')
    if user.role == CA and rr.notif_state == 'Final Notified':
        raise ActionError('Final result notified: modification requires prior approval from the Controller of Examinations.', 403)
    rr.notif_status = '' if p['notif'] == rr.dmc_status else p['notif']
    rr.verified = False
    rr.save()
    S.audit(user, 'Modified result status', 'Result Notification', st.roll_number, st.college.code)
    return {'message': 'Result updated.'}


@action('result_request', (CA,))
def result_request(user, p):
    st, rr = _result(user, p['pk'])
    req(p, 'reason', 'to')
    if p['to'] not in RESULT_STATES:
        raise ActionError('Invalid requested result status.')
    if rr.notif_state != 'Final Notified':
        raise ActionError('A request is needed only for finally notified results.')
    if ResultModificationRequest.objects.filter(student=st, status='Pending').exists():
        raise ActionError('A pending modification request already exists for this result.')
    ResultModificationRequest.objects.create(student=st, requested_by=user,
        current_status=rr.effective_notif, requested_status=p['to'], reason=p['reason'])
    S.audit(user, 'Requested result modification', 'Result Notification', st.roll_number, st.college.code, 'Pending')
    return {'message': 'Request sent to the Controller of Examinations.'}


@action('result_request_review', (SA,))
def result_request_review(user, p):
    req(p, 'request_id', 'decision')
    if p['decision'] not in ('Approved', 'Rejected'):
        raise ActionError('Decision must be Approved or Rejected.')
    try:
        request = ResultModificationRequest.objects.select_related('student', 'student__result').get(pk=p['request_id'])
    except ResultModificationRequest.DoesNotExist:
        raise ActionError('Modification request not found.', 404)
    if request.status != 'Pending':
        raise ActionError('This modification request has already been reviewed.')
    request.status = p['decision']
    request.reviewed_by = user
    request.reviewed_at = timezone.now()
    request.save(update_fields=['status', 'reviewed_by', 'reviewed_at'])
    if p['decision'] == 'Approved':
        rr = request.student.result
        rr.notif_status = '' if request.requested_status == rr.dmc_status else request.requested_status
        rr.verified = False
        rr.save(update_fields=['notif_status', 'verified'])
    S.audit(user, f'{p["decision"]} result modification request', 'Result Notification',
            request.student.roll_number, request.student.college.code, p['decision'])
    return {'message': f'Request {p["decision"].lower()}.'}


@action('notif_state', (SA,))
def notif_state(user, p):
    st, rr = _result(user, p['pk'])
    if p.get('state') not in ('Not Notified', 'Provisional', 'Final Notified'):
        raise ActionError('Invalid notification state.')
    if p['state'] == 'Final Notified' and rr.mismatch:
        raise ActionError('Cannot finalise a notification that mismatches the DMC status.')
    rr.notif_state = p['state']
    rr.save()
    S.audit(user, f'Set notification to {p["state"]}', 'Result Notification', st.roll_number, st.college.code)
    return {'message': 'Notification state updated.'}


# ---- Documents ---------------------------------------------------------------------------
def _serial(prefix, n):
    return f'{prefix}-{date.today().year}-{n:05d}'


@action('roll_slip_issue', (SA,))
def roll_slip_issue(user, p):
    st = get_student(user, p['pk'])
    eligibility = S.slip_info(st)
    if not eligibility['eligible']:
        raise ActionError(eligibility['why'])
    session = get(AcademicSession, pk=p['session']) if p.get('session') else (
        st.college.academic_session or AcademicSession.objects.filter(is_current=True).first() or st.admission_session
    )
    if session is None:
        raise ActionError('Assign an academic session before issuing a roll number slip.')
    exam = str(p.get('exam') or f'{session.name} Examination').strip()
    if not exam or len(exam) > 160:
        raise ActionError('Enter a valid examination title (maximum 160 characters).')
    venue = str(p.get('venue') or '').strip()
    if len(venue) > 200:
        raise ActionError('Venue must be 200 characters or fewer.')

    enrolled = {
        e.course_offering_id: e.course_offering
        for e in StudentEnrollment.objects.filter(student=st, is_active=True)
        .select_related('course_offering__course')
    }
    raw_timetable = p.get('timetable')
    if not isinstance(raw_timetable, list) or not raw_timetable:
        raise ActionError('Add an exam date and time for every registered course.')
    timetable, seen = [], set()
    for row in raw_timetable:
        if not isinstance(row, dict):
            raise ActionError('Invalid examination timetable entry.')
        try:
            course_id = int(row.get('courseId'))
        except (TypeError, ValueError):
            raise ActionError('Each timetable row must identify a registered course.')
        offering = enrolled.get(course_id)
        if offering is None or course_id in seen:
            raise ActionError('The timetable must contain each registered course exactly once.')
        exam_date = pdate(row.get('date'), 'Exam date')
        exam_time = str(row.get('time') or '').strip()
        try:
            datetime.strptime(exam_time, '%H:%M')
        except ValueError:
            raise ActionError('Each exam time must use 24-hour HH:MM format.')
        timetable.append({'courseId': course_id, 'code': offering.course.code,
                          'title': offering.course.title, 'date': exam_date.isoformat(), 'time': exam_time})
        seen.add(course_id)
    if seen != set(enrolled):
        raise ActionError('Add an exam date and time for every registered course.')

    slip, created = RollNumberSlip.objects.get_or_create(
        student=st, session=session, exam_title=exam,
        defaults={'venue': venue, 'timetable': timetable,
                  'serial': f'RNS-{date.today().year}-{st.id:05d}-{secrets.token_hex(4).upper()}',
                  'issued_by': user},
    )
    if not created:
        slip.venue = venue
        slip.timetable = timetable
        slip.issued_by = user
        slip.issued_at = timezone.now()
        slip.save(update_fields=['venue', 'timetable', 'issued_by', 'issued_at'])
    activity = 'Issued' if created else 'Updated'
    S.audit(user, f'{activity} roll number slip', 'Roll Number Slips', slip.serial, st.college.code)
    return {'message': f'Roll number slip {activity.lower()} with {len(timetable)} registered course(s).',
            'serial': slip.serial, 'id': slip.pk}


@action('roll_slip_issue_bulk', (SA,))
def roll_slip_issue_bulk(user, p):
    """Issue slips to all eligible students in one college/program/semester cohort."""
    ids = p.get('students')
    if not isinstance(ids, list) or not ids or len(ids) > 500:
        raise ActionError('Choose a cohort containing between 1 and 500 students.')
    try:
        ids = list(dict.fromkeys(int(value) for value in ids))
    except (TypeError, ValueError):
        raise ActionError('The selected cohort contains an invalid student.')
    students = list(StudentProfile.objects.filter(pk__in=ids).select_related(
        'college__academic_session', 'program', 'admission_session', 'current_semester'
    ).order_by('roll_number'))
    if len(students) != len(ids):
        raise ActionError('One or more selected students could not be found.')
    first = students[0]
    cohort = (first.college_id, first.program_id, first.current_semester_id)
    if any((st.college_id, st.program_id, st.current_semester_id) != cohort for st in students):
        raise ActionError('A batch must contain students from one college, program, and semester.')
    for st in students:
        eligibility = S.slip_info(st)
        if not eligibility['eligible']:
            raise ActionError(f'{st.roll_number} is not eligible: {eligibility["why"]}')

    sessions = {st.college.academic_session or st.admission_session for st in students}
    sessions.discard(None)
    if p.get('session'):
        session = get(AcademicSession, pk=p['session'])
        if any(st.college.academic_session_id and st.college.academic_session_id != session.pk for st in students):
            raise ActionError('The selected examination session does not match the college assignment.')
    elif len(sessions) == 1:
        session = next(iter(sessions))
    elif not sessions:
        session = AcademicSession.objects.filter(is_current=True).first()
    else:
        raise ActionError('Students in this cohort do not share one examination session.')
    if session is None:
        raise ActionError('Assign an academic session before issuing roll number slips.')
    exam = str(p.get('exam') or f'{session.name} Examination').strip()
    venue = str(p.get('venue') or '').strip()
    if not exam or len(exam) > 160:
        raise ActionError('Enter a valid examination title (maximum 160 characters).')
    if len(venue) > 200:
        raise ActionError('Venue must be 200 characters or fewer.')

    enrolled_by_student = {}
    offering_map = {}
    for st in students:
        enrolled = {e.course_offering_id: e.course_offering for e in
                    StudentEnrollment.objects.filter(student=st, is_active=True).select_related('course_offering__course')}
        if not enrolled:
            raise ActionError(f'{st.roll_number} has no active registered courses.')
        enrolled_by_student[st.pk] = enrolled
        offering_map.update(enrolled)
    raw_timetable = p.get('timetable')
    if not isinstance(raw_timetable, list) or not raw_timetable:
        raise ActionError('Add an exam date and time for every subject in the cohort.')
    timetable_by_course = {}
    for row in raw_timetable:
        if not isinstance(row, dict):
            raise ActionError('Invalid examination timetable entry.')
        try:
            course_id = int(row.get('courseId'))
        except (TypeError, ValueError):
            raise ActionError('Each timetable row must identify a registered course.')
        offering = offering_map.get(course_id)
        if offering is None or course_id in timetable_by_course:
            raise ActionError('The timetable must contain each cohort subject exactly once.')
        exam_date = pdate(row.get('date'), 'Exam date')
        exam_time = str(row.get('time') or '').strip()
        try:
            datetime.strptime(exam_time, '%H:%M')
        except ValueError:
            raise ActionError('Each exam time must use 24-hour HH:MM format.')
        timetable_by_course[course_id] = {'courseId': course_id, 'code': offering.course.code,
            'title': offering.course.title, 'date': exam_date.isoformat(), 'time': exam_time}
    if set(timetable_by_course) != set(offering_map):
        raise ActionError('Add an exam date and time for every subject in the cohort.')

    for st in students:
        timetable = [timetable_by_course[course_id] for course_id in enrolled_by_student[st.pk]]
        slip, created = RollNumberSlip.objects.get_or_create(
            student=st, session=session, exam_title=exam,
            defaults={'venue': venue, 'timetable': timetable,
                'serial': f'RNS-{date.today().year}-{st.id:05d}-{secrets.token_hex(4).upper()}', 'issued_by': user},
        )
        if not created:
            slip.venue, slip.timetable, slip.issued_by = venue, timetable, user
            slip.issued_at = timezone.now()
            slip.save(update_fields=['venue', 'timetable', 'issued_by', 'issued_at'])
        S.audit(user, 'Issued cohort roll number slip' if created else 'Updated cohort roll number slip',
                'Roll Number Slips', slip.serial, st.college.code)
    return {'message': f'Roll number slips issued or updated for {len(students)} eligible students.',
            'count': len(students)}

@action('dmc_generate', (SA,))
def dmc_generate(user, p):
    st = get_student(user, p['pk'])
    label = p.get('label', 'Original')
    if label not in ('Original', 'Duplicate', 'Revised'):
        raise ActionError('Invalid DMC type.')
    d = DMC.objects.get_or_create(student=st)[0]
    d.status, d.label = 'Generated', label
    d.serial = d.serial or _serial('DMC', st.id)
    d.save()
    S.audit(user, f'Generated DMC{"" if label == "Original" else " (" + label.lower() + ")"}', 'DMC', st.roll_number, st.college.code)
    return {'message': 'DMC generated.'}


@action('dmc_advance', (SA,))
def dmc_advance(user, p):
    st = get_student(user, p['pk'])
    d = get(DMC, student=st)
    i = DMC.FLOW.index(d.status)
    if i == len(DMC.FLOW) - 1:
        raise ActionError('Already issued.')
    d.status = DMC.FLOW[i + 1]
    d.save()
    S.audit(user, f'DMC status set to {d.status}', 'DMC', st.roll_number, st.college.code)
    return {'message': 'Status updated.'}


@action('dmc_print', (SA,))
def dmc_print(user, p):
    st = get_student(user, p['pk'])
    d = get(DMC, student=st)
    if d.status == 'Ready for Printing':
        d.status = 'Printed'
        d.save()
    S.audit(user, 'Printed DMC', 'DMC', st.roll_number, st.college.code)
    return {'message': 'DMC printed.'}


@action('transcript_issue', (SA,))
def transcript_issue(user, p):
    st = get_student(user, p['pk'])
    if p.get('issue') not in ('Original', 'Duplicate', 'Revised'):
        raise ActionError('Invalid issue type.')
    t = Transcript.objects.get_or_create(student=st)[0]
    t.issue_type = p['issue']
    t.serial = t.serial or _serial('TR', st.id)
    t.save()
    S.audit(user, f'Issued {p["issue"].lower()} transcript', 'Transcripts', st.roll_number, st.college.code)
    return {'message': f'{p["issue"]} transcript prepared.'}


@action('degree_print', (SA,))
def degree_print(user, p):
    st = get_student(user, p['pk'])
    if not S.degree_eligible(st):
        raise ActionError('Student is not eligible for a degree.')
    dg = Degree.objects.get_or_create(student=st)[0]
    dg.print_status, dg.printed_at = 'Printed', timezone.now()
    dg.serial = dg.serial or _serial('DEG', st.id)
    dg.save()
    S.audit(user, 'Printed degree', 'Degree Printing', st.roll_number, st.college.code)
    return {'message': 'Degree marked as printed.'}


@action('penalty_verify', (SA,))
def penalty_verify(user, p):
    pen = get(Penalty.objects.select_related('student__college'), pk=p['id'])
    pen.compliant = True
    pen.save()
    S.audit(user, 'Verified penalty compliance', 'Penalty Verification', pen.student.roll_number, pen.student.college.code)
    return {'message': 'Compliance verified.'}


@action('penalty_set', (SA,))
def penalty_set(user, p):
    st = get(StudentProfile.objects.select_related('college'), pk=p['student'])
    status = p.get('status', 'Imposed')
    if status not in ('Imposed', 'Paid', 'Waived'):
        raise ActionError('Invalid penalty status.')
    req(p, 'details')
    if p.get('id'):
        pen = get(Penalty, pk=p['id'])
    else:
        pen = Penalty(student=st)
    pen.details, pen.status = p['details'], status
    pen.save()
    S.audit(user, f'Penalty {status.lower()}', 'Penalty Verification', st.roll_number, st.college.code)
    return {'message': 'Penalty saved.'}


# ---- Fees ---------------------------------------------------------------------------------
@action('fee_save', (SA, CA))
def fee_save(user, p):
    req(p, 'college', 'cat')
    col = get(College, name=p['college'])
    own_college(user, col.code)
    try:
        amount = int(float(p.get('amount')))
    except (TypeError, ValueError):
        raise ActionError('Enter a valid amount.')
    if amount <= 0:
        raise ActionError('Enter a valid amount greater than zero.')
    status = p.get('status', 'Pending')
    if status not in ('Submitted', 'Pending', 'Overdue'):
        raise ActionError('Invalid status.')
    on = pdate(p['date'], 'Submission date') if p.get('date') and p['date'] != '—' else None
    if status == 'Submitted' and not on:
        raise ActionError('Submitted records need a submission date.')
    f = get(FeePayment, pk=p['id']) if p.get('id') else FeePayment()
    if f.pk:
        own_college(user, f.college.code)
    f.college, f.category, f.semester = col, p['cat'], p.get('sem', '')
    f.session, f.financial_year, f.amount = p.get('session', ''), p.get('fy', ''), amount
    f.status, f.submitted_on = status, (on if status == 'Submitted' else None)
    f.save()
    S.audit(user, 'Saved fee record', 'Fee Records', f'{col.name} / {f.category}', col.code)
    return {'message': 'Fee record saved.'}


@action('fee_deadline', (SA,))
def fee_deadline(user, p):
    d = get(FeeDeadline.objects.select_related('college'), college__name=p['college'],
            program_type=p['ptype'], category=p['cat'])
    nd = pdate(p.get('date'), 'New deadline')
    if nd < S.today():
        raise ActionError('The new deadline cannot be in the past.')
    if nd == d.effective:
        raise ActionError('The new deadline is the same as the current deadline.')
    d.current_deadline, d.updated_deadline = d.effective, nd
    d.save()
    S.audit(user, 'Updated fee deadline', 'Fee Schedule', f'{d.college.code} / {d.program_type} / {d.category}', d.college.code)
    return {'message': f'Deadline updated for {d.college.name} only.'}


# ---- Student self-service -----------------------------------------------------------------
@action('register', (ST,))
def register(user, p):
    st = getattr(user, 'student_profile', None)
    if st is None:
        raise ActionError('Student profile not found.', 403)
    if not p.get('confirm'):
        raise ActionError('You must confirm that your academic details are reviewed before registration.')
    ids = [int(x) for x in p.get('offerings', [])]
    if not ids:
        raise ActionError('Select at least one course before submitting registration.')
    if S.has_blocking_penalty(st):
        raise ActionError('Registration blocked: resolve the pending penalty compliance verification first.', 403)
    if st.status != 'ACTIVE':
        raise ActionError('Only active students can register.', 403)
    offs = list(CourseOffering.objects.filter(id__in=ids).select_related('course', 'college'))
    if len(offs) != len(set(ids)):
        raise ActionError('One or more selected courses are invalid.')
    for o in offs:
        if o.college_id != st.college_id or o.course.program_id != st.program_id or not o.is_active:
            raise ActionError(f'Course {o.course.code} is not available for your college / program.', 403)
        if st.current_semester_id and o.semester_id != st.current_semester_id:
            raise ActionError(f'Course {o.course.code} is not in your current semester.')
    for o in offs:
        StudentEnrollment.objects.get_or_create(student=st, course_offering=o, defaults={'is_active': True})
    S.refresh_result(st)
    S.audit(user, 'Submitted course registration', 'Registration', st.roll_number, st.college.code)
    return {'message': f'Successfully registered for {len(offs)} course(s).'}


@action('student_challan_create', (SA, CA))
def student_challan_create(user, p):
    req(p, 'student', 'amount', 'due_date')
    st = get(StudentProfile.objects.select_related('college', 'admission_session', 'current_semester'), pk=p['student'])
    own_college(user, st.college.code)
    try:
        amount = int(p['amount'])
    except (TypeError, ValueError):
        raise ActionError('Enter a valid semester fee amount.')
    if amount <= 0:
        raise ActionError('Semester fee amount must be greater than zero.')
    due = pdate(p['due_date'], 'Due date')
    if due < S.today():
        raise ActionError('Due date cannot be in the past.')
    semester_no = st.current_semester.number if st.current_semester else 1
    semester = f'Semester {semester_no}'
    session = st.college.academic_session or st.admission_session
    if session is None:
        raise ActionError('Assign an academic session before creating student fee challans.')
    if StudentChallan.objects.filter(student=st, head='Semester-wise Fees', semester=semester,
                                    session=session.name).exists():
        raise ActionError('A semester fee challan already exists for this student, semester and session.')
    challan = StudentChallan.objects.create(
        student=st, challan_no=f'SEM-{st.pk}-{date.today():%Y%m%d}-{secrets.token_hex(3).upper()}',
        head='Semester-wise Fees', semester=semester, session=session.name,
        amount=amount, due_date=due, status='Unpaid', bank=str(p.get('bank') or 'University Designated Bank').strip(),
    )
    S.audit(user, 'Issued semester fee challan', 'Student Fees', challan.challan_no, st.college.code)
    return {'message': f'Semester fee challan {challan.challan_no} issued.', 'id': challan.pk}

@action('challan_submit_payment', (ST,))
def challan_submit_payment(user, p):
    st = getattr(user, 'student_profile', None)
    if st is None:
        raise ActionError('Student profile not found.', 403)
    req(p, 'id', 'reference')
    reference = str(p['reference']).strip()
    if len(reference) < 4 or len(reference) > 100:
        raise ActionError('Enter a valid bank payment reference (4 to 100 characters).')
    challan = get(StudentChallan, pk=p['id'], student=st)
    if challan.status not in ('Unpaid', 'Overdue'):
        raise ActionError('Only an unpaid challan can be submitted for payment verification.', 409)
    if StudentChallan.objects.filter(payment_reference=reference).exclude(pk=challan.pk).exists():
        raise ActionError('This bank reference is already attached to another challan.')
    challan.payment_reference = reference
    challan.payment_submitted_at = timezone.now()
    challan.status = 'Submitted'
    challan.verified_by = None
    challan.save(update_fields=['payment_reference', 'payment_submitted_at', 'status', 'verified_by'])
    S.audit(user, 'Submitted challan payment for verification', 'Student Fees', challan.challan_no,
            st.college.code, 'Pending')
    return {'message': 'Payment reference submitted for university verification.'}


@action('challan_verify_payment', (SA,))
def challan_verify_payment(user, p):
    req(p, 'id', 'status')
    challan = get(StudentChallan.objects.select_related('student__college'), pk=p['id'])
    status = p['status']
    if status not in ('Paid', 'Unpaid', 'Waived'):
        raise ActionError('Verification status must be Paid, Unpaid, or Waived.')
    if status == 'Paid' and challan.status != 'Submitted':
        raise ActionError('Only a submitted payment can be verified as Paid.')
    if status == 'Paid' and not challan.payment_reference:
        raise ActionError('A submitted bank payment reference is required before marking a challan Paid.')
    challan.status = status
    challan.paid_on = S.today() if status == 'Paid' else None
    challan.verified_by = user
    challan.save(update_fields=['status', 'paid_on', 'verified_by'])
    S.audit(user, f'Verified student challan as {status}', 'Student Fees', challan.challan_no,
            challan.student.college.code)
    return {'message': f'Challan marked {status}.'}


@action('transcript_request', (ST,))
def transcript_request(user, p):
    st = getattr(user, 'student_profile', None)
    if st is None:
        raise ActionError('Student profile not found.', 403)
    req(p, 'type', 'purpose')
    if p['type'] not in ('Original', 'Duplicate', 'Revised'):
        raise ActionError('Invalid request type.')
    TranscriptRequest.objects.create(student=st, req_type=p['type'], copies=int(p.get('copies') or 1),
                                     purpose=p['purpose'], remarks=p.get('remarks', ''))
    S.audit(user, 'Requested transcript', 'Transcripts', st.roll_number, st.college.code, 'Pending')
    return {'message': 'Transcript request submitted.'}


@action('profile_email', (SA, CA, TE, ST))
def profile_email(user, p, request=None):
    req(p, 'email')
    from apps.accounts.email_verification import EmailAddressError, validate_google_email
    try:
        email = validate_google_email(p['email'])
    except EmailAddressError as exc:
        raise ActionError(str(exc)) from exc
    if User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
        raise ActionError('That email address is already in use.')
    if user.email.casefold() != email.casefold():
        user.email = email
        user.email_verified = False
        user.save(update_fields=['email', 'email_verified'])
    S.audit(user, 'Updated own email', 'Profile', user.username)
    return {'message': 'Email updated. Gmail address format was checked; the specific inbox was not verified.'}
