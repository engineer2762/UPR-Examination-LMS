"""Tests for the affiliated-college modules: campus scoping, faculties/departments, admissions, notices."""
from django.contrib.auth import get_user_model
from django.core.management import call_command

from apps.academics.models import AdmissionApplication, College, CustomField, Department, Faculty, Notice, StudentProfile
from apps.exams.tests import Base

User = get_user_model()
SA = 'controller.upr'


class CampusScopeTests(Base):
    def test_default_shows_every_affiliated_college(self):
        d = self.login(SA).get('/api/bootstrap/').json()
        self.assertIsNone(d['campus'])
        self.assertEqual(len(d['colleges']), 6)
        self.assertGreater(len(d['students']), 0)

    def test_selecting_a_college_scopes_data_server_side(self):
        c = self.login(SA)
        r, j = self.act(c, 'campus_select', code='PVDC')
        self.assertTrue(j['ok'])
        d = c.get('/api/bootstrap/').json()
        self.assertEqual(d['campus']['id'], 'PVDC')
        self.assertEqual(len(d['colleges']), 6)                      # picker still lists every college
        self.assertTrue(d['students'])
        self.assertEqual({s['collegeId'] for s in d['students']}, {'PVDC'})
        self.assertEqual({x['college'] for x in d['courses']}, {'PVDC'})
        self.assertEqual({a['collegeId'] for a in d['admissions']}, {'PVDC'})
        self.act(c, 'campus_select', code='')
        self.assertIsNone(c.get('/api/bootstrap/').json()['campus'])

    def test_unknown_college_rejected_and_non_sa_forbidden(self):
        r, j = self.act(self.login(SA), 'campus_select', code='NOPE')
        self.assertEqual(r.status_code, 404)
        r, j = self.act(self.login('pvdc.admin'), 'campus_select', code='HMDC')
        self.assertEqual(r.status_code, 403)

    def test_college_admin_cannot_escape_own_college(self):
        d = self.login('pvdc.admin').get('/api/bootstrap/').json()
        self.assertEqual({s['collegeId'] for s in d['students']}, {'PVDC'})
        self.assertEqual({a['collegeId'] for a in d['admissions']}, {'PVDC'})


class FacultyDepartmentTests(Base):
    def test_faculty_department_program_link(self):
        c = self.login(SA)
        r, j = self.act(c, 'faculty_save', name='Faculty of Arts', code='fa')
        self.assertTrue(j['ok'])
        self.assertTrue(Faculty.objects.filter(code='FA').exists())
        r, j = self.act(c, 'faculty_save', name='Dup', code='FA')
        self.assertEqual(r.status_code, 400)
        r, j = self.act(c, 'department_save', name='Department of Urdu', code='UR', faculty='FA')
        self.assertTrue(j['ok'])
        r, j = self.act(c, 'program_save', id='BSUR', name='BS Urdu', type='BS', years=4, disc='Urdu', dept='UR')
        self.assertTrue(j['ok'])
        d = c.get('/api/bootstrap/').json()
        p = [x for x in d['programs'] if x['id'] == 'BSUR'][0]
        self.assertEqual(p['dept'], 'UR')
        self.assertEqual([x for x in d['departments'] if x['id'] == 'UR'][0]['programs'], 1)

    def test_only_university_admin_manages_faculties(self):
        r, j = self.act(self.login('pvdc.admin'), 'faculty_save', name='X', code='X')
        self.assertEqual(r.status_code, 403)

    def test_college_affiliation_fields(self):
        c = self.login(SA)
        pk = College.objects.get(code='PVDC').pk
        r, j = self.act(c, 'college_save', pk=pk, name='Poonch Valley Degree College', code='PVDC', loc='Rawalakot',
                        gender='Boys', affNo='UPR/AFF/2020/55', affDate='2020-08-15')
        self.assertTrue(j['ok'])
        col = College.objects.get(code='PVDC')
        self.assertEqual((col.gender_type, col.affiliation_number), ('BOYS', 'UPR/AFF/2020/55'))


class AdmissionTests(Base):
    def _payload(self, **kw):
        base = dict(name='New Applicant', father='Father Name', progId='BSCS', session='Fall 2026', obt=700, total=1100)
        base.update(kw)
        return base

    def test_only_affiliated_program_allowed(self):
        c = self.login('pvdc.admin')                                  # PVDC offers BSCS, BSMT, ADCM
        r, j = self.act(c, 'admission_save', **self._payload(progId='BED'))
        self.assertEqual(r.status_code, 400)
        self.assertIn('not affiliated', j['error'])
        r, j = self.act(c, 'admission_save', **self._payload())
        self.assertTrue(j['ok'])

    def test_marks_validation(self):
        r, j = self.act(self.login('pvdc.admin'), 'admission_save', **self._payload(obt=1200))
        self.assertEqual(r.status_code, 400)

    def test_merit_list_and_admit_creates_student(self):
        c = self.login('pvdc.admin')
        r, j = self.act(c, 'admission_merit', progId='BSCS', session='Fall 2026', seats=1)
        self.assertTrue(j['ok'])
        sel = AdmissionApplication.objects.get(college__code='PVDC', program__code='BSCS', status='SELECTED')
        self.assertEqual(sel.applicant_name, 'Mariam Bibi')           # highest merit (910/1100)
        r, j = self.act(c, 'admission_admit', id=sel.id)
        self.assertTrue(j['ok'], j)
        sel.refresh_from_db()
        self.assertEqual(sel.status, 'ADMITTED')
        sp = StudentProfile.objects.get(pk=sel.student_id)
        self.assertEqual(sp.college.code, 'PVDC')
        self.assertEqual(sp.user.role, 'STUDENT')
        self.assertEqual(sp.current_semester.number, 1)
        r, j = self.act(c, 'admission_admit', id=sel.id)               # cannot admit twice
        self.assertEqual(r.status_code, 400)

    def test_cannot_admit_unselected(self):
        a = AdmissionApplication.objects.filter(college__code='PVDC').first()
        r, j = self.act(self.login('pvdc.admin'), 'admission_admit', id=a.id)
        self.assertEqual(r.status_code, 400)

    def test_college_isolation(self):
        a = AdmissionApplication.objects.filter(college__code='HMDC').first()
        r, j = self.act(self.login('pvdc.admin'), 'admission_decide', id=a.id, decision='Selected')
        self.assertEqual(r.status_code, 403)

    def test_university_admin_is_read_only(self):
        r, j = self.act(self.login(SA), 'admission_save', **self._payload())
        self.assertEqual(r.status_code, 403)

    def test_students_and_teachers_cannot_use_admissions(self):
        for u in ('t01', 'PVDC-BSCS-25-001'):
            r, j = self.act(self.login(u), 'admission_merit', progId='BSCS', session='Fall 2026', seats=1)
            self.assertEqual(r.status_code, 403)


class NoticeTests(Base):
    def test_visibility_rules(self):
        d = self.login('pvdc.admin').get('/api/bootstrap/').json()
        self.assertEqual({n['title'] for n in d['notices']}, {'Fall 2026 admissions open', 'PVDC: mid-term schedule'})
        d = self.login('hmdc.admin').get('/api/bootstrap/').json()
        self.assertEqual({n['title'] for n in d['notices']}, {'Fall 2026 admissions open'})   # other college's notice hidden
        d = self.login('PVDC-BSCS-25-001').get('/api/bootstrap/').json()
        self.assertIn('PVDC: mid-term schedule', {n['title'] for n in d['notices']})
        d = self.login('t01').get('/api/bootstrap/').json()
        self.assertNotIn('PVDC: mid-term schedule', {n['title'] for n in d['notices']})       # students-only

    def test_college_admin_posts_only_for_own_college(self):
        c = self.login('hmdc.admin')
        r, j = self.act(c, 'notice_save', title='HMDC holiday', body='Closed Friday.', audience='Everyone', college='PVDC')
        self.assertTrue(j['ok'])
        self.assertEqual(Notice.objects.get(title='HMDC holiday').college.code, 'HMDC')       # forced to own college
        other = Notice.objects.get(title='PVDC: mid-term schedule')
        r, j = self.act(c, 'notice_toggle', id=other.id)
        self.assertEqual(r.status_code, 403)

    def test_students_cannot_post(self):
        r, j = self.act(self.login('PVDC-BSCS-25-001'), 'notice_save', title='x', body='y')
        self.assertEqual(r.status_code, 403)


class RealAffiliatedCollegesTests(Base):
    def test_command_is_idempotent(self):
        call_command('seed_affiliated_colleges', verbosity=0)
        n = College.objects.count()
        call_command('seed_affiliated_colleges', verbosity=0)
        self.assertEqual(College.objects.count(), n)
        self.assertTrue(College.objects.filter(code='GBPGCB').exists())


class PageTests(Base):
    def test_new_pages_render_for_their_roles(self):
        for user, folder, pages in (
                (SA, 'super_admin', ['faculties', 'departments', 'admissions', 'notice_board', 'campuses']),
                ('pvdc.admin', 'college_admin', ['admissions', 'notice_board']),
                ('t01', 'teacher', ['notice_board']), ('PVDC-BSCS-25-001', 'student', ['notice_board'])):
            c = self.login(user)
            for p in pages:
                self.assertEqual(c.get(f'/templates/{folder}/{p}.html').status_code, 200, f'{folder}/{p}')
        self.assertEqual(self.login('pvdc.admin').get('/templates/super_admin/faculties.html').status_code, 403)


class EmployeeAndSeatTests(Base):
    def test_teacher_designation_and_joining_date(self):
        c = self.login('pvdc.admin')
        t = User.objects.get(username='t01')
        r, j = self.act(c, 'teacher_save', pk=t.pk, id='t01', name='Test Teacher', email='t@x.pk', dept='Computer Science',
                        desig='Assistant Professor', joined='2021-09-01')
        self.assertTrue(j['ok'], j)
        t.refresh_from_db()
        self.assertEqual((t.designation, str(t.joining_date)), ('Assistant Professor', '2021-09-01'))
        r, j = self.act(c, 'teacher_save', pk=t.pk, id='t01', name='Test Teacher', email='t@x.pk', dept='CS', joined='nope')
        self.assertEqual(r.status_code, 400)

    def test_seat_limit_enforced(self):
        c = self.login('pvdc.admin')
        r, j = self.act(c, 'seats_save', progId='BSCS', seats=1)
        self.assertTrue(j['ok'])
        ids = list(AdmissionApplication.objects.filter(college__code='PVDC', program__code='BSCS').values_list('id', flat=True))
        self.assertGreaterEqual(len(ids), 2)
        r, j = self.act(c, 'admission_decide', id=ids[0], decision='Selected')
        self.assertTrue(j['ok'])
        r, j = self.act(c, 'admission_decide', id=ids[1], decision='Selected')
        self.assertEqual(r.status_code, 400)
        self.assertIn('seats', j['error'])

    def test_merit_uses_stored_seats(self):
        c = self.login('pvdc.admin')
        self.act(c, 'seats_save', progId='BSCS', seats=1)
        r, j = self.act(c, 'admission_merit', progId='BSCS', session='Fall 2026')
        self.assertTrue(j['ok'])
        self.assertEqual(AdmissionApplication.objects.filter(college__code='PVDC', program__code='BSCS', status='SELECTED').count(), 1)

    def test_seats_isolated(self):
        r, j = self.act(self.login('hmdc.admin'), 'seats_save', progId='BED', seats=5)     # HMDC not in PVDC scope, still own college
        self.assertIn(r.status_code, (200, 404))                                           # own-college only: never touches PVDC
        r, j = self.act(self.login('t01'), 'seats_save', progId='BSCS', seats=5)
        self.assertEqual(r.status_code, 403)


class AttendanceTests(Base):
    def _course(self, username='t01'):
        d = self.login(username).get('/api/bootstrap/').json()
        c = [x for x in d['courses'] if x['rolls']][0]
        return c

    def _entries(self, c, st='Present'):
        return {r: {'st': st, 'rem': ''} for r in c['rolls']}

    def test_submit_persists_and_is_final(self):
        cl = self.login('t01')
        c = self._course()
        ents = self._entries(c)
        first = c['rolls'][0]
        ents[first] = {'st': 'Absent', 'rem': 'sick'}
        r, j = self.act(cl, 'attendance_submit', code=c['code'], date='2026-11-02', lecture='Lecture 1', entries=ents)
        self.assertTrue(j['ok'], j)
        d = cl.get('/api/bootstrap/').json()
        rec = [a for a in d['attRecords'] if a['code'] == c['code']][0]
        self.assertEqual((rec['total'], rec['absent']), (len(c['rolls']), 1))
        self.assertEqual([x for x in d['courses'] if x['code'] == c['code']][0]['att'], 'Recorded')
        r, j = self.act(cl, 'attendance_submit', code=c['code'], date='2026-11-02', lecture='Lecture 1', entries=ents)
        self.assertEqual(r.status_code, 403)                                               # cannot overwrite

    def test_validation(self):
        cl = self.login('t01')
        c = self._course()
        r, j = self.act(cl, 'attendance_submit', code=c['code'], date='2999-01-01', entries=self._entries(c))
        self.assertEqual(r.status_code, 400)
        partial = self._entries(c)
        partial.pop(c['rolls'][0])
        r, j = self.act(cl, 'attendance_submit', code=c['code'], date='2026-11-03', entries=partial)
        self.assertEqual(r.status_code, 400)
        bad = self._entries(c, 'Maybe')
        r, j = self.act(cl, 'attendance_submit', code=c['code'], date='2026-11-03', entries=bad)
        self.assertEqual(r.status_code, 400)

    def test_other_teacher_cannot_mark_and_roles(self):
        c = self._course()
        other = User.objects.filter(role='TEACHER').exclude(username='t01').first()
        if other:
            self.client.logout()
            cl = self.login(other.username)
            r, j = self.act(cl, 'attendance_submit', code=c['code'], date='2026-11-03', entries=self._entries(c))
            self.assertEqual(r.status_code, 404)
        r, j = self.act(self.login('pvdc.admin'), 'attendance_submit', code=c['code'], date='2026-11-03', entries={})
        self.assertEqual(r.status_code, 403)

    def test_visibility_student_and_college_admin(self):
        cl = self.login('t01')
        c = self._course()
        self.act(cl, 'attendance_submit', code=c['code'], date='2026-11-04', lecture='L1', entries=self._entries(c, 'Leave'))
        roll = c['rolls'][0]
        d = self.login(roll).get('/api/bootstrap/').json()
        self.assertTrue(d['attMine'])
        self.assertEqual(d['attMine'][0]['status'], 'Leave')
        d = self.login('pvdc.admin').get('/api/bootstrap/').json()
        self.assertTrue(any(a['code'] == c['code'] for a in d['attRecords']))
        d = self.login('hmdc.admin').get('/api/bootstrap/').json()
        self.assertFalse(any(a['code'] == c['code'] and a['college'] == 'PVDC' for a in d['attRecords']))


class CustomFieldTests(Base):
    def test_define_and_fill_values(self):
        c = self.login('pvdc.admin')
        r, j = self.act(c, 'customfield_save', label='Domicile', entity='STUDENT', kind='CHOICE', choices='AJK, Punjab, KPK', required=True, college='HMDC')
        self.assertTrue(j['ok'])
        f = CustomField.objects.get(label='Domicile')
        self.assertEqual(f.college.code, 'PVDC')                                           # forced to own college
        sp = StudentProfile.objects.filter(college__code='PVDC').first()
        r, j = self.act(c, 'customvalues_save', entity='STUDENT', pk=sp.pk, values={str(f.id): 'Mars'})
        self.assertEqual(r.status_code, 400)
        r, j = self.act(c, 'customvalues_save', entity='STUDENT', pk=sp.pk, values={})
        self.assertEqual(r.status_code, 400)                                               # required
        r, j = self.act(c, 'customvalues_save', entity='STUDENT', pk=sp.pk, values={str(f.id): 'AJK'})
        self.assertTrue(j['ok'], j)
        sp.refresh_from_db()
        self.assertEqual(sp.custom_data[str(f.id)], 'AJK')

    def test_number_and_date_validation_and_isolation(self):
        sa = self.login(SA)
        self.act(sa, 'customfield_save', label='Hostel Room', entity='STUDENT', kind='NUMBER')
        self.act(sa, 'customfield_save', label='Joined Hostel', entity='STUDENT', kind='DATE')
        n, dt = CustomField.objects.get(label='Hostel Room'), CustomField.objects.get(label='Joined Hostel')
        sp = StudentProfile.objects.filter(college__code='HMDC').first()
        r, j = self.act(sa, 'customvalues_save', entity='STUDENT', pk=sp.pk, values={str(n.id): 'abc'})
        self.assertEqual(r.status_code, 400)
        r, j = self.act(sa, 'customvalues_save', entity='STUDENT', pk=sp.pk, values={str(n.id): '12', str(dt.id): '2026-01-05'})
        self.assertTrue(j['ok'])
        r, j = self.act(self.login('pvdc.admin'), 'customvalues_save', entity='STUDENT', pk=sp.pk, values={})
        self.assertEqual(r.status_code, 403)                                               # other college's student
        r, j = self.act(self.login('PVDC-BSCS-25-001'), 'customfield_save', label='x', entity='STUDENT', kind='TEXT')
        self.assertEqual(r.status_code, 403)

    def test_choice_needs_options_and_teacher_entity(self):
        c = self.login('pvdc.admin')
        r, j = self.act(c, 'customfield_save', label='Grade', entity='STUDENT', kind='CHOICE', choices='')
        self.assertEqual(r.status_code, 400)
        r, j = self.act(c, 'customfield_save', label='Qualification', entity='TEACHER', kind='TEXT')
        t = User.objects.get(username='t01')
        f = CustomField.objects.get(label='Qualification')
        r, j = self.act(c, 'customvalues_save', entity='TEACHER', pk=t.pk, values={str(f.id): 'MPhil'})
        self.assertTrue(j['ok'], j)


class NoticeExpiryAndExportTests(Base):
    def test_expired_notice_hidden_from_readers_not_admins(self):
        c = self.login('pvdc.admin')
        self.act(c, 'notice_save', title='Old news', body='b', audience='Everyone', expires='2020-01-01')
        self.assertIn('Old news', {n['title'] for n in c.get('/api/bootstrap/').json()['notices']})
        d = self.login('PVDC-BSCS-25-001').get('/api/bootstrap/').json()
        self.assertNotIn('Old news', {n['title'] for n in d['notices']})

    def test_admissions_csv_scoped_and_ranked(self):
        r = self.login('pvdc.admin').get('/api/export/admissions.csv')
        self.assertEqual(r.status_code, 200)
        body = r.content.decode()
        self.assertIn('Mariam Bibi', body)
        self.assertNotIn('Iqra Shaheen', body)                                             # HMDC applicant
        lines = body.splitlines()
        self.assertTrue(lines[1].split(',')[3] == '1')

    def test_export_permissions_and_injection(self):
        self.assertEqual(self.login('t01').get('/api/export/admissions.csv').status_code, 403)
        c = self.login('pvdc.admin')
        self.act(c, 'admission_save', name='=HYPERLINK("x")', progId='BSCS', session='Fall 2026', obt=500, total=1100)
        self.assertIn("'=HYPERLINK", c.get('/api/export/admissions.csv').content.decode())
        self.assertEqual(c.get('/api/export/nothing.csv').status_code, 404)
        self.client.logout()
        self.assertIn(self.client.get('/api/export/admissions.csv').status_code, (401, 302))


class RemainingPagesTests(Base):
    def test_remaining_work_pages_render(self):
        cases = (
            (SA, 'super_admin', ['employees', 'custom_fields', 'registration_print', 'attendance_monitoring']),
            ('pvdc.admin', 'college_admin', ['custom_fields', 'registration_print', 'attendance_monitoring']),
            ('t01', 'teacher', ['attendance', 'attendance_records']),
            ('PVDC-BSCS-25-001', 'student', ['attendance', 'attendance_summary']),
        )
        for user, folder, pages in cases:
            c = self.login(user)
            for p in pages:
                self.assertEqual(c.get(f'/templates/{folder}/{p}.html').status_code, 200, f'{folder}/{p}')
        self.assertEqual(self.login('t01').get('/templates/super_admin/employees.html').status_code, 403)


class CustomFieldDuplicateTests(Base):
    def test_duplicate_label_rejected(self):
        c = self.login('pvdc.admin')
        self.assertTrue(self.act(c, 'customfield_save', label='Hobby', entity='STUDENT', kind='TEXT')[1]['ok'])
        r, j = self.act(c, 'customfield_save', label='hobby', entity='STUDENT', kind='TEXT')
        self.assertEqual(r.status_code, 400)
        r, j = self.act(c, 'customfield_save', label='Hobby', entity='TEACHER', kind='TEXT')   # different entity is fine
        self.assertTrue(j['ok'])
