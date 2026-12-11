"""
Custom User Model and Role Definitions for UPR Examination & LMS.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.accounts.managers import CustomUserManager


class Role(models.TextChoices):
    """
    The five portal access roles across the UPR LMS, highest authority first:
    University Admin (Controller) > Assistant Controller (Examinations) >
    College Admin > Teacher > Student.
    """
    UNIVERSITY_ADMIN = 'UNIVERSITY_ADMIN', _('University Admin')
    ASSISTANT_CONTROLLER = 'ASSISTANT_CONTROLLER', _('Assistant Controller (Examinations)')
    COLLEGE_ADMIN = 'COLLEGE_ADMIN', _('College Admin')
    TEACHER = 'TEACHER', _('Teacher')
    STUDENT = 'STUDENT', _('Student')


class StaffRole(models.TextChoices):
    """
    Internal staff roles within the University Admin portal.
    These are responsibilities/sub-roles within the University Admin, NOT separate portals.
    """
    CONTROLLER = 'CONTROLLER', _('Controller of Examinations')
    EXAM_STAFF = 'EXAM_STAFF', _('Examination Staff')
    FEE_STAFF = 'FEE_STAFF', _('Fee Staff')
    DEGREE_STAFF = 'DEGREE_STAFF', _('Degree Section Staff')
    GENERAL_STAFF = 'GENERAL_STAFF', _('General Administrative Staff')
    NONE = 'NONE', _('Not Applicable')


class CustomUser(AbstractUser):
    """
    Custom user model for UPR Examination & LMS supporting role-based access
    and affiliated college data isolation.
    """

    email = models.EmailField(_('email address'), blank=True)
    email_verified = models.BooleanField(
        default=False,
        help_text=_('Whether the user has confirmed control of this email address.')
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        db_index=True,
        help_text=_('Portal access role determining dashboard and module authorization.')
    )

    staff_role = models.CharField(
        max_length=20,
        choices=StaffRole.choices,
        default=StaffRole.NONE,
        help_text=_(
            'Internal staff responsibility for University Admin portal users '
            '(Controller, Examination, Fee, Degree Section).'
        )
    )

    college_code = models.CharField(
        max_length=50,
        blank=True,
        db_index=True,
        help_text=_(
            'Affiliated college code (e.g. PVDC, HMDC, AGDC) used for '
            'college-level data isolation.'
        )
    )

    registration_number = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        db_index=True,
        help_text=_('University registration / roll number (primarily for students).')
    )

    phone_number = models.CharField(
        max_length=25,
        blank=True,
        help_text=_('Contact telephone / mobile number.')
    )

    department = models.CharField(
        max_length=100,
        blank=True,
        help_text=_('Department / discipline (primarily for teachers).')
    )

    designation = models.CharField(max_length=100, blank=True, help_text=_('Job title, e.g. Lecturer, Assistant Professor.'))
    joining_date = models.DateField(null=True, blank=True)
    custom_data = models.JSONField(default=dict, blank=True)

    profile_photo = models.FileField(
        upload_to='profile_photos/%Y/%m/',
        blank=True,
        help_text=_('Optional profile photo (JPEG, PNG or WebP).')
    )

    objects = CustomUserManager()

    class Meta:
        verbose_name = _('User')
        verbose_name_plural = _('Users')
        ordering = ['username']

    def __str__(self):
        full_name = self.get_full_name().strip()
        display = full_name if full_name else self.username
        return f"{display} ({self.get_role_display()})"

    def clean(self):
        super().clean()
        # If user is not University Admin, reset staff_role to NONE
        if self.role != Role.UNIVERSITY_ADMIN:
            self.staff_role = StaffRole.NONE

    # Role check properties
    @property
    def is_university_admin(self):
        return self.role == Role.UNIVERSITY_ADMIN

    @property
    def is_assistant_controller(self):
        return self.role == Role.ASSISTANT_CONTROLLER

    @property
    def is_university_level(self):
        """True for the two university-wide roles (Controller and Assistant Controller)."""
        return self.role in (Role.UNIVERSITY_ADMIN, Role.ASSISTANT_CONTROLLER)

    @property
    def is_college_admin(self):
        return self.role == Role.COLLEGE_ADMIN

    @property
    def is_teacher(self):
        return self.role == Role.TEACHER

    @property
    def is_student(self):
        return self.role == Role.STUDENT

    # Staff role check properties (within University Admin)
    @property
    def is_controller(self):
        return self.is_university_admin and self.staff_role == StaffRole.CONTROLLER

    @property
    def is_exam_staff(self):
        return self.is_university_admin and (
            self.staff_role in (StaffRole.CONTROLLER, StaffRole.EXAM_STAFF)
        )

    @property
    def is_fee_staff(self):
        return self.is_university_admin and (
            self.staff_role in (StaffRole.CONTROLLER, StaffRole.FEE_STAFF)
        )

    @property
    def is_degree_staff(self):
        return self.is_university_admin and (
            self.staff_role in (StaffRole.CONTROLLER, StaffRole.DEGREE_STAFF)
        )

    def get_portal_dashboard_url(self):
        """
        Returns the appropriate portal dashboard URL for the authenticated user.
        """
        if self.is_university_admin:
            return '/portal/super-admin/dashboard/'
        elif self.is_assistant_controller:
            return '/portal/assistant-controller/dashboard/'
        elif self.is_college_admin:
            return '/portal/college-admin/dashboard/'
        elif self.is_teacher:
            return '/portal/teacher/dashboard/'
        elif self.is_student:
            return '/portal/student/dashboard/'
        return '/login/'
