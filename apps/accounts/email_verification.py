"""Syntax and Google-hosted domain checks for account email addresses."""
from django.core.exceptions import ValidationError
from django.core.validators import validate_email


class EmailAddressError(ValueError):
    pass


def validate_google_email(email):
    email = (email or '').strip()
    if not email:
        raise EmailAddressError('An email address is required.')
    try:
        validate_email(email)
    except ValidationError as exc:
        raise EmailAddressError('Enter a valid email address.') from exc
    domain = email.rsplit('@', 1)[-1].casefold()
    if domain not in {'gmail.com', 'googlemail.com'}:
        raise EmailAddressError('Use a Google Gmail address ending in @gmail.com or @googlemail.com.')
    return email
