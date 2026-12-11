"""All write operations. Each action validates role, college isolation and business rules
server-side, writes an audit entry, and returns a short message."""
import secrets
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.contrib.auth import get_user_model
from django.db import transaction
from decimal import Decimal, InvalidOperation
from apps.exams import student_admin as SAD
from django.db.models import Q as models_Q
from django.utils import timezone

from apps.academics.models import (
    AcademicSession, AdmissionApplication, ApplicationDocument, AttendanceCorrection, AttendanceEntry, NoticeAttachment, NoticeRead, AttendanceSession, CustomField, College, CollegeProgram, Course, CourseOffering, Department, Faculty,
    Notice, Program, Semester, StudentEnrollment, StudentProfile,
)
from apps.exams import services as S
from apps.exams.models import (
    Cutlist, CutlistEntry, DMC, Degree, FeeDeadline, FeePayment, MarksEntry, MarksSheet, Penalty, ResultRecord,
    RollNumberSlip, StudentChallan, Transcript, TranscriptRequest, ResultModificationRequest,
)

User = get_user_model()
SA, CA, TE, ST = 'UNIVERSITY_ADMIN', 'COLLEGE_ADMIN', 'TEACHER', 'STUDENT'
AC = 'ASSISTANT_CONTROLLER'          # Assistant Controller (Examinations): below SA, above CA
UNI = (SA, AC)                       # the two university-level roles that can select a working college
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
    # The working college chosen in the Controller / Assistant Controller portal lives in the
    # server-side session. It is attached to the user for this one call so every guard below
    # (and the audit trail) sees the same value; it is reset on every dispatch.
    user._campus = _session_campus(user, request)
    with transaction.atomic():
        if name in ('profile_email', 'campus_select'):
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


def _session_campus(user, request):
    """Working college selected by a university-level user ('' = all affiliated colleges)."""
    if user.role not in UNI or request is None or not hasattr(request, 'session'):
        return ''
    code = str(request.session.get('upr_campus') or '').strip().upper()
    return code if code and College.objects.filter(code=code).exists() else ''


def campus_of(user):
    """The working college of a university-level user for the current action ('' = none selected)."""
    return (getattr(user, '_campus', '') or '') if user.role in UNI else ''


def campus_guard(user, college_code):
    """Once an affiliated college is selected, a university-level user may change that college ONLY."""
    campus = campus_of(user)
    if campus and college_code != campus:
        raise ActionError(
            f'You are working inside {campus}, but this record belongs to {college_code}. '
            f'Switch the working college (Campuses page) before changing it.', 403)


def global_guard(user, what):
    """University-wide changes (they would reach every college) need the "all colleges" view."""
    campus = campus_of(user)
    if campus:
        raise ActionError(
            f'You are working inside {campus}. {what} is a university-wide change that would apply to '
            f'all affiliated colleges. Choose "All Affiliated Colleges" on the Campuses page first.', 403)


def scope_guard(user, college_code, what):
    """Guard a record that may belong to one college (code) or to the whole university (empty)."""
    if college_code:
        campus_guard(user, college_code)
    else:
        global_guard(user, what)


def acting_college(user):
    """College a college-bound write acts on: the college admin's own, or a controller's selected one."""
    if user.role == CA:
        return get(College, code=user.college_code)
    campus = campus_of(user)
    if not campus:
        raise ActionError('Select an affiliated college first (Campuses page). Course and teacher '
                          'changes always apply to one college only.')
    return get(College, code=campus)


def uni_college(user, code):
    """Resolve the college of a notice / custom field / seat setting for a university-level user.
    The selected working college always wins, so a change can never spill into other colleges."""
    code, campus = str(code or '').strip().upper(), campus_of(user)
    if campus:
        if code and code != campus:
            campus_guard(user, code)
        return get(College, code=campus)
    return get(College, code=code) if code else None


def own_college(user, college_code):
    if user.role == CA and user.college_code != college_code:
        raise ActionError('Security violation: you cannot access another college\'s data.', 403)
    campus_guard(user, college_code)


def offerings_in_scope(user, ids):
    """Offerings for a bulk operation. With a working college selected, every id must belong to it."""
    qs = CourseOffering.objects.filter(id__in=ids).select_related('college', 'course')
    campus = campus_of(user)
    if campus and qs.exclude(college__code=campus).exists():
        raise ActionError(f'Some selected courses are outside {campus}. You are working inside {campus}; '
                          f'switch the working college or deselect those courses.', 403)
    return qs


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
        campus_guard(user, c.code)
    else:
        global_guard(user, 'Adding a new affiliated college')
        if College.objects.filter(code__iexact=code).exists():
            raise ActionError(f'A college with code {code} already exists.')
        c = College()
    if College.objects.filter(code__iexact=code).exclude(pk=c.pk).exists():
        raise ActionError(f'A college with code {code} already exists.')
    old_code = c.code
    c.code, c.name, c.location = code, p['name'].strip(), p['loc'].strip()
    c.contact_number, c.address = p.get('contact', ''), p.get('address', '')
    gender = {'Boys': 'BOYS', 'Girls': 'GIRLS', 'Co-Education': 'COED'}.get(p.get('gender'), c.gender_type or 'COED')
    c.gender_type = gender
    try:
        c.application_fee = Decimal(str(p.get('fee') or 0))
        if c.application_fee < 0 or c.application_fee > 1000000:
            raise InvalidOperation
    except InvalidOperation:
        raise ActionError('Application fee must be a number between 0 and 1,000,000.')
    c.affiliation_number = (p.get('affNo') or '').strip()
    c.affiliation_date = pdate(p['affDate'], 'Affiliation date') if p.get('affDate') else None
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
    campus_guard(user, c.code)
    c.is_active = not c.is_active
    c.save()
    S.audit(user, f'{"Activated" if c.is_active else "Deactivated"} college', 'Colleges', c.code)
    return {'message': 'College status updated.'}


@action('college_programs', (SA,))
def college_programs(user, p):
    c = get(College, code=p['code'])
    campus_guard(user, c.code)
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
    campus_guard(user, college.code)
    first, _, last = p['name'].strip().partition(' ')
    password = None
    if p.get('pk'):
        u = get(User, pk=p['pk'], role=CA)
        campus_guard(user, u.college_code)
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
    campus_guard(user, u.college_code)
    u.is_active = not u.is_active
    u.save()
    S.audit(user, f'{"Activated" if u.is_active else "Deactivated"} college admin', 'Colleges', u.username, u.college_code)
    return {'message': 'Admin status updated.'}


# ---- Assistant Controllers (Examinations): created and managed by the Controller (SA) only ----------
@action('controller_save', (SA,))
def controller_save(user, p):
    """Create or edit an Assistant Controller account (university-wide, examination management)."""
    req(p, 'name', 'user', 'email')
    global_guard(user, 'Managing an Assistant Controller account')
    username = p['user'].strip()
    if not username or len(username) > 150 or ' ' in username:
        raise ActionError('Username is required (no spaces, up to 150 characters).')
    first, _, last = p['name'].strip().partition(' ')
    password = None
    if p.get('pk'):
        u = get(User, pk=p['pk'], role=AC)
    else:
        u = User(role=AC)
        password = secrets.token_urlsafe(9)          # random one-time password, shown once to the Controller
        u.set_password(password)
    if User.objects.filter(username__iexact=username).exclude(pk=u.pk).exists():
        raise ActionError('That username is already taken.')
    email = p['email'].strip()
    if User.objects.filter(email__iexact=email).exclude(pk=u.pk).exists():
        raise ActionError('That email address is already in use.')
    u.username, u.first_name, u.last_name, u.email = username, first, last, email
    u.college_code = ''                              # university-wide: never bound to one college
    u.designation = (p.get('desig') or u.designation or 'Assistant Controller of Examinations').strip()[:100]
    u.department = (p.get('dept') or u.department or 'Examinations').strip()[:100]
    u.joining_date = pdate(p['joined'], 'Joining date') if p.get('joined') else u.joining_date
    if p.get('status'):
        u.is_active = p['status'] == 'Active'
    u.save()
    S.audit(user, 'Saved assistant controller', 'Assistant Controllers', u.username, 'All')
    return {'message': 'Assistant Controller saved.' + (f' Temporary password: {password}' if password else '')}


@action('controller_toggle', (SA,))
def controller_toggle(user, p):
    global_guard(user, 'Managing an Assistant Controller account')
    u = get(User, pk=p['pk'], role=AC)
    u.is_active = not u.is_active
    u.save(update_fields=['is_active'])
    S.audit(user, f'{"Activated" if u.is_active else "Deactivated"} assistant controller', 'Assistant Controllers',
            u.username, 'All')
    return {'message': 'Assistant Controller status updated.'}


@action('program_save', (SA,))
def program_save(user, p):
    req(p, 'id', 'name', 'type', 'disc')
    global_guard(user, 'Changing a program')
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
    if 'dept' in p:
        prog.department = get(Department, code=p['dept']) if p['dept'] else None
    prog.save()
    for n in range(1, prog.total_semesters + 1):
        Semester.objects.get_or_create(program=prog, number=n, defaults={'title': f'Semester {n}'})
    S.audit(user, 'Saved program', 'Administration', code)
    return {'message': 'Program saved.'}


@action('session_save', (SA,))
def session_save(user, p):
    req(p, 'name', 'start', 'end')
    global_guard(user, 'Changing an academic session')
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
    u.designation = (p.get('desig') or '').strip()
    u.joining_date = pdate(p['joined'], 'Joining date') if p.get('joined') else None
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


@action('assign_teacher', (CA, AC, SA))
def assign_teacher(user, p):
    off = get_offering(user, p['offering'])
    _assign(user, off, p.get('teacher', ''))
    S.audit(user, 'Updated teacher assignment', 'Courses', off.course.code)
    return {'message': 'Teacher assignment updated.'}


@action('assign_courses', (CA, AC, SA))
def assign_courses(user, p):
    t = get(User, pk=p['teacher_pk'], role=TE)
    own_college(user, t.college_code)
    chosen = set(int(x) for x in p.get('offerings', []))
    for off in CourseOffering.objects.filter(college__code=t.college_code):
        if off.id in chosen:
            _assign(user, off, t.username)
        elif off.teacher_id == t.id:
            _assign(user, off, '')
    S.audit(user, 'Assigned courses to teacher', 'Teachers', t.username)
    return {'message': 'Courses assigned.'}


@action('course_save', (CA, AC, SA))
def course_save(user, p):
    """Offer (or edit) a course. A college admin works on their own college; a controller works on the
    ONE affiliated college selected in the portal, so an offering can never leak into another college."""
    req(p, 'code', 'title', 'program', 'sem')
    prog = get(Program, name=p['program'])
    college = acting_college(user)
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
            raise ActionError(f'This course is already offered at {college.name}.')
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
@action('lock_set', (SA, AC))
def lock_set(user, p):
    to_lock = p.get('to') == 'Locked'
    ids = p.get('offerings') or []
    if not ids:
        raise ActionError('Select at least one course.')
    n = 0
    for off in offerings_in_scope(user, ids):
        lk = S.ensure_lock(off)
        lk.is_locked, lk.central = to_lock, to_lock
        lk.sched_date, lk.sched_type = None, ''
        lk.save()
        n += 1
    S.audit(user, f'{"Locked" if to_lock else "Unlocked"} courses (central)', 'Locking', f'{n} course(s)')
    return {'message': f'{"Locked" if to_lock else "Unlocked"} {n} course(s).'}


@action('lock_schedule', (SA, AC))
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
    for off in offerings_in_scope(user, ids):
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


@action('cutlist_review', (SA, AC))
def cutlist_review(user, p):
    req(p, 'id', 'status')
    cutlist = get(Cutlist.objects.select_related('college'), pk=p['id'])
    campus_guard(user, cutlist.college.code)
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


@action('result_verify', (SA, AC))
def result_verify(user, p):
    st, rr = _result(user, p['pk'])
    if rr.mismatch:
        raise ActionError('Resolve the mismatch first.')
    rr.verified = True
    rr.notif_state = ResultRecord.Notif.FINAL
    rr.save()
    S.audit(user, 'Verified and released result', 'Result Verification', st.roll_number, st.college.code)
    return {'message': 'Result verified and released to the student portal.'}


@action('result_resolve', (SA, AC))
def result_resolve(user, p):
    st, rr = _result(user, p['pk'])
    if not rr.mismatch:
        raise ActionError('No mismatch to resolve.')
    rr.notif_status, rr.verified = '', True
    rr.notif_state = ResultRecord.Notif.FINAL
    rr.save()
    S.audit(user, 'Resolved and released result mismatch', 'Result Verification', st.roll_number, st.college.code)
    return {'message': 'Mismatch resolved and result released to the student portal.'}


@action('result_modify', (SA, AC, CA))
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


@action('result_request_review', (SA, AC))
def result_request_review(user, p):
    req(p, 'request_id', 'decision')
    if p['decision'] not in ('Approved', 'Rejected'):
        raise ActionError('Decision must be Approved or Rejected.')
    try:
        request = ResultModificationRequest.objects.select_related('student', 'student__result').get(pk=p['request_id'])
    except ResultModificationRequest.DoesNotExist:
        raise ActionError('Modification request not found.', 404)
    campus_guard(user, request.student.college.code)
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


@action('notif_state', (SA, AC))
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


@action('roll_slip_issue', (SA, AC))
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


@action('roll_slip_issue_bulk', (SA, AC))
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
    campus_guard(user, first.college.code)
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

@action('dmc_generate', (SA, AC))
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


@action('dmc_advance', (SA, AC))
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


@action('dmc_print', (SA, AC))
def dmc_print(user, p):
    st = get_student(user, p['pk'])
    d = get(DMC, student=st)
    if d.status == 'Ready for Printing':
        d.status = 'Printed'
        d.save()
    S.audit(user, 'Printed DMC', 'DMC', st.roll_number, st.college.code)
    return {'message': 'DMC printed.'}


@action('transcript_issue', (SA, AC))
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


@action('degree_print', (SA, AC))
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


@action('penalty_verify', (SA, AC))
def penalty_verify(user, p):
    pen = get(Penalty.objects.select_related('student__college'), pk=p['id'])
    campus_guard(user, pen.student.college.code)
    pen.compliant = True
    pen.save()
    S.audit(user, 'Verified penalty compliance', 'Penalty Verification', pen.student.roll_number, pen.student.college.code)
    return {'message': 'Compliance verified.'}


@action('penalty_set', (SA, AC))
def penalty_set(user, p):
    st = get(StudentProfile.objects.select_related('college'), pk=p['student'])
    campus_guard(user, st.college.code)
    status = p.get('status', 'Imposed')
    if status not in ('Imposed', 'Paid', 'Waived'):
        raise ActionError('Invalid penalty status.')
    req(p, 'details')
    if p.get('id'):
        pen = get(Penalty, pk=p['id'], student=st)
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
    campus_guard(user, d.college.code)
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
    campus_guard(user, challan.student.college.code)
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


@action('profile_email', (SA, AC, CA, TE, ST))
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


# ---- Campus / college selection (Controller and Assistant Controller work inside ONE affiliated college) --
@action('campus_select', (SA, AC))
def campus_select(user, p, request=None):
    code = str(p.get('code') or '').strip().upper()
    if code:
        c = get(College, code=code)
        request.session['upr_campus'] = c.code
        return {'message': f'Working college: {c.name}.'}
    request.session.pop('upr_campus', None)
    return {'message': 'Showing all affiliated colleges.'}


# ---- Faculties & departments (Faculty -> Department -> Program) --------------------------------
@action('faculty_save', (SA,))
def faculty_save(user, p):
    req(p, 'name', 'code')
    global_guard(user, 'Changing a faculty')
    code = p['code'].strip().upper()
    f = get(Faculty, pk=p['pk']) if p.get('pk') else Faculty()
    if Faculty.objects.filter(code__iexact=code).exclude(pk=f.pk).exists():
        raise ActionError(f'A faculty with code {code} already exists.')
    f.code, f.name = code, p['name'].strip()
    f.save()
    S.audit(user, 'Saved faculty', 'Administration', code)
    return {'message': 'Faculty saved.'}


@action('faculty_toggle', (SA,))
def faculty_toggle(user, p):
    global_guard(user, 'Changing a faculty')
    f = get(Faculty, pk=p['pk'])
    f.is_active = not f.is_active
    f.save()
    S.audit(user, f'{"Activated" if f.is_active else "Deactivated"} faculty', 'Administration', f.code)
    return {'message': 'Faculty status updated.'}


@action('department_save', (SA,))
def department_save(user, p):
    req(p, 'name', 'code', 'faculty')
    global_guard(user, 'Changing a department')
    code = p['code'].strip().upper()
    d = get(Department, pk=p['pk']) if p.get('pk') else Department()
    if Department.objects.filter(code__iexact=code).exclude(pk=d.pk).exists():
        raise ActionError(f'A department with code {code} already exists.')
    d.faculty = get(Faculty, code=p['faculty'])
    d.code, d.name = code, p['name'].strip()
    d.head_name, d.head_designation = (p.get('head') or '').strip()[:150], (p.get('headDesig') or '').strip()[:100]
    d.save()
    S.audit(user, 'Saved department', 'Administration', code)
    return {'message': 'Department saved.'}


@action('department_toggle', (SA,))
def department_toggle(user, p):
    global_guard(user, 'Changing a department')
    d = get(Department, pk=p['pk'])
    d.is_active = not d.is_active
    d.save()
    S.audit(user, f'{"Activated" if d.is_active else "Deactivated"} department', 'Administration', d.code)
    return {'message': 'Department status updated.'}


# ---- Admissions (college admin; only for programs the college is affiliated to offer) ----------
def _own_application(user, pk):
    a = get(AdmissionApplication.objects.select_related('college', 'program', 'session'), pk=pk)
    own_college(user, a.college.code)
    return a


@action('admission_save', (CA,))
def admission_save(user, p):
    req(p, 'name', 'progId', 'session')
    college = get(College, code=user.college_code)
    prog = get(Program, code=p['progId'])
    if not CollegeProgram.objects.filter(college=college, program=prog, is_active=True).exists():
        raise ActionError(f'{college.name} is not affiliated to offer {prog.name}.')
    sess = get(AcademicSession, name=p['session'])
    try:
        obt, tot = int(p.get('obt') or 0), int(p.get('total') or 1100)
    except ValueError:
        raise ActionError('Marks must be numbers.')
    if tot <= 0 or obt < 0 or obt > tot:
        raise ActionError('Obtained marks must be between 0 and the total marks.')
    if p.get('id'):
        a = _own_application(user, p['id'])
        if a.status == AdmissionApplication.Status.ADMITTED:
            raise ActionError('An admitted applicant can no longer be edited.')
    else:
        a = AdmissionApplication(college=college, fee_amount=college.application_fee,
                                 fee_status='PAID' if not college.application_fee else 'UNPAID')
        if not college.application_fee:
            a.fee_paid_on = date.today()
    a.program, a.session = prog, sess
    a.applicant_name, a.father_name = p['name'].strip(), (p.get('father') or '').strip()
    a.cnic, a.email, a.phone = (p.get('cnic') or '').strip(), (p.get('email') or '').strip(), (p.get('phone') or '').strip()
    a.marks_obtained, a.marks_total = obt, tot
    a.save()
    S.audit(user, 'Saved admission application', 'Admissions', a.applicant_name)
    return {'message': 'Application saved.'}


@action('admission_decide', (CA,))
def admission_decide(user, p):
    a = _own_application(user, p['id'])
    if a.status == AdmissionApplication.Status.ADMITTED:
        raise ActionError('This applicant has already been admitted.')
    new = {'Selected': 'SELECTED', 'Rejected': 'REJECTED', 'Applied': 'APPLIED'}.get(p.get('decision'))
    if not new:
        raise ActionError('Decision must be Selected, Rejected or Applied.')
    if new == 'SELECTED' and a.fee_status != 'PAID':
        raise ActionError('The application fee is not paid yet. Mark it paid before selecting this applicant.')
    if new == 'SELECTED' and a.status != 'SELECTED':
        cp = CollegeProgram.objects.filter(college=a.college, program=a.program).first()
        if cp and cp.seats:
            taken = AdmissionApplication.objects.filter(college=a.college, program=a.program, session=a.session,
                                                        status__in=['SELECTED', 'ADMITTED']).count()
            if taken >= cp.seats:
                raise ActionError(f'All {cp.seats} approved seats of {a.program.name} are already filled.')
    a.status, a.remarks = new, (p.get('remarks') or '')[:255]
    a.save()
    S.audit(user, f'Admission {new.lower()}', 'Admissions', a.applicant_name)
    return {'message': f'Applicant marked {new.title()}.'}


@action('admission_merit', (CA,))
def admission_merit(user, p):
    """Select the top N applied candidates (by merit) for one affiliated program and session."""
    req(p, 'progId', 'session')
    cp = CollegeProgram.objects.filter(college__code=user.college_code, program__code=p['progId']).first()
    try:
        seats = int(p.get('seats') or (cp.seats if cp else 0) or 0)
    except ValueError:
        raise ActionError('Seats must be a number.')
    if seats < 1:
        raise ActionError('No seats are set for this program. Enter the number of seats here, or save the approved seats first (Approved Seats).')
    qs = AdmissionApplication.objects.filter(college__code=user.college_code, program__code=p['progId'],
                                             session__name=p['session'])
    already = qs.filter(status__in=['SELECTED', 'ADMITTED']).count()
    free = max(seats - already, 0)
    pool = sorted(qs.filter(status='APPLIED', fee_status='PAID'), key=lambda a: (-a.merit, a.created_at))
    for a in pool[:free]:
        a.status = AdmissionApplication.Status.SELECTED
        a.save(update_fields=['status', 'updated_at'])
    S.audit(user, f'Merit list generated ({len(pool[:free])} selected)', 'Admissions', p['progId'])
    return {'message': f'{len(pool[:free])} applicant(s) selected on merit ({already} seat(s) already filled).'}


@action('admission_admit', (CA,))
def admission_admit(user, p):
    a = _own_application(user, p['id'])
    if a.status != AdmissionApplication.Status.SELECTED:
        raise ActionError('Only selected applicants can be admitted.')
    college = a.college
    if not CollegeProgram.objects.filter(college=college, program=a.program, is_active=True).exists():
        raise ActionError(f'{college.name} is no longer affiliated to offer {a.program.name}.')
    try:
        prof, password = SAD.create_student(college, a.program, a.session, a.applicant_name, a.father_name,
                                            a.email, p.get('roll') or '', 1)
    except SAD.StudentCreateError as e:
        raise ActionError(str(e))
    a.status, a.student = AdmissionApplication.Status.ADMITTED, prof
    a.save()
    roll = prof.roll_number
    SAD.attach_application_photo(prof, a)
    emailed = SAD.email_credentials(prof, password)
    S.audit(user, 'Admitted applicant as student', 'Admissions', roll)
    return {'message': f'{a.applicant_name} admitted.' + (' Login details were emailed.' if emailed else ' No email was sent: give the login details to the student.'),
            'roll': roll, 'password': password, 'emailed': emailed, 'name': a.applicant_name, 'email': prof.user.email}


# ---- Notice board --------------------------------------------------------------------------------
@action('notice_save', (SA, AC, CA))
def notice_save(user, p):
    req(p, 'title', 'body')
    aud = {'Everyone': 'ALL', 'College admins & teachers': 'STAFF', 'Students': 'STUDENTS'}.get(p.get('audience'), 'ALL')
    if user.role == CA:
        college = get(College, code=user.college_code)
    else:
        college = uni_college(user, p.get('college'))
    if p.get('id'):
        n = get(Notice.objects.select_related('college'), pk=p['id'])
        if user.role == CA and n.college_id != college.id:
            raise ActionError('You can only edit your own college notices.', 403)
        if user.role in UNI:
            scope_guard(user, n.college.code if n.college_id else '', 'Editing a university-wide notice')
    else:
        n = Notice(posted_by=user)
    n.college, n.title, n.body, n.audience = college, p['title'].strip(), p['body'].strip(), aud
    n.expires_on = pdate(p['expires'], 'Expiry date') if p.get('expires') else None
    n.save()
    S.audit(user, 'Saved notice', 'Notice Board', n.title[:60])
    return {'message': 'Notice published.'}


@action('notice_toggle', (SA, AC, CA))
def notice_toggle(user, p):
    n = get(Notice.objects.select_related('college'), pk=p['id'])
    if user.role == CA and (n.college_id is None or n.college.code != user.college_code):
        raise ActionError('You can only manage your own college notices.', 403)
    if user.role in UNI:
        scope_guard(user, n.college.code if n.college_id else '', 'Publishing or unpublishing a university-wide notice')
    n.is_published = not n.is_published
    n.save()
    S.audit(user, f'{"Published" if n.is_published else "Unpublished"} notice', 'Notice Board', n.title[:60])
    return {'message': 'Notice updated.'}


@action('seats_save', (SA, CA))
def seats_save(user, p):
    """Approved intake for one college/program affiliation. College admins may only set their own college."""
    req(p, 'progId')
    code = user.college_code if user.role == CA else (p.get('college') or campus_of(user))
    campus_guard(user, code)
    cp = get(CollegeProgram, college__code=code, program__code=p['progId'])
    try:
        n = int(p.get('seats') or 0)
    except ValueError:
        raise ActionError('Seats must be a number.')
    if n < 0 or n > 5000:
        raise ActionError('Seats must be between 0 and 5000.')
    cp.seats = n
    cp.save(update_fields=['seats'])
    S.audit(user, f'Set seats to {n}', 'Admissions', f'{code}/{p["progId"]}')
    return {'message': 'Approved seats saved.'}


# ---- Attendance (teacher submits per lecture; final once submitted) ---------------------------
@action('attendance_submit', (TE,))
def attendance_submit(user, p):
    off = get(CourseOffering.objects.select_related('course', 'college'), course__code=p.get('code'), teacher=user)
    d = pdate(p.get('date'), 'Attendance date')
    if d > date.today():
        raise ActionError('Attendance cannot be marked for a future date.')
    lecture = (p.get('lecture') or 'Lecture 1').strip()[:60]
    if AttendanceSession.objects.filter(offering=off, date=d, lecture=lecture).exists():
        raise ActionError(f'Attendance for {lecture} on {d} is already submitted and cannot be edited.', 403)
    studs = {s.roll_number: s for s in S.enrolled_students(off)}
    if not studs:
        raise ActionError('No students are enrolled in this course.')
    rows = p.get('entries') or {}
    if set(rows) != set(studs):
        raise ActionError('Attendance must be marked for every enrolled student.')
    for roll, e in rows.items():
        if (e.get('st') or '') not in ('Present', 'Absent', 'Leave'):
            raise ActionError(f'Invalid attendance status for {roll}.')
    with transaction.atomic():
        sess = AttendanceSession.objects.create(offering=off, date=d, lecture=lecture, submitted_by=user)
        code = {'Present': 'P', 'Absent': 'A', 'Leave': 'L'}
        AttendanceEntry.objects.bulk_create([
            AttendanceEntry(session=sess, student=studs[r], status=code[e['st']], remark=(e.get('rem') or '')[:200])
            for r, e in rows.items()])
    S.audit(user, 'Submitted attendance', 'Attendance', f'{off.course.code} {d} {lecture}')
    return {'message': f'Attendance submitted for {len(rows)} students.'}


# ---- Custom fields -------------------------------------------------------------------------------
@action('customfield_save', (SA, CA))
def customfield_save(user, p):
    req(p, 'label', 'entity', 'kind')
    if p['entity'] not in ('STUDENT', 'TEACHER') or p['kind'] not in ('TEXT', 'NUMBER', 'DATE', 'CHOICE'):
        raise ActionError('Invalid entity or field type.')
    choices = ','.join(c.strip() for c in str(p.get('choices') or '').split(',') if c.strip())
    if p['kind'] == 'CHOICE' and not choices:
        raise ActionError('A choice field needs at least one option.')
    college = get(College, code=user.college_code) if user.role == CA else uni_college(user, p.get('college'))
    f = get(CustomField.objects.select_related('college'), pk=p['id']) if p.get('id') else CustomField()
    if f.pk and user.role in UNI:
        scope_guard(user, f.college.code if f.college_id else '', 'Editing a university-wide custom field')
    if CustomField.objects.filter(entity=p['entity'], label__iexact=p['label'].strip(), college=college).exclude(pk=f.pk).exists():
        raise ActionError(f'A {p["entity"].lower()} field called "{p["label"].strip()}" already exists here.')
    if f.pk and user.role == CA and f.college_id != college.id:
        raise ActionError('You can only edit your own college fields.', 403)
    f.college, f.entity, f.label, f.kind, f.choices = college, p['entity'], p['label'].strip()[:80], p['kind'], choices
    f.required = bool(p.get('required'))
    f.save()
    S.audit(user, 'Saved custom field', 'Custom Fields', f.label)
    return {'message': 'Custom field saved.'}


@action('customfield_toggle', (SA, CA))
def customfield_toggle(user, p):
    f = get(CustomField.objects.select_related('college'), pk=p['id'])
    if user.role == CA and (f.college_id is None or f.college.code != user.college_code):
        raise ActionError('You can only manage your own college fields.', 403)
    if user.role in UNI:
        scope_guard(user, f.college.code if f.college_id else '', 'Changing a university-wide custom field')
    f.is_active = not f.is_active
    f.save(update_fields=['is_active'])
    S.audit(user, f'{"Activated" if f.is_active else "Deactivated"} custom field', 'Custom Fields', f.label)
    return {'message': 'Custom field updated.'}


@action('customvalues_save', (SA, CA))
def customvalues_save(user, p):
    req(p, 'entity', 'pk')
    ent = p['entity']
    if ent == 'STUDENT':
        rec = get(StudentProfile.objects.select_related('college'), pk=p['pk'])
        code = rec.college.code
    elif ent == 'TEACHER':
        rec = get(User, pk=p['pk'], role=TE)
        code = rec.college_code
    else:
        raise ActionError('Invalid entity.')
    own_college(user, code)
    defs = CustomField.objects.filter(entity=ent, is_active=True).filter(models_Q(college__isnull=True) | models_Q(college__code=code))
    vals, out = p.get('values') or {}, dict(rec.custom_data or {})
    for f in defs:
        v = str(vals.get(str(f.id), '') if vals.get(str(f.id)) is not None else '').strip()
        if not v:
            if f.required:
                raise ActionError(f'"{f.label}" is required.')
            out.pop(str(f.id), None)
            continue
        if f.kind == 'NUMBER':
            try:
                float(v)
            except ValueError:
                raise ActionError(f'"{f.label}" must be a number.')
        elif f.kind == 'DATE':
            pdate(v, f.label)
        elif f.kind == 'CHOICE' and v not in [c.strip() for c in f.choices.split(',')]:
            raise ActionError(f'"{f.label}" must be one of: {f.choices}.')
        out[str(f.id)] = v[:300]
    rec.custom_data = out
    rec.save(update_fields=['custom_data'])
    S.audit(user, 'Saved custom field values', 'Custom Fields', str(p['pk']))
    return {'message': 'Custom field values saved.'}


# ---- Admission fee / documents ---------------------------------------------------------------
@action('admission_fee_mark', (CA,))
def admission_fee_mark(user, p):
    a = _own_application(user, p['id'])
    if a.status == AdmissionApplication.Status.ADMITTED:
        raise ActionError('This applicant has already been admitted.')
    paid = bool(p.get('paid', True))
    a.fee_status = 'PAID' if paid else 'UNPAID'
    a.fee_paid_on = date.today() if paid else None
    a.save(update_fields=['fee_status', 'fee_paid_on', 'updated_at'])
    S.audit(user, f'Application fee marked {a.fee_status.lower()}', 'Admissions', a.applicant_name)
    return {'message': f'Application fee marked {a.fee_status.lower()}.'}


@action('admission_doc_delete', (CA,))
def admission_doc_delete(user, p):
    d = get(ApplicationDocument.objects.select_related('application__college'), pk=p['id'])
    own_college(user, d.application.college.code)
    if d.application.status == AdmissionApplication.Status.ADMITTED:
        raise ActionError('Documents of an admitted applicant cannot be removed.')
    d.file.delete(save=False)
    d.delete()
    S.audit(user, 'Deleted application document', 'Admissions', d.application.applicant_name)
    return {'message': 'Document removed.'}


# ---- Notice attachments / read receipts ---------------------------------------------------------
@action('notice_attach_delete', (SA, AC, CA))
def notice_attach_delete(user, p):
    a = get(NoticeAttachment.objects.select_related('notice__college'), pk=p['id'])
    if user.role == CA and (a.notice.college_id is None or a.notice.college.code != user.college_code):
        raise ActionError('You can only manage your own college notices.', 403)
    if user.role in UNI:
        scope_guard(user, a.notice.college.code if a.notice.college_id else '', 'Removing a university-wide notice attachment')
    a.file.delete(save=False)
    a.delete()
    return {'message': 'Attachment removed.'}


@action('notice_read', (SA, AC, CA, TE, ST))
def notice_read(user, p):
    """Mark notices as read. Only notices this user is actually allowed to see are recorded."""
    from apps.exams import bootstrap
    ids = {int(i) for i in (p.get('ids') or []) if str(i).isdigit()}
    visible = {n['id'] for n in bootstrap.build(user)['notices']}
    n = 0
    for nid in ids & visible:
        _, made = NoticeRead.objects.get_or_create(notice_id=nid, user=user)
        n += made
    return {'message': f'{n} notice(s) marked read.'}


# ---- Attendance correction requests -------------------------------------------------------------
@action('attendance_correct_request', (TE,))
def attendance_correct_request(user, p):
    req(p, 'session', 'roll', 'status', 'reason')
    e = get(AttendanceEntry.objects.select_related('session__offering__course', 'student'),
            session_id=p['session'], student__roll_number=p['roll'], session__offering__teacher=user)
    code = {'Present': 'P', 'Absent': 'A', 'Leave': 'L'}.get(p['status'])
    if not code:
        raise ActionError('Status must be Present, Absent or Leave.')
    if code == e.status:
        raise ActionError('The student already has that status.')
    if AttendanceCorrection.objects.filter(entry=e, status='PENDING').exists():
        raise ActionError('A correction for this student is already pending.')
    AttendanceCorrection.objects.create(entry=e, new_status=code, reason=p['reason'].strip()[:255], requested_by=user)
    S.audit(user, 'Requested attendance correction', 'Attendance', f'{p["roll"]} {e.session.offering.course.code}')
    return {'message': 'Correction sent to the college admin for approval.'}


@action('attendance_correct_decide', (CA,))
def attendance_correct_decide(user, p):
    c = get(AttendanceCorrection.objects.select_related('entry__session__offering__college', 'entry__student'), pk=p['id'])
    own_college(user, c.entry.session.offering.college.code)
    if c.status != 'PENDING':
        raise ActionError('This request has already been decided.')
    approve = p.get('decision') == 'Approved'
    if p.get('decision') not in ('Approved', 'Rejected'):
        raise ActionError('Decision must be Approved or Rejected.')
    if approve:
        c.entry.status = c.new_status
        c.entry.save(update_fields=['status'])
    c.status, c.decided_by, c.decided_at = ('APPROVED' if approve else 'REJECTED'), user, timezone.now()
    c.decision_note = (p.get('note') or '')[:255]
    c.save()
    S.audit(user, f'Attendance correction {c.status.lower()}', 'Attendance', c.entry.student.roll_number)
    return {'message': f'Correction {c.status.lower()}.'}
