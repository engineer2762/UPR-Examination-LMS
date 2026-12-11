"""
Forms for Student Management and Course Registration.
"""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Role
from apps.academics.models import (
    College,
    Program,
    CollegeProgram,
    AcademicSession,
    Semester,
    CourseOffering,
    StudentProfile,
    StudentEnrollment,
)

User = get_user_model()

MAX_PHOTO_BYTES = 5 * 1024 * 1024


def validate_profile_photo(photo):
    """Accept only real JPEG / PNG / WebP images up to 5 MB; store them as a square JPEG."""
    from apps.accounts.photos import PhotoError, process_profile_photo
    try:
        return process_profile_photo(photo)
    except PhotoError as exc:
        raise ValidationError(str(exc))


def _photo_field():
    return forms.FileField(
        required=False,
        label=_('Profile Picture (Avatar)'),
        widget=forms.FileInput(attrs={'accept': 'image/jpeg,image/png,image/webp', 'class': 'form-control'}),
        help_text=_('Optional. JPEG, PNG or WebP, up to 5 MB.'),
    )


class StudentCreateForm(forms.Form):
    """
    Form used by University Admin and College Admin to register new students.
    Atomically provisions both CustomUser and StudentProfile records.
    """
    username = forms.CharField(max_length=150, required=True, label=_('Username'))
    email = forms.EmailField(required=False, label=_('Email'))
    first_name = forms.CharField(max_length=150, required=True, label=_('First Name'))
    last_name = forms.CharField(max_length=150, required=False, label=_('Last Name'))
    father_name = forms.CharField(max_length=150, required=True, label=_('Father Name'))
    roll_number = forms.CharField(max_length=60, required=False, label=_('Roll Number'),
                                  help_text=_('Leave blank to assign the next roll number automatically (1, 2, 3 ...).'))
    registration_number = forms.CharField(max_length=60, required=False, label=_('Registration Number'))
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=True,
        label=_('Initial Password'),
        help_text=_('Set a unique initial password for this student.')
    )

    college = forms.ModelChoiceField(
        queryset=College.objects.filter(is_active=True),
        required=False,
        label=_('College')
    )
    program = forms.ModelChoiceField(
        queryset=Program.objects.filter(is_active=True),
        required=True,
        label=_('Program')
    )
    admission_session = forms.ModelChoiceField(
        queryset=AcademicSession.objects.all(),
        required=True,
        label=_('Admission Session')
    )
    current_semester = forms.ModelChoiceField(
        queryset=Semester.objects.all(),
        required=False,
        label=_('Current Semester')
    )

    profile_photo = _photo_field()

    def clean_profile_photo(self):
        photo = self.cleaned_data.get('profile_photo')
        return validate_profile_photo(photo) if photo else None

    def __init__(self, *args, requesting_user=None, **kwargs):
        # For College Admins, normalize the submitted college BEFORE field validation.
        # This prevents a forged college ID from failing ModelChoiceField validation;
        # the server always substitutes the admin's own college.
        admin_college = None
        if requesting_user and requesting_user.is_college_admin:
            admin_college = College.objects.filter(
                code=requesting_user.college_code,
                is_active=True
            ).first()

            if admin_college:
                if args and args[0] is not None:
                    bound_data = args[0].copy()
                    bound_data['college'] = str(admin_college.pk)
                    args = (bound_data, *args[1:])
                elif kwargs.get('data') is not None:
                    bound_data = kwargs['data'].copy()
                    bound_data['college'] = str(admin_college.pk)
                    kwargs['data'] = bound_data

        super().__init__(*args, **kwargs)
        self.requesting_user = requesting_user
        self.admin_college = admin_college

        # College-level restriction for College Admin
        if admin_college:
            self.fields['college'].queryset = College.objects.filter(
                pk=admin_college.pk,
                is_active=True
            )
            self.fields['college'].initial = admin_college
            self.fields['college'].widget = forms.HiddenInput()

            # Restrict programs to those approved for this college
            self.fields['program'].queryset = Program.objects.filter(
                program_college_affiliations__college=admin_college,
                program_college_affiliations__is_active=True,
                is_active=True
            ).distinct()

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError(_('A user with this username already exists.'))
        return username

    def clean_roll_number(self):
        roll_number = self.cleaned_data['roll_number'].strip()
        if not roll_number:
            return roll_number
        if StudentProfile.objects.filter(roll_number__iexact=roll_number).exists():
            raise ValidationError(_('A student with this roll number already exists.'))
        return roll_number

    def clean_registration_number(self):
        from apps.exams import student_admin as SAD
        reg = (self.cleaned_data.get('registration_number') or '').strip()
        if reg and SAD.registration_taken(reg):
            raise ValidationError(_('This registration number is already assigned to another student.'))
        return reg

    def clean_password(self):
        password = self.cleaned_data['password']
        validate_password(password)
        return password

    def clean(self):
        cleaned_data = super().clean()
        college = cleaned_data.get('college')
        program = cleaned_data.get('program')
        current_semester = cleaned_data.get('current_semester')

        # If College Admin, force their own college regardless of submitted POST data
        if self.requesting_user and self.requesting_user.is_college_admin:
            if not self.admin_college:
                raise ValidationError(_('Your college admin account is not mapped to an active college.'))
            college = self.admin_college
            cleaned_data['college'] = college

        if not college:
            raise ValidationError({'college': _('College must be selected.')})

        # Validate that the college is approved to offer this program
        if college and program:
            if not CollegeProgram.objects.filter(college=college, program=program, is_active=True).exists():
                raise ValidationError({
                    'program': _(f"{college.name} is not affiliated to offer {program.name}.")
                })

        # Validate semester belongs to the program
        if current_semester and program:
            if current_semester.program_id != program.id:
                raise ValidationError({
                    'current_semester': _('Selected semester does not belong to the selected program.')
                })

        return cleaned_data

    @transaction.atomic
    def save(self):
        data = self.cleaned_data
        college = data['college']
        program = data['program']
        admission_session = data['admission_session']
        current_semester = data.get('current_semester')
        raw_password = data['password']

        from apps.exams import student_admin as SAD
        data['roll_number'] = (data.get('roll_number') or '').strip() or SAD.next_roll(college, program, admission_session)
        reg = (data.get('registration_number') or '').strip()
        if not reg:
            reg = SAD.next_registration(college, program, admission_session)
        data['registration_number'] = reg

        # Create CustomUser
        user = User.objects.create_user(
            username=data['username'],
            email=data.get('email', ''),
            password=raw_password,
            first_name=data['first_name'],
            last_name=data.get('last_name', ''),
            role=Role.STUDENT,
            college_code=college.code,
            registration_number=data.get('registration_number', '')
        )

        # Create StudentProfile
        profile = StudentProfile.objects.create(
            user=user,
            college=college,
            program=program,
            admission_session=admission_session,
            current_semester=current_semester,
            roll_number=data['roll_number'],
            registration_number=data.get('registration_number', ''),
            father_name=data['father_name'],
            status=StudentProfile.Status.ACTIVE
        )

        photo = data.get('profile_photo')
        if photo:
            user.profile_photo = photo
            user.save(update_fields=['profile_photo'])

        return profile


class StudentUpdateForm(forms.ModelForm):
    """
    Form for updating existing student details.
    Restricts college modification to preserve institutional scoping.
    """
    first_name = forms.CharField(max_length=150, required=True, label=_('First Name'))
    last_name = forms.CharField(max_length=150, required=False, label=_('Last Name'))
    email = forms.EmailField(required=False, label=_('Email'))
    profile_photo = _photo_field()
    remove_photo = forms.BooleanField(required=False, label=_('Remove current photo'))

    def clean_profile_photo(self):
        photo = self.cleaned_data.get('profile_photo')
        return validate_profile_photo(photo) if photo else None

    class Meta:
        model = StudentProfile
        fields = [
            'father_name',
            'roll_number',
            'registration_number',
            'current_semester',
            'status',
        ]

    def __init__(self, *args, requesting_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.requesting_user = requesting_user
        if self.instance and self.instance.user:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
            self.fields['email'].initial = self.instance.user.email

        # Scope current_semester choices to the student's program
        if self.instance and self.instance.program:
            self.fields['current_semester'].queryset = Semester.objects.filter(
                program=self.instance.program
            )

    def clean(self):
        cleaned_data = super().clean()
        current_semester = cleaned_data.get('current_semester')
        if current_semester and self.instance.program_id != current_semester.program_id:
            raise ValidationError({'current_semester': _('Semester must belong to the student program.')})
        return cleaned_data

    def clean_registration_number(self):
        from apps.exams import student_admin as SAD
        reg = (self.cleaned_data.get('registration_number') or '').strip()
        if reg and SAD.registration_taken(reg, exclude_profile=self.instance):
            raise ValidationError(_('This registration number is already assigned to another student.'))
        return reg or None

    @transaction.atomic
    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        user.registration_number = profile.registration_number
        update_fields = ['first_name', 'last_name', 'email', 'registration_number']
        old_name = user.profile_photo.name if user.profile_photo else ''
        new_photo = self.cleaned_data.get('profile_photo')
        photo_changed = False
        if new_photo:
            user.profile_photo = new_photo
            update_fields.append('profile_photo')
            photo_changed = True
        elif self.cleaned_data.get('remove_photo') and old_name:
            user.profile_photo = ''
            update_fields.append('profile_photo')
            photo_changed = True
        user.save(update_fields=update_fields)
        if photo_changed and old_name:
            user.profile_photo.storage.delete(old_name)

        if commit:
            profile.save()
        return profile


class CourseRegistrationForm(forms.Form):
    """
    Validates course offering selections submitted by a student.
    """
    course_offerings = forms.ModelMultipleChoiceField(
        queryset=CourseOffering.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=True,
        error_messages={'required': _('Please select at least one course to register.')}
    )
    confirm_details = forms.BooleanField(
        required=True,
        error_messages={'required': _('You must confirm that your academic details are reviewed.')}
    )

    def __init__(self, *args, student_profile=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.student_profile = student_profile

        if student_profile:
            # Query valid offerings strictly belonging to this student's college, program, and current semester
            available_offerings = CourseOffering.objects.filter(
                college=student_profile.college,
                course__program=student_profile.program,
                is_active=True
            )
            if student_profile.current_semester:
                available_offerings = available_offerings.filter(
                    semester=student_profile.current_semester
                )
            self.fields['course_offerings'].queryset = available_offerings

    def clean_course_offerings(self):
        selected_offerings = self.cleaned_data['course_offerings']
        if not selected_offerings:
            raise ValidationError(_('Select at least one course before submitting.'))

        student = self.student_profile
        for offering in selected_offerings:
            # 1. Cross-college validation
            if offering.college_id != student.college_id:
                raise ValidationError(
                    _(f"Course '{offering.course.code}' belongs to college '{offering.college.code}', "
                      f"which does not match your college '{student.college.code}'.")
                )

            # 2. Program alignment validation
            if offering.course.program_id != student.program_id:
                raise ValidationError(
                    _(f"Course '{offering.course.code}' is from program '{offering.course.program.code}', "
                      f"not your program '{student.program.code}'.")
                )

            # 3. Semester alignment validation
            if student.current_semester and offering.semester_id != student.current_semester_id:
                raise ValidationError(
                    _(f"Course '{offering.course.code}' is for Semester {offering.semester.number}, "
                      f"not your current Semester {student.current_semester.number}.")
                )

        return selected_offerings

    @transaction.atomic
    def process_registration(self):
        """
        Creates StudentEnrollment records avoiding duplicates.
        """
        student = self.student_profile
        selected_offerings = self.cleaned_data['course_offerings']
        enrolled_list = []

        for offering in selected_offerings:
            enrollment, created = StudentEnrollment.objects.get_or_create(
                student=student,
                course_offering=offering,
                defaults={'is_active': True}
            )
            if created:
                enrolled_list.append(enrollment)

        return enrolled_list
