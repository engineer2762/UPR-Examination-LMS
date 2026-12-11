"""
Server-side access control decorators for the four UPR portals and internal staff roles.
"""

from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.contrib.auth.views import redirect_to_login

from apps.accounts.models import Role, StaffRole


def role_required(*allowed_roles):
    """
    Decorator for views that checks whether the logged-in user belongs to one of the allowed roles.
    Redirects unauthenticated users to login, and raises PermissionDenied (403) for unauthorized users.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path(), login_url='accounts:login')

            if request.user.role not in allowed_roles:
                raise PermissionDenied(
                    f"Access Denied: Your account role ({request.user.get_role_display()}) "
                    f"is not authorized to access this portal."
                )

            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def university_admin_required(staff_roles=None):
    """
    Restricts access strictly to University Admin portal users.
    Optionally enforces specific internal staff roles (e.g. CONTROLLER, FEE_STAFF).
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path(), login_url='accounts:login')

            if not request.user.is_university_admin:
                raise PermissionDenied(
                    "Access Denied: University Admin credentials required."
                )

            # If specific staff roles are specified, controller always has super access
            if staff_roles:
                allowed = set(staff_roles) | {StaffRole.CONTROLLER}
                if request.user.staff_role not in allowed:
                    raise PermissionDenied(
                        f"Access Denied: Requires one of the following staff roles: "
                        f"{', '.join(allowed)}."
                    )

            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def college_admin_required(view_func):
    """
    Restricts access strictly to College Admin portal users.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), login_url='accounts:login')

        if not request.user.is_college_admin:
            raise PermissionDenied(
                "Access Denied: College Admin credentials required."
            )

        return view_func(request, *args, **kwargs)
    return _wrapped_view


def teacher_required(view_func):
    """
    Restricts access strictly to Teacher portal users.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), login_url='accounts:login')

        if not request.user.is_teacher:
            raise PermissionDenied(
                "Access Denied: Faculty / Teacher credentials required."
            )

        return view_func(request, *args, **kwargs)
    return _wrapped_view


def student_required(view_func):
    """
    Restricts access strictly to Student portal users.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), login_url='accounts:login')

        if not request.user.is_student:
            raise PermissionDenied(
                "Access Denied: Student credentials required."
            )

        return view_func(request, *args, **kwargs)
    return _wrapped_view


def assistant_controller_required(view_func):
    """
    Restricts access strictly to Assistant Controller (Examinations) portal users.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), login_url='accounts:login')

        if not request.user.is_assistant_controller:
            raise PermissionDenied(
                "Access Denied: Assistant Controller credentials required."
            )

        return view_func(request, *args, **kwargs)
    return _wrapped_view
