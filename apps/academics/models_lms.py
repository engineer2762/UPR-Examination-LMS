"""Models for the LMS-aligned college modules (settings, categories, rooms, date sheet, fee heads and
structure, degree / convocation applications, enrollment applications, course evaluation, graduate survey)."""
from datetime import date

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from .models import College, CourseOffering, Program, Semester, StudentProfile


class SystemSetting(models.Model):
    """The 'Update Custom Fields' form of the main LMS.

    One row per college (college set) plus one university-wide default row (college empty).
    A college without its own row uses the university defaults."""
    college = models.OneToOneField(College, on_delete=models.CASCADE, null=True, blank=True, related_name='system_setting')
    prospectus_fee = models.PositiveIntegerField(default=600)
    admission_option_fee = models.PositiveIntegerField(default=300, help_text=_('Admission second/third option fee.'))
    admission_session = models.CharField(max_length=20, default='2026', help_text=_('Current admission session.'))
    card_issue_date = models.DateField(null=True, blank=True, default=date(2025, 3, 18))
    card_valid_upto = models.DateField(null=True, blank=True, default=date(2029, 12, 26))
    convocation_fee = models.PositiveIntegerField(default=3500)
    convocation_due_date = models.DateField(null=True, blank=True)
    degree_fee = models.PositiveIntegerField(default=5000)
    degree_fee_urgent = models.PositiveIntegerField(default=7000)
    practical_fee_ad = models.PositiveIntegerField(default=700, help_text=_('Affiliated colleges practical fee, AD programs.'))
    practical_fee_bs = models.PositiveIntegerField(default=400, help_text=_('Affiliated colleges practical fee, BS programs.'))
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Settings: {self.college.code if self.college_id else "university defaults"}'


class StudentCategory(models.Model):
    """Student / admission category (open merit, self-finance, reserved seat ...)."""
    college = models.ForeignKey(College, on_delete=models.CASCADE, null=True, blank=True, related_name='student_categories',
                                help_text=_('Empty = available to every college.'))
    name = models.CharField(max_length=80)
    description = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        constraints = [models.UniqueConstraint(fields=['college', 'name'], name='uniq_category_per_college')]
        verbose_name_plural = 'Student categories'

    def __str__(self):
        return self.name


class ExamRoom(models.Model):
    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name='exam_rooms')
    name = models.CharField(max_length=60)
    building = models.CharField(max_length=80, blank=True)
    capacity = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['college', 'name']
        constraints = [models.UniqueConstraint(fields=['college', 'name'], name='uniq_room_per_college')]

    def __str__(self):
        return f'{self.name} ({self.college.code})'


class DateSheetEntry(models.Model):
    """Examination date / time / room of one course offering."""
    offering = models.OneToOneField(CourseOffering, on_delete=models.CASCADE, related_name='date_sheet')
    exam_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField(null=True, blank=True)
    room = models.ForeignKey(ExamRoom, on_delete=models.SET_NULL, null=True, blank=True, related_name='date_sheet_entries')
    notes = models.CharField(max_length=160, blank=True)

    class Meta:
        ordering = ['exam_date', 'start_time']


class FeeHead(models.Model):
    college = models.ForeignKey(College, on_delete=models.CASCADE, null=True, blank=True, related_name='fee_heads',
                                help_text=_('Empty = university-wide fee head.'))
    name = models.CharField(max_length=80)
    default_amount = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        constraints = [models.UniqueConstraint(fields=['college', 'name'], name='uniq_feehead_per_college')]

    def __str__(self):
        return self.name


class FeeStructure(models.Model):
    """Amount of one fee head for a program of one college (semester 0 = every semester)."""
    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name='fee_structures')
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name='fee_structures')
    fee_head = models.ForeignKey(FeeHead, on_delete=models.CASCADE, related_name='structures')
    semester_no = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(12)])
    amount = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['program', 'semester_no', 'fee_head']
        constraints = [models.UniqueConstraint(fields=['college', 'program', 'fee_head', 'semester_no'], name='uniq_fee_structure')]


class DegreeApplication(models.Model):
    class Kind(models.TextChoices):
        CONVOCATION = 'CONVOCATION', _('Convocation')
        DEGREE = 'DEGREE', _('Degree')
        DEGREE_URGENT = 'DEGREE_URGENT', _('Degree (urgent)')

    class Status(models.TextChoices):
        APPLIED = 'APPLIED', _('Applied')
        APPROVED = 'APPROVED', _('Approved')
        REJECTED = 'REJECTED', _('Rejected')
        ISSUED = 'ISSUED', _('Issued')

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='degree_applications')
    kind = models.CharField(max_length=14, choices=Kind.choices, default=Kind.DEGREE)
    fee_amount = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.APPLIED, db_index=True)
    remarks = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']


class EnrollmentApplication(models.Model):
    """One course-registration submission of a student (by the student or by the college on their behalf)."""
    class Status(models.TextChoices):
        APPROVED = 'APPROVED', _('Approved')
        REJECTED = 'REJECTED', _('Rejected')

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='enrollment_applications')
    semester = models.ForeignKey(Semester, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    offerings = models.ManyToManyField(CourseOffering, related_name='enrollment_applications', blank=True)
    course_codes = models.CharField(max_length=400, blank=True)
    source = models.CharField(max_length=10, default='STUDENT', choices=[('STUDENT', 'Student'), ('COLLEGE', 'College')])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.APPROVED, db_index=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    decided_at = models.DateTimeField(null=True, blank=True)
    remarks = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-submitted_at']


RATING = [MinValueValidator(1), MaxValueValidator(5)]


class CourseEvaluation(models.Model):
    """Student's evaluation of a course and its teacher (1 = poor ... 5 = excellent)."""
    offering = models.ForeignKey(CourseOffering, on_delete=models.CASCADE, related_name='evaluations')
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='course_evaluations')
    r_content = models.PositiveSmallIntegerField(validators=RATING)
    r_delivery = models.PositiveSmallIntegerField(validators=RATING)
    r_assessment = models.PositiveSmallIntegerField(validators=RATING)
    r_overall = models.PositiveSmallIntegerField(validators=RATING)
    comment = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['offering', 'student'], name='uniq_course_evaluation')]


class GraduateSurvey(models.Model):
    """Exit survey filled by a graduating student."""
    student = models.OneToOneField(StudentProfile, on_delete=models.CASCADE, related_name='graduate_survey')
    r_curriculum = models.PositiveSmallIntegerField(validators=RATING)
    r_faculty = models.PositiveSmallIntegerField(validators=RATING)
    r_facilities = models.PositiveSmallIntegerField(validators=RATING)
    r_overall = models.PositiveSmallIntegerField(validators=RATING)
    plan = models.CharField(max_length=20, default='JOB', choices=[
        ('JOB', 'Job'), ('STUDY', 'Higher studies'), ('BUSINESS', 'Own business'), ('OTHER', 'Other')])
    comment = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
