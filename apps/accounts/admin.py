"""
Django Admin integration for CustomUser model.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """
    Admin configuration for CustomUser with UPR LMS role fields.
    """
    list_display = (
        'username',
        'email',
        'email_verified',
        'get_full_name',
        'role',
        'staff_role',
        'college_code',
        'registration_number',
        'is_active',
    )
    list_filter = ('role', 'staff_role', 'college_code', 'is_active', 'is_staff')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'registration_number', 'college_code')
    ordering = ('username',)
    readonly_fields = ('email', 'email_verified')

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Personal info'), {'fields': ('first_name', 'last_name', 'email', 'email_verified', 'phone_number', 'profile_photo')}),
        (
            _('Portal & Role Access'),
            {
                'fields': ('role', 'staff_role', 'college_code', 'registration_number'),
                'description': _(
                    'Role defines portal access. Staff role applies only to University Admin portal. '
                    'College code is used for college-level data scoping.'
                ),
            },
        ),
        (_('Permissions'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': (
                    'username',
                    'email',
                    'role',
                    'staff_role',
                    'college_code',
                    'registration_number',
                    'password',
                ),
            },
        ),
    )
