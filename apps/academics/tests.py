"""
Automated unit tests for Academic Structure models, relationships, and constraints.
"""

from datetime import date
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from apps.accounts.models import Role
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


class AcademicStructureModelTests(TestCase):
    """Test suite covering academic models, constraints, and relationships."""

    def setUp(self):
        # 1. Colleges
        self.college_pvdc = College.objects.create(
            code='PVDC',
            name='Poonch Valley Degree College',
            location='Rawalakot',
            contact_number='05824-000101',
            email='pvdc@example.edu.pk',
            address='Main Road, Rawalakot, Azad Kashmir'
        )
        self.college_hmdc = College.objects.create(
            code='HMDC',
            name='Hajira Model Degree College',
            location='Hajira',
            contact_number='05824-000102',
            email='hmdc@example.edu.pk'
        )

        # 2. Academic Session
        self.session_fall26 = AcademicSession.objects.create(
            name='Fall 2026',
            academic_year='2026-2027',
            start_date=date(2026, 9, 1),
            end_date=date(2027, 1, 31),
            status=AcademicSession.Status.ACTIVE,
            is_current=True
        )

        # 3. Programs
        self.program_bscs = Program.objects.create(
            code='BSCS',
            name='BS Computer Science',
            degree_type=Program.DegreeType.BS,
            duration_years=4,
            total_semesters=8,
            discipline='Computer Science'
        )
        self.program_bsen = Program.objects.create(
            code='BSEN',
            name='BS English',
            degree_type=Program.DegreeType.BS,
            duration_years=4,
            total_semesters=8,
            discipline='English'
        )

        # Affiliate PVDC with BSCS, and HMDC with BSEN
        CollegeProgram.objects.create(college=self.college_pvdc, program=self.program_bscs)
        CollegeProgram.objects.create(college=self.college_hmdc, program=self.program_bsen)

        # 4. Semesters for BSCS
        self.sem1_bscs = Semester.objects.create(program=self.program_bscs, number=1, title='First Semester')
        self.sem2_bscs = Semester.objects.create(program=self.program_bscs, number=2, title='Second Semester')
        self.sem3_bscs = Semester.objects.create(program=self.program_bscs, number=3, title='Third Semester')

        # 5. Courses
        self.course_cs101 = Course.objects.create(
            code='CS-101',
            title='Programming Fundamentals',
            program=self.program_bscs,
            semester=self.sem1_bscs,
            credit_hours=3,
            course_type=Course.CourseType.THEORY
        )
        self.course_cs301 = Course.objects.create(
            code='CS-301',
            title='Data Structures',
            program=self.program_bscs,
            semester=self.sem3_bscs,
            credit_hours=3,
            course_type=Course.CourseType.THEORY
        )

        # Teachers
        self.teacher_pvdc = User.objects.create_user(
            username='teacher.ayesha',
            email='ayesha@example.edu.pk',
            password='TeacherPass123!',
            role=Role.TEACHER,
            college_code='PVDC'
        )
        self.teacher_hmdc = User.objects.create_user(
            username='teacher.hamid',
            email='hamid@example.edu.pk',
            password='TeacherPass123!',
            role=Role.TEACHER,
            college_code='HMDC'
        )

        # Students
        self.student_user = User.objects.create_user(
            username='student.ali',
            email='ali@example.edu.pk',
            password='StudentPass123!',
            role=Role.STUDENT,
            college_code='PVDC',
            registration_number='UPR-2024-BSCS-0101'
        )

    # --------------------------------------------------------------------------
    # 1. College Tests
    # --------------------------------------------------------------------------
    def test_college_unique_code_constraint(self):
        """Verifies duplicate college code raises IntegrityError."""
        with self.assertRaises(IntegrityError):
            College.objects.create(code='PVDC', name='Duplicate College')

    def test_college_string_representation(self):
        self.assertEqual(str(self.college_pvdc), 'Poonch Valley Degree College (PVDC)')

    # --------------------------------------------------------------------------
    # 2. Academic Session Tests
    # --------------------------------------------------------------------------
    def test_academic_session_date_validation(self):
        """clean() should raise ValidationError if start_date > end_date."""
        invalid_session = AcademicSession(
            name='Invalid Session',
            start_date=date(2027, 2, 1),
            end_date=date(2026, 1, 1)
        )
        with self.assertRaises(ValidationError):
            invalid_session.full_clean()

    def test_academic_session_uniqueness(self):
        with self.assertRaises(IntegrityError):
            AcademicSession.objects.create(name='Fall 2026')

    # --------------------------------------------------------------------------
    # 3. Academic Programs & Affiliations Tests
    # --------------------------------------------------------------------------
    def test_college_program_affiliation(self):
        """Verifies program is linked to college through CollegeProgram."""
        self.assertTrue(self.college_pvdc.programs.filter(code='BSCS').exists())
        self.assertFalse(self.college_pvdc.programs.filter(code='BSEN').exists())

    def test_college_program_unique_together(self):
        """Duplicate college-program affiliation raises IntegrityError."""
        with self.assertRaises(IntegrityError):
            CollegeProgram.objects.create(college=self.college_pvdc, program=self.program_bscs)

    # --------------------------------------------------------------------------
    # 4. Semester Tests
    # --------------------------------------------------------------------------
    def test_semester_number_validation(self):
        """Semester number cannot exceed program total semesters."""
        invalid_sem = Semester(program=self.program_bscs, number=9)
        with self.assertRaises(ValidationError):
            invalid_sem.full_clean()

    def test_semester_unique_together(self):
        """A program cannot have duplicate semester numbers."""
        with self.assertRaises(IntegrityError):
            Semester.objects.create(program=self.program_bscs, number=1)

    # --------------------------------------------------------------------------
    # 5. Course Tests
    # --------------------------------------------------------------------------
    def test_course_semester_program_consistency(self):
        """clean() verifies course semester belongs to the same program."""
        sem_bsen = Semester.objects.create(program=self.program_bsen, number=1)
        inconsistent_course = Course(
            code='CS-ERR',
            title='Inconsistent Course',
            program=self.program_bscs,
            semester=sem_bsen,
            credit_hours=3
        )
        with self.assertRaises(ValidationError):
            inconsistent_course.full_clean()

    def test_course_code_uniqueness(self):
        with self.assertRaises(IntegrityError):
            Course.objects.create(
                code='CS-101',
                title='Duplicate Course',
                program=self.program_bscs,
                semester=self.sem1_bscs
            )

    # --------------------------------------------------------------------------
    # 6. Course Offering & Teacher Assignment Tests
    # --------------------------------------------------------------------------
    def test_valid_course_offering_and_teacher_assignment(self):
        """Creates valid course offering with assigned teacher."""
        offering = CourseOffering(
            college=self.college_pvdc,
            course=self.course_cs301,
            session=self.session_fall26,
            semester=self.sem3_bscs,
            teacher=self.teacher_pvdc,
            section='A'
        )
        offering.full_clean()
        offering.save()
        self.assertEqual(offering.teacher.username, 'teacher.ayesha')
        self.assertIn('PVDC', str(offering))

    def test_offering_rejected_if_college_not_affiliated_for_program(self):
        """Cannot schedule a course offering if college lacks affiliation for that program."""
        # PVDC does not offer BSEN
        course_en = Course.objects.create(
            code='EN-101',
            title='English Literature',
            program=self.program_bsen,
            semester=Semester.objects.create(program=self.program_bsen, number=1),
            credit_hours=3
        )
        unaffiliated_offering = CourseOffering(
            college=self.college_pvdc,
            course=course_en,
            session=self.session_fall26,
            semester=course_en.semester,
            teacher=self.teacher_pvdc,
            section='A'
        )
        with self.assertRaises(ValidationError):
            unaffiliated_offering.full_clean()

    def test_cross_college_teacher_assignment_rejected(self):
        """Teacher from HMDC cannot be assigned to an offering in PVDC."""
        cross_college_offering = CourseOffering(
            college=self.college_pvdc,
            course=self.course_cs301,
            session=self.session_fall26,
            semester=self.sem3_bscs,
            teacher=self.teacher_hmdc,  # Belonging to HMDC
            section='A'
        )
        with self.assertRaises(ValidationError):
            cross_college_offering.full_clean()

    def test_offering_unique_together_constraint(self):
        """Duplicate section for same college, course, and session is rejected."""
        CourseOffering.objects.create(
            college=self.college_pvdc,
            course=self.course_cs301,
            session=self.session_fall26,
            semester=self.sem3_bscs,
            teacher=self.teacher_pvdc,
            section='A'
        )
        with self.assertRaises(IntegrityError):
            CourseOffering.objects.create(
                college=self.college_pvdc,
                course=self.course_cs301,
                session=self.session_fall26,
                semester=self.sem3_bscs,
                teacher=self.teacher_pvdc,
                section='A'
            )

    # --------------------------------------------------------------------------
    # 7. Student Academic Record Groundwork Tests
    # --------------------------------------------------------------------------
    def test_student_profile_creation(self):
        profile = StudentProfile(
            user=self.student_user,
            college=self.college_pvdc,
            program=self.program_bscs,
            admission_session=self.session_fall26,
            current_semester=self.sem1_bscs,
            roll_number='PVDC-BSCS-24-001',
            registration_number='UPR-2024-BSCS-0101',
            father_name='Muhammad Bashir'
        )
        profile.full_clean()
        profile.save()
        self.assertEqual(profile.user.student_profile, profile)
        self.assertEqual(str(profile), 'PVDC-BSCS-24-001 — student.ali (BSCS)')

    def test_student_profile_requires_student_role(self):
        """Attempting to attach a Teacher account to StudentProfile raises ValidationError."""
        invalid_profile = StudentProfile(
            user=self.teacher_pvdc,
            college=self.college_pvdc,
            program=self.program_bscs,
            admission_session=self.session_fall26,
            roll_number='ERR-001'
        )
        with self.assertRaises(ValidationError):
            invalid_profile.full_clean()

    def test_student_course_enrollment(self):
        profile = StudentProfile.objects.create(
            user=self.student_user,
            college=self.college_pvdc,
            program=self.program_bscs,
            admission_session=self.session_fall26,
            current_semester=self.sem1_bscs,
            roll_number='PVDC-BSCS-24-001'
        )
        offering = CourseOffering.objects.create(
            college=self.college_pvdc,
            course=self.course_cs101,
            session=self.session_fall26,
            semester=self.sem1_bscs,
            teacher=self.teacher_pvdc,
            section='A'
        )
        enrollment = StudentEnrollment.objects.create(
            student=profile,
            course_offering=offering
        )
        self.assertEqual(enrollment.student, profile)
        self.assertEqual(enrollment.course_offering, offering)

        # Duplicate enrollment should be rejected
        with self.assertRaises(IntegrityError):
            StudentEnrollment.objects.create(
                student=profile,
                course_offering=offering
            )
