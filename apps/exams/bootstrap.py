"""Serialise database state into the shape the frontend's `DATA` object expects.

Every query is scoped by the requesting user's role (server-side data isolation):
  University Admin (Controller) -> everything, including the audit trail;
  Assistant Controller -> every college for examination work, but NO audit trail, fee,
      admission or account-management data;
  College Admin -> own college only;
  Teacher -> own course offerings and their students;  Student -> own record only.
The audit trail is delivered to the University Admin (Controller) only.
"""
from datetime import date

from django.contrib.auth import get_user_model
from django.db import models
from django.db.models import Prefetch

from apps.academics.models import (
    AcademicSession, AdmissionApplication, AttendanceCorrection, AttendanceEntry, AttendanceSession, NoticeAttachment, NoticeRead, Course, College, CustomField, CollegeProgram, CourseOffering, Department, Faculty, Notice,
    Program, StudentEnrollment, StudentProfile,
)
from apps.accounts.photos import photo_url
from apps.exams import services as S
from apps.exams.models import (
    AuditLog, Cutlist, DMC, FeeDeadline, FeePayment, MarksEntry, Penalty, RollNumberSlip, StudentChallan, TranscriptRequest,
    ResultModificationRequest,
)

User = get_user_model()
STATUS_LABEL = {'ACTIVE': 'Active', 'INACTIVE': 'Inactive', 'SUSPENDED': 'Suspended', 'COMPLETED': 'Completed'}


def iso(d):
    return d.isoformat() if d else ''


def student_session(p):
    return 'Fall 2026' if S.sem_no(p) % 2 else 'Spring 2026'


def build(user, scope=''):
    S.apply_schedules()
    role = user.role
    is_sa, is_ca, is_t, is_s = (role == 'UNIVERSITY_ADMIN', role == 'COLLEGE_ADMIN',
                                role == 'TEACHER', role == 'STUDENT')
    is_ac = role == 'ASSISTANT_CONTROLLER'
    is_uni = is_sa or is_ac                # the two university-level roles
    college_code = user.college_code if (is_ca or is_t) else ''
    # University-level users may work inside ONE affiliated college (server-side campus selection).
    scope = (scope or '').strip().upper() if is_uni else ''
    if scope and not College.objects.filter(code=scope).exists():
        scope = ''
    focus = college_code or scope          # college whose data every list below is limited to
    scoped = bool(is_ca or (is_uni and scope))

    # ---- scoped querysets
    off_qs = CourseOffering.objects.select_related(
        'college', 'course__program', 'course__semester', 'semester', 'session', 'teacher', 'lock').prefetch_related('marks_sheets')
    stu_qs = StudentProfile.objects.select_related(
        'user', 'college__academic_session', 'admission_session', 'program', 'current_semester', 'result', 'dmc',
        'transcript', 'degree').prefetch_related(
        'challans', 'penalties', 'course_enrollments',
        Prefetch('roll_number_slips', queryset=RollNumberSlip.objects.select_related('session'))).order_by('roll_number')
    if scoped:
        off_qs, stu_qs = off_qs.filter(college__code=focus), stu_qs.filter(college__code=focus)
    elif is_t:
        off_qs = off_qs.filter(teacher=user)
        stu_qs = stu_qs.filter(course_enrollments__course_offering__teacher=user,
                               course_enrollments__is_active=True).distinct()
    elif is_s:
        stu_qs = stu_qs.filter(user=user)
        sp = getattr(user, 'student_profile', None)
        off_qs = off_qs.filter(college=sp.college) if sp else off_qs.none()
    offerings = list(off_qs.order_by('college__code', 'course__code'))
    students = list(stu_qs)
    if is_s:
        cache = S.MarksCache([e.course_offering_id for e in students[0].course_enrollments.all()] if students else [])
    else:
        cache = S.MarksCache([o.id for o in offerings])
    enr = {}
    for e in StudentEnrollment.objects.filter(student__in=students, is_active=True) \
            .select_related('course_offering__course'):
        enr.setdefault(e.student_id, []).append(e.course_offering)
    rolls_by_off, enr_by_off = {}, {}
    for e in StudentEnrollment.objects.filter(is_active=True, course_offering__in=offerings) \
            .select_related('student'):
        rolls_by_off.setdefault(e.course_offering_id, []).append(e.student.roll_number)
        enr_by_off.setdefault(e.course_offering_id, []).append(e)

    D = {'today': iso(S.today()), 'role': role}
    if is_uni:
        colleges_qs = College.objects.all()
    elif is_s:
        colleges_qs = College.objects.filter(pk=students[0].college_id) if students else College.objects.none()
    else:
        colleges_qs = College.objects.filter(code=college_code)
    colleges_qs = colleges_qs.select_related('academic_session')
    D['sessions'] = list(AcademicSession.objects.exclude(status='CLOSED').order_by('-start_date').values_list('name', flat=True))
    D['years'] = ['2025-26', '2026-27']
    progs = list(Program.objects.select_related('department').order_by('name'))
    D['programs'] = [{'id': p.code, 'name': p.name, 'type': S.PTYPE_LABEL.get(p.degree_type, p.degree_type),
                      'years': p.duration_years, 'disc': p.discipline, 'semesters': p.total_semesters,
                      'dept': p.department.code if p.department_id else '',
                      'deptName': p.department.name if p.department_id else ''} for p in progs]
    D['faculties'] = [{'id': f.code, 'pk': f.id, 'code': f.code, 'name': f.name,
                       'departments': f.departments.count(), 'status': 'Active' if f.is_active else 'Inactive'}
                      for f in Faculty.objects.prefetch_related('departments')]
    D['departments'] = [{'id': d.code, 'pk': d.id, 'code': d.code, 'name': d.name, 'faculty': d.faculty.code,
                         'facultyName': d.faculty.name, 'programs': d.programs.count(),
                         'head': d.head_name, 'headDesig': d.head_designation,
                         'status': 'Active' if d.is_active else 'Inactive'}
                        for d in Department.objects.select_related('faculty').prefetch_related('programs')]
    aff = {}
    for cp in CollegeProgram.objects.filter(is_active=True).select_related('program'):
        aff.setdefault(cp.college_id, []).append(cp.program.name)
    D['colleges'] = [{'id': c.code, 'pk': c.id, 'code': c.code, 'name': c.name, 'loc': c.location,
                      'contact': c.contact_number, 'address': c.address, 'email': c.email,
                      'programs': ', '.join(aff.get(c.id, [])), 'session': c.academic_session.name if c.academic_session else '',
                      'status': 'Active' if c.is_active else 'Inactive',
                      'fee': float(c.application_fee), 'gender': c.get_gender_type_display(), 'genderCode': c.gender_type,
                      'affNo': c.affiliation_number, 'affDate': iso(c.affiliation_date)} for c in colleges_qs]
    D['seats'] = {f'{cp.college.code}|{cp.program.code}': cp.seats
                  for cp in CollegeProgram.objects.select_related('college', 'program').filter(is_active=True)
                  if cp.seats and (is_uni or cp.college.code == (college_code or ''))}
    D['catalog'] = [{'dept': c.program.department.code if c.program.department_id else '',
                     'deptName': c.program.department.name if c.program.department_id else 'Unassigned',
                     'progId': c.program.code, 'program': c.program.name, 'sem': c.semester.number, 'code': c.code,
                     'title': c.title, 'cr': c.credit_hours}
                    for c in Course.objects.select_related('program__department', 'semester').order_by('program__code', 'semester__number', 'code')] if is_uni or is_ca else []
    sc = College.objects.filter(code=scope).first() if scope else None
    D['campus'] = {'id': sc.code, 'pk': sc.id, 'name': sc.name} if sc else None
    D['sessionRows'] = [{'id': s.id, 'name': s.name, 'start': iso(s.start_date), 'end': iso(s.end_date),
                         'status': s.get_status_display()} for s in AcademicSession.objects.order_by('-start_date')]
    D['admins'], D['controllers'] = [], []
    if is_sa:
        D['controllers'] = [{'id': 'C%02d' % u.id, 'pk': u.id, 'name': u.get_full_name() or u.username, 'user': u.username,
                             'email': u.email, 'status': 'Active' if u.is_active else 'Inactive',
                             'desig': u.designation, 'joined': iso(u.joining_date), 'dept': u.department}
                            for u in User.objects.filter(role='ASSISTANT_CONTROLLER').order_by('username')]
        D['admins'] = [{'id': 'A%02d' % u.id, 'pk': u.id, 'name': u.get_full_name() or u.username, 'user': u.username,
                        'college': u.college_code, 'email': u.email, 'status': 'Active' if u.is_active else 'Inactive',
                        'desig': u.designation, 'joined': iso(u.joining_date), 'dept': u.department, 'custom': u.custom_data or {}}
                       for u in User.objects.filter(role='COLLEGE_ADMIN').order_by('username')]
    tq = User.objects.filter(role='TEACHER').order_by('username')
    if scoped:
        tq = tq.filter(college_code=focus)
    elif is_t:
        tq = tq.filter(pk=user.pk)
    elif is_s:
        tq = tq.none()
    D['teachers'] = [{'id': u.username, 'pk': u.id, 'name': u.get_full_name() or u.username, 'college': u.college_code,
                      'photo': photo_url(u), 'dept': u.department, 'email': u.email, 'status': 'Active' if u.is_active else 'Inactive',
                      'desig': u.designation, 'joined': iso(u.joining_date), 'custom': u.custom_data or {}}
                     for u in tq]

    # ---- courses (one entry per offering)
    courses = []
    for o in offerings:
        c, lk = o.course, getattr(o, 'lock', None)
        sheets = list(o.marks_sheets.all())
        base = 'Submitted' if sheets and all(s.status == 'Submitted' for s in sheets) else 'Draft'
        last = max([s.submitted_at for s in sheets if s.submitted_at], default=None)
        mk = {}
        courses.append({
            'id': o.id, 'code': c.code, 'title': c.title, 'progId': c.program.code, 'program': c.program.name,
            'disc': c.program.discipline, 'sem': c.semester.number, 'cr': c.credit_hours,
            'type': 'Practical' if c.course_type == 'PRACTICAL' else 'Theory', 'college': o.college.code,
            'teacher': o.teacher.username if o.teacher else '', 'status': 'Active' if (c.is_active and o.is_active) else 'Inactive',
            'lock': 'Locked' if (lk and lk.is_locked) else 'Unlocked', 'central': bool(lk and lk.is_locked and lk.central),
            'sched': iso(lk.sched_date) if lk else '', 'schedType': (lk.sched_type if lk and lk.sched_date else ''),
            'base': base, 'session': o.session.name, 'last': iso(last.date()) if last else '—',
            'rolls': rolls_by_off.get(o.id, []), 'mk': mk})
    # percentage per roll for submitted courses (award lists / monitoring)
    by_off = {o.id: o for o in offerings}
    if not is_s:
        for c in courses:
            o = by_off[c['id']]
            if c['base'] == 'Submitted':
                for e in enr_by_off.get(o.id, []):
                    r = S.course_result(e.student, o, cache)
                    if r:
                        c['mk'][e.student.roll_number] = round(r['pct'])
    D['courses'] = courses

    # Persisted examination cutlists and their review state. The college portal
    # sees its own submissions; university staff can review all colleges.
    cutlists_qs = Cutlist.objects.select_related(
        'offering__course', 'college', 'session', 'semester', 'submitted_by', 'reviewed_by'
    ).prefetch_related('entries__student__user')
    if scoped:
        cutlists_qs = cutlists_qs.filter(college__code=focus)
    elif not is_uni:
        cutlists_qs = cutlists_qs.none()
    D['cutlists'] = [{
        'id': c.pk, 'offering': c.offering_id, 'collegeId': c.college.code,
        'college': c.college.name, 'program': c.offering.course.program.name,
        'code': c.offering.course.code, 'title': c.offering.course.title,
        'session': c.session.name, 'sem': c.semester.number, 'status': c.status,
        'eligible': c.entries.filter(eligible=True).count(),
        'ineligible': c.entries.filter(eligible=False).count(),
        'submittedBy': c.submitted_by.get_full_name() if c.submitted_by else '',
        'submittedAt': iso(c.submitted_at.date()) if c.submitted_at else '',
        'reviewedBy': c.reviewed_by.get_full_name() if c.reviewed_by else '',
        'reviewNote': c.review_note,
        'students': [{'roll': e.student.roll_number,
                      'name': e.student.user.get_full_name() or e.student.user.username,
                      'eligible': e.eligible, 'reason': e.reason}
                     for e in c.entries.all()],
    } for c in cutlists_qs.order_by('-created_at')]

    # ---- students, results, documents
    D['students'], D['results'], D['degrees'], D['dmc'], D['transcripts'] = [], [], [], [], []
    D['penalties'] = []
    pen_by = {}
    for p in Penalty.objects.filter(student__in=students):
        pen_by.setdefault(p.student_id, []).append(p)
    att_short = S.attendance_shortfalls_bulk([p.id for p in students])
    for idx, p in enumerate(students):
        offs = enr.get(p.id, [])
        rec = S.build_record(p, cache, offs)
        rr = getattr(p, 'result', None)
        if rr is None:
            rr = S.refresh_result(p)
        dmc_status = S.compute_dmc_status(p, rec, cache, offs)
        if dmc_status != rr.dmc_status:
            rr = S.refresh_result(p)
        pt, sn = S.ptype(p), S.sem_no(p)
        base = {'idx': idx, 'pk': p.id, 'roll': p.roll_number, 'name': p.user.get_full_name() or p.user.username,
                'photo': photo_url(p.user),
                'collegeId': p.college.code, 'college': p.college.name, 'progId': p.program.code,
                'program': p.program.name, 'ptype': pt, 'disc': p.program.discipline, 'sem': sn,
                'session': student_session(p),
                'slipSession': (p.college.academic_session or p.admission_session).name
                    if (p.college.academic_session or p.admission_session) else '',
                'slipSessionId': (p.college.academic_session_id or p.admission_session_id)}
        D['students'].append(dict(base, reg=p.registration_number or '—', father=p.father_name,
                                  status=STATUS_LABEL.get(p.status, p.status),
                                  regStatus='Registered' if offs else 'Pending',
                                  enrolled=[o.id for o in offs],
                                  rec=rec, slip=S.slip_info(p, att_short.get(p.id, [])), email=p.user.email,
                                  custom=p.custom_data or {}))
        D['results'].append(dict(base, dmc=rr.dmc_status, notif=rr.effective_notif, final=S.is_final(p),
                                 verified=rr.verified, nstate=rr.notif_state,
                                 standing=rec.get('standing'), reqCgpa=rec.get('requiredCgpa'),
                                 cgpa=rec.get('cgpa')))
        dm = getattr(p, 'dmc', None)
        D['dmc'].append(dict(base, reg=p.registration_number or '—', status=dm.status if dm else 'Generated',
                             label=dm.label if dm else 'Original', serial=dm.serial if dm else ''))
        tr = getattr(p, 'transcript', None)
        thesis = rec.get('thesis')
        D['transcripts'].append(dict(base, reg=p.registration_number or '—',
                                     gpa='Satisfactory' if thesis else rec['gpa'],
                                     cgpa='Satisfactory' if thesis else rec['cgpa'],
                                     status=rr.dmc_status, issue=tr.issue_type if tr else 'Original',
                                     serial=tr.serial if tr else ''))
        dg = getattr(p, 'degree', None) if S.is_graduating(p) else None
        if dg is not None:
            elig = S.degree_eligible(p)
            D['degrees'].append(dict(base, elig='Eligible' if elig else 'Not Eligible',
                                     print=dg.print_status if elig else 'Pending', serial=dg.serial))
        for pen in pen_by.get(p.id, []):
            comp = pen.compliance
            D['penalties'].append(dict(base, id=pen.id, details=pen.details, pstatus=pen.status,
                                       comp=comp if comp == 'Compliant' else (
                                           'Pending' if pen.id % 2 == 0 else 'Non-compliant')))
    # degree rows need a stable idx into D.students (idx already points there)

    # ---- fees
    fq = FeePayment.objects.select_related('college')
    if is_ac:                                # fee records are not part of examination management
        fq = fq.none()
    elif scoped:
        fq = fq.filter(college__code=focus)
    elif is_t or is_s:
        fq = fq.none()
    student_challans = StudentChallan.objects.select_related('student__college', 'student__program', 'student__user')
    if is_ac:
        student_challans = student_challans.none()
    elif scoped:
        student_challans = student_challans.filter(student__college__code=focus)
    elif is_t or is_s:
        student_challans = student_challans.none()
    D['studentChallans'] = [{
        'id': c.id, 'student': c.student_id, 'roll': c.student.roll_number,
        'name': c.student.user.get_full_name() or c.student.user.username,
        'collegeId': c.student.college.code, 'college': c.student.college.name,
        'program': c.student.program.name, 'challan': c.challan_no, 'head': c.head,
        'sem': c.semester, 'session': c.session, 'amount': c.amount,
        'due': iso(c.due_date), 'paid': iso(c.paid_on) or '—',
        'status': 'Overdue' if c.status == 'Unpaid' and c.due_date < S.today() else c.status,
        'bank': c.bank, 'paymentReference': c.payment_reference or '',
        'paymentSubmittedAt': iso(c.payment_submitted_at.date()) if c.payment_submitted_at else '',
        'verified': bool(c.verified_by_id),
    } for c in student_challans.order_by('-id')]
    D['fees'] = [{'id': f.id, 'collegeId': f.college.code, 'college': f.college.name, 'cat': f.category,
                  'sem': f.semester, 'session': f.session, 'fy': f.financial_year, 'amount': f.amount,
                  'date': iso(f.submitted_on) or '—', 'status': f.status} for f in fq]
    D['feeCats'] = ['Semester-wise Fees', 'Session-wise Fees', 'Subject-wise Fees', 'Degree Fees',
                    'DMC Verification Fees', 'English Proficiency Fees']
    D['sched'] = []
    if is_sa:
        sched_qs = FeeDeadline.objects.select_related('college')
        if scope:
            sched_qs = sched_qs.filter(college__code=scope)
        D['sched'] = [{'id': d.id, 'collegeId': d.college.code, 'college': d.college.name, 'ptype': d.program_type,
                       'cat': d.category, 'current': iso(d.current_deadline),
                       'updated': iso(d.updated_deadline) or '—',
                       'status': 'Updated' if d.updated_deadline else 'Original'}
                      for d in sched_qs]
    # ---- audit: visible to the University Admin (Controller) ONLY. College admins, the Assistant
    # Controller, teachers and students never receive audit rows.
    aq = AuditLog.objects.all() if is_sa else AuditLog.objects.none()
    if is_sa and scoped:
        aq = aq.filter(college_code=focus)
    D['audit'] = [{'when': a.when.astimezone().strftime('%Y-%m-%d %H:%M'), 'user': a.user_name, 'role': a.role,
                   'college': a.college_code or '—', 'activity': a.activity, 'module': a.module,
                   'ref': a.reference, 'status': a.status} for a in aq[:300]]

    # ---- per-role extras
    ME = {'college': college_code, 'teacher': user.username if is_t else '', 'admin': user.username}
    if is_t:
        sheets = {}
        for o in offerings:
            for sh in cache.sheets.get(o.id, []):
                vals = {}
                for st in students:
                    v = cache.entry.get((sh.id, st.id))
                    if v is not None:
                        vals[st.roll_number] = float(v)
                sheets[f'{o.course.code}|{sh.component}'] = {
                    'status': sh.status, 'total': sh.total_marks, 'vals': vals, 'sheetId': sh.id}
        D['marksSheets'] = sheets
    if is_s:
        ME['student'] = 0
        mine = {}
        if students:
            for o in enr.get(students[0].id, []):
                shs = cache.sheets.get(o.id, [])
                pub = bool(shs) and all(s.status == 'Submitted' for s in shs)
                items = []
                for s in shs:
                    v = cache.entry.get((s.id, students[0].id))
                    items.append({'type': s.component, 'total': s.total_marks,
                                  'obt': float(v) if (pub and v is not None) else None})
                mine[o.course.code] = {'pub': pub, 'items': items}
        D['marksMine'] = mine
        ch = []
        if students:
            for i, c in enumerate(students[0].challans.all(), 1):
                st = c.status
                if st == 'Unpaid' and c.due_date < S.today():
                    st = 'Overdue'
                ch.append({'id': c.id, 'challan': c.challan_no, 'head': c.head, 'sem': c.semester, 'session': c.session,
                           'amount': c.amount, 'due': iso(c.due_date), 'paid': iso(c.paid_on) or '—',
                           'status': st, 'bank': c.bank, 'paymentReference': c.payment_reference or '',
                           'paymentSubmittedAt': iso(c.payment_submitted_at.date()) if c.payment_submitted_at else '',
                           'verified': bool(c.verified_by_id)})
        D['myFees'] = ch
        D['myRequests'] = [{'no': f'TR-REQ-{r.id:04d}', 'date': iso(r.created_at.date()), 'type': r.req_type,
                            'copies': str(r.copies), 'purpose': r.purpose, 'status': r.status}
                           for r in (students[0].transcript_requests.all() if students else [])]
        D['myPenaltyBlock'] = bool(students and S.has_blocking_penalty(students[0]))
    # ---- admissions (college admin: own college; university admin: read-only, honours campus scope)
    adm_qs = AdmissionApplication.objects.select_related('college', 'program', 'session', 'student').prefetch_related('documents')
    if is_ac:                                # applicant CNIC / documents are not part of examination management
        adm_qs = adm_qs.none()
    elif scoped:
        adm_qs = adm_qs.filter(college__code=focus)
    elif not is_sa:
        adm_qs = adm_qs.none()
    D['admissions'] = [{'id': a.id, 'name': a.applicant_name, 'father': a.father_name, 'cnic': a.cnic,
                        'email': a.email, 'phone': a.phone, 'obt': a.marks_obtained, 'total': a.marks_total,
                        'merit': a.merit, 'collegeId': a.college.code, 'college': a.college.name,
                        'progId': a.program.code, 'program': a.program.name, 'session': a.session.name,
                        'status': a.get_status_display(), 'roll': a.student.roll_number if a.student_id else '',
                        'remarks': a.remarks, 'date': iso(a.created_at.date()),
                        'tracking': a.tracking_code, 'source': a.get_source_display(), 'fee': float(a.fee_amount),
                        'feeStatus': a.get_fee_status_display(), 'challan': a.challan_no,
                        'docs': [{'id': d.id, 'kind': d.get_kind_display(), 'name': d.original_name, 'size': d.size}
                                 for d in a.documents.all()]} for a in adm_qs]
    # ---- notice board: published notices that apply to this user's college / audience
    nq = Notice.objects.select_related('college', 'posted_by').filter(is_published=True)
    if is_uni:
        nq = Notice.objects.select_related('college', 'posted_by')
        if scope:
            nq = nq.filter(college__code__in=[scope]) | nq.filter(college__isnull=True)
    else:
        mycol = college_code or (students[0].college.code if students else '')
        nq = nq.filter(college__isnull=True) | nq.filter(college__code=mycol)
        nq = nq.filter(is_published=True)
        if is_s:
            nq = nq.filter(audience__in=['ALL', 'STUDENTS'])
        elif is_t:
            nq = nq.filter(audience__in=['ALL', 'STAFF'])
        # college admins see every notice of their own college (they manage all audiences)
    if not (is_uni or is_ca):
        nq = nq.filter(models.Q(expires_on__isnull=True) | models.Q(expires_on__gte=date.today()))
    D['notices'] = [{'id': n.id, 'expires': iso(n.expires_on), 'title': n.title, 'body': n.body, 'audience': n.get_audience_display(),
                     'audCode': n.audience, 'collegeId': n.college.code if n.college_id else '',
                     'college': n.college.name if n.college_id else 'All Affiliated Colleges',
                     'by': (n.posted_by.get_full_name() or n.posted_by.username) if n.posted_by_id else '',
                     'date': iso(n.created_at.date()), 'published': n.is_published} for n in nq.distinct()[:100]]
    # ---- custom fields (definitions visible to this user: university-wide + own college)
    cf = CustomField.objects.select_related('college').filter(is_active=True) if not is_sa else CustomField.objects.select_related('college')
    if scoped:
        cf = cf.filter(college__isnull=True) | cf.filter(college__code=focus)
    elif not is_uni:
        cf = cf.none()
    D['customFields'] = [{'id': f.id, 'label': f.label, 'entity': f.entity, 'kind': f.kind,
                          'choices': [c.strip() for c in f.choices.split(',') if c.strip()],
                          'required': f.required, 'collegeId': f.college.code if f.college_id else '',
                          'college': f.college.name if f.college_id else 'All Affiliated Colleges',
                          'status': 'Active' if f.is_active else 'Inactive'} for f in cf.distinct()]
    # ---- attendance: persisted lectures (teacher: own; college admin / university admin: scoped; student: own)
    ases = AttendanceSession.objects.select_related('offering__course__program', 'offering__college', 'offering__teacher') \
        .prefetch_related('entries__student__user')
    if is_t:
        ases = ases.filter(offering__teacher=user)
    elif is_s:
        ases = ases.filter(entries__student__user=user).distinct()
    elif scoped:
        ases = ases.filter(offering__college__code=focus)
    D['attRecords'], D['attMine'] = [], []
    for a in ases:
        ents = list(a.entries.all())
        o = a.offering
        D['attRecords'].append({'id': a.id, 'code': o.course.code, 'title': o.course.title, 'college': o.college.code,
                                'teacher': o.teacher.username if o.teacher else '', 'sem': o.course.semester.number,
                                'date': iso(a.date), 'lecture': a.lecture, 'total': len(ents),
                                'present': sum(e.status == 'P' for e in ents), 'absent': sum(e.status == 'A' for e in ents),
                                'leave': sum(e.status == 'L' for e in ents), 'status': 'Submitted',
                                'entries': [] if is_s else [{'roll': e.student.roll_number, 'name': e.student.user.get_full_name() or e.student.roll_number,
                                                             'st': e.get_status_display()} for e in ents]})
        if is_s:
            for e in ents:
                if e.student.user_id == user.id:
                    D['attMine'].append({'code': o.course.code, 'title': o.course.title, 'date': iso(a.date),
                                         'lecture': a.lecture, 'status': e.get_status_display(), 'remark': e.remark})
    from django.conf import settings as dj
    from collections import defaultdict
    D['attMin'] = dj.ATTENDANCE_MIN_PERCENT
    D['attShort'], D['attCorr'] = [], []
    if not is_s:
        held, pres, info = defaultdict(int), defaultdict(int), {}
        for e in AttendanceEntry.objects.filter(session__in=ases).select_related('student__user', 'session__offering__course', 'session__offering__college'):
            k = (e.session.offering_id, e.student_id)
            held[k] += 1
            pres[k] += e.status == 'P'
            info[k] = e
        for k, e in info.items():
            pct = round(100.0 * pres[k] / held[k], 1)
            if dj.ATTENDANCE_MIN_PERCENT and pct < dj.ATTENDANCE_MIN_PERCENT:
                o = e.session.offering
                D['attShort'].append({'roll': e.student.roll_number, 'name': e.student.user.get_full_name() or e.student.roll_number,
                                      'code': o.course.code, 'title': o.course.title, 'college': o.college.code,
                                      'held': held[k], 'present': pres[k], 'pct': pct})
        D['attShort'].sort(key=lambda r: (r['college'], r['code'], r['pct']))
        cq = AttendanceCorrection.objects.select_related('entry__student__user', 'entry__session__offering__course',
                                                         'entry__session__offering__college', 'requested_by')
        if is_t:
            cq = cq.filter(requested_by=user)
        elif scoped:
            cq = cq.filter(entry__session__offering__college__code=focus)
        names = {'P': 'Present', 'A': 'Absent', 'L': 'Leave'}
        D['attCorr'] = [{'id': c.id, 'roll': c.entry.student.roll_number, 'name': c.entry.student.user.get_full_name() or c.entry.student.roll_number,
                         'code': c.entry.session.offering.course.code, 'college': c.entry.session.offering.college.code,
                         'date': iso(c.entry.session.date), 'lecture': c.entry.session.lecture, 'old': names[c.entry.status],
                         'new': names[c.new_status], 'reason': c.reason, 'status': c.get_status_display(),
                         'by': c.requested_by.username if c.requested_by_id else '', 'note': c.decision_note} for c in cq[:300]]
    att_by = {}
    for r in D['attRecords']:
        att_by[(r['code'], r['college'])] = att_by.get((r['code'], r['college']), 0) + 1
    for c in D['courses']:
        c['att'] = 'Recorded' if att_by.get((c['code'], c['college'])) else 'Not Started'
    # attachments + read receipts for the notices this user can see
    nids = [n['id'] for n in D['notices']]
    att_map, read_mine, read_cnt = {}, set(), {}
    for at in NoticeAttachment.objects.filter(notice_id__in=nids):
        att_map.setdefault(at.notice_id, []).append({'id': at.id, 'name': at.original_name, 'size': at.size})
    read_mine = set(NoticeRead.objects.filter(notice_id__in=nids, user=user).values_list('notice_id', flat=True))
    if is_uni or is_ca:
        for r in NoticeRead.objects.filter(notice_id__in=nids).values('notice_id').annotate(c=models.Count('id')):
            read_cnt[r['notice_id']] = r['c']
    for n in D['notices']:
        n['attach'], n['read'], n['readCount'] = att_map.get(n['id'], []), n['id'] in read_mine, read_cnt.get(n['id'], 0)
    D['ME'] = ME
    D['me_email'] = user.email
    D['user'] = {'username': user.username, 'name': user.get_full_name() or user.username, 'role': role,
                 'college': college_code}
    req_qs = ResultModificationRequest.objects.select_related('student__user', 'student__college', 'requested_by', 'reviewed_by')
    if is_uni:
        if scope:
            req_qs = req_qs.filter(student__college__code=scope)
    elif is_ca:
        req_qs = req_qs.filter(student__college__code=college_code)
    else:
        req_qs = req_qs.none()
    D['resultModificationRequests'] = [{'id': r.id, 'roll': r.student.roll_number,
        'name': r.student.user.get_full_name() or r.student.user.username,
        'college': r.student.college.code, 'collegeName': r.student.college.name,
        'current': r.current_status, 'requested': r.requested_status, 'reason': r.reason,
        'status': r.status, 'requestedBy': r.requested_by.get_full_name() if r.requested_by else '',
        'createdAt': iso(r.created_at.date())} for r in req_qs.order_by('-created_at')]
    return D

