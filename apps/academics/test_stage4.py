"""
Automated tests for Stage 4: Student Management and Course Registration.
"""

from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse

from apps.accounts.models import Role, StaffRole
from apps.academics.models import (
    College,
    AcademicSession,
    Program,
    CollegeProgram,
    Semester,
    Course,
    CourseOffering,
    StudentProfile,
    StudentEnrollment,
)

User = get_user_model()


class Stage4StudentManagementTests(TestCase):
    """Test suite covering Student Management, College Data Isolation, and Security."""

    def setUp(self):
        self.client = Client()

        # 1. Colleges
        self.college_pvdc = College.objects.create(
            code='PVDC',
            name='Poonch Valley Degree College',
            location='Rawalakot'
        )
        self.college_hmdc = College.objects.create(
            code='HMDC',
            name='Hajira Model Degree College',
            location='Hajira'
        )

        # 2. Session & Programs
        self.session = AcademicSession.objects.create(
            name='Fall 2026',
            status=AcademicSession.Status.ACTIVE,
            is_current=True
        )
        self.program_bscs = Program.objects.create(
            code='BSCS',
            name='BS Computer Science',
            degree_type=Program.DegreeType.BS,
            total_semesters=8
        )
        self.program_bsen = Program.objects.create(
            code='BSEN',
            name='BS English',
            degree_type=Program.DegreeType.BS,
            total_semesters=8
        )
        CollegeProgram.objects.create(college=self.college_pvdc, program=self.program_bscs)
        CollegeProgram.objects.create(college=self.college_hmdc, program=self.program_bsen)

        # Semesters
        self.sem1_bscs = Semester.objects.create(program=self.program_bscs, number=1, title='Semester 1')
        self.sem1_bsen = Semester.objects.create(program=self.program_bsen, number=1, title='Semester 1')

        # 3. Users: Super Admin, College Admins, Teacher, Students
        self.super_admin = User.objects.create_superuser(
            username='controller.upr',
            email='controller@upr.edu.pk',
            password='Password123!'
        )
        self.admin_pvdc = User.objects.create_user(
            username='admin.pvdc',
            password='Password123!',
            role=Role.COLLEGE_ADMIN,
            college_code='PVDC'
        )
        self.admin_hmdc = User.objects.create_user(
            username='admin.hmdc',
            password='Password123!',
            role=Role.COLLEGE_ADMIN,
            college_code='HMDC'
        )
        self.teacher_pvdc = User.objects.create_user(
            username='teacher.tariq',
            password='Password123!',
            role=Role.TEACHER,
            college_code='PVDC'
        )

        # Existing Students
        self.user_student_pvdc = User.objects.create_user(
            username='student.pvdc',
            password='Password123!',
            role=Role.STUDENT,
            college_code='PVDC'
        )
        self.profile_pvdc = StudentProfile.objects.create(
            user=self.user_student_pvdc,
            college=self.college_pvdc,
            program=self.program_bscs,
            admission_session=self.session,
            current_semester=self.sem1_bscs,
            roll_number='PVDC-BSCS-24-001',
            father_name='Muhammad Akram'
        )

        self.user_student_hmdc = User.objects.create_user(
            username='student.hmdc',
            password='Password123!',
            role=Role.STUDENT,
            college_code='HMDC'
        )
        self.profile_hmdc = StudentProfile.objects.create(
            user=self.user_student_hmdc,
            college=self.college_hmdc,
            program=self.program_bsen,
            admission_session=self.session,
            current_semester=self.sem1_bsen,
            roll_number='HMDC-BSEN-24-001',
            father_name='Muhammad Farooq'
        )

    # --------------------------------------------------------------------------
    # Student Creation & Permissions
    # --------------------------------------------------------------------------
    def test_college_admin_create_student_forced_to_own_college(self):
        """College admin creating a student has college forced to their own college."""
        self.client.force_login(self.admin_pvdc)
        post_data = {
            'username': 'new.student.pvdc',
            'email': 'new.pvdc@example.edu.pk',
            'first_name': 'Zain',
            'last_name': 'Abbasi',
            'father_name': 'Saeed Abbasi',
            'roll_number': 'PVDC-BSCS-24-002',
            'college': self.college_hmdc.id,  # Attempting to post HMDC
            'program': self.program_bscs.id,
            'admission_session': self.session.id,
            'current_semester': self.sem1_bscs.id,
            'password': 'SecureStudentPass123!'
        }
        res = self.client.post(reverse('academics:student_create'), post_data)
        self.assertEqual(res.status_code, 302)

        # Verify student was created strictly under PVDC, not HMDC
        new_profile = StudentProfile.objects.get(roll_number='PVDC-BSCS-24-002')
        self.assertEqual(new_profile.college.code, 'PVDC')
        self.assertEqual(new_profile.user.role, Role.STUDENT)

    def test_super_admin_can_create_student_in_any_college(self):
        """Super admin can specify any affiliated college when registering a student."""
        self.client.force_login(self.super_admin)
        post_data = {
            'username': 'super.created.student',
            'first_name': 'Bilal',
            'father_name': 'Tahir Khan',
            'roll_number': 'HMDC-BSEN-24-002',
            'college': self.college_hmdc.id,
            'program': self.program_bsen.id,
            'admission_session': self.session.id,
            'current_semester': self.sem1_bsen.id,
            'password': 'SecureStudentPass123!',
        }
        res = self.client.post(reverse('academics:student_create'), post_data)
        self.assertEqual(res.status_code, 302)
        new_profile = StudentProfile.objects.get(roll_number='HMDC-BSEN-24-002')
        self.assertEqual(new_profile.college.code, 'HMDC')

    # --------------------------------------------------------------------------
    # College Admin Data Isolation
    # --------------------------------------------------------------------------
    def test_college_admin_student_list_isolated(self):
        """College Admin only sees students of their own college in listing."""
        self.client.force_login(self.admin_pvdc)
        res = self.client.get(reverse('academics:student_list'), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        rolls = [s['roll'] for s in data['students']]
        self.assertIn('PVDC-BSCS-24-001', rolls)
        self.assertNotIn('HMDC-BSEN-24-001', rolls)

    def test_super_admin_student_list_sees_all(self):
        """Super Admin sees students across all colleges."""
        self.client.force_login(self.super_admin)
        res = self.client.get(reverse('academics:student_list'), HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        rolls = [s['roll'] for s in data['students']]
        self.assertIn('PVDC-BSCS-24-001', rolls)
        self.assertIn('HMDC-BSEN-24-001', rolls)

    def test_college_admin_cross_college_view_rejected(self):
        """College Admin viewing a student from another college receives 403 Forbidden."""
        self.client.force_login(self.admin_pvdc)
        res = self.client.get(reverse('academics:student_detail', kwargs={'pk': self.profile_hmdc.pk}))
        self.assertEqual(res.status_code, 403)

    def test_college_admin_cross_college_edit_rejected(self):
        """College Admin editing a student from another college receives 403 Forbidden."""
        self.client.force_login(self.admin_pvdc)
        res = self.client.post(reverse('academics:student_update', kwargs={'pk': self.profile_hmdc.pk}), {
            'first_name': 'Hacked',
            'father_name': 'Hacked'
        })
        self.assertEqual(res.status_code, 403)

    def test_college_admin_cannot_delete_student(self):
        """College Admin is forbidden from deleting any student."""
        self.client.force_login(self.admin_pvdc)
        res = self.client.post(reverse('academics:student_delete', kwargs={'pk': self.profile_pvdc.pk}))
        self.assertEqual(res.status_code, 403)
        self.assertTrue(StudentProfile.objects.filter(pk=self.profile_pvdc.pk).exists())

    def test_super_admin_can_delete_student(self):
        """Super Admin can delete a student."""
        self.client.force_login(self.super_admin)
        res = self.client.post(reverse('academics:student_delete', kwargs={'pk': self.profile_pvdc.pk}))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(StudentProfile.objects.filter(pk=self.profile_pvdc.pk).exists())

    # --------------------------------------------------------------------------
    # Student Access Restrictions
    # --------------------------------------------------------------------------
    def test_student_cannot_access_admin_student_list(self):
        """Student accessing student management receives 403 Forbidden."""
        self.client.force_login(self.user_student_pvdc)
        res = self.client.get(reverse('academics:student_list'))
        self.assertEqual(res.status_code, 403)

    def test_student_cannot_view_other_student_detail(self):
        """Student viewing another student's detail receives 403 Forbidden."""
        self.client.force_login(self.user_student_pvdc)
        res = self.client.get(reverse('academics:student_detail', kwargs={'pk': self.profile_hmdc.pk}))
        self.assertEqual(res.status_code, 403)


class Stage4CourseRegistrationTests(TestCase):
    """Test suite covering Course Registration, duplicate rejection, and cross-college isolation."""

    def setUp(self):
        self.client = Client()

        # 1. College
        self.college_pvdc = College.objects.create(code='PVDC', name='Poonch Valley Degree College')
        self.college_hmdc = College.objects.create(code='HMDC', name='Hajira Model Degree College')

        # 2. Session & Programs
        self.session = AcademicSession.objects.create(name='Fall 2026', is_current=True)
        self.program_bscs = Program.objects.create(code='BSCS', name='BS Computer Science', total_semesters=8)
        self.program_bsen = Program.objects.create(code='BSEN', name='BS English', total_semesters=8)

        CollegeProgram.objects.create(college=self.college_pvdc, program=self.program_bscs)
        CollegeProgram.objects.create(college=self.college_hmdc, program=self.program_bsen)

        # Semesters
        self.sem1_bscs = Semester.objects.create(program=self.program_bscs, number=1)
        self.sem2_bscs = Semester.objects.create(program=self.program_bscs, number=2)
        self.sem1_bsen = Semester.objects.create(program=self.program_bsen, number=1)

        # Courses
        self.course_cs101 = Course.objects.create(
            code='CS-101', title='Programming Fundamentals', program=self.program_bscs, semester=self.sem1_bscs, credit_hours=3
        )
        self.course_cs102 = Course.objects.create(
            code='CS-102', title='Discrete Mathematics', program=self.program_bscs, semester=self.sem1_bscs, credit_hours=3
        )
        self.course_en101 = Course.objects.create(
            code='EN-101', title='English Grammar', program=self.program_bsen, semester=self.sem1_bsen, credit_hours=3
        )

        # Offerings
        self.offering_cs101 = CourseOffering.objects.create(
            college=self.college_pvdc, course=self.course_cs101, session=self.session, semester=self.sem1_bscs, section='A'
        )
        self.offering_cs102 = CourseOffering.objects.create(
            college=self.college_pvdc, course=self.course_cs102, session=self.session, semester=self.sem1_bscs, section='A'
        )
        # Offering in different college (HMDC)
        self.offering_hmdc_en = CourseOffering.objects.create(
            college=self.college_hmdc, course=self.course_en101, session=self.session, semester=self.sem1_bsen, section='A'
        )

        # Student in PVDC
        self.student_user = User.objects.create_user(
            username='student.test', password='Password123!', role=Role.STUDENT, college_code='PVDC'
        )
        self.student_profile = StudentProfile.objects.create(
            user=self.student_user,
            college=self.college_pvdc,
            program=self.program_bscs,
            admission_session=self.session,
            current_semester=self.sem1_bscs,
            roll_number='PVDC-BSCS-24-100',
            father_name='Test Father'
        )

    def test_student_course_registration_success(self):
        """Student successfully registers for offered courses in their college and semester."""
        self.client.force_login(self.student_user)
        post_data = {
            'course_offerings': [self.offering_cs101.id, self.offering_cs102.id],
            'confirm_details': 'on'
        }
        res = self.client.post(reverse('academics:student_course_registration'), post_data)
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, reverse('academics:student_course_list'))

        # Verify enrollment records created
        enrollments = StudentEnrollment.objects.filter(student=self.student_profile)
        self.assertEqual(enrollments.count(), 2)

    def test_registration_requires_confirmation(self):
        """Registration is rejected if confirm_details is missing."""
        self.client.force_login(self.student_user)
        post_data = {
            'course_offerings': [self.offering_cs101.id],
            # confirm_details omitted
        }
        res = self.client.post(reverse('academics:student_course_registration'), post_data)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'You must confirm that your academic details are reviewed')
        self.assertEqual(StudentEnrollment.objects.filter(student=self.student_profile).count(), 0)

    def test_registration_prevents_duplicate_enrollments(self):
        """Submitting registration again does not duplicate StudentEnrollment records."""
        self.client.force_login(self.student_user)
        post_data = {
            'course_offerings': [self.offering_cs101.id],
            'confirm_details': 'on'
        }
        # First registration
        self.client.post(reverse('academics:student_course_registration'), post_data)
        self.assertEqual(StudentEnrollment.objects.filter(student=self.student_profile).count(), 1)

        # Second registration for same offering
        self.client.post(reverse('academics:student_course_registration'), post_data)
        self.assertEqual(StudentEnrollment.objects.filter(student=self.student_profile).count(), 1)

    def test_cross_college_registration_rejected(self):
        """Student attempting to register for a course offering in another college is rejected with 403."""
        self.client.force_login(self.student_user)
        post_data = {
            'course_offerings': [self.offering_hmdc_en.id],  # HMDC course offering
            'confirm_details': 'on'
        }
        res = self.client.post(reverse('academics:student_course_registration'), post_data)
        self.assertEqual(res.status_code, 403)
        self.assertEqual(StudentEnrollment.objects.filter(student=self.student_profile).count(), 0)

    def test_unauthorized_registration_attempt_by_teacher(self):
        """A Teacher attempting to access student registration receives 403 Forbidden."""
        teacher = User.objects.create_user(username='teacher.user', password='Password123!', role=Role.TEACHER)
        self.client.force_login(teacher)
        res = self.client.get(reverse('academics:student_course_registration'))
        self.assertEqual(res.status_code, 403)

    def test_student_courses_page_displays_registered_courses(self):
        """Courses page displays enrolled courses."""
        StudentEnrollment.objects.create(student=self.student_profile, course_offering=self.offering_cs101)
        self.client.force_login(self.student_user)
        res = self.client.get(reverse('academics:student_course_list'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'CS-101')
        self.assertContains(res, 'Programming Fundamentals')
