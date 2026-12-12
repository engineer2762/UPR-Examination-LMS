"""Extra datasets for the LMS-aligned college modules (kept apart from bootstrap.build for readability)."""
from decimal import Decimal

from django.db.models import Avg, Count, Q

from apps.academics.models import (
    College, CourseEvaluation, DateSheetEntry, DegreeApplication, EnrollmentApplication, ExamRoom, FeeHead,
    FeeStructure, GraduateSurvey, StudentCategory, SystemSetting,
)
from apps.exams import services as S
from apps.exams.actions_lms import INT_FIELDS, resolve_setting


def iso(d):
    return d.isoformat() if d else ''


def _policy():
    f = lambda v: float(v) if isinstance(v, Decimal) else v
    return {'ugRequired': {str(k): f(v) for k, v in S.UG_REQUIRED_CGPA.items()}, 'ugLater': f(S.UG_REQUIRED_CGPA_LATER),
            'gradBachelors': f(S.GRADUATION_MIN_CGPA_BACHELORS), 'gradMasters': f(S.GRADUATION_MIN_CGPA_MASTERS),
            'relegationExit': f(S.RELEGATION_EXIT_CGPA),
            'gradRequired': {str(k): f(v) for k, v in S.GRADUATE_REQUIRED_CGPA.items()}}


def add(D, user, focus, scoped, students, offerings):
    role = user.role
    is_admin = role in ('UNIVERSITY_ADMIN', 'COLLEGE_ADMIN')
    col = College.objects.filter(code=focus).first() if focus else None
    D['policy'] = _policy()
    D['settings'], D['categories'], D['rooms'], D['dateSheet'] = None, [], [], []
    D['feeHeads'], D['feeStructure'], D['degreeApps'], D['enrollApps'] = [], [], [], []
    D['evaluations'], D['surveys'] = [], None
    D['myEvals'], D['mySurvey'], D['canSurvey'] = [], False, False

    if is_admin:
        cfg = resolve_setting(col)
        own = bool(col and SystemSetting.objects.filter(college=col).exists())
        D['settings'] = {k: getattr(cfg, k) for k, _ in INT_FIELDS}
        D['settings'].update({'admission_session': cfg.admission_session, 'card_issue_date': iso(cfg.card_issue_date),
                              'card_valid_upto': iso(cfg.card_valid_upto), 'convocation_due_date': iso(cfg.convocation_due_date),
                              'own': own, 'scope': col.name if col else 'University defaults (all colleges)',
                              'canEdit': True})
        cq = StudentCategory.objects.select_related('college')
        if col:
            cq = cq.filter(Q(college__isnull=True) | Q(college=col))
        D['categories'] = [{'id': c.id, 'name': c.name, 'description': c.description,
                            'college': c.college.code if c.college_id else '', 'collegeName': c.college.name if c.college_id else 'All colleges',
                            'status': 'Active' if c.is_active else 'Inactive',
                            'students': c.students.count(), 'applicants': c.applications.count()} for c in cq]
        rq = ExamRoom.objects.select_related('college')
        dq = DateSheetEntry.objects.select_related('offering__course', 'offering__college', 'room')
        fq = FeeHead.objects.select_related('college')
        sq = FeeStructure.objects.select_related('program', 'fee_head', 'college')
        gq = DegreeApplication.objects.select_related('student__user', 'student__program', 'student__college')
        eq = EnrollmentApplication.objects.select_related('student__user', 'student__program', 'student__college', 'semester') \
            .prefetch_related('offerings__course')
        if col:
            rq, dq = rq.filter(college=col), dq.filter(offering__college=col)
            fq = fq.filter(Q(college__isnull=True) | Q(college=col))
            sq, gq, eq = sq.filter(college=col), gq.filter(student__college=col), eq.filter(student__college=col)
        D['rooms'] = [{'id': r.id, 'name': r.name, 'building': r.building, 'capacity': r.capacity, 'college': r.college.code,
                       'collegeName': r.college.name, 'status': 'Active' if r.is_active else 'Inactive'} for r in rq]
        D['dateSheet'] = [{'id': e.id, 'offering': e.offering_id, 'code': e.offering.course.code, 'title': e.offering.course.title,
                           'college': e.offering.college.code, 'collegeName': e.offering.college.name, 'date': iso(e.exam_date),
                           'start': e.start_time.strftime('%H:%M'), 'end': e.end_time.strftime('%H:%M') if e.end_time else '',
                           'room': e.room.name if e.room_id else '', 'roomId': e.room_id or '', 'notes': e.notes} for e in dq]
        D['feeHeads'] = [{'id': h.id, 'name': h.name, 'amount': h.default_amount, 'college': h.college.code if h.college_id else '',
                          'collegeName': h.college.name if h.college_id else 'All colleges',
                          'status': 'Active' if h.is_active else 'Inactive'} for h in fq]
        D['feeStructure'] = [{'id': r.id, 'college': r.college.code, 'progId': r.program.code, 'program': r.program.name,
                              'head': r.fee_head.name, 'headId': r.fee_head_id, 'sem': r.semester_no, 'amount': r.amount} for r in sq]
        D['degreeApps'] = [{'id': a.id, 'pk': a.student_id, 'roll': a.student.roll_number,
                            'name': a.student.user.get_full_name() or a.student.user.username, 'college': a.student.college.code,
                            'program': a.student.program.name, 'kind': a.get_kind_display(), 'kindCode': a.kind, 'fee': a.fee_amount,
                            'status': a.get_status_display(), 'date': iso(a.created_at.date()), 'remarks': a.remarks} for a in gq]
        D['enrollApps'] = [{'id': a.id, 'roll': a.student.roll_number,
                            'name': a.student.user.get_full_name() or a.student.user.username, 'college': a.student.college.code,
                            'program': a.student.program.name, 'sem': a.semester.number if a.semester_id else '',
                            'courses': a.course_codes, 'n': a.offerings.count(), 'source': a.get_source_display(),
                            'status': a.get_status_display(), 'date': iso(a.submitted_at.date()), 'remarks': a.remarks}
                           for a in eq]

    # ---- evaluations (anonymous aggregates) for admins and teachers
    if is_admin or role == 'TEACHER':
        ev = CourseEvaluation.objects.filter(offering__in=offerings)
        agg = {r['offering']: r for r in ev.values('offering').annotate(
            n=Count('id'), a=Avg('r_content'), b=Avg('r_delivery'), c=Avg('r_assessment'), d=Avg('r_overall'))}
        cm = {}
        for e in ev.exclude(comment='').order_by('-created_at'):
            cm.setdefault(e.offering_id, [])
            if len(cm[e.offering_id]) < 10:
                cm[e.offering_id].append(e.comment)
        for o in offerings:
            r = agg.get(o.id)
            D['evaluations'].append({
                'id': o.id, 'code': o.course.code, 'title': o.course.title, 'college': o.college.code, 'sem': o.course.semester.number,
                'program': o.course.program.name, 'teacher': (o.teacher.get_full_name() or o.teacher.username) if o.teacher_id else 'Unassigned',
                'n': r['n'] if r else 0, 'content': round(r['a'], 2) if r else None, 'delivery': round(r['b'], 2) if r else None,
                'assessment': round(r['c'], 2) if r else None, 'overall': round(r['d'], 2) if r else None,
                'comments': cm.get(o.id, [])})
    if is_admin:
        sv = GraduateSurvey.objects.select_related('student')
        if col:
            sv = sv.filter(student__college=col)
        a = sv.aggregate(c=Avg('r_curriculum'), f=Avg('r_faculty'), l=Avg('r_facilities'), o=Avg('r_overall'))
        plans = {r['plan']: r['n'] for r in sv.values('plan').annotate(n=Count('id'))}
        grads = [s for s in students if S.is_graduating(s) or s.status == 'COMPLETED']
        done = set(sv.values_list('student_id', flat=True))
        D['surveys'] = {'n': sv.count(), 'graduating': len(grads), 'pending': len([s for s in grads if s.id not in done]),
                        'avg': {k: (round(v, 2) if v is not None else None) for k, v in
                                {'curriculum': a['c'], 'faculty': a['f'], 'facilities': a['l'], 'overall': a['o']}.items()},
                        'plans': plans, 'comments': list(sv.exclude(comment='').order_by('-created_at').values_list('comment', flat=True)[:30])}
    if role == 'STUDENT' and students:
        st = students[0]
        D['myEvals'] = list(CourseEvaluation.objects.filter(student=st).values_list('offering_id', flat=True))
        D['mySurvey'] = GraduateSurvey.objects.filter(student=st).exists()
        D['canSurvey'] = S.is_graduating(st) or st.status == 'COMPLETED'
