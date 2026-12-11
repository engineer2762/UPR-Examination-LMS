"""
Class-Based View (CBV) Mixins for RBAC and College-Level Data Isolation.
"""

from django.contrib.auth.mixins import AccessMixin
from django.core.exceptions import PermissionDenied

from apps.accounts.models import Role, StaffRole


class RoleRequiredMixin(AccessMixin):
    """
    CBV mixin verifying that the current user belongs to one of `allowed_roles`.
    """
    allowed_roles = ()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if self.allowed_roles and request.user.role not in self.allowed_roles:
            raise PermissionDenied(
                f"Access Denied: Your account role ({request.user.get_role_display()}) "
                f"is not authorized for this resource."
            )

        return super().dispatch(request, *args, **kwargs)


class UniversityAdminRequiredMixin(RoleRequiredMixin):
    """
    CBV mixin restricting access to University Admin portal users.
    Optionally enforces specific staff roles.
    """
    allowed_roles = (Role.UNIVERSITY_ADMIN,)
    allowed_staff_roles = ()

    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        if self.allowed_staff_roles:
            allowed = set(self.allowed_staff_roles) | {StaffRole.CONTROLLER}
            if request.user.staff_role not in allowed:
                raise PermissionDenied(
                    f"Access Denied: Requires one of: {', '.join(allowed)}."
                )
        return response


class AssistantControllerRequiredMixin(RoleRequiredMixin):
    """
    CBV mixin restricting access to Assistant Controller (Examinations) portal users.
    """
    allowed_roles = (Role.ASSISTANT_CONTROLLER,)


class CollegeAdminRequiredMixin(RoleRequiredMixin):
    """
    CBV mixin restricting access to College Admin portal users.
    """
    allowed_roles = (Role.COLLEGE_ADMIN,)


class TeacherRequiredMixin(RoleRequiredMixin):
    """
    CBV mixin restricting access to Teacher portal users.
    """
    allowed_roles = (Role.TEACHER,)


class StudentRequiredMixin(RoleRequiredMixin):
    """
    CBV mixin restricting access to Student portal users.
    """
    allowed_roles = (Role.STUDENT,)


class CollegeDataIsolationMixin:
    """
    Mixin that enforces college-level data isolation on QuerySets and object access.
    
    Behavior:
    - University Admin: Can view and manage data across all colleges.
    - College Admin: Automatically filters QuerySet to records matching `request.user.college_code`.
    - If a College Admin attempts to retrieve a record belonging to another college,
      PermissionDenied (403) is raised.
    """
    college_field_name = 'college_code'  # Can be overridden to 'college__code' or custom

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user

        if not user.is_authenticated:
            return qs.none()

        # University Admin and Assistant Controller see all records
        if user.is_university_level:
            return qs

        # College Admin is strictly isolated to their own college_code
        if user.is_college_admin:
            if not user.college_code:
                # If no college is assigned, return empty queryset for safety
                return qs.none()
            filter_kwargs = {self.college_field_name: user.college_code}
            return qs.filter(**filter_kwargs)

        return qs

    def check_college_object_permission(self, obj):
        """
        Validates that a single object belongs to the user's assigned college.
        """
        user = self.request.user
        if user.is_university_level:
            return True

        if user.is_college_admin:
            obj_college = getattr(obj, self.college_field_name, None)
            if not obj_college and hasattr(obj, 'college'):
                obj_college = getattr(obj.college, 'code', None) or getattr(obj.college, 'college_code', None)

            if obj_college != user.college_code:
                raise PermissionDenied(
                    "Security Violation: You do not have permission to access data belonging to another college."
                )

        return True
