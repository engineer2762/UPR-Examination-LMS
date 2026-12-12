"""Tests for the LMS-aligned college modules (custom-fields settings, categories, bulk update, registration,
admissions extras, rooms / date sheet, fee heads / structure / bulk challans, degree applications, evaluations)."""
from datetime import date, timedelta

from apps.academics.models import (AdmissionApplication, CourseOffering, DateSheetEntry, EnrollmentApplication, StudentEnrollment,
                                   StudentProfile, StudentCategory, SystemSetting)
from apps.exams.models import MarksEntry, StudentChallan
from apps.exams.tests import Base

CA, SA = 'pvdc.admin', 'controller.upr'


class LmsBase(Base):
    def ok(self, client, action, **p):
        r, j = self.act(client, action, **p)
        self.assertEqual(r.status_code, 200, j)
        self.assertTrue(j['ok'], j)
        return j

    def bad(self, client, action, code=400, **p):
        r, j = self.act(client, action, **p)
        self.assertEqual(r.status_code, code, j)
        return j


class SettingsTests(LmsBase):
    PAYLOAD = dict(prospectus_fee=650, admission_option_fee=350, admission_session='2026', card_issue_date='2025-03-18',
                   card_valid_upto='2029-12-26', convocation_fee=3600, convocation_due_date='2026-12-31', degree_fee=5100,
                   degree_fee_urgent=7100, practical_fee_ad=750, practical_fee_bs=450)

    def test_college_admin_saves_own_college_row_only(self):
        c = self.login(CA)
        d0 = c.get('/api/bootstrap/').json()['settings']
        self.assertEqual((d0['prospectus_fee'], d0['degree_fee_urgent']), (600, 7000))      # screenshot defaults
        self.ok(c, 'settings_save', **self.PAYLOAD)
        d = c.get('/api/bootstrap/').json()['settings']
        self.assertEqual(d['prospectus_fee'], 650)
        self.assertTrue(d['own'])
        self.assertEqual(SystemSetting.objects.filter(college__isnull=True).first().prospectus_fee, 600)
        other = self.login('hmdc.admin').get('/api/bootstrap/').json()['settings']
        self.assertEqual(other['prospectus_fee'], 600)

    def test_validation(self):
        c = self.login(CA)
        self.bad(c, 'settings_save', **dict(self.PAYLOAD, prospectus_fee='abc'))
        self.bad(c, 'settings_save', **dict(self.PAYLOAD, admission_session='twenty'))
        self.bad(c, 'settings_save', **dict(self.PAYLOAD, card_valid_upto='2020-01-01'))
        self.bad(c, 'settings_save', **dict(self.PAYLOAD, convocation_due_date=''))

    def test_university_admin_edits_defaults_without_campus(self):
        c = self.login(SA)
        self.ok(c, 'settings_save', **self.PAYLOAD)
        self.assertEqual(SystemSetting.objects.get(college__isnull=True).prospectus_fee, 650)

    def test_students_cannot_save(self):
        self.bad(self.login('PVDC-BSCS-25-001'), 'settings_save', code=403, **self.PAYLOAD)


class StudentModuleTests(LmsBase):
    def test_categories_and_bulk_update(self):
        c = self.login(CA)
        self.ok(c, 'category_save', name='Open Merit')
        cat = StudentCategory.objects.get(name='Open Merit')
        self.bad(c, 'category_save', name='open merit')                                       # duplicate
        ids = list(StudentProfile.objects.filter(college__code='PVDC').values_list('pk', flat=True)[:3])
        self.ok(c, 'student_bulk_update', ids=ids, category=cat.pk, status='Suspended')
        self.assertEqual(StudentProfile.objects.filter(pk__in=ids, category=cat, status='SUSPENDED').count(), 3)
        self.bad(c, 'student_bulk_update', ids=ids)                                            # nothing to change
        foreign = StudentProfile.objects.exclude(college__code='PVDC').first().pk
        self.bad(c, 'student_bulk_update', code=403, ids=[foreign], **{'status': 'Active'})

    def test_registration_numbers(self):
        c = self.login(CA)
        st = StudentProfile.objects.filter(college__code='PVDC').first()
        StudentProfile.objects.filter(pk=st.pk).update(registration_number='')
        self.ok(c, 'registration_assign', ids=[st.pk])
        st.refresh_from_db()
        self.assertTrue(st.registration_number)
        other = StudentProfile.objects.filter(college__code='PVDC').exclude(pk=st.pk).first()
        self.bad(c, 'registration_set', pk=other.pk, reg=st.registration_number)               # already used

    def test_admin_registers_courses_and_application_is_logged(self):
        c = self.login(CA)
        st = StudentProfile.objects.filter(college__code='PVDC', program__code__startswith='B').first()
        offs = CourseOffering.objects.filter(college=st.college, course__program=st.program, semester=st.current_semester)
        if not offs.exists():
            self.skipTest('no offerings for the sample student')
        StudentEnrollment.objects.filter(student=st).delete()
        self.ok(c, 'admin_register_courses', student=st.pk, offerings=[o.pk for o in offs])
        self.assertEqual(StudentEnrollment.objects.filter(student=st, is_active=True).count(), offs.count())
        app = EnrollmentApplication.objects.get(student=st)
        self.assertEqual(app.source, 'COLLEGE')
        j = self.bad(c, 'enrollment_decide', id=app.pk, decision='Rejected') if MarksEntry.objects.filter(student=st, obtained__isnull=False).exists() else None
        MarksEntry.objects.filter(student=st).delete()
        self.ok(c, 'enrollment_decide', id=app.pk, decision='Rejected')
        self.assertFalse(StudentEnrollment.objects.filter(student=st, is_active=True).exists())
        d = c.get('/api/bootstrap/').json()
        self.assertEqual(d['enrollApps'][0]['status'], 'Rejected')

    def test_university_admin_needs_a_campus(self):
        c = self.login(SA)
        st = StudentProfile.objects.filter(college__code='PVDC').first()
        j = self.bad(c, 'student_bulk_update', ids=[st.pk], **{'status': 'Active'})
        self.assertIn('Select a college', j['error'])
        self.ok(c, 'campus_select', code='PVDC')
        self.ok(c, 'student_bulk_update', ids=[st.pk], **{'status': 'Active'})


class AdmissionExtraTests(LmsBase):
    def setUp(self):
        super().setUp()
        self.a = AdmissionApplication.objects.filter(college__code='PVDC').first()
        if self.a is None:
            self.skipTest('no sample application')

    def test_entry_test_and_eligibility(self):
        c = self.login(CA)
        self.ok(c, 'admission_entry_test', id=self.a.pk, marks=70, total=100)
        self.bad(c, 'admission_entry_test', id=self.a.pk, marks=120, total=100)
        self.ok(c, 'admission_eligibility', id=self.a.pk, eligible=False, remarks='Documents missing')
        self.a.refresh_from_db()
        self.assertEqual((self.a.entry_test_marks, self.a.eligible), (70, False))
        j = self.bad(c, 'admission_decide', id=self.a.pk, decision='Selected')
        self.assertIn('not eligible', j['error'])

    def test_challan_uses_settings_fee(self):
        c = self.login(CA)
        AdmissionApplication.objects.filter(pk=self.a.pk).update(fee_status='UNPAID')
        self.ok(c, 'admission_challan_create', id=self.a.pk, option='Second option')
        self.a.refresh_from_db()
        self.assertEqual(int(self.a.fee_amount), 300)
        self.assertTrue(self.a.challan_no)

    def test_other_college_application_is_protected(self):
        other = AdmissionApplication.objects.exclude(college__code='PVDC').first()
        if other:
            self.bad(self.login(CA), 'admission_eligibility', code=403, id=other.pk, eligible=False)


class ExamAndFeeTests(LmsBase):
    def test_rooms_and_datesheet_clash(self):
        c = self.login(CA)
        self.ok(c, 'room_save', name='Hall A', capacity=40)
        self.bad(c, 'room_save', name='hall a', capacity=10)
        room = c.get('/api/bootstrap/').json()['rooms'][0]['id']
        o1, o2 = CourseOffering.objects.filter(college__code='PVDC')[:2]
        d = (date.today() + timedelta(days=10)).isoformat()
        self.ok(c, 'datesheet_save', offering=o1.pk, date=d, start='09:00', end='12:00', room=room)
        j = self.bad(c, 'datesheet_save', offering=o2.pk, date=d, start='10:00', room=room)
        self.assertIn('already used', j['error'])
        self.ok(c, 'datesheet_save', offering=o2.pk, date=d, start='13:00', room=room)
        self.assertEqual(DateSheetEntry.objects.count(), 2)

    def test_fee_structure_and_bulk_challans(self):
        c = self.login(CA)
        self.ok(c, 'feehead_seed')
        heads = c.get('/api/bootstrap/').json()['feeHeads']
        self.assertGreaterEqual(len(heads), 6)
        st = StudentProfile.objects.filter(college__code='PVDC', status='ACTIVE').first()
        due = (date.today() + timedelta(days=20)).isoformat()
        sem = st.current_semester.number
        j = self.bad(c, 'challan_bulk_create', program=st.program.code, semester=sem, due_date=due)
        self.assertIn('Fee Structure', j['error'])
        self.ok(c, 'feestructure_save', program=st.program.code, head=heads[0]['id'], semester=0, amount=12000)
        self.ok(c, 'feestructure_save', program=st.program.code, head=heads[1]['id'], semester=sem, amount=3000)
        StudentChallan.objects.filter(student__college=st.college).delete()
        j = self.ok(c, 'challan_bulk_create', program=st.program.code, semester=sem, due_date=due)
        ch = StudentChallan.objects.filter(student=st).first()
        self.assertEqual(ch.amount, 15000)
        again = self.ok(c, 'challan_bulk_create', program=st.program.code, semester=sem, due_date=due)
        self.assertIn('already had one', again['message'])

    def test_degree_application_fee_from_settings(self):
        c = self.login(CA)
        final = [s for s in StudentProfile.objects.filter(college__code='PVDC') if s.current_semester and s.current_semester.number in (4, 8)]
        if not final:
            self.skipTest('no final-semester student')
        self.ok(c, 'degree_apply', student=final[0].pk, kind='DEGREE_URGENT')
        app = c.get('/api/bootstrap/').json()['degreeApps'][0]
        self.assertEqual(app['fee'], 7000)
        self.bad(c, 'degree_apply', student=final[0].pk, kind='DEGREE_URGENT')                 # duplicate
        self.ok(c, 'degree_decide', id=app['id'], decision='Approved')


class StudentSelfServiceTests(LmsBase):
    def test_evaluation_requires_enrollment_and_is_anonymous(self):
        roll = 'PVDC-BSCS-25-001'
        c = self.login(roll)
        st = StudentProfile.objects.get(roll_number=roll)
        enr = StudentEnrollment.objects.filter(student=st, is_active=True).first()
        if enr is None:
            self.skipTest('student has no registration')
        r = dict(r_content=5, r_delivery=4, r_assessment=4, r_overall=5, comment='Good')
        self.ok(c, 'evaluation_submit', offering=enr.course_offering_id, **r)
        self.bad(c, 'evaluation_submit', offering=enr.course_offering_id, **r)                  # only once
        self.bad(c, 'evaluation_submit', offering=enr.course_offering_id, **dict(r, r_overall=9))
        rep = self.login(CA).get('/api/bootstrap/').json()['evaluations']
        row = [e for e in rep if e['id'] == enr.course_offering_id][0]
        self.assertEqual((row['n'], row['overall']), (1, 5.0))
        self.assertNotIn(roll, str(row))                                                       # no student identity in the report
