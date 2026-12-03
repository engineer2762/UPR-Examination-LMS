"""Business rules for marks, grading, results, eligibility and auditing."""
from datetime import date
from decimal import Decimal

from django.utils import timezone

from apps.academics.models import CourseOffering, StudentEnrollment, StudentProfile
from apps.exams.models import (
    AuditLog, CourseLock, DMC, Degree, MarksEntry, MarksSheet, Penalty,
    ResultRecord, RollNumberSlip, StudentChallan, Transcript, components_for,
)

PTYPE_LABEL = {'BS': 'BS', 'AD': 'AD', 'BED': 'B.Ed', 'PHARMD': 'Pharm-D',
               'MPHIL': 'MPhil', 'PHD': 'PhD', 'OTHER': 'Other'}
PASS_PERCENT = 50
GRADE_TABLE = [(85, 'A', 4), (80, 'A-', 3.67), (75, 'B+', 3.33), (70, 'B', 3),
               (65, 'B-', 2.67), (60, 'C+', 2.33), (55, 'C', 2), (50, 'D', 1)]


def today():
    return date.today()


def grade_for(pct):
    for floor, letter, points in GRADE_TABLE:
        if pct >= floor:
            return letter, points
    return 'F', 0


def ptype(student):
    return PTYPE_LABEL.get(student.program.degree_type, student.program.degree_type)


def sem_no(student):
    return student.current_semester.number if student.current_semester else 1


def is_final(student):
    t, n = ptype(student), sem_no(student)
    return (t in ('BS', 'B.Ed') and n == 8) or (t == 'Pharm-D' and n == 10)


def is_graduating(student):
    t, n = ptype(student), sem_no(student)
    return is_final(student) or (t == 'AD' and n == 4) or (t == 'PhD' and n == 4)


def is_thesis(student):
    return ptype(student) == 'MPhil' and sem_no(student) == 3


# ---- audit ---------------------------------------------------------------
def audit(user, activity, module, ref='', college='', status='Success'):
    role = 'System'
    name = 'System'
    if user is not None and getattr(user, 'is_authenticated', False):
        name = user.get_full_name() or user.username
        role = {'UNIVERSITY_ADMIN': 'Super Admin', 'COLLEGE_ADMIN': 'College Admin',
                'TEACHER': 'Teacher', 'STUDENT': 'Student'}.get(user.role, user.role)
        if not college and user.role != 'UNIVERSITY_ADMIN':
            college = user.college_code
        if user.role == 'UNIVERSITY_ADMIN' and not college:
            college = 'All'
    return AuditLog.objects.create(
        user=user if getattr(user, 'is_authenticated', False) else None,
        user_name=name, role=role, college_code=college or '',
        activity=activity, module=module, reference=ref, status=status)


# ---- offerings, locks, marks ----------------------------------------------
def ensure_lock(offering):
    return CourseLock.objects.get_or_create(offering=offering)[0]


def ensure_sheets(offering):
    """Create the assessment sheets (and blank entries) for an offering."""
    sheets = []
    for name, total in components_for(offering.course.course_type):
        sheet, _ = MarksSheet.objects.get_or_create(
            offering=offering, component=name, defaults={'total_marks': total})
        sheets.append(sheet)
    return sheets


def enrolled_students(offering):
    return [e.student for e in offering.student_enrollments.filter(is_active=True)
            .select_related('student__user').order_by('student__roll_number')]


def offering_base_status(offering):
    sheets = list(offering.marks_sheets.all())
    if sheets and all(s.status == 'Submitted' for s in sheets):
        return 'Submitted'
    return 'Draft'


def apply_schedules(user=None):
    """Execute scheduled central lock/unlock actions whose date has arrived."""
    n = 0
    for lk in CourseLock.objects.filter(sched_date__isnull=False, sched_date__lte=today()).select_related(
            'offering__course', 'offering__college'):
        to_lock = lk.sched_type == 'Lock'
        lk.is_locked, lk.central = to_lock, to_lock
        lk.sched_date, lk.sched_type = None, ''
        lk.save()
        audit(None, ('Locked' if to_lock else 'Unlocked') + ' course (scheduled)', 'Locking',
              lk.offering.course.code, lk.offering.college.code)
        n += 1
    return n


# ---- records / results -------------------------------------------------------
class MarksCache:
    """Preloaded sheets/entries so bulk serialisation avoids N+1 queries."""
    def __init__(self, offering_ids=None):
        qs = MarksSheet.objects.all()
        if offering_ids is not None:
            qs = qs.filter(offering_id__in=offering_ids)
        self.sheets = {}
        for sh in qs.order_by('id'):
            self.sheets.setdefault(sh.offering_id, []).append(sh)
        self.entry = {}
        eq = MarksEntry.objects.filter(sheet__in=[s.id for v in self.sheets.values() for s in v])
        for e in eq:
            self.entry[(e.sheet_id, e.student_id)] = e.obtained


def course_result(student, offering, cache=None):
    """Return dict for one course using submitted marks only (None if incomplete)."""
    if cache is not None:
        sheets = cache.sheets.get(offering.id, [])
    else:
        sheets = list(offering.marks_sheets.all())
    if not sheets or any(s.status != 'Submitted' for s in sheets):
        return None
    total = sum(s.total_marks for s in sheets)
    obt = Decimal(0)
    for s in sheets:
        if cache is not None:
            v = cache.entry.get((s.id, student.id))
        else:
            e = MarksEntry.objects.filter(sheet=s, student=student).first()
            v = e.obtained if e else None
        if v is None:
            return None
        obt += v
    pct = float(obt) / total * 100 if total else 0
    letter, pts = grade_for(pct)
    return {'total': total, 'obt': float(obt), 'pct': round(pct, 1), 'grade': letter, 'points': pts}


def student_offerings(student):
    return [e.course_offering for e in student.course_enrollments.filter(is_active=True)
            .select_related('course_offering__course').order_by('course_offering__course__code')]


def build_record(student, cache=None, offs=None):
    """Academic record (courses, GPA, CGPA) from submitted marks."""
    if is_thesis(student):
        return {'thesis': True, 'gpa': None, 'cgpa': None, 'complete': True,
                'courses': [{'code': student.program.code + '-690', 'title': 'MPhil Thesis / Research Work',
                             'cr': 6, 'total': None, 'obt': None, 'grade': 'Satisfactory'}]}
    courses, pts, cr_total, complete = [], 0.0, 0, True
    offs = student_offerings(student) if offs is None else offs
    for off in offs:
        c = off.course
        res = course_result(student, off, cache)
        row = {'code': c.code, 'title': c.title, 'cr': c.credit_hours}
        if res is None:
            complete = False
            row.update({'total': None, 'obt': None, 'grade': '—', 'pct': None})
        else:
            row.update({'total': res['total'], 'obt': res['obt'], 'grade': res['grade'], 'pct': res['pct']})
            pts += res['points'] * c.credit_hours
            cr_total += c.credit_hours
        courses.append(row)
    gpa = round(pts / cr_total, 2) if cr_total else None
    cgpa = gpa
    rr = getattr(student, 'result', None)
    if gpa is not None and rr is not None and rr.prior_cgpa is not None and rr.prior_credits:
        cgpa = round((float(rr.prior_cgpa) * rr.prior_credits + pts) / (rr.prior_credits + cr_total), 2)
    return {'thesis': False, 'courses': courses, 'complete': complete and bool(offs),
            'gpa': None if gpa is None else f'{gpa:.2f}', 'cgpa': None if cgpa is None else f'{cgpa:.2f}'}


def compute_dmc_status(student, record=None, cache=None, offs=None):
    rr = getattr(student, 'result', None)
    record = record or build_record(student, cache, offs)
    if record.get('thesis'):
        return 'Promoted'
    if not record['complete']:
        return 'Incomplete'
    if any((c['pct'] or 0) < PASS_PERCENT for c in record['courses']):
        return 'Failed'
    if is_final(student):
        return 'Failed-Passed' if (rr and rr.cleared_backlog) else 'Passed'
    return 'Promoted'


def refresh_result(student):
    """Recompute and persist the DMC-side result status of a student."""
    rr, _ = ResultRecord.objects.get_or_create(student=student)
    new = compute_dmc_status(student)
    if new != rr.dmc_status:
        rr.dmc_status = new
        rr.verified = False
        rr.save()
    return rr


def degree_eligible(student):
    rr = getattr(student, 'result', None)
    return bool(rr and rr.dmc_status in ('Passed', 'Failed-Passed') and not rr.mismatch)


def result_released(student):
    rr = getattr(student, 'result', None)
    return bool(rr and rr.notif_state == 'Final Notified' and not rr.mismatch)


def slip_info(student):
    reasons = []
    if student.status != 'ACTIVE':
        reasons.append(f'your student status is {student.get_status_display()}')
    if not student.course_enrollments.filter(is_active=True).exists():
        reasons.append('your registration is Pending')
    semester_label = f'Semester {sem_no(student)}'
    semester_fee_qs = student.challans.filter(
        head__in=('Semester-wise Fees', 'Semester Fee', 'Semester Fees'),
        semester__iexact=semester_label,
    )
    academic_session = student.college.academic_session or student.admission_session
    if academic_session:
        semester_fee_qs = semester_fee_qs.filter(session__iexact=academic_session.name)
    semester_fee = semester_fee_qs.order_by('-id').first()
    if semester_fee is None or semester_fee.status not in ('Paid', 'Waived'):
        reasons.append('the overall semester fee is not paid')
    if any(p.blocks_registration for p in student.penalties.all()):
        reasons.append('a penalty is unresolved')
    issued = student.roll_number_slips.select_related('session').order_by('-issued_at').first()
    eligible = not reasons
    if issued is None and not reasons:
        reasons.append('the university has not issued your slip yet')
    return {'ok': issued is not None, 'eligible': eligible, 'issued': issued is not None,
            'exam': issued.exam_title if issued else 'Final Term Examination 2026',
            'serial': issued.serial if issued else '', 'venue': issued.venue if issued else '',
            'session': issued.session.name if issued else '',
            'issued_on': issued.issued_at.date().isoformat() if issued else '',
            'timetable': issued.timetable if issued else [],
            'why': ('Roll number slip is not available because ' + ', '.join(reasons) + '.') if reasons else ''}


def ensure_documents(student):
    """Create DMC / Transcript / Degree rows for a student as needed."""
    DMC.objects.get_or_create(student=student)
    Transcript.objects.get_or_create(student=student)
    if is_graduating(student):
        Degree.objects.get_or_create(student=student)
    ResultRecord.objects.get_or_create(student=student)


def has_blocking_penalty(student):
    return any(p.blocks_registration for p in student.penalties.all())
