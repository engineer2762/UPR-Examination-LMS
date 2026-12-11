"""Assistant Controller (Examinations) portal, audit privacy and the "selected college only" rule."""
from django.contrib.auth import get_user_model

from apps.academics.models import College, Course, CourseOffering, Notice, Program, StudentProfile
from apps.exams.models import AuditLog, CourseLock
from apps.exams.tests import Base

User = get_user_model()
SA, AC = 'controller.upr', 'asst.controller'


class RolePortalTests(Base):
    def test_role_properties_and_dashboard(self):
        ac = User.objects.get(username=AC)
        self.assertEqual(ac.role, 'ASSISTANT_CONTROLLER')
        self.assertTrue(ac.is_assistant_controller and ac.is_university_level)
        self.assertFalse(ac.is_university_admin)
        self.assertEqual(ac.get_portal_dashboard_url(), '/portal/assistant-controller/dashboard/')
        self.assertEqual(ac.college_code, '')
        self.assertTrue(User.objects.get(username=SA).is_university_level)
        self.assertFalse(User.objects.get(username='pvdc.admin').is_university_level)

    def test_portal_login_and_redirect(self):
        r = self.client.post('/login/', {'username': AC, 'password': 'Upr@12345', 'portal_role': 'assistant_controller'})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r['Location'], '/portal/assistant-controller/dashboard/')
        self.assertEqual(self.client.get(r['Location']).url, '/templates/assistant_controller/dashboard.html')

    def test_wrong_portal_is_refused(self):
        for portal in ('super_admin', 'college_admin'):
            r = self.client.post('/login/', {'username': AC, 'password': 'Upr@12345', 'portal_role': portal})
            self.assertEqual(r.status_code, 200, portal)             # login page again, not a redirect
        r = self.client.post('/login/', {'username': SA, 'password': 'Upr@12345', 'portal_role': 'assistant_controller'})
        self.assertEqual(r.status_code, 200)

    def test_page_folders_are_role_scoped(self):
        ac, sa, ca = self.login(AC), self.login(SA), self.login('pvdc.admin')
        for pg in ('dashboard', 'courses', 'results', 'marks_control', 'dmc'):
            self.assertEqual(ac.get(f'/templates/assistant_controller/{pg}.html').status_code, 200, pg)
        for c in (sa, ca):
            self.assertEqual(c.get('/templates/assistant_controller/dashboard.html').status_code, 403)
        # the assistant controller cannot open super-admin only pages
        for pg in ('audit_logs', 'fees', 'admissions', 'college_admins', 'controllers', 'colleges'):
            self.assertEqual(ac.get(f'/templates/super_admin/{pg}.html').status_code, 403, pg)
        self.assertEqual(sa.get('/templates/super_admin/controllers.html').status_code, 200)
        self.assertEqual(sa.get('/templates/super_admin/audit_logs.html').status_code, 200)


class AuditPrivacyTests(Base):
    def make_audit(self):
        # every portal that can act writes an audit row; only the Super Admin may ever read them
        self.act(self.login(AC), 'lock_set', offerings=[CourseOffering.objects.first().id], to='Locked')
        self.assertEqual(self.act(self.login('pvdc.admin'), 'notice_save', title='Hello', body='Body', audience='Everyone')[0].status_code, 200)
        self.assertTrue(AuditLog.objects.exists())

    def test_only_super_admin_receives_audit(self):
        self.make_audit()
        self.assertTrue(self.login(SA).get('/api/bootstrap/').json()['audit'])
        for who in (AC, 'pvdc.admin', 't01', 'PVDC-BSCS-25-001'):
            resp = self.login(who).get('/api/bootstrap/')
            data = resp.json()
            self.assertIn('audit', data, (who, resp.status_code, str(data)[:200]))
            self.assertEqual(data['audit'], [], who)

    def test_audit_hidden_even_with_a_selected_college(self):
        self.make_audit()
        ac = self.login(AC)
        self.act(ac, 'campus_select', code='PVDC')
        self.assertEqual(ac.get('/api/bootstrap/').json()['audit'], [])

    def test_audit_records_assistant_controller_role_and_college(self):
        ac = self.login(AC)
        self.act(ac, 'campus_select', code='PVDC')
        o = CourseOffering.objects.filter(college__code='PVDC').first()
        self.act(ac, 'lock_set', offerings=[o.id], to='Locked')
        row = AuditLog.objects.order_by('-id').first()
        self.assertEqual((row.role, row.college_code), ('Assistant Controller', 'PVDC'))
        sa_rows = self.login(SA).get('/api/bootstrap/').json()['audit']
        self.assertTrue(any(r['role'] == 'Assistant Controller' for r in sa_rows))

    def test_assistant_controller_gets_no_fees_admissions_or_accounts(self):
        d = self.login(AC).get('/api/bootstrap/').json()
        for key in ('fees', 'studentChallans', 'admissions', 'admins', 'controllers'):
            self.assertEqual(d[key], [], key)
        self.assertTrue(d['colleges'] and d['courses'] and d['students'])      # but all exam data is there
        self.assertTrue(self.login(SA).get('/api/bootstrap/').json()['admins'])


class ControllerAccountTests(Base):
    def test_super_admin_creates_and_toggles_assistant_controller(self):
        sa = self.login(SA)
        r, j = self.act(sa, 'controller_save', name='Hina Malik', user='hina.ac', email='hina@example.edu.pk')
        self.assertEqual(r.status_code, 200, j)
        self.assertIn('Temporary password:', j['message'])
        u = User.objects.get(username='hina.ac')
        self.assertEqual((u.role, u.college_code), ('ASSISTANT_CONTROLLER', ''))
        self.assertTrue(u.has_usable_password())
        self.assertFalse(u.check_password('upr@12345'))                  # no shared default password
        self.assertEqual(self.act(sa, 'controller_save', name='X', user='hina.ac', email='x@e.pk')[0].status_code, 400)
        self.act(sa, 'controller_toggle', pk=u.pk)
        u.refresh_from_db()
        self.assertFalse(u.is_active)
        self.assertTrue(any(c['user'] == 'hina.ac' for c in sa.get('/api/bootstrap/').json()['controllers']))

    def test_nobody_else_can_manage_controllers(self):
        for who in (AC, 'pvdc.admin', 't01'):
            r, j = self.act(self.login(who), 'controller_save', name='A B', user='zzz', email='z@e.pk')
            self.assertEqual(r.status_code, 403, who)
        self.assertFalse(User.objects.filter(username='zzz').exists())

    def test_assistant_controller_cannot_use_governance_actions(self):
        ac = self.login(AC)
        for a in ('college_save', 'college_toggle', 'admin_save', 'admin_toggle', 'program_save', 'session_save',
                  'fee_deadline', 'challan_verify_payment', 'teacher_save', 'seats_save', 'customfield_save',
                  'faculty_save', 'department_save', 'controller_toggle'):
            self.assertEqual(self.act(ac, a)[0].status_code, 403, a)


class SelectedCollegeRuleTests(Base):
    """After a college is selected, a change can only ever touch that college."""

    def pair(self):
        pv = CourseOffering.objects.filter(college__code='PVDC').first()
        hm = CourseOffering.objects.filter(college__code='HMDC').first()
        return pv, hm

    def test_bulk_lock_is_limited_to_the_selected_college(self):
        for who in (AC, SA):
            pv, hm = self.pair()
            c = self.login(who)
            # start from a known state: both courses unlocked (the demo data may lock some)
            self.act(self.login(SA), 'lock_set', offerings=[pv.id, hm.id], to='Unlocked')
            self.act(c, 'campus_select', code='PVDC')
            r, j = self.act(c, 'lock_set', offerings=[pv.id, hm.id], to='Locked')
            self.assertEqual(r.status_code, 403, who)
            self.assertEqual(CourseLock.objects.filter(offering__in=[pv, hm], is_locked=True).count(), 0, who)
            self.assertEqual(self.act(c, 'lock_set', offerings=[pv.id], to='Locked')[0].status_code, 200)
            self.assertTrue(CourseLock.objects.get(offering=pv).is_locked)
            self.assertEqual(self.act(c, 'lock_set', offerings=[hm.id], to='Locked')[0].status_code, 403)
            self.assertFalse(CourseLock.objects.get(offering=hm).is_locked, who)

    def test_without_selection_the_central_bulk_operation_still_works(self):
        pv, hm = self.pair()
        r, j = self.act(self.login(AC), 'lock_set', offerings=[pv.id, hm.id], to='Locked')
        self.assertEqual(r.status_code, 200, j)
        self.assertEqual(CourseLock.objects.filter(offering__in=[pv, hm], is_locked=True).count(), 2)

    def test_lock_schedule_is_limited_to_the_selected_college(self):
        pv, hm = self.pair()
        c = self.login(AC)
        self.act(c, 'campus_select', code='PVDC')
        r, j = self.act(c, 'lock_schedule', offerings=[hm.id], date='2030-01-01', type='Lock')
        self.assertEqual(r.status_code, 403, j)

    def test_results_documents_and_penalties_are_limited(self):
        c = self.login(AC)
        self.act(c, 'campus_select', code='PVDC')
        other = StudentProfile.objects.filter(college__code='HMDC').first()
        own = StudentProfile.objects.filter(college__code='PVDC').first()
        self.assertEqual(self.act(c, 'roll_slip_issue', pk=other.pk)[0].status_code, 403)
        self.assertEqual(self.act(c, 'dmc_generate', pk=other.pk)[0].status_code, 403)
        self.assertEqual(self.act(c, 'penalty_set', student=other.pk, details='x', status='Imposed')[0].status_code, 403)
        r, j = self.act(c, 'result_resolve', pk=other.pk)
        self.assertEqual(r.status_code, 403, j)
        r, j = self.act(c, 'penalty_set', student=own.pk, details='Late fee', status='Imposed')
        self.assertEqual(r.status_code, 200, j)

    def test_university_wide_changes_need_the_all_colleges_view(self):
        sa = self.login(SA)
        self.act(sa, 'campus_select', code='PVDC')
        for a, kw in [('program_save', dict(id='ZZ', name='Z Prog', type='BS', disc='Z', years=4)),
                      ('session_save', dict(name='2031-2035', start='2031-09-01', end='2035-06-30')),
                      ('faculty_save', dict(name='Zoo', code='ZOO')),
                      ('college_save', dict(name='New College', code='NEWC', loc='Rawalakot')),
                      ('controller_save', dict(name='A B', user='nn', email='nn@e.pk'))]:
            r, j = self.act(sa, a, **kw)
            self.assertEqual(r.status_code, 403, a)
            self.assertIn('All Affiliated Colleges', j['error'])
        self.assertFalse(Program.objects.filter(code='ZZ').exists())
        self.assertFalse(College.objects.filter(code='NEWC').exists())
        # clearing the selection re-enables them
        self.act(sa, 'campus_select', code='')
        self.assertEqual(self.act(sa, 'faculty_save', name='Zoo', code='ZOO')[0].status_code, 200)

    def test_editing_another_college_is_refused(self):
        sa = self.login(SA)
        self.act(sa, 'campus_select', code='PVDC')
        hm = College.objects.get(code='HMDC')
        r, j = self.act(sa, 'college_toggle', pk=hm.pk)
        self.assertEqual(r.status_code, 403, j)
        hm.refresh_from_db()
        self.assertTrue(hm.is_active)
        admin = User.objects.get(username='hmdc.admin')
        self.assertEqual(self.act(sa, 'admin_toggle', pk=admin.pk)[0].status_code, 403)

    def test_notice_goes_only_to_the_selected_college(self):
        c = self.login(AC)
        self.act(c, 'campus_select', code='HMDC')
        r, j = self.act(c, 'notice_save', title='Exam', body='Datesheet', audience='Everyone')
        self.assertEqual(r.status_code, 200, j)
        self.assertEqual(Notice.objects.get(title='Exam').college.code, 'HMDC')       # not university-wide
        self.assertEqual(self.act(c, 'notice_save', title='Other', body='b', audience='Everyone', college='PVDC')[0].status_code, 403)

    def test_selected_college_scopes_the_data_sent_to_the_portal(self):
        ac = self.login(AC)
        self.act(ac, 'campus_select', code='PVDC')
        d = ac.get('/api/bootstrap/').json()
        self.assertEqual(d['campus']['id'], 'PVDC')
        self.assertTrue(d['students'] and all(s['collegeId'] == 'PVDC' for s in d['students']))
        self.assertTrue(d['courses'] and all(x['college'] == 'PVDC' for x in d['courses']))

    def test_student_pages_respect_the_selected_college(self):
        ac = self.login(AC)
        self.act(ac, 'campus_select', code='PVDC')
        r = ac.get('/api/bootstrap/').json()
        self.assertFalse(any(s['collegeId'] == 'HMDC' for s in r['students']))


class OfferCoursesTests(Base):
    PAYLOAD = dict(code='ZTEST-101', title='Exam Test Course', program='BS Computer Science', sem=1, cr=3, type='Theory')

    def program_name(self, college_code):
        cp = College.objects.get(code=college_code).college_program_affiliations.filter(is_active=True).first()
        return cp.program.name

    def payload(self, college_code):
        return dict(self.PAYLOAD, program=self.program_name(college_code))

    def test_assistant_controller_must_select_a_college_first(self):
        r, j = self.act(self.login(AC), 'course_save', **self.payload('PVDC'))
        self.assertEqual(r.status_code, 400)
        self.assertIn('Select an affiliated college', j['error'])
        self.assertFalse(Course.objects.filter(code='ZTEST-101').exists())

    def test_course_is_offered_to_the_selected_college_only(self):
        for who in (AC, SA):
            Course.objects.filter(code='ZTEST-101').delete()
            c = self.login(who)
            self.act(c, 'campus_select', code='PVDC')
            r, j = self.act(c, 'course_save', **self.payload('PVDC'))
            self.assertEqual(r.status_code, 200, (who, j))
            offs = CourseOffering.objects.filter(course__code='ZTEST-101')
            self.assertEqual([o.college.code for o in offs], ['PVDC'], who)

    def test_assign_teacher_and_edit_are_confined(self):
        c = self.login(AC)
        self.act(c, 'campus_select', code='PVDC')
        hm = CourseOffering.objects.filter(college__code='HMDC').first()
        t = User.objects.get(username='t01')                       # PVDC teacher
        self.assertEqual(self.act(c, 'assign_teacher', offering=hm.id, teacher=t.username)[0].status_code, 403)
        self.assertEqual(self.act(c, 'course_save', id=hm.id, **self.payload('PVDC'))[0].status_code, 403)

    def test_college_admin_flow_is_unchanged(self):
        r, j = self.act(self.login('pvdc.admin'), 'course_save', **self.payload('PVDC'))
        self.assertEqual(r.status_code, 200, j)
        self.assertEqual(list(CourseOffering.objects.filter(course__code='ZTEST-101').values_list('college__code', flat=True)), ['PVDC'])
