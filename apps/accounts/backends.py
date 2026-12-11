"""
Authentication backend allowing login via username, email, or registration number.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailOrUsernameModelBackend(ModelBackend):
    """
    Authenticates against CustomUser using username, email, or registration_number.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)

        if not username or not password:
            return None

        # Email is not unique in this project, so check every matching account.
        # When the login form specifies a portal, prefer a matching account role.
        try:
            users = list(UserModel.objects.filter(
                Q(username__iexact=username) |
                Q(email__iexact=username) |
                Q(registration_number__iexact=username)
            ))
        except Exception:
            return None

        requested_portal = ''
        portal_roles = {
            'super_admin': 'UNIVERSITY_ADMIN',
            'assistant_controller': 'ASSISTANT_CONTROLLER',
            'college_admin': 'COLLEGE_ADMIN',
            'teacher': 'TEACHER',
            'student': 'STUDENT',
        }
        if request is not None:
            requested_portal = request.POST.get('portal_role', '')
            if not requested_portal and request.content_type == 'application/json':
                try:
                    import json
                    requested_portal = json.loads(request.body.decode('utf-8')).get('portal_role', '')
                except (ValueError, TypeError, AttributeError):
                    requested_portal = ''
        expected_role = portal_roles.get(requested_portal)
        users.sort(key=lambda user: user.role != expected_role if expected_role else False)
        for user in users:
            if user.check_password(password) and self.user_can_authenticate(user):
                return user
        return None
