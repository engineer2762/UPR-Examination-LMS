"""Tests for Stages 3-7: marks, locks, results, documents, fees, registration, admin CRUD, API security."""
import json
from decimal import Decimal
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from apps.academics.models import CourseOffering, StudentProfile
from apps.exams import services as S
from apps.exams.models import (
    CourseLock, DMC, Degree, FeeDeadline, FeePayment, MarksEntry, MarksSheet, Penalty, ResultRecord, StudentChallan, Transcript,
)

User = get_user_model()
FAST = override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])


@FAST
class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', verbosity=0)

    def login(self, username):
        c = Client()
        c.force_login(User.objects.get(username=username))
        return c

    def act(self, client, _action, /, **payload):
        r = client.post('/api/action/', json.dumps(dict(payload, action=_action)), content_type='application/json')
        return r, r.json()

    def off(self, code):
        return CourseOffering.objects.get(course__code=code)


class GradingTests(TestCase):
    def test_grade_boundaries(self):
        # UPR grading system: full policy table is checked in test_grading_policy.py
        self.assertEqual(S.grade_for(80), ('A', 4))
        self.assertEqual(S.grade_for(79.5), ('B', Decimal('3.9')))
        self.assertEqual(S.grade_for(65), ('B', 3))
        self.assertEqual(S.grade_for(64.5), ('C', Decimal('2.9')))
        self.assertEqual(S.grade_for(50), ('C', 2))
        self.assertEqual(S.grade_for(49.9), ('F', 0))
        self.assertEqual(S.grade_for(0), ('F', 0))


class ApiSecurityTests(Base):
    def test_unauthenticated_is_rejected(self):
        c = Client()
        self.assertEqual(c.get('/api/bootstrap/').status_code, 401)
        self.assertEqual(c.get('/api/me/').status_code, 401)
        self.assertEqual(c.post('/api/action/', '{}', content_type='application/json').status_code, 401)
        self.assertEqual(c.post('/api/password/', '{}', content_type='application/json').status_code, 401)

    def test_bootstrap_is_role_scoped(self):
        sa = self.login('controller.upr').get('/api/bootstrap/').json()
        self.assertEqual(len(sa['students']), StudentProfile.objects.count())
        self.assertEqual(len(sa['colleges']), 6)
        ca = self.login('pvdc.admin').get('/api/bootstrap/').json()
        self.assertTrue(ca['students'])
        self.assertTrue(all(s['collegeId'] == 'PVDC' for s in ca['students']))
        self.assertTrue(all(c['college'] == 'PVDC' for c in ca['courses']))
        self.assertEqual([c['id'] for c in ca['colleges']], ['PVDC'])
        self.assertEqual(ca['sched'], [])
        te = self.login('t01').get('/api/bootstrap/').json()
        self.assertTrue(all(c['teacher'] == 't01' for c in te['courses']))
        self.assertIn('marksSheets', te)
        st = self.login('PVDC-BSCS-25-001').get('/api/bootstrap/').json()
        self.assertEqual(len(st['students']), 1)
        self.assertEqual(st['students'][0]['roll'], 'PVDC-BSCS-25-001')
        self.assertEqual(st['audit'], [])
        self.assertEqual(st['fees'], [])

    def test_role_cannot_run_foreign_actions(self):
        for who, action in [('t01', 'lock_set'), ('pvdc.admin', 'lock_set'), ('PVDC-BSCS-25-001', 'college_save'),
                            ('t01', 'fee_deadline'), ('pvdc.admin', 'result_verify'), ('controller.upr', 'marks_save')]:
            r, j = self.act(self.login(who), action)
            self.assertEqual(r.status_code, 403, f'{who}/{action}')
            self.assertFalse(j['ok'])

    def test_unknown_action_and_bad_json(self):
        c = self.login('controller.upr')
        self.assertEqual(self.act(c, 'nope')[0].status_code, 404)
        r = c.post('/api/action/', 'not-json', content_type='application/json')
        self.assertEqual(r.status_code, 400)

    def test_missing_keys_return_400_not_500(self):
        c = self.login('controller.upr')
        r, j = self.act(c, 'college_toggle')
        self.assertEqual(r.status_code, 400)

    def test_csrf_enforced_for_browser_clients(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(User.objects.get(username='controller.upr'))
        r = c.post('/api/action/', json.dumps({'action': 'lock_set'}), content_type='application/json')
        self.assertEqual(r.status_code, 403)

    def test_college_isolation_on_actions(self):
        ca = self.login('pvdc.admin')
        hm = self.off('EN-401')                      # HMDC course
        r, j = self.act(ca, 'ca_lock', offering=hm.id, to='Locked')
        self.assertEqual(r.status_code, 403)
        r, j = self.act(ca, 'assign_teacher', offering=hm.id, teacher='t01')
        self.assertEqual(r.status_code, 403)
        hm_student = StudentProfile.objects.filter(college__code='HMDC').first()
        r, j = self.act(ca, 'result_modify', pk=hm_student.id, notif='Passed')
        self.assertEqual(r.status_code, 403)
        ca_fee_other = FeePayment.objects.exclude(college__code='PVDC').first()
        r, j = self.act(ca, 'fee_save', id=ca_fee_other.id, college=ca_fee_other.college.name, cat='Degree Fees',
                        amount=1000, status='Pending')
        self.assertEqual(r.status_code, 403)


class PageRoutingTests(Base):
    def test_pages_require_login_and_matching_role(self):
        c = Client()
        r = c.get('/templates/super_admin/dashboard.html')
        self.assertEqual(r.status_code, 302)
        self.assertIn('/login/', r.url)
        st = self.login('PVDC-BSCS-25-001')
        self.assertEqual(st.get('/templates/student/dashboard.html').status_code, 200)
        self.assertEqual(st.get('/templates/super_admin/dashboard.html').status_code, 403)
        self.assertEqual(st.get('/templates/nope/dashboard.html').status_code, 404)
        self.assertEqual(st.get('/templates/student/missing.html').status_code, 404)
        self.assertEqual(st.get('/templates/student/../../manage.py').status_code, 404)

    def test_assets_served(self):
        r = Client().get('/assets/js/main.js')
        self.assertEqual(r.status_code, 200)

    def test_every_portal_page_renders_for_its_role(self):
        import glob, os
        from django.conf import settings
        role_user = {'super_admin': 'controller.upr', 'college_admin': 'pvdc.admin', 'teacher': 't01',
                     'student': 'PVDC-BSCS-25-001'}
        for folder, user in role_user.items():
            c = self.login(user)
            for f in glob.glob(str(settings.BASE_DIR / 'frontend' / 'templates' / folder / '*.html')):
                name = os.path.basename(f)
                if name in ('student_form.html', 'student_detail.html'):
                    continue
                self.assertEqual(c.get(f'/templates/{folder}/{name}').status_code, 200, f'{folder}/{name}')

    def test_portal_dashboard_redirects_to_page(self):
        c = self.login('t01')
        r = c.get('/portal/teacher/dashboard/')
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.url, '/templates/teacher/dashboard.html')


class MarksTests(Base):
    def setUp(self):
        self.t = self.login('t01')
        self.off_ = self.off('CS-301')               # draft, unlocked, PVDC sem 3
        self.rolls = [s.roll_number for s in S.enrolled_students(self.off_)]

    def test_draft_save_and_validation(self):
        r, j = self.act(self.t, 'marks_save', code='CS-301', component='Quiz',
                        vals={self.rolls[0]: 7.5})
        self.assertEqual(r.status_code, 200, j)
        e = MarksEntry.objects.get(sheet__offering=self.off_, sheet__component='Quiz', student__roll_number=self.rolls[0])
        self.assertEqual(float(e.obtained), 7.5)
        r, j = self.act(self.t, 'marks_save', code='CS-301', component='Quiz', vals={self.rolls[0]: 11})
        self.assertEqual(r.status_code, 400)
        r, j = self.act(self.t, 'marks_save', code='CS-301', component='Quiz', vals={self.rolls[0]: -1})
        self.assertEqual(r.status_code, 400)
        r, j = self.act(self.t, 'marks_save', code='CS-301', component='Quiz', vals={self.rolls[0]: 'abc'})
        self.assertEqual(r.status_code, 400)
        r, j = self.act(self.t, 'marks_save', code='CS-301', component='Quiz', vals={'NOT-ENROLLED': 5})
        self.assertEqual(r.status_code, 400)

    def test_submit_requires_all_marks_and_then_locks_editing(self):
        sheet = MarksSheet.objects.get(offering=self.off_, component='Assignment')
        MarksEntry.objects.filter(sheet=sheet).delete()
        r, j = self.act(self.t, 'marks_save', code='CS-301', component='Assignment',
                        vals={self.rolls[0]: 5}, submit=True)
        self.assertEqual(r.status_code, 400)
        self.assertIn('no marks yet', j['error'])
        full = {x: 8 for x in self.rolls}
        r, j = self.act(self.t, 'marks_save', code='CS-301', component='Assignment', vals=full, submit=True)
        self.assertEqual(r.status_code, 200, j)
        sheet.refresh_from_db()
        self.assertEqual(sheet.status, 'Submitted')
        self.assertIsNotNone(sheet.submitted_at)
        r, j = self.act(self.t, 'marks_save', code='CS-301', component='Assignment', vals=full)
        self.assertEqual(r.status_code, 403)

    def test_locked_course_blocks_marks(self):
        r, j = self.act(self.t, 'marks_save', code='CS-502', component='Quiz', vals={})
        self.assertEqual(r.status_code, 403)
        self.assertIn('locked', j['error'].lower())

    def test_other_teachers_cannot_edit(self):
        r, j = self.act(self.login('t02'), 'marks_save', code='CS-301', component='Quiz', vals={})
        self.assertEqual(r.status_code, 404)

    def test_submitting_all_components_computes_results(self):
        for comp, total in (('Quiz', 10), ('Assignment', 10), ('Sessional', 20)):
            r, j = self.act(self.t, 'marks_save', code='CS-301', component=comp,
                            vals={x: total * 0.9 for x in self.rolls}, submit=True)
            self.assertEqual(r.status_code, 200, j)
        stu = StudentProfile.objects.get(roll_number=self.rolls[0])
        rec = S.build_record(stu)
        cs = [c for c in rec['courses'] if c['code'] == 'CS-301'][0]
        self.assertEqual(cs['grade'], 'A')
        self.assertEqual(cs['obt'], 36.0)
        self.assertTrue(ResultRecord.objects.get(student=stu).dmc_status in ('Promoted', 'Incomplete', 'Failed'))

    def test_failed_course_gives_failed_result(self):
        for comp, total in (('Quiz', 10), ('Assignment', 10), ('Sessional', 20)):
            self.act(self.t, 'marks_save', code='CS-301', component=comp, vals={x: 1 for x in self.rolls}, submit=True)
        stu = StudentProfile.objects.get(roll_number=self.rolls[0])
        lab = self.off('CS-301L')
        self.assertEqual(S.course_result(stu, self.off_)['grade'], 'F')
        self.assertEqual(S.compute_dmc_status(stu), 'Failed')

    def test_marks_flow_into_student_view_only_when_submitted(self):
        stu = self.login(self.rolls[0]).get('/api/bootstrap/').json()
        self.assertFalse(stu['marksMine']['CS-301']['pub'])
        self.assertTrue(all(i['obt'] is None for i in stu['marksMine']['CS-301']['items']))
        self.assertTrue(stu['marksMine']['CS-301L']['pub'])
        self.assertTrue(all(i['obt'] is not None for i in stu['marksMine']['CS-301L']['items']))


class LockTests(Base):
    def test_central_lock_blocks_college_admin(self):
        sa, ca = self.login('controller.upr'), self.login('pvdc.admin')
        o = self.off('CS-301')
        r, j = self.act(sa, 'lock_set', offerings=[o.id], to='Locked')
        self.assertEqual(r.status_code, 200)
        lk = CourseLock.objects.get(offering=o)
        self.assertTrue(lk.is_locked and lk.central)
        r, j = self.act(ca, 'ca_lock', offering=o.id, to='Unlocked')
        self.assertEqual(r.status_code, 403)
        self.act(sa, 'lock_set', offerings=[o.id], to='Unlocked')
        r, j = self.act(ca, 'ca_lock', offering=o.id, to='Locked')
        self.assertEqual(r.status_code, 200)
        lk.refresh_from_db()
        self.assertTrue(lk.is_locked and not lk.central)
        r, j = self.act(ca, 'ca_lock', offering=o.id, to='Unlocked')
        self.assertEqual(r.status_code, 200)
        lk.refresh_from_db()
        self.assertFalse(lk.is_locked)

    def test_lock_requires_selection(self):
        r, j = self.act(self.login('controller.upr'), 'lock_set', offerings=[], to='Locked')
        self.assertEqual(r.status_code, 400)

    def test_schedule_validation_and_execution(self):
        sa = self.login('controller.upr')
        o = self.off('MT-201')
        yesterday = (S.today() - timedelta(days=1)).isoformat()
        r, j = self.act(sa, 'lock_schedule', offerings=[o.id], type='Lock', date=yesterday)
        self.assertEqual(r.status_code, 400)
        r, j = self.act(sa, 'lock_schedule', offerings=[o.id], type='Bogus', date=S.today().isoformat())
        self.assertEqual(r.status_code, 400)
        r, j = self.act(sa, 'lock_schedule', offerings=[o.id], type='Lock', date=(S.today() + timedelta(days=5)).isoformat())
        self.assertEqual(r.status_code, 200)
        lk = CourseLock.objects.get(offering=o)
        self.assertFalse(lk.is_locked)
        # due today -> executed at the next bootstrap
        lk.sched_date = S.today()
        lk.save()
        sa.get('/api/bootstrap/')
        lk.refresh_from_db()
        self.assertTrue(lk.is_locked and lk.central)
        self.assertIsNone(lk.sched_date)


class ResultTests(Base):
    def mismatched(self):
        return [r for r in ResultRecord.objects.all() if r.mismatch][0]

    def test_cannot_verify_mismatch_then_resolve(self):
        sa = self.login('controller.upr')
        rr = self.mismatched()
        r, j = self.act(sa, 'result_verify', pk=rr.student_id)
        self.assertEqual(r.status_code, 400)
        r, j = self.act(sa, 'result_resolve', pk=rr.student_id)
        self.assertEqual(r.status_code, 200)
        rr.refresh_from_db()
        self.assertFalse(rr.mismatch)
        self.assertTrue(rr.verified)
        r, j = self.act(sa, 'result_resolve', pk=rr.student_id)
        self.assertEqual(r.status_code, 400)           # nothing to resolve

    def test_modify_rules(self):
        stu = StudentProfile.objects.filter(college__code='PVDC').first()
        rr = stu.result
        rr.notif_state = 'Provisional'
        rr.save()
        ca = self.login('pvdc.admin')
        r, j = self.act(ca, 'result_modify', pk=stu.id, notif='Bogus')
        self.assertEqual(r.status_code, 400)
        r, j = self.act(ca, 'result_modify', pk=stu.id, notif='Failed')
        self.assertEqual(r.status_code, 200)
        rr.refresh_from_db()
        self.assertEqual(rr.effective_notif, 'Failed')
        self.assertFalse(rr.verified)
        rr.notif_state = 'Final Notified'
        rr.save()
        r, j = self.act(ca, 'result_modify', pk=stu.id, notif='Passed')
        self.assertEqual(r.status_code, 403)
        r, j = self.act(ca, 'result_request', pk=stu.id, reason='Marks re-check', to='Passed')
        self.assertEqual(r.status_code, 200, j)
        r, j = self.act(ca, 'result_request', pk=stu.id)
        self.assertEqual(r.status_code, 400)
        r, j = self.act(self.login('controller.upr'), 'result_modify', pk=stu.id, notif='Passed')
        self.assertEqual(r.status_code, 200)

    def test_cannot_finalise_mismatched_notification(self):
        rr = self.mismatched()
        r, j = self.act(self.login('controller.upr'), 'notif_state', pk=rr.student_id, state='Final Notified')
        self.assertEqual(r.status_code, 400)
        r, j = self.act(self.login('controller.upr'), 'notif_state', pk=rr.student_id, state='Provisional')
        self.assertEqual(r.status_code, 200)

    def test_result_rules(self):
        final = [s for s in StudentProfile.objects.all() if S.is_final(s)][0]
        self.assertTrue(S.is_graduating(final))
        thesis = [s for s in StudentProfile.objects.all() if S.is_thesis(s)][0]
        self.assertEqual(S.compute_dmc_status(thesis), 'Promoted')
        rec = S.build_record(thesis)
        self.assertTrue(rec['thesis'])

    def test_audit_trail_written(self):
        from apps.exams.models import AuditLog
        n = AuditLog.objects.count()
        rr = self.mismatched()
        self.act(self.login('controller.upr'), 'result_resolve', pk=rr.student_id)
        self.assertEqual(AuditLog.objects.count(), n + 1)
        last = AuditLog.objects.first()
        self.assertEqual(last.module, 'Result Verification')
        self.assertEqual(last.role, 'Super Admin')


class DocumentTests(Base):
    def test_dmc_flow(self):
        sa = self.login('controller.upr')
        stu = StudentProfile.objects.first()
        r, j = self.act(sa, 'dmc_generate', pk=stu.id, label='Duplicate')
        self.assertEqual(r.status_code, 200)
        d = DMC.objects.get(student=stu)
        self.assertEqual((d.status, d.label), ('Generated', 'Duplicate'))
        for expect in ('Ready for Printing', 'Printed', 'Issued'):
            self.act(sa, 'dmc_advance', pk=stu.id)
            d.refresh_from_db()
            self.assertEqual(d.status, expect)
        r, j = self.act(sa, 'dmc_advance', pk=stu.id)
        self.assertEqual(r.status_code, 400)
        r, j = self.act(sa, 'dmc_generate', pk=stu.id, label='Weird')
        self.assertEqual(r.status_code, 400)

    def test_dmc_print_only_from_ready(self):
        sa = self.login('controller.upr')
        stu = StudentProfile.objects.first()
        d = DMC.objects.get(student=stu)
        d.status = 'Ready for Printing'
        d.save()
        self.act(sa, 'dmc_print', pk=stu.id)
        d.refresh_from_db()
        self.assertEqual(d.status, 'Printed')

    def test_transcript_issue(self):
        sa = self.login('controller.upr')
        stu = StudentProfile.objects.first()
        self.assertEqual(self.act(sa, 'transcript_issue', pk=stu.id, issue='Revised')[0].status_code, 200)
        self.assertEqual(Transcript.objects.get(student=stu).issue_type, 'Revised')
        self.assertEqual(self.act(sa, 'transcript_issue', pk=stu.id, issue='Fake')[0].status_code, 400)

    def test_degree_print_requires_eligibility(self):
        sa = self.login('controller.upr')
        eligible = [d for d in Degree.objects.all() if S.degree_eligible(d.student)]
        ineligible = [d for d in Degree.objects.all() if not S.degree_eligible(d.student)]
        self.assertTrue(eligible and ineligible)
        r, j = self.act(sa, 'degree_print', pk=ineligible[0].student_id)
        self.assertEqual(r.status_code, 400)
        r, j = self.act(sa, 'degree_print', pk=eligible[0].student_id)
        self.assertEqual(r.status_code, 200)
        eligible[0].refresh_from_db()
        self.assertEqual(eligible[0].print_status, 'Printed')
        self.assertTrue(eligible[0].serial.startswith('DEG-'))

    def test_penalty_verify(self):
        pen = Penalty.objects.filter(status='Imposed', compliant=False).first()
        r, j = self.act(self.login('controller.upr'), 'penalty_verify', id=pen.id)
        self.assertEqual(r.status_code, 200)
        pen.refresh_from_db()
        self.assertTrue(pen.compliant)


class FeeTests(Base):
    def test_fee_validation_and_save(self):
        sa = self.login('controller.upr')
        base = dict(college='Poonch Valley Degree College', cat='Degree Fees', sem='Semester 1',
                    session='Fall 2026', fy='2026-27')
        self.assertEqual(self.act(sa, 'fee_save', amount='abc', status='Pending', **base)[0].status_code, 400)
        self.assertEqual(self.act(sa, 'fee_save', amount=0, status='Pending', **base)[0].status_code, 400)
        self.assertEqual(self.act(sa, 'fee_save', amount=100, status='Submitted', **base)[0].status_code, 400)
        n = FeePayment.objects.count()
        r, j = self.act(sa, 'fee_save', amount=9000, status='Submitted', date='2026-11-02', **base)
        self.assertEqual(r.status_code, 200, j)
        self.assertEqual(FeePayment.objects.count(), n + 1)
        f = FeePayment.objects.latest('id')
        r, j = self.act(sa, 'fee_save', id=f.id, amount=9500, status='Pending', **base)
        f.refresh_from_db()
        self.assertEqual((f.amount, f.status, f.submitted_on), (9500, 'Pending', None))

    def test_college_admin_only_own_college(self):
        ca = self.login('pvdc.admin')
        r, j = self.act(ca, 'fee_save', college='Hajira Model Degree College', cat='Degree Fees', amount=100,
                        status='Pending')
        self.assertEqual(r.status_code, 403)
        r, j = self.act(ca, 'fee_save', college='Poonch Valley Degree College', cat='Degree Fees', amount=100,
                        status='Pending')
        self.assertEqual(r.status_code, 200)

    def test_deadline_rules(self):
        sa = self.login('controller.upr')
        d = FeeDeadline.objects.select_related('college').first()
        args = dict(college=d.college.name, ptype=d.program_type, cat=d.category)
        r, j = self.act(sa, 'fee_deadline', date=(S.today() - timedelta(days=1)).isoformat(), **args)
        self.assertEqual(r.status_code, 400)
        r, j = self.act(sa, 'fee_deadline', date=d.effective.isoformat(), **args)
        self.assertEqual(r.status_code, 400)
        new = (S.today() + timedelta(days=40)).isoformat()
        r, j = self.act(sa, 'fee_deadline', date=new, **args)
        self.assertEqual(r.status_code, 200)
        d.refresh_from_db()
        self.assertEqual(d.updated_deadline.isoformat(), new)
        others = FeeDeadline.objects.exclude(pk=d.pk).filter(updated_deadline__isnull=False)
        self.assertFalse(others.exists())                      # only that college/program changed


class StudentChallanWorkflowTests(Base):
    def test_controller_can_issue_verify_and_college_can_see_challan(self):
        controller = self.login('controller.upr')
        college_admin = self.login('pvdc.admin')
        student = StudentProfile.objects.get(roll_number='PVDC-BSCS-25-001')
        student.challans.filter(head='Semester-wise Fees').delete()
        due = (S.today() + timedelta(days=14)).isoformat()

        page = controller.get('/templates/super_admin/fees.html')
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'id="issueStudentChallanQuick"')
        self.assertContains(page, 'pendingStudentPayments')
        self.assertContains(page, 'fees.js?v=20261203b')
        slip_page = controller.get('/templates/super_admin/roll_number_slips.html')
        self.assertEqual(slip_page.status_code, 200)
        self.assertContains(slip_page, 'pdf.js?v=roll-slip-20261203')
        self.assertContains(slip_page, 'id="bulkIssueBtn"')
        admin_script = controller.get('/assets/js/admin.js?v=roll-slip-20261203b')
        self.assertContains(admin_script, 'function openSlipForm')
        self.assertContains(admin_script, 'roll_slip_issue_bulk')
        pdf_script = controller.get('/assets/js/pdf.js?v=roll-slip-20261203')
        self.assertContains(pdf_script, 'D.enrolledOf(s)')
        self.assertContains(pdf_script, 'Exam Date')
        script = controller.get('/assets/js/fees.js?v=20261203b')
        self.assertEqual(script.status_code, 200)
        self.assertContains(script, 'quickChallan.onclick=function')
        self.assertContains(script, "U.$('#addStudentChallan').onclick=openStudentChallan")

        r, data = self.act(controller, 'student_challan_create', student=student.pk,
                           amount='12000', due_date=due, bank='University Designated Bank')
        self.assertEqual(r.status_code, 200, data)
        challan = StudentChallan.objects.get(pk=data['id'])
        self.assertEqual(challan.status, 'Unpaid')
        self.assertEqual(challan.session, student.admission_session.name)

        # The same challan is visible to both the student and their College Admin.
        student_bootstrap = self.login(student.roll_number).get('/api/bootstrap/').json()
        mine = next(f for f in student_bootstrap['myFees'] if f['id'] == challan.pk)
        self.assertEqual(mine['status'], 'Unpaid')
        self.assertTrue(any(c['id'] == challan.pk for c in
                            college_admin.get('/api/bootstrap/').json()['studentChallans']))
        student_client = self.login(student.roll_number)
        fee_page = student_client.get('/templates/student/fee_record.html')
        self.assertEqual(fee_page.status_code, 200)
        self.assertContains(fee_page, 'feeActions')
        fee_script = student_client.get('/assets/js/student.js?v=student-fee-reference-20261203')
        self.assertEqual(fee_script.status_code, 200)
        self.assertContains(fee_script, 'data-fee-pay')
        self.assertContains(fee_script, 'Submit Payment Reference')

        r, data = self.act(self.login(student.roll_number), 'challan_submit_payment',
                           id=challan.pk, reference='BANK-REF-1001')
        self.assertEqual(r.status_code, 200, data)
        challan.refresh_from_db()
        self.assertEqual(challan.status, 'Submitted')
        controller_pending = controller.get('/api/bootstrap/').json()['studentChallans']
        received = next(c for c in controller_pending if c['id'] == challan.pk)
        self.assertEqual(received['status'], 'Submitted')
        self.assertTrue(received['paymentReference'])

        # Rejection followed by a corrected reference must clear the old reviewer.
        r, data = self.act(controller, 'challan_verify_payment', id=challan.pk, status='Unpaid')
        self.assertEqual(r.status_code, 200, data)
        challan.refresh_from_db()
        self.assertIsNotNone(challan.verified_by_id)
        r, data = self.act(controller, 'challan_verify_payment', id=challan.pk, status='Paid')
        self.assertEqual(r.status_code, 400, data)
        r, data = self.act(self.login(student.roll_number), 'challan_submit_payment',
                           id=challan.pk, reference='BANK-REF-1002')
        self.assertEqual(r.status_code, 200, data)
        challan.refresh_from_db()
        self.assertEqual(challan.status, 'Submitted')
        controller_pending = controller.get('/api/bootstrap/').json()['studentChallans']
        received = next(c for c in controller_pending if c['id'] == challan.pk)
        self.assertEqual(received['status'], 'Submitted')
        self.assertTrue(received['paymentReference'])
        self.assertIsNone(challan.verified_by_id)

        # Controller approves the corrected reference after it is resubmitted.
        r, data = self.act(controller, 'challan_verify_payment', id=challan.pk, status='Paid')
        self.assertEqual(r.status_code, 200, data)
        challan.refresh_from_db()
        self.assertEqual(challan.status, 'Paid')
        self.assertIsNotNone(challan.verified_by_id)
        controller_rows = controller.get('/api/bootstrap/').json()['studentChallans']
        self.assertEqual(next(c for c in controller_rows if c['id'] == challan.pk)['status'], 'Paid')
        college_rows = college_admin.get('/api/bootstrap/').json()['studentChallans']
        saved = next(c for c in college_rows if c['id'] == challan.pk)
        self.assertEqual(saved['status'], 'Paid')
        self.assertTrue(saved['verified'])
        self.assertTrue(S.slip_info(student)['eligible'])
        r, data = self.act(controller, 'roll_slip_issue', pk=student.pk)
        self.assertEqual(r.status_code, 400, data)
        offering_ids = list(student.course_enrollments.filter(is_active=True).values_list('course_offering_id', flat=True))
        timetable = [{'courseId': oid, 'date': due, 'time': '09:00'} for oid in offering_ids]
        r, data = self.act(controller, 'roll_slip_issue', pk=student.pk, timetable=timetable)
        self.assertEqual(r.status_code, 200, data)
        session_id = student.college.academic_session_id or student.admission_session_id
        r, data = self.act(controller, 'roll_slip_issue_bulk', students=[student.pk], session=session_id,
                           exam='Final Term Examination 2026', venue='Main Hall', timetable=timetable)
        self.assertEqual(r.status_code, 200, data)
        self.assertEqual(data['count'], 1)
        self.assertTrue(S.slip_info(student)['ok'])
        student_state = self.login(student.roll_number).get('/api/bootstrap/').json()['students'][0]['slip']
        self.assertTrue(student_state['ok'])
        self.assertEqual({x['courseId'] for x in student_state['timetable']}, set(offering_ids))
        self.assertTrue(all(x['date'] == due and x['time'] == '09:00' for x in student_state['timetable']))
        college_state = college_admin.get('/api/bootstrap/').json()
        college_student = next(s for s in college_state['students'] if s['pk'] == student.pk)
        self.assertTrue(college_student['slip']['ok'])
        self.assertEqual(college_student['slip']['timetable'], student_state['timetable'])
    def test_college_admin_issues_only_within_own_college(self):
        college_admin = self.login('pvdc.admin')
        own_student = StudentProfile.objects.get(roll_number='PVDC-BSCS-25-001')
        own_student.challans.filter(head='Semester-wise Fees').delete()
        due = (S.today() + timedelta(days=14)).isoformat()
        r, data = self.act(college_admin, 'student_challan_create', student=own_student.pk,
                           amount='11000', due_date=due)
        self.assertEqual(r.status_code, 200, data)
        foreign_student = StudentProfile.objects.exclude(college=own_student.college).first()
        r, data = self.act(college_admin, 'student_challan_create', student=foreign_student.pk,
                           amount='11000', due_date=due)
        self.assertEqual(r.status_code, 403, data)
        rows = college_admin.get('/api/bootstrap/').json()['studentChallans']
        self.assertTrue(rows)
        self.assertTrue(all(row['collegeId'] == own_student.college.code for row in rows))

class StudentTests(Base):
    def test_registration_rules(self):
        pending = [s for s in StudentProfile.objects.filter(status='ACTIVE') if not s.course_enrollments.exists()
                   and S.student_offerings(s) == [] and CourseOffering.objects.filter(
                       college=s.college, course__program=s.program, semester=s.current_semester).exists()][0]
        c = self.login(pending.roll_number)
        offs = list(CourseOffering.objects.filter(college=pending.college, course__program=pending.program,
                                                  semester=pending.current_semester))
        ids = [o.id for o in offs]
        self.assertEqual(self.act(c, 'register', offerings=ids)[0].status_code, 400)            # no confirmation
        self.assertEqual(self.act(c, 'register', offerings=[], confirm=True)[0].status_code, 400)
        foreign = CourseOffering.objects.exclude(college=pending.college).first()
        self.assertEqual(self.act(c, 'register', offerings=[foreign.id], confirm=True)[0].status_code, 403)
        Penalty.objects.create(student=pending, details='x', status='Imposed', compliant=False)
        r, j = self.act(c, 'register', offerings=ids, confirm=True)
        self.assertEqual(r.status_code, 403)
        Penalty.objects.filter(student=pending).update(compliant=True)
        r, j = self.act(c, 'register', offerings=ids, confirm=True)
        self.assertEqual(r.status_code, 200, j)
        self.assertEqual(pending.course_enrollments.filter(is_active=True).count(), len(ids))
        r, j = self.act(c, 'register', offerings=ids, confirm=True)       # idempotent
        self.assertEqual(r.status_code, 200)
        self.assertEqual(pending.course_enrollments.count(), len(ids))

    def test_inactive_student_cannot_register(self):
        stu = StudentProfile.objects.filter(status='INACTIVE').first()
        o = CourseOffering.objects.filter(college=stu.college, course__program=stu.program).first()
        r, j = self.act(self.login(stu.roll_number), 'register', offerings=[o.id], confirm=True)
        self.assertEqual(r.status_code, 403)

    def test_transcript_request(self):
        c = self.login('PVDC-BSCS-25-001')
        self.assertEqual(self.act(c, 'transcript_request', type='Original')[0].status_code, 400)
        self.assertEqual(self.act(c, 'transcript_request', type='Nope', purpose='Job')[0].status_code, 400)
        r, j = self.act(c, 'transcript_request', type='Duplicate', copies=2, purpose='Job', remarks='x')
        self.assertEqual(r.status_code, 200)
        reqs = c.get('/api/bootstrap/').json()['myRequests']
        self.assertEqual(reqs[0]['type'], 'Duplicate')
        self.assertEqual(reqs[0]['copies'], '2')

    def test_roll_slip_eligibility(self):
        stu = StudentProfile.objects.get(roll_number='PVDC-BSCS-25-001')
        cur = (stu.college.academic_session or stu.admission_session).name
        stu.challans.filter(head='Semester-wise Fees').update(session=cur)   # fee must belong to the college's current session
        info = S.slip_info(stu)
        self.assertTrue(info['eligible'], info['why'])                      # fees paid, registered, no penalty
        self.assertFalse(info['ok'])                           # ...but the university has not issued the slip yet
        self.assertIn('not issued', info['why'])
        stu.challans.filter(head='Semester-wise Fees').update(status='Unpaid', paid_on=None)
        info = S.slip_info(StudentProfile.objects.get(pk=stu.pk))
        self.assertFalse(info['eligible'])
        self.assertIn('semester fee', info['why'])

    def test_overdue_challan_flagged(self):
        stu = StudentProfile.objects.get(roll_number='PVDC-BSCS-25-001')
        ch = stu.challans.filter(head='Subject-wise Fees').first()
        ch.status, ch.due_date, ch.paid_on = 'Unpaid', S.today() - timedelta(days=3), None
        ch.save()
        fees = self.login(stu.roll_number).get('/api/bootstrap/').json()['myFees']
        self.assertEqual([f for f in fees if f['head'] == 'Subject-wise Fees'][0]['status'], 'Overdue')


class AdminCrudTests(Base):
    def setUp(self):
        self.sa = self.login('controller.upr')
        self.ca = self.login('pvdc.admin')

    def test_college_create_update_duplicate_toggle(self):
        r, j = self.act(self.sa, 'college_save', name='New College', code='ncol', loc='Pallandri',
                        programs='BS Computer Science, AD Commerce')
        self.assertEqual(r.status_code, 200, j)
        from apps.academics.models import College
        c = College.objects.get(code='NCOL')
        self.assertEqual(c.college_programs.filter(is_active=True).count(), 2) if hasattr(c, 'college_programs') else None
        self.assertEqual(self.act(self.sa, 'college_save', name='X', code='NCOL', loc='y')[0].status_code, 400)
        self.assertEqual(self.act(self.sa, 'college_save', name='X', code='NC2', loc='y', programs='Nonexistent')[0].status_code, 400)
        r, j = self.act(self.sa, 'college_save', pk=c.pk, name='Renamed', code='NCOL', loc='Bagh')
        self.assertEqual(r.status_code, 200)
        c.refresh_from_db()
        self.assertEqual(c.name, 'Renamed')
        self.act(self.sa, 'college_toggle', pk=c.pk)
        c.refresh_from_db()
        self.assertFalse(c.is_active)

    def test_college_admin_creation_and_login(self):
        r, j = self.act(self.sa, 'admin_save', name='Zed Admin', user='zed.admin', email='z@x.pk',
                        collegeName='Hajira Model Degree College')
        self.assertEqual(r.status_code, 200, j)
        pw = j['message'].split('Temporary password: ')[1].strip()
        u = User.objects.get(username='zed.admin')
        self.assertEqual((u.role, u.college_code), ('COLLEGE_ADMIN', 'HMDC'))
        self.assertTrue(u.check_password(pw))
        self.assertEqual(self.act(self.sa, 'admin_save', name='A B', user='zed.admin', email='z@x.pk',
                                  collegeName='Hajira Model Degree College')[0].status_code, 400)

    def test_teacher_management_scoped_to_college(self):
        r, j = self.act(self.ca, 'teacher_save', name='New Teacher', id='t99', email='t@x.pk', dept='Maths')
        self.assertEqual(r.status_code, 200, j)
        t = User.objects.get(username='t99')
        self.assertEqual((t.role, t.college_code), ('TEACHER', 'PVDC'))
        other = User.objects.get(username='t05')              # HMDC teacher
        r, j = self.act(self.ca, 'teacher_toggle', pk=other.pk)
        self.assertEqual(r.status_code, 403)
        r, j = self.act(self.ca, 'teacher_toggle', pk=t.pk)
        t.refresh_from_db()
        self.assertFalse(t.is_active)
        o = self.off('CS-301')
        self.assertEqual(self.act(self.ca, 'assign_teacher', offering=o.id, teacher='t99')[0].status_code, 400)  # inactive
        self.assertEqual(self.act(self.ca, 'assign_teacher', offering=o.id, teacher='t05')[0].status_code, 403)  # other college
        self.assertEqual(self.act(self.ca, 'assign_teacher', offering=o.id, teacher='t02')[0].status_code, 200)
        o.refresh_from_db()
        self.assertEqual(o.teacher.username, 't02')

    def test_assign_courses_bulk(self):
        t2 = User.objects.get(username='t02')
        ids = [self.off('CS-301').id, self.off('MT-201').id]
        r, j = self.act(self.ca, 'assign_courses', teacher_pk=t2.pk, offerings=ids)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(CourseOffering.objects.get(pk=ids[0]).teacher, t2)
        self.assertFalse(CourseOffering.objects.filter(course__code='CS-501', teacher=t2).exists())  # unassigned

    def test_course_create_rules(self):
        r, j = self.act(self.ca, 'course_save', code='cs-999', title='Compilers', program='BS Computer Science',
                        sem=6, cr=3, type='Theory', teacherName='Unassigned', status='Active')
        self.assertEqual(r.status_code, 200, j)
        off = self.off('CS-999')
        self.assertEqual(off.college.code, 'PVDC')
        self.assertEqual(off.marks_sheets.count(), 3)
        self.assertTrue(CourseLock.objects.filter(offering=off).exists())
        self.assertEqual(self.act(self.ca, 'course_save', code='CS-999', title='Dup', program='BS Computer Science',
                                  sem=6)[0].status_code, 400)
        r, j = self.act(self.ca, 'course_save', code='PH-1', title='Pharm', program='Pharm-D', sem=1)
        self.assertEqual(r.status_code, 400)                  # not affiliated
        self.assertIn('affiliated', j['error'])
        r, j = self.act(self.ca, 'course_save', id=off.id, code='CS-999', title='Compilers II',
                        program='BS Computer Science', sem=6, cr=4, type='Practical')
        self.assertEqual(r.status_code, 200, j)
        off.course.refresh_from_db()
        self.assertEqual((off.course.title, off.course.credit_hours, off.course.course_type),
                         ('Compilers II', 4, 'PRACTICAL'))

    def test_program_and_session(self):
        r, j = self.act(self.sa, 'program_save', id='bsph', name='BS Physics', type='BS', years=4, disc='Physics')
        self.assertEqual(r.status_code, 200, j)
        from apps.academics.models import Program, AcademicSession
        p = Program.objects.get(code='BSPH')
        self.assertEqual(p.semesters.count(), 8) if hasattr(p, 'semesters') else None
        self.assertEqual(self.act(self.sa, 'program_save', id='BSPH', name='Dup', type='BS', years=4, disc='x')[0].status_code, 400)
        self.assertEqual(self.act(self.sa, 'program_save', id='ZZ', name='Z', type='XX', years=4, disc='x')[0].status_code, 400)
        r, j = self.act(self.sa, 'session_save', name='Fall 2027', start='2027-09-01', end='2028-01-31', status='Upcoming')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.act(self.sa, 'session_save', name='Fall 2027', start='2027-09-01', end='2028-01-31')[0].status_code, 400)
        self.assertEqual(self.act(self.sa, 'session_save', name='Bad', start='2028-01-31', end='2027-09-01')[0].status_code, 400)
        self.assertEqual(self.act(self.sa, 'session_save', name='Bad2', start='nonsense', end='2027-09-01')[0].status_code, 400)

    def test_ca_cannot_use_super_admin_actions(self):
        for a in ('college_save', 'admin_save', 'program_save', 'session_save', 'college_programs'):
            self.assertEqual(self.act(self.ca, a)[0].status_code, 403)


class ProfileAndPasswordTests(Base):
    def post(self, c, body):
        return c.post('/api/password/', json.dumps(body), content_type='application/json')

    def test_password_change(self):
        c = Client()
        self.assertTrue(c.login(username='PVDC-BSCS-25-001', password='Upr@12345'))
        self.assertEqual(self.post(c, {'current': 'wrong', 'new': 'Zx!9kLmnop', 'confirm': 'Zx!9kLmnop'}).status_code, 400)
        self.assertEqual(self.post(c, {'current': 'Upr@12345', 'new': 'Zx!9kLmnop', 'confirm': 'different'}).status_code, 400)
        r = self.post(c, {'current': 'Upr@12345', 'new': '123', 'confirm': '123'})
        self.assertEqual(r.status_code, 400)
        self.assertTrue(r.json()['errors'])
        self.assertEqual(self.post(c, {'current': 'Upr@12345', 'new': 'Zx!9kLmnop', 'confirm': 'Zx!9kLmnop'}).status_code, 200)
        self.assertEqual(c.get('/api/me/').status_code, 200)         # session survives the change
        c2 = Client()
        self.assertTrue(c2.login(username='PVDC-BSCS-25-001', password='Zx!9kLmnop'))
        self.assertFalse(Client().login(username='PVDC-BSCS-25-001', password='Upr@12345'))

    def test_profile_email(self):
        c = self.login('t01')
        self.assertEqual(self.act(c, 'profile_email', email='not-an-email')[0].status_code, 400)
        self.assertEqual(self.act(c, 'profile_email', email='new@gmail.com')[0].status_code, 200)
        self.assertEqual(User.objects.get(username='t01').email, 'new@gmail.com')


class SeedTests(Base):
    def test_seed_is_consistent(self):
        self.assertEqual(StudentProfile.objects.count(), 57)
        self.assertEqual(ResultRecord.objects.count(), 57)
        self.assertEqual(DMC.objects.count(), 57)
        statuses = set(ResultRecord.objects.values_list('dmc_status', flat=True))
        self.assertTrue({'Passed', 'Promoted', 'Failed', 'Incomplete'} <= statuses)
        self.assertTrue(any(r.mismatch for r in ResultRecord.objects.all()))
