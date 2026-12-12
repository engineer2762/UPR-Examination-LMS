"""Write actions for the LMS-aligned college modules (screens of the main UPR LMS).

Roles: most actions work for the College Admin (own college) and for the University Admin once a
college has been chosen under Campuses (the working college is kept in the Django session).
"""
import re
import secrets
from datetime import date, datetime

from django.contrib.auth import get_user_model
from django.db.models import Q

from apps.academics.models import (
    AdmissionApplication, College, CollegeProgram, CourseOffering, DateSheetEntry, DegreeApplication,
    EnrollmentApplication, ExamRoom, FeeHead, FeeStructure, CourseEvaluation, GraduateSurvey, Program, Semester,
    StudentCategory, StudentEnrollment, StudentProfile, SystemSetting,
)
from apps.exams import services as S
from apps.exams import student_admin as SAD
from apps.exams.actions import CA, SA, ST, ActionError, action, get, pdate, req
from apps.exams.models import MarksEntry, StudentChallan

User = get_user_model()


# ---- helpers --------------------------------------------------------------------------------------
def acting_college(user):
    """College the action works inside: the College Admin's own college, or the University Admin's chosen campus."""
    if user.role == CA:
        return get(College, code=user.college_code)
    code = getattr(user, '_campus', '') or ''
    if not code:
        raise ActionError('Select a college first (Dashboard > Campuses > Select Campus/College), then repeat this action.')
    return get(College, code=code)


def optional_college(user):
    """Like acting_college but the University Admin without a chosen campus gets None (university-wide)."""
    if user.role == CA:
        return get(College, code=user.college_code)
    code = getattr(user, '_campus', '') or ''
    return get(College, code=code) if code else None


def _int(p, key, label, lo=0, hi=10_000_000):
    try:
        v = int(str(p.get(key)).strip())
    except (TypeError, ValueError):
        raise ActionError(f'{label} must be a whole number.')
    if v < lo or v > hi:
        raise ActionError(f'{label} must be between {lo} and {hi}.')
    return v


def _ids(p, key='ids'):
    try:
        ids = sorted({int(x) for x in (p.get(key) or [])})
    except (TypeError, ValueError):
        raise ActionError('Invalid selection.')
    if not ids:
        raise ActionError('Select at least one record.')
    if len(ids) > 500:
        raise ActionError('Select at most 500 records at a time.')
    return ids


def _students(user, ids):
    col = acting_college(user)
    qs = list(StudentProfile.objects.select_related('user', 'college', 'program', 'current_semester', 'admission_session')
              .filter(pk__in=ids, college=col))
    if len(qs) != len(ids):
        raise ActionError('One or more selected students do not belong to the working college.', 403)
    return col, qs


def _category(col, cid):
    if cid in (None, '', 0, '0'):
        return None
    c = get(StudentCategory, pk=cid)
    if c.college_id and c.college_id != col.id:
        raise ActionError('That category belongs to another college.', 403)
    return c


# ---- Custom Fields form (system settings) ----------------------------------------------------
INT_FIELDS = [('prospectus_fee', 'Prospectus Fee'), ('admission_option_fee', 'Admission Second/Third Option Fee'),
              ('convocation_fee', 'Convocation Fee'), ('degree_fee', 'Degree Fee'),
              ('degree_fee_urgent', 'Degree Fee Urgent'),
              ('practical_fee_ad', 'Affiliated Colleges Practical Fee Ad Programs'),
              ('practical_fee_bs', 'Affiliated Colleges Practical Fee BS Programs')]
DATE_FIELDS = [('card_issue_date', 'Student Card Issue Date'), ('card_valid_upto', 'Valid Upto'),
               ('convocation_due_date', 'Convocation Fee Due Date')]


def resolve_setting(college):
    """Setting row used for a college: its own row, else the university defaults (created on demand)."""
    row = SystemSetting.objects.filter(college=college).first() if college else None
    return row or SystemSetting.objects.filter(college__isnull=True).first() or SystemSetting.objects.create()


@action('settings_save', (SA, CA))
def settings_save(user, p):
    college = optional_college(user)
    row = resolve_setting(None) if college is None else SystemSetting.objects.filter(college=college).first()
    if row is None:
        base = resolve_setting(None)
        row = SystemSetting(college=college)
        for f in INT_FIELDS:
            setattr(row, f[0], getattr(base, f[0]))
    for key, label in INT_FIELDS:
        setattr(row, key, _int(p, key, label))
    sess = str(p.get('admission_session') or '').strip()
    if not re.fullmatch(r'\d{4}(-\d{2,4})?', sess):
        raise ActionError('Current Admission Session must look like 2026 or 2026-27.')
    row.admission_session = sess
    for key, label in DATE_FIELDS:
        if not p.get(key):
            raise ActionError(f'{label} is required.')
        setattr(row, key, pdate(p[key], label))
    if row.card_valid_upto < row.card_issue_date:
        raise ActionError('Valid Upto cannot be before the Student Card Issue Date.')
    row.save()
    S.audit(user, 'Updated custom fields (fees / dates)', 'Custom Fields', college.code if college else 'University defaults',
            college.code if college else '')
    return {'message': 'Custom fields updated.'}


# ---- Student categories -------------------------------------------------------------------------
@action('category_save', (SA, CA))
def category_save(user, p):
    req(p, 'name')
    college = optional_college(user)
    name = p['name'].strip()[:80]
    c = get(StudentCategory, pk=p['id']) if p.get('id') else StudentCategory(college=college)
    if c.pk and user.role == CA and c.college_id != college.id:
        raise ActionError('You can only edit your own college categories.', 403)
    if StudentCategory.objects.filter(college=c.college if c.pk else college, name__iexact=name).exclude(pk=c.pk).exists():
        raise ActionError(f'A category called "{name}" already exists.')
    c.name, c.description = name, (p.get('description') or '').strip()[:200]
    c.save()
    S.audit(user, 'Saved student category', 'Student Categories', c.name)
    return {'message': 'Category saved.'}


@action('category_toggle', (SA, CA))
def category_toggle(user, p):
    c = get(StudentCategory, pk=p['id'])
    if user.role == CA and (c.college_id is None or c.college.code != user.college_code):
        raise ActionError('You can only manage your own college categories.', 403)
    c.is_active = not c.is_active
    c.save(update_fields=['is_active'])
    S.audit(user, f'{"Activated" if c.is_active else "Deactivated"} student category', 'Student Categories', c.name)
    return {'message': 'Category updated.'}


# ---- Students: bulk update, registration numbers, course registration ---------------------------------
STATUS_MAP = {'Active': 'ACTIVE', 'Inactive': 'INACTIVE', 'Suspended': 'SUSPENDED', 'Completed': 'COMPLETED'}


@action('student_bulk_update', (SA, CA))
def student_bulk_update(user, p):
    col, studs = _students(user, _ids(p))
    status = STATUS_MAP.get(p.get('status') or '')
    if p.get('status') and not status:
        raise ActionError('Invalid status.')
    sem = int(p['semester']) if str(p.get('semester') or '').isdigit() else None
    has_cat = 'category' in p and p.get('category') != '__keep__'
    cat = _category(col, p.get('category')) if has_cat else None
    if not (status or sem or has_cat):
        raise ActionError('Choose at least one change to apply (status, semester or category).')
    n = 0
    for st in studs:
        if status:
            st.status = status
        if sem:
            target = Semester.objects.filter(program=st.program, number=sem).first()
            if not target:
                raise ActionError(f'{st.program.name} has no semester {sem}.')
            st.current_semester = target
        if has_cat:
            st.category = cat
        st.save()
        if sem:
            S.refresh_result(st)
        n += 1
    S.audit(user, f'Bulk updated {n} student(s)', 'Students', col.code, col.code)
    return {'message': f'{n} student(s) updated.'}


@action('registration_assign', (SA, CA))
def registration_assign(user, p):
    """Give every selected student without one a university registration number."""
    col = acting_college(user)
    qs = StudentProfile.objects.select_related('user', 'college', 'program', 'admission_session').filter(college=col)
    if p.get('ids'):
        qs = qs.filter(pk__in=_ids(p))
    n = 0
    for st in qs.order_by('pk'):
        if (st.registration_number or '').strip():
            continue
        reg = SAD.next_registration(st.college, st.program, st.admission_session)
        st.registration_number = reg
        st.save(update_fields=['registration_number'])
        st.user.registration_number = reg
        st.user.save(update_fields=['registration_number'])
        n += 1
    S.audit(user, f'Assigned {n} registration number(s)', 'University Registration', col.code, col.code)
    return {'message': f'{n} registration number(s) assigned.' if n else 'Every selected student already has a registration number.'}


@action('registration_set', (SA, CA))
def registration_set(user, p):
    req(p, 'pk', 'reg')
    col, (st,) = _students(user, [int(p['pk'])])
    reg = str(p['reg']).strip()[:60]
    if SAD.registration_taken(reg, exclude_profile=st):
        raise ActionError('This registration number is already used by another student.')
    st.registration_number = reg
    st.save(update_fields=['registration_number'])
    st.user.registration_number = reg
    st.user.save(update_fields=['registration_number'])
    S.audit(user, 'Set registration number', 'University Registration', st.roll_number, col.code)
    return {'message': 'Registration number saved.'}


@action('admin_register_courses', (SA, CA))
def admin_register_courses(user, p):
    """College registers a student in the offered courses of the student's current semester."""
    req(p, 'student')
    col, (st,) = _students(user, [int(p['student'])])
    ids = [int(x) for x in (p.get('offerings') or [])]
    if not ids:
        raise ActionError('Select at least one course.')
    if st.status != 'ACTIVE':
        raise ActionError('Only active students can be registered.')
    offs = list(CourseOffering.objects.filter(id__in=ids).select_related('course', 'college'))
    if len(offs) != len(set(ids)):
        raise ActionError('One or more selected courses are invalid.')
    for o in offs:
        if o.college_id != st.college_id or o.course.program_id != st.program_id or not o.is_active:
            raise ActionError(f'Course {o.course.code} is not offered for this student\'s college / program.', 403)
        if st.current_semester_id and o.semester_id != st.current_semester_id:
            raise ActionError(f'Course {o.course.code} is not in the student\'s current semester.')
    for o in offs:
        e, created = StudentEnrollment.objects.get_or_create(student=st, course_offering=o, defaults={'is_active': True})
        if not created and not e.is_active:
            e.is_active = True
            e.save(update_fields=['is_active'])
    record_enrollment_application(st, offs, 'COLLEGE', user)
    S.refresh_result(st)
    S.audit(user, 'Registered courses for student', 'Registration', st.roll_number, col.code)
    return {'message': f'{st.roll_number} registered in {len(offs)} course(s).'}


def record_enrollment_application(student, offerings, source, user=None):
    app = EnrollmentApplication.objects.create(
        student=student, semester=student.current_semester, source=source, status='APPROVED',
        course_codes=', '.join(sorted(o.course.code for o in offerings))[:400],
        decided_by=user if source == 'COLLEGE' else None)
    app.offerings.set(offerings)
    return app


@action('enrollment_decide', (SA, CA))
def enrollment_decide(user, p):
    req(p, 'id', 'decision')
    col = acting_college(user)
    app = get(EnrollmentApplication.objects.select_related('student'), pk=p['id'])
    if app.student.college_id != col.id:
        raise ActionError('This application belongs to another college.', 403)
    offs = list(app.offerings.all())
    if p['decision'] == 'Rejected':
        if MarksEntry.objects.filter(student=app.student, sheet__offering__in=offs, obtained__isnull=False).exists():
            raise ActionError('Marks are already entered for these courses; the registration cannot be withdrawn.')
        StudentEnrollment.objects.filter(student=app.student, course_offering__in=offs).update(is_active=False)
        app.status = 'REJECTED'
    elif p['decision'] == 'Approved':
        StudentEnrollment.objects.filter(student=app.student, course_offering__in=offs).update(is_active=True)
        app.status = 'APPROVED'
    else:
        raise ActionError('Decision must be Approved or Rejected.')
    app.decided_by, app.decided_at = user, datetime.now().astimezone()
    app.remarks = (p.get('remarks') or '')[:200]
    app.save()
    S.refresh_result(app.student)
    S.audit(user, f'Enrollment application {app.status.lower()}', 'Enrollment Applications', app.student.roll_number, col.code)
    return {'message': f'Application {app.status.lower()}.'}


# ---- Admissions extras ----------------------------------------------------------------------------
def _app(user, pk):
    a = get(AdmissionApplication.objects.select_related('college', 'program', 'session'), pk=pk)
    if a.college_id != acting_college(user).id:
        raise ActionError('This application belongs to another college.', 403)
    return a


@action('admission_entry_test', (SA, CA))
def admission_entry_test(user, p):
    req(p, 'id')
    a = _app(user, p['id'])
    if a.status == 'ADMITTED':
        raise ActionError('An admitted applicant can no longer be edited.')
    if p.get('marks') in (None, ''):
        a.entry_test_marks = None
    else:
        total = _int(p, 'total', 'Total marks', 1, 1000) if p.get('total') not in (None, '') else a.entry_test_total
        marks = _int(p, 'marks', 'Marks obtained', 0, 1000)
        if marks > total:
            raise ActionError('Marks obtained cannot exceed the total marks.')
        a.entry_test_marks, a.entry_test_total = marks, total
    a.save(update_fields=['entry_test_marks', 'entry_test_total', 'updated_at'])
    S.audit(user, 'Recorded entry test marks', 'Entry Test', a.applicant_name, a.college.code)
    return {'message': 'Entry test marks saved.'}


@action('admission_eligibility', (SA, CA))
def admission_eligibility(user, p):
    req(p, 'id')
    a = _app(user, p['id'])
    if a.status == 'ADMITTED':
        raise ActionError('An admitted applicant can no longer be edited.')
    a.eligible = bool(p.get('eligible'))
    if not a.eligible and a.status == 'SELECTED':
        a.status = 'APPLIED'
    if p.get('remarks') is not None:
        a.remarks = str(p.get('remarks'))[:255]
    a.save(update_fields=['eligible', 'status', 'remarks', 'updated_at'])
    S.audit(user, f'Applicant marked {"eligible" if a.eligible else "not eligible"}', 'Admissions', a.applicant_name, a.college.code)
    return {'message': 'Eligibility saved.'}


@action('admission_fee_set', (SA, CA))
def admission_fee_set(user, p):
    req(p, 'id')
    a = _app(user, p['id'])
    if a.status == 'ADMITTED':
        raise ActionError('This applicant has already been admitted.')
    paid = bool(p.get('paid', True))
    a.fee_status = 'PAID' if paid else 'UNPAID'
    a.fee_paid_on = date.today() if paid else None
    a.save(update_fields=['fee_status', 'fee_paid_on', 'updated_at'])
    S.audit(user, f'Application fee marked {a.fee_status.lower()}', 'Admissions', a.applicant_name, a.college.code)
    return {'message': f'Application fee marked {a.fee_status.lower()}.'}


@action('admission_bulk', (SA, CA))
def admission_bulk(user, p):
    col = acting_college(user)
    apps = list(AdmissionApplication.objects.filter(pk__in=_ids(p), college=col).exclude(status='ADMITTED'))
    if not apps:
        raise ActionError('No editable applications in the selection (admitted applicants cannot be changed).')
    fee, elig = p.get('fee'), p.get('eligible')
    has_cat = 'category' in p and p.get('category') != '__keep__'
    cat = _category(col, p.get('category')) if has_cat else None
    if not (fee or elig or has_cat):
        raise ActionError('Choose at least one change (fee, eligibility or category).')
    for a in apps:
        if fee in ('Paid', 'Unpaid'):
            a.fee_status = 'PAID' if fee == 'Paid' else 'UNPAID'
            a.fee_paid_on = date.today() if fee == 'Paid' else None
        if elig in ('Yes', 'No'):
            a.eligible = elig == 'Yes'
            if not a.eligible and a.status == 'SELECTED':
                a.status = 'APPLIED'
        if has_cat:
            a.category = cat
        a.save()
    S.audit(user, f'Bulk updated {len(apps)} application(s)', 'Admissions', col.code, col.code)
    return {'message': f'{len(apps)} application(s) updated.'}


@action('admission_challan_create', (SA, CA))
def admission_challan_create(user, p):
    """Issue / re-issue the application-fee challan using the Prospectus / Option fees of the Custom Fields form."""
    req(p, 'id')
    a = _app(user, p['id'])
    if a.fee_status == 'PAID':
        raise ActionError('The application fee is already paid.')
    cfg = resolve_setting(a.college)
    option = p.get('option') or 'First option'
    amount = cfg.prospectus_fee if option == 'First option' else cfg.admission_option_fee
    a.fee_amount = amount
    a.fee_status = 'UNPAID' if amount else 'PAID'
    a.challan_no = ''
    a.save()
    S.audit(user, 'Issued admission challan', 'Admissions', a.applicant_name, a.college.code)
    return {'message': f'Challan {a.challan_no} issued (PKR {amount}).', 'id': a.pk}


# ---- Rooms and date sheet ------------------------------------------------------------------------
@action('room_save', (SA, CA))
def room_save(user, p):
    req(p, 'name')
    col = acting_college(user)
    name = p['name'].strip()[:60]
    r = get(ExamRoom, pk=p['id']) if p.get('id') else ExamRoom(college=col)
    if r.college_id != col.id:
        raise ActionError('This room belongs to another college.', 403)
    if ExamRoom.objects.filter(college=col, name__iexact=name).exclude(pk=r.pk).exists():
        raise ActionError(f'A room called "{name}" already exists.')
    r.name, r.building = name, (p.get('building') or '').strip()[:80]
    r.capacity = _int(p, 'capacity', 'Capacity', 1, 5000)
    r.save()
    S.audit(user, 'Saved examination room', 'Rooms', r.name, col.code)
    return {'message': 'Room saved.'}


@action('room_toggle', (SA, CA))
def room_toggle(user, p):
    r = get(ExamRoom, pk=p['id'])
    if r.college_id != acting_college(user).id:
        raise ActionError('This room belongs to another college.', 403)
    r.is_active = not r.is_active
    r.save(update_fields=['is_active'])
    return {'message': 'Room updated.'}


def _time(v, label):
    try:
        return datetime.strptime(str(v)[:5], '%H:%M').time()
    except ValueError:
        raise ActionError(f'{label} must be a valid time (HH:MM).')


@action('datesheet_save', (SA, CA))
def datesheet_save(user, p):
    req(p, 'offering', 'date', 'start')
    col = acting_college(user)
    off = get(CourseOffering.objects.select_related('course'), pk=p['offering'])
    if off.college_id != col.id:
        raise ActionError('This course belongs to another college.', 403)
    d, st = pdate(p['date'], 'Exam date'), _time(p['start'], 'Start time')
    en = _time(p['end'], 'End time') if p.get('end') else None
    if en and en <= st:
        raise ActionError('End time must be after the start time.')
    room = None
    if p.get('room'):
        room = get(ExamRoom, pk=p['room'])
        if room.college_id != col.id or not room.is_active:
            raise ActionError('Choose an active room of this college.')
        for o in DateSheetEntry.objects.filter(room=room, exam_date=d).exclude(offering=off).select_related('offering__course'):
            o_end = o.end_time or datetime.combine(d, o.start_time).replace(hour=min(23, o.start_time.hour + 3)).time()
            n_end = en or datetime.combine(d, st).replace(hour=min(23, st.hour + 3)).time()
            if st < o_end and o.start_time < n_end:
                raise ActionError(f'Room {room.name} is already used by {o.offering.course.code} at that time.')
    e = DateSheetEntry.objects.filter(offering=off).first() or DateSheetEntry(offering=off)
    e.exam_date, e.start_time, e.end_time, e.room = d, st, en, room
    e.notes = (p.get('notes') or '')[:160]
    e.save()
    S.audit(user, 'Saved date sheet entry', 'Datesheet', off.course.code, col.code)
    return {'message': 'Date sheet entry saved.'}


@action('datesheet_delete', (SA, CA))
def datesheet_delete(user, p):
    e = get(DateSheetEntry.objects.select_related('offering'), pk=p['id'])
    if e.offering.college_id != acting_college(user).id:
        raise ActionError('This entry belongs to another college.', 403)
    e.delete()
    return {'message': 'Date sheet entry removed.'}


# ---- Fee heads, structure, bulk challans ------------------------------------------------------------
DEFAULT_HEADS = [('Tuition Fee', 0), ('Admission Fee', 0), ('Registration Fee', 0), ('Examination Fee', 0),
                 ('Library Fee', 0), ('Student Card Fee', 0)]


@action('feehead_save', (SA, CA))
def feehead_save(user, p):
    req(p, 'name')
    college = optional_college(user)
    name = p['name'].strip()[:80]
    h = get(FeeHead, pk=p['id']) if p.get('id') else FeeHead(college=college)
    if h.pk and user.role == CA and h.college_id != college.id:
        raise ActionError('You can only edit your own college fee heads.', 403)
    if FeeHead.objects.filter(college=h.college if h.pk else college, name__iexact=name).exclude(pk=h.pk).exists():
        raise ActionError(f'A fee head called "{name}" already exists.')
    h.name, h.default_amount = name, _int(p, 'amount', 'Default amount')
    h.save()
    S.audit(user, 'Saved fee head', 'Feeheads', h.name)
    return {'message': 'Fee head saved.'}


@action('feehead_toggle', (SA, CA))
def feehead_toggle(user, p):
    h = get(FeeHead, pk=p['id'])
    if user.role == CA and (h.college_id is None or h.college.code != user.college_code):
        raise ActionError('You can only manage your own college fee heads.', 403)
    h.is_active = not h.is_active
    h.save(update_fields=['is_active'])
    return {'message': 'Fee head updated.'}


@action('feehead_seed', (SA, CA))
def feehead_seed(user, p):
    college = optional_college(user)
    n = 0
    for name, amt in DEFAULT_HEADS:
        _, created = FeeHead.objects.get_or_create(college=college, name=name, defaults={'default_amount': amt})
        n += created
    S.audit(user, f'Added {n} default fee head(s)', 'Feeheads', college.code if college else 'University')
    return {'message': f'{n} default fee head(s) added.'}


@action('feestructure_save', (SA, CA))
def feestructure_save(user, p):
    req(p, 'program', 'head')
    col = acting_college(user)
    prog = get(Program, code=p['program'])
    if not CollegeProgram.objects.filter(college=col, program=prog, is_active=True).exists():
        raise ActionError(f'{col.name} is not affiliated to offer {prog.name}.')
    head = get(FeeHead, pk=p['head'])
    if head.college_id and head.college_id != col.id:
        raise ActionError('That fee head belongs to another college.', 403)
    sem = _int(p, 'semester', 'Semester', 0, prog.total_semesters)
    amount = _int(p, 'amount', 'Amount')
    row, _ = FeeStructure.objects.get_or_create(college=col, program=prog, fee_head=head, semester_no=sem,
                                                defaults={'amount': amount})
    row.amount = amount
    row.save()
    S.audit(user, 'Saved fee structure', 'Fee Structure', f'{prog.code} / {head.name}', col.code)
    return {'message': 'Fee structure saved.'}


@action('feestructure_delete', (SA, CA))
def feestructure_delete(user, p):
    r = get(FeeStructure, pk=p['id'])
    if r.college_id != acting_college(user).id:
        raise ActionError('This record belongs to another college.', 403)
    r.delete()
    return {'message': 'Fee structure line removed.'}


@action('challan_bulk_create', (SA, CA))
def challan_bulk_create(user, p):
    """Fee Management: issue the semester fee challan to every student of a program / semester that has none yet."""
    req(p, 'program', 'semester', 'due_date')
    col = acting_college(user)
    prog = get(Program, code=p['program'])
    sem = _int(p, 'semester', 'Semester', 1, 12)
    due = pdate(p['due_date'], 'Due date')
    if due < S.today():
        raise ActionError('Due date cannot be in the past.')
    lines = FeeStructure.objects.filter(college=col, program=prog, semester_no__in=[0, sem], fee_head__is_active=True)
    total = sum(l.amount for l in lines)
    if total <= 0:
        raise ActionError('Define the Fee Structure for this program first (Accounts > Fee Structure).')
    session = col.academic_session
    made = skipped = 0
    studs = StudentProfile.objects.select_related('admission_session', 'current_semester').filter(
        college=col, program=prog, status='ACTIVE', current_semester__number=sem)
    for st in studs:
        sess = session or st.admission_session
        label = f'Semester {sem}'
        if StudentChallan.objects.filter(student=st, head='Semester-wise Fees', semester=label, session=sess.name).exists():
            skipped += 1
            continue
        StudentChallan.objects.create(
            student=st, challan_no=f'SEM-{st.pk}-{date.today():%Y%m%d}-{secrets.token_hex(3).upper()}',
            head='Semester-wise Fees', semester=label, session=sess.name, amount=total, due_date=due,
            status='Unpaid', bank=str(p.get('bank') or 'University Designated Bank').strip()[:80])
        made += 1
    S.audit(user, f'Issued {made} semester challan(s)', 'Fee Management', f'{prog.code} / Sem {sem}', col.code)
    return {'message': f'{made} challan(s) issued (PKR {total} each); {skipped} student(s) already had one.'}


# ---- Convocation / degree applications ----------------------------------------------------------------
@action('degree_apply', (SA, CA))
def degree_apply(user, p):
    req(p, 'student', 'kind')
    col, (st,) = _students(user, [int(p['student'])])
    if p['kind'] not in ('CONVOCATION', 'DEGREE', 'DEGREE_URGENT'):
        raise ActionError('Invalid application type.')
    if not (S.is_graduating(st) or st.status == 'COMPLETED'):
        raise ActionError('Only students of the final semester (or graduates) can apply.')
    if DegreeApplication.objects.filter(student=st, kind=p['kind']).exclude(status='REJECTED').exists():
        raise ActionError('This student already has an application of this type.')
    cfg = resolve_setting(col)
    fee = {'CONVOCATION': cfg.convocation_fee, 'DEGREE': cfg.degree_fee, 'DEGREE_URGENT': cfg.degree_fee_urgent}[p['kind']]
    DegreeApplication.objects.create(student=st, kind=p['kind'], fee_amount=fee)
    S.audit(user, 'Recorded degree / convocation application', 'Degree Applications', st.roll_number, col.code)
    return {'message': f'Application recorded (fee PKR {fee}).'}


@action('degree_decide', (SA, CA))
def degree_decide(user, p):
    req(p, 'id', 'decision')
    a = get(DegreeApplication.objects.select_related('student'), pk=p['id'])
    if a.student.college_id != acting_college(user).id:
        raise ActionError('This application belongs to another college.', 403)
    new = {'Approved': 'APPROVED', 'Rejected': 'REJECTED', 'Issued': 'ISSUED'}.get(p['decision'])
    if not new:
        raise ActionError('Decision must be Approved, Rejected or Issued.')
    a.status, a.decided_by, a.decided_at = new, user, datetime.now().astimezone()
    a.remarks = (p.get('remarks') or '')[:200]
    a.save()
    S.audit(user, f'Degree application {new.lower()}', 'Degree Applications', a.student.roll_number, a.student.college.code)
    return {'message': f'Application {new.lower()}.'}


# ---- Student self-service: evaluation and exit survey ------------------------------------------------------
def _stars(p, *keys):
    out = {}
    for k in keys:
        try:
            v = int(p.get(k))
        except (TypeError, ValueError):
            raise ActionError('Rate every question from 1 to 5.')
        if not 1 <= v <= 5:
            raise ActionError('Ratings must be between 1 and 5.')
        out[k] = v
    return out


@action('evaluation_submit', (ST,))
def evaluation_submit(user, p):
    st = getattr(user, 'student_profile', None)
    if st is None:
        raise ActionError('Student profile not found.', 403)
    req(p, 'offering')
    off = get(CourseOffering.objects.select_related('course'), pk=p['offering'])
    if not StudentEnrollment.objects.filter(student=st, course_offering=off, is_active=True).exists():
        raise ActionError('You can only evaluate courses you are registered in.', 403)
    r = _stars(p, 'r_content', 'r_delivery', 'r_assessment', 'r_overall')
    if CourseEvaluation.objects.filter(offering=off, student=st).exists():
        raise ActionError('You have already evaluated this course.')
    CourseEvaluation.objects.create(offering=off, student=st, comment=(p.get('comment') or '')[:300], **r)
    S.audit(user, 'Submitted course evaluation', 'Evaluation', off.course.code, st.college.code)
    return {'message': 'Thank you. Your evaluation was submitted anonymously to the college.'}


@action('survey_submit', (ST,))
def survey_submit(user, p):
    st = getattr(user, 'student_profile', None)
    if st is None:
        raise ActionError('Student profile not found.', 403)
    if not (S.is_graduating(st) or st.status == 'COMPLETED'):
        raise ActionError('The graduating student survey is only for final-semester students.', 403)
    if GraduateSurvey.objects.filter(student=st).exists():
        raise ActionError('You have already submitted the survey.')
    r = _stars(p, 'r_curriculum', 'r_faculty', 'r_facilities', 'r_overall')
    plan = p.get('plan') if p.get('plan') in ('JOB', 'STUDY', 'BUSINESS', 'OTHER') else 'OTHER'
    GraduateSurvey.objects.create(student=st, plan=plan, comment=(p.get('comment') or '')[:300], **r)
    S.audit(user, 'Submitted graduating student survey', 'Survey', st.roll_number, st.college.code)
    return {'message': 'Thank you. Your survey was submitted.'}
