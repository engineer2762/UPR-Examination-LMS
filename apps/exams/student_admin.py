"""Shared student-creation logic (admission 'Admit' and bulk Excel import)."""
import secrets
from datetime import date

from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction

from apps.academics.models import Semester, StudentProfile

User = get_user_model()


DEFAULT_PASSWORD = 'upr@12345'


class StudentCreateError(ValueError):
    pass


def registration_taken(reg, exclude_profile=None):
    """True if another student already uses this registration number (or owns it as a roll number / login)."""
    reg = (reg or '').strip()
    if not reg:
        return False
    profiles = StudentProfile.objects.all()
    users = User.objects.all()
    if exclude_profile is not None and exclude_profile.pk:
        profiles = profiles.exclude(pk=exclude_profile.pk)
        users = users.exclude(pk=exclude_profile.user_id)
    return (profiles.filter(registration_number__iexact=reg).exists()
            or profiles.filter(roll_number__iexact=reg).exists()
            or users.filter(registration_number__iexact=reg).exists()
            or users.filter(username__iexact=reg).exists())


def next_registration(college, program, session):
    """Next free registration number in the same format as roll numbers, e.g. 121-CS_1-26-003."""
    yy = str((session.start_date or date.today()).year)[-2:]
    n = StudentProfile.objects.filter(college=college, program=program, admission_session=session).count() + 1
    while True:
        reg = f'{college.code}-{program.code}-{yy}-{n:03d}'
        if not registration_taken(reg):
            return reg
        n += 1


def next_roll(college=None, program=None, session=None):
    """Next roll number: a plain whole number (1, 2, 3 ...). First admitted gets the lowest number; always unique."""
    used = [int(r) for r in StudentProfile.objects.values_list('roll_number', flat=True) if str(r).isdigit()]
    n = max(used, default=0) + 1
    while True:
        roll = str(n)
        if not StudentProfile.objects.filter(roll_number__iexact=roll).exists() and \
                not User.objects.filter(username__iexact=roll).exists():
            return roll
        n += 1


def create_student(college, program, session, name, father='', email='', roll='', semester_no=1, registration=''):
    """Create the login + student profile. Returns (profile, plain_password). Raises StudentCreateError."""
    name = (name or '').strip()
    if not name:
        raise StudentCreateError('Student name is required.')
    email = (email or '').strip()
    if not email:
        raise StudentCreateError('An email address is required: the student signs in to the Student Portal with it.')
    if User.objects.filter(role='STUDENT', email__iexact=email).exists():
        raise StudentCreateError(f'A student with the email {email} already exists. Each student needs a unique email.')
    roll = (roll or '').strip().upper() or next_roll(college, program, session)
    if StudentProfile.objects.filter(roll_number__iexact=roll).exists() or User.objects.filter(username__iexact=roll).exists():
        raise StudentCreateError(f'Roll number {roll} is already in use.')
    reg = (registration or '').strip()
    if reg:
        if registration_taken(reg):
            raise StudentCreateError(f'Registration number {reg} is already assigned to another student.')
    else:
        reg = next_registration(college, program, session)
    sem = Semester.objects.filter(program=program, number=semester_no).first()
    if sem is None:
        raise StudentCreateError(f'{program.name} has no Semester {semester_no}.')
    first, _, last = name.partition(' ')
    password = DEFAULT_PASSWORD
    with transaction.atomic():
        u = User.objects.create_user(username=roll, email=(email or '').strip(), password=password,
                                     first_name=first, last_name=last, role='STUDENT', college_code=college.code,
                                     registration_number=reg)
        prof = StudentProfile.objects.create(user=u, college=college, program=program, admission_session=session,
                                             current_semester=sem, roll_number=roll, registration_number=reg, father_name=(father or '').strip(),
                                             status=StudentProfile.Status.ACTIVE)
    return prof, password


def attach_application_photo(prof, application):
    """Copy the photograph uploaded with the application to the student's profile photo.
    Every screen (dashboards, student list, ID card, slips) reads that one field. Returns True if copied."""
    from django.core.files.base import ContentFile
    from apps.accounts.photos import PhotoError, process_profile_photo
    d = application.documents.filter(kind='PHOTO').order_by('-uploaded_at').first()
    if d is None:
        return False
    try:
        with d.file.open('rb') as fh:
            data = fh.read()
        processed = process_profile_photo(ContentFile(data), prof.user.username)
    except (PhotoError, OSError, ValueError):
        return False
    u = prof.user
    u.profile_photo.save(processed.name, processed, save=False)
    u.save(update_fields=['profile_photo'])
    return True


def email_credentials(prof, password):
    """Email the login details when the student has an address. Returns True if the mail backend accepted it."""
    if not prof.user.email:
        return False
    try:
        send_mail(
            'Your UPR affiliated-college portal account',
            f'Dear {prof.user.get_full_name() or prof.roll_number},\n\n'
            f'Your student account at {prof.college.name} has been created.\n'
            f'Sign in at the Student Portal with:\nEmail: {prof.user.email}\nTemporary password: {password}\n'
            f'(Your roll number {prof.roll_number} also works as a login.)\n\n'
            'Please sign in and change your password immediately.\n',
            None, [prof.user.email], fail_silently=False)
        return True
    except Exception:  # SMTP down / not configured: the admin still sees the password on screen
        return False
