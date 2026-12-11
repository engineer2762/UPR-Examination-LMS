"""
Custom User Manager for UPR Examination & LMS.
"""

from django.contrib.auth.base_user import BaseUserManager
from django.utils.translation import gettext_lazy as _


class CustomUserManager(BaseUserManager):
    """
    Custom user manager where username is the primary identifier,
    with email normalization and role initialization.
    """

    def create_user(self, username, email=None, password=None, role=None, **extra_fields):
        if not username:
            raise ValueError(_('The Username field must be set.'))

        email = self.normalize_email(email) if email else ''
        extra_fields.setdefault('is_active', True)

        # Default role to STUDENT if not specified
        from apps.accounts.models import Role
        if not role:
            role = Role.STUDENT

        user = self.model(username=username, email=email, role=role, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        from apps.accounts.models import Role, StaffRole

        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', Role.UNIVERSITY_ADMIN)
        extra_fields.setdefault('staff_role', StaffRole.CONTROLLER)

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))

        return self.create_user(username, email, password, **extra_fields)
