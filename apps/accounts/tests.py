"""
Automated test suite for CustomUser model, authentication, and Role-Based Access Control.
"""

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import TestCase, Client
from django.urls import reverse

from apps.accounts.models import Role, StaffRole
from apps.accounts.mixins import CollegeDataIsolationMixin

User = get_user_model()


class CustomUserModelTests(TestCase):
    """Tests for CustomUser model and role constraints."""

    def test_create_student_user(self):
        user = User.objects.create_user(
            username='student1',
            email='student1@example.com',
            password='TestPassword123!',
            role=Role.STUDENT,
            registration_number='UPR-2024-BSCS-0001',
            college_code='PVDC'
        )
        self.assertEqual(user.username, 'student1')
        self.assertEqual(user.role, Role.STUDENT)
        self.assertTrue(user.is_student)
        self.assertFalse(user.is_university_admin)
        self.assertFalse(user.is_college_admin)
        self.assertFalse(user.is_teacher)
        self.assertTrue(user.check_password('TestPassword123!'))

    def test_create_university_admin_with_staff_role(self):
        controller = User.objects.create_user(
            username='controller.upr',
            email='controller@upr.edu.pk',
            password='ControllerPass123!',
            role=Role.UNIVERSITY_ADMIN,
            staff_role=StaffRole.CONTROLLER
        )
        self.assertTrue(controller.is_university_admin)
        self.assertTrue(controller.is_controller)
        self.assertTrue(controller.is_exam_staff)
        self.assertTrue(controller.is_fee_staff)
        self.assertTrue(controller.is_degree_staff)

        fee_staff = User.objects.create_user(
            username='feestaff.upr',
            email='fee@upr.edu.pk',
            password='FeeStaffPass123!',
            role=Role.UNIVERSITY_ADMIN,
            staff_role=StaffRole.FEE_STAFF
        )
        self.assertTrue(fee_staff.is_university_admin)
        self.assertTrue(fee_staff.is_fee_staff)
        self.assertFalse(fee_staff.is_controller)

    def test_create_college_admin_and_teacher(self):
        college_admin = User.objects.create_user(
            username='pvdc.admin',
            email='pvdc@example.edu.pk',
            password='AdminPass123!',
            role=Role.COLLEGE_ADMIN,
            college_code='PVDC'
        )
        self.assertTrue(college_admin.is_college_admin)
        self.assertEqual(college_admin.college_code, 'PVDC')

        teacher = User.objects.create_user(
            username='teacher.tariq',
            email='tariq@example.edu.pk',
            password='TeacherPass123!',
            role=Role.TEACHER,
            college_code='PVDC'
        )
        self.assertTrue(teacher.is_teacher)

    def test_create_superuser_defaults(self):
        admin = User.objects.create_superuser(
            username='superadmin',
            email='admin@upr.edu.pk',
            password='SuperAdminPass123!'
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertEqual(admin.role, Role.UNIVERSITY_ADMIN)
        self.assertEqual(admin.staff_role, StaffRole.CONTROLLER)


class AuthenticationBackendTests(TestCase):
    """Tests for multi-identifier authentication backend."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='student.test',
            email='student.test@upr.edu.pk',
            password='SecurePassword123!',
            role=Role.STUDENT,
            registration_number='UPR-2024-TEST-9999'
        )
        self.client = Client()

    def test_authenticate_by_username(self):
        res = self.client.post(reverse('accounts:login'), {
            'username': 'student.test',
            'password': 'SecurePassword123!'
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, '/portal/student/dashboard/')

    def test_authenticate_by_email(self):
        res = self.client.post(reverse('accounts:login'), {
            'username': 'student.test@upr.edu.pk',
            'password': 'SecurePassword123!'
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, '/portal/student/dashboard/')

    def test_authenticate_by_registration_number(self):
        res = self.client.post(reverse('accounts:login'), {
            'username': 'UPR-2024-TEST-9999',
            'password': 'SecurePassword123!'
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, '/portal/student/dashboard/')

    def test_authenticate_invalid_password(self):
        res = self.client.post(reverse('accounts:login'), {
            'username': 'student.test',
            'password': 'WrongPassword!'
        })
        self.assertEqual(res.status_code, 200)  # Re-renders login page with error
        self.assertContains(res, 'Invalid username or password')

    def test_logout_session(self):
        self.client.login(username='student.test', password='SecurePassword123!')
        res = self.client.get(reverse('accounts:logout'))
        self.assertEqual(res.status_code, 302)
        # Verify user is now anonymous
        dashboard_res = self.client.get(reverse('accounts:student_dashboard'))
        self.assertEqual(dashboard_res.status_code, 302)  # Redirects to login


class ServerSideRBACProtectionTests(TestCase):
    """Verifies that portal dashboards strictly enforce server-side role checks."""

    def setUp(self):
        self.client = Client()
        self.super_admin = User.objects.create_user(
            username='admin.upr',
            password='Password123!',
            role=Role.UNIVERSITY_ADMIN,
            staff_role=StaffRole.CONTROLLER
        )
        self.college_admin = User.objects.create_user(
            username='pvdc.admin',
            password='Password123!',
            role=Role.COLLEGE_ADMIN,
            college_code='PVDC'
        )
        self.teacher = User.objects.create_user(
            username='teacher.ali',
            password='Password123!',
            role=Role.TEACHER,
            college_code='PVDC'
        )
        self.student = User.objects.create_user(
            username='student.usman',
            password='Password123!',
            role=Role.STUDENT,
            registration_number='UPR-2024-BSCS-0002',
            college_code='PVDC'
        )

    def test_unauthenticated_access_redirects(self):
        for route_name in ['super_admin_dashboard', 'college_admin_dashboard', 'teacher_dashboard', 'student_dashboard']:
            res = self.client.get(reverse(f'accounts:{route_name}'))
            self.assertEqual(res.status_code, 302, f"Expected 302 for unauthenticated {route_name}")

    def test_super_admin_portal_access(self):
        # Super Admin accesses Super Admin dashboard -> 200 OK
        self.client.force_login(self.super_admin)
        res = self.client.get(reverse('accounts:super_admin_dashboard'), follow=True)
        self.assertEqual(res.status_code, 200)

        # Student attempts to access Super Admin dashboard -> 403 Forbidden
        self.client.force_login(self.student)
        res = self.client.get(reverse('accounts:super_admin_dashboard'))
        self.assertEqual(res.status_code, 403)

        # College Admin attempts to access Super Admin dashboard -> 403 Forbidden
        self.client.force_login(self.college_admin)
        res = self.client.get(reverse('accounts:super_admin_dashboard'))
        self.assertEqual(res.status_code, 403)

    def test_college_admin_portal_access(self):
        # College Admin accesses College Admin dashboard -> 200 OK
        self.client.force_login(self.college_admin)
        res = self.client.get(reverse('accounts:college_admin_dashboard'), follow=True)
        self.assertEqual(res.status_code, 200)

        # Teacher attempts to access College Admin dashboard -> 403 Forbidden
        self.client.force_login(self.teacher)
        res = self.client.get(reverse('accounts:college_admin_dashboard'))
        self.assertEqual(res.status_code, 403)

    def test_teacher_portal_access(self):
        # Teacher accesses Teacher dashboard -> 200 OK
        self.client.force_login(self.teacher)
        res = self.client.get(reverse('accounts:teacher_dashboard'), follow=True)
        self.assertEqual(res.status_code, 200)

        # Student attempts to access Teacher dashboard -> 403 Forbidden
        self.client.force_login(self.student)
        res = self.client.get(reverse('accounts:teacher_dashboard'))
        self.assertEqual(res.status_code, 403)

    def test_student_portal_access(self):
        # Student accesses Student dashboard -> 200 OK
        self.client.force_login(self.student)
        res = self.client.get(reverse('accounts:student_dashboard'), follow=True)
        self.assertEqual(res.status_code, 200)

        # Teacher attempts to access Student dashboard -> 403 Forbidden
        self.client.force_login(self.teacher)
        res = self.client.get(reverse('accounts:student_dashboard'))
        self.assertEqual(res.status_code, 403)


class CollegeDataIsolationTests(TestCase):
    """Tests the CollegeDataIsolationMixin scoping behavior."""

    class MockRequest:
        def __init__(self, user):
            self.user = user

    class DummyRecord:
        def __init__(self, college_code):
            self.college_code = college_code

    def test_college_isolation_object_permission(self):
        college_admin_pvdc = User.objects.create_user(
            username='admin.pvdc',
            password='Password123!',
            role=Role.COLLEGE_ADMIN,
            college_code='PVDC'
        )
        super_admin = User.objects.create_user(
            username='admin.super',
            password='Password123!',
            role=Role.UNIVERSITY_ADMIN
        )

        pvdc_record = self.DummyRecord('PVDC')
        hmdc_record = self.DummyRecord('HMDC')

        mixin = CollegeDataIsolationMixin()

        # College admin accessing their own college record -> OK
        mixin.request = self.MockRequest(college_admin_pvdc)
        self.assertTrue(mixin.check_college_object_permission(pvdc_record))

        # College admin accessing another college record -> Raises PermissionDenied (403)
        with self.assertRaises(PermissionDenied):
            mixin.check_college_object_permission(hmdc_record)

        # Super admin accessing any college record -> OK
        mixin.request = self.MockRequest(super_admin)
        self.assertTrue(mixin.check_college_object_permission(pvdc_record))
        self.assertTrue(mixin.check_college_object_permission(hmdc_record))
