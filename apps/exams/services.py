"""Business rules for marks, grading, results, eligibility and auditing."""
from django.conf import settings
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

from django.utils import timezone

from apps.academics.models import CourseOffering, StudentEnrollment, StudentProfile
from apps.exams.models import (
    AuditLog, CourseLock, DMC, Degree, MarksEntry, MarksSheet, Penalty,
    ResultRecord, RollNumberSlip, StudentChallan, Transcript, components_for,
)

PTYPE_LABEL = {'BS': 'BS', 'AD': 'AD', 'BED': 'B.Ed', 'PHARMD': 'Pharm-D',
               'MPHIL': 'MPhil', 'PHD': 'PhD', 'OTHER': 'Other'}

# ---------------------------------------------------------------------------
# UPR Grading System (UPR policy, section 12)
#   * Maximum GPA is 4.00.
#   * 50% marks -> GP 2.0 (C); GP then rises by 0.1 for every further 1.5% marks.
#   * 65% and above is "B", 80% and above is "A" with GP 4.0; below 50% is "F" (0.0).
# The policy table is printed in 0.5% steps; the rule above reproduces every row.
# ---------------------------------------------------------------------------
PASS_PERCENT = 50
B_PERCENT = 65
A_PERCENT = 80
GP_AT_PASS = Decimal('2.0')
GP_STEP = Decimal('0.1')
MARKS_PER_GP_STEP = Fraction(3, 2)
GP_MAX = Decimal('4.0')


def _q2(value):
    """Round to 2 decimals the conventional way (half up), not banker's rounding."""
    return Decimal(value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def grade_for(pct):
    """(letter, grade point) for a percentage. Exact arithmetic: no float drift at 51.5, 65.0, 80.0 ..."""
    p = pct if isinstance(pct, Fraction) else Fraction(str(pct))
    if p < PASS_PERCENT:
        return 'F', Decimal('0.0')
    if p >= A_PERCENT:
        return 'A', GP_MAX
    steps = (p - PASS_PERCENT) // MARKS_PER_GP_STEP
    return ('B' if p >= B_PERCENT else 'C'), GP_AT_PASS + GP_STEP * int(steps)


def today():
    return date.today()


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


# ---------------------------------------------------------------------------
# Promotion criteria (UPR policy, section 12.1)
# ---------------------------------------------------------------------------
GRADUATE_TYPES = ('MPhil', 'PhD')
GRADUATION_MIN_CGPA_BACHELORS = Decimal('2.00')     # 12.1 (i): 2.00/4.00 for Bachelors ...
GRADUATION_MIN_CGPA_MASTERS = Decimal('2.50')       # ... and 2.5/4.00 for Masters students
# Table 1 - required CGPA per semester, undergraduate programs (semester 4 onwards: 2.0).
UG_REQUIRED_CGPA = {1: Decimal('1.70'), 2: Decimal('1.70'), 3: Decimal('1.90')}
UG_REQUIRED_CGPA_LATER = Decimal('2.00')
# Table 1, semester-4 remark: a relegated student who cannot come out of relegation by reaching a
# CGPA of 2.0 is dropped from the University rolls.
RELEGATION_EXIT_CGPA = Decimal('2.00')
# Table 2 (graduate programs, semester-wise required CGPA) was not part of the supplied policy pages.
# Until it is filled in as {semester_no: Decimal('x.xx')}, graduate probation is NOT evaluated; only the
# 2.5 graduation CGPA is enforced. Do not guess these numbers.
GRADUATE_REQUIRED_CGPA = {}

Standing = ResultRecord.Standing
STANDING_GOOD = Standing.GOOD.value
STANDING_PROBATION_1 = Standing.PROBATION_1.value
STANDING_LAST_PROBATION = Standing.LAST_PROBATION.value
STANDING_RELEGATED = Standing.RELEGATED.value
STANDING_DROPPED = 'Dropped'


def is_graduate(student):
    return ptype(student) in GRADUATE_TYPES


def graduation_min_cgpa(student):
    return GRADUATION_MIN_CGPA_MASTERS if is_graduate(student) else GRADUATION_MIN_CGPA_BACHELORS


def required_cgpa(student, relegated=False):
    """Threshold CGPA for the student's current semester, or None where the policy tables give none."""
    n = sem_no(student)
    if is_graduate(student):
        return GRADUATE_REQUIRED_CGPA.get(n)
    req = UG_REQUIRED_CGPA.get(n, UG_REQUIRED_CGPA_LATER)
    return max(req, RELEGATION_EXIT_CGPA) if relegated else req


def next_standing(prior, relegation_used, meets_required, graduate=False):
    """One step of the 12.1 (ii) ladder:
    below the threshold -> 1st Probation -> Last Probation -> Relegated (once only, undergraduates) -> Dropped.
    Reaching the required CGPA at any step brings the student back to Good Standing.
    Graduate programs have no relegation: failing to come out of Last Probation means being dropped."""
    if meets_required:
        return STANDING_GOOD
    if prior == STANDING_PROBATION_1:
        return STANDING_LAST_PROBATION
    if prior == STANDING_LAST_PROBATION:
        return STANDING_DROPPED if (graduate or relegation_used) else STANDING_RELEGATED
    if prior == STANDING_RELEGATED:
        return STANDING_DROPPED
    return STANDING_PROBATION_1          # was in good standing


def evaluate_standing(student, cgpa, rr=None):
    """Standing after this semester's result as (label, required_cgpa); (None, None) when not evaluable."""
    if cgpa is None or is_thesis(student):
        return None, None
    prior = rr.prior_standing if rr is not None else STANDING_GOOD
    used = bool(rr.relegation_used) if rr is not None else False
    req = required_cgpa(student, relegated=(prior == STANDING_RELEGATED))
    if req is None:
        return None, None
    return next_standing(prior, used, Decimal(str(cgpa)) >= req, graduate=is_graduate(student)), req


# ---- audit ---------------------------------------------------------------
def audit(user, activity, module, ref='', college='', status='Success'):
    role = 'System'
    name = 'System'
    if user is not None and getattr(user, 'is_authenticated', False):
        name = user.get_full_name() or user.username
        role = {'UNIVERSITY_ADMIN': 'Super Admin', 'ASSISTANT_CONTROLLER': 'Assistant Controller',
                'COLLEGE_ADMIN': 'College Admin',
                'TEACHER': 'Teacher', 'STUDENT': 'Student'}.get(user.role, user.role)
        if user.role in ('UNIVERSITY_ADMIN', 'ASSISTANT_CONTROLLER'):
            # university-level users act on the affiliated college they selected (if any), else on all
            college = college or getattr(user, '_campus', '') or 'All'
        elif not college:
            college = user.college_code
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
    exact_pct = Fraction(obt) * 100 / total if total else Fraction(0)
    letter, pts = grade_for(exact_pct)
    return {'total': total, 'obt': float(obt), 'pct': round(float(exact_pct), 1), 'grade': letter,
            'points': float(pts), 'passed': letter != 'F'}


def student_offerings(student):
    return [e.course_offering for e in student.course_enrollments.filter(is_active=True)
            .select_related('course_offering__course').order_by('course_offering__course__code')]


def build_record(student, cache=None, offs=None):
    """Academic record (courses, GPA, CGPA, standing) from submitted marks.

    GPA  = sum(credit hours x grade point) / total semester credit hours
    CGPA = same sum over every course taken in all semesters (earlier semesters come from
           ResultRecord.prior_cgpa / prior_credits). Both are rounded half-up to 2 decimals.
    """
    if is_thesis(student):
        return {'thesis': True, 'gpa': None, 'cgpa': None, 'complete': True, 'standing': None,
                'requiredCgpa': None,
                'courses': [{'code': student.program.code + '-690', 'title': 'MPhil Thesis / Research Work',
                             'cr': 6, 'total': None, 'obt': None, 'grade': 'Satisfactory'}]}
    courses, pts, cr_total, complete = [], Decimal(0), 0, True
    offs = student_offerings(student) if offs is None else offs
    for off in offs:
        c = off.course
        res = course_result(student, off, cache)
        row = {'code': c.code, 'title': c.title, 'cr': c.credit_hours}
        if res is None:
            complete = False
            row.update({'total': None, 'obt': None, 'grade': '\u2014', 'pct': None})
        else:
            row.update({'total': res['total'], 'obt': res['obt'], 'grade': res['grade'], 'pct': res['pct']})
            pts += Decimal(str(res['points'])) * c.credit_hours
            cr_total += c.credit_hours
        courses.append(row)
    gpa = _q2(pts / cr_total) if cr_total else None
    cgpa = gpa
    rr = getattr(student, 'result', None)
    if gpa is not None and rr is not None and rr.prior_cgpa is not None and rr.prior_credits:
        cgpa = _q2((Decimal(str(rr.prior_cgpa)) * rr.prior_credits + pts) / (rr.prior_credits + cr_total))
    is_complete = complete and bool(offs)
    # Standing is only meaningful once every course of the semester has a result.
    standing, req = evaluate_standing(student, cgpa, rr) if is_complete else (None, None)
    return {'thesis': False, 'courses': courses, 'complete': is_complete,
            'gpa': None if gpa is None else f'{gpa:.2f}', 'cgpa': None if cgpa is None else f'{cgpa:.2f}',
            'standing': standing, 'requiredCgpa': None if req is None else f'{req:.2f}'}


def compute_dmc_status(student, record=None, cache=None, offs=None):
    rr = getattr(student, 'result', None)
    record = record or build_record(student, cache, offs)
    if record.get('thesis'):
        return 'Promoted'
    if not record['complete'] or record['cgpa'] is None:
        return 'Incomplete'
    # A course fails when its grade is F (below 50%); decided on the exact grade, not the rounded percentage.
    if any(c['grade'] == 'F' for c in record['courses']):
        return 'Failed'
    if is_final(student):
        # 12.1 (i): minimum qualifying CGPA for graduation.
        if Decimal(record['cgpa']) < graduation_min_cgpa(student):
            return 'Failed'
        return 'Failed-Passed' if (rr and rr.cleared_backlog) else 'Passed'
    # 12.1 (ii): relegated / dropped students are not promoted. Probation students are promoted
    # (on probation) into the next semester.
    if record.get('standing') in (STANDING_RELEGATED, STANDING_DROPPED):
        return 'Failed'
    return 'Promoted'


def carry_forward(student):
    """Close out the student's current semester: store the cumulative CGPA / credits and the standing
    that the NEXT semester starts from. Call it once the semester result is final, before the student
    is moved to the next semester (or to the repeat semester when relegated). It does not move the
    student between semesters. Raises ValueError when the semester is incomplete or the student has
    been dropped (nothing is carried forward for a dropped student)."""
    rr, _ = ResultRecord.objects.get_or_create(student=student)
    rec = build_record(student)
    if rec.get('thesis'):
        raise ValueError('Thesis semester has no GPA/CGPA to carry forward.')
    if not rec['complete'] or rec['cgpa'] is None:
        raise ValueError('The semester result is incomplete.')
    if rec['standing'] == STANDING_DROPPED:
        raise ValueError('The student is to be dropped from the University rolls; nothing to carry forward.')
    credits = sum(c['cr'] for c in rec['courses'])
    rr.prior_cgpa = Decimal(rec['cgpa'])
    rr.prior_credits = (rr.prior_credits or 0) + credits
    if rec['standing'] is not None:
        rr.prior_standing = rec['standing']
        rr.relegation_used = rr.relegation_used or rec['standing'] == STANDING_RELEGATED
    rr.save()
    return rr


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


def attendance_shortfalls(student):
    """Course codes where the student's attendance is under the minimum, once enough lectures were held."""
    from django.db.models import Count, Q
    from apps.academics.models import AttendanceEntry
    minimum = settings.ATTENDANCE_MIN_PERCENT
    if not minimum:
        return []
    rows = AttendanceEntry.objects.filter(student=student).values('session__offering__course__code').annotate(
        n=Count('id'), p=Count('id', filter=Q(status='P')))
    return sorted(r['session__offering__course__code'] for r in rows
                  if r['n'] >= settings.ATTENDANCE_MIN_LECTURES and 100.0 * r['p'] / r['n'] < minimum)


def attendance_shortfalls_bulk(student_ids):
    """{student_id: [course codes below the minimum]} using one query for many students."""
    from collections import defaultdict
    from django.db.models import Count, Q
    from apps.academics.models import AttendanceEntry
    out = defaultdict(list)
    minimum = settings.ATTENDANCE_MIN_PERCENT
    ids = list(student_ids)
    if not minimum or not ids:
        return out
    for i in range(0, len(ids), 500):
        rows = AttendanceEntry.objects.filter(student_id__in=ids[i:i + 500]).values(
            'student_id', 'session__offering__course__code').annotate(n=Count('id'), p=Count('id', filter=Q(status='P')))
        for r in rows:
            if r['n'] >= settings.ATTENDANCE_MIN_LECTURES and 100.0 * r['p'] / r['n'] < minimum:
                out[r['student_id']].append(r['session__offering__course__code'])
    for v in out.values():
        v.sort()
    return out


def slip_info(student, shortfalls=None):
    reasons = []
    if student.status != 'ACTIVE':
        reasons.append(f'your student status is {student.get_status_display()}')
    if not any(e.is_active for e in student.course_enrollments.all()):
        reasons.append('your registration is Pending')
    semester_label = f'Semester {sem_no(student)}'
    cands = [c for c in student.challans.all()
             if c.head in ('Semester-wise Fees', 'Semester Fee', 'Semester Fees')
             and (c.semester or '').lower() == semester_label.lower()]
    academic_session = student.college.academic_session or student.admission_session
    if academic_session:
        cands = [c for c in cands if (c.session or '').lower() == academic_session.name.lower()]
    semester_fee = max(cands, key=lambda c: c.id) if cands else None
    if semester_fee is None or semester_fee.status not in ('Paid', 'Waived'):
        reasons.append('the overall semester fee is not paid')
    if any(p.blocks_registration for p in student.penalties.all()):
        reasons.append('a penalty is unresolved')
    short = shortfalls if shortfalls is not None else attendance_shortfalls(student)
    if short:
        reasons.append(f'attendance is below {settings.ATTENDANCE_MIN_PERCENT}% in {", ".join(short)}')
    slips = list(student.roll_number_slips.all())
    issued = max(slips, key=lambda s: (s.issued_at, s.id)) if slips else None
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
