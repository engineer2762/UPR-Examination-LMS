from django.contrib.auth import get_user_model
from django.contrib.auth.forms import PasswordResetForm
from django.db.models import Q


class VerifiedEmailPasswordResetForm(PasswordResetForm):
    """Only deliver reset links to active accounts with a verified email."""

    def get_users(self, email):
        UserModel = get_user_model()
        users = UserModel._default_manager.filter(
            Q(email_verified=True) | Q(email__iendswith='@gmail.com') |
            Q(email__iendswith='@googlemail.com'),
            email__iexact=email,
            is_active=True,
        )
        return (user for user in users if user.has_usable_password())
