"""
Examination domain models (Stages 3-7): marks, locks, results, documents,
fees, penalties and the system audit trail.
"""
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.academics.models import (
    AcademicSession, College, CourseOffering, Semester, StudentProfile,
)

# --------------------------------------------------------------------------
# Stage 3: marks, lock control
# --------------------------------------------------------------------------
COMPONENTS_THEORY = [('Quiz', 10), ('Assignment', 10), ('Sessional', 20)]
COMPONENTS_PRACTICAL = [('Practical', 30), ('Assignment', 10)]


def components_for(course_type):
    """Assessment components (name, max marks) for a course type."""
    return COMPONENTS_PRACTICAL if course_type == 'PRACTICAL' else COMPONENTS_THEORY


class MarksSheet(models.Model):
    """One assessment component of a course offering (Draft -> Submitted)."""
    class Status(models.TextChoices):
        DRAFT = 'Draft', _('Draft')
        SUBMITTED = 'Submitted', _('Submitted')

    offering = models.ForeignKey(CourseOffering, on_delete=models.CASCADE, related_name='marks_sheets')
    component = models.CharField(max_length=30)
    total_marks = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    submitted_at = models.DateTimeField(null=True, blank=True)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name='+')

    class Meta:
        unique_together = ('offering', 'component')
        ordering = ['offering', 'id']

    def __str__(self):
        return f'{self.offering.course.code} / {self.component} [{self.status}]'


class MarksEntry(models.Model):
    sheet = models.ForeignKey(MarksSheet, on_delete=models.CASCADE, related_name='entries')
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='marks_entries')
    obtained = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    remarks = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ('sheet', 'student')

    def __str__(self):
        return f'{self.student.roll_number}: {self.obtained}/{self.sheet.total_marks}'


class CourseLock(models.Model):
    """Lock state for a course offering. `central` = locked by the University
    (College Admins cannot override)."""
    offering = models.OneToOneField(CourseOffering, on_delete=models.CASCADE, related_name='lock')
    is_locked = models.BooleanField(default=False)
    central = models.BooleanField(default=False)
    sched_date = models.DateField(null=True, blank=True)
    sched_type = models.CharField(max_length=10, blank=True)  # Lock / Unlock

    def __str__(self):
        return f'{self.offering} locked={self.is_locked} central={self.central}'


class Cutlist(models.Model):
    """Persisted college submission and university review for one offering."""
    class Status(models.TextChoices):
        DRAFT = 'Draft', _('Draft')
        SUBMITTED = 'Submitted', _('Submitted')
        APPROVED = 'Approved', _('Approved')
        REJECTED = 'Rejected', _('Rejected')

    offering = models.OneToOneField(CourseOffering, on_delete=models.PROTECT, related_name='cutlist')
    college = models.ForeignKey(College, on_delete=models.PROTECT, related_name='exam_cutlists')
    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name='exam_cutlists')
    semester = models.ForeignKey(Semester, on_delete=models.PROTECT, related_name='exam_cutlists')
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                     blank=True, related_name='submitted_exam_cutlists')
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                    blank=True, related_name='reviewed_exam_cutlists')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['college', 'session', 'status'])]

    def clean(self):
        if self.offering_id:
            offering = self.offering
            if self.college_id != offering.college_id or self.session_id != offering.session_id:
                from django.core.exceptions import ValidationError
                raise ValidationError('Cutlist college and session must match the course offering.')
            if self.semester_id != offering.semester_id:
                from django.core.exceptions import ValidationError
                raise ValidationError({'semester': 'Cutlist semester must match the course offering.'})


class CutlistEntry(models.Model):
    cutlist = models.ForeignKey(Cutlist, on_delete=models.CASCADE, related_name='entries')
    student = models.ForeignKey(StudentProfile, on_delete=models.PROTECT, related_name='exam_cutlist_entries')
    eligible = models.BooleanField(default=True)
    reason = models.CharField(max_length=255, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['cutlist', 'student'], name='unique_cutlist_student_entry')]
        ordering = ['student__roll_number']

    def clean(self):
        if self.cutlist_id and self.student_id:
            offering = self.cutlist.offering
            if self.student.college_id != offering.college_id or self.student.program_id != offering.course.program_id:
                from django.core.exceptions import ValidationError
                raise ValidationError({'student': 'Student must belong to the offering college and program.'})
            if not offering.student_enrollments.filter(student_id=self.student_id, is_active=True).exists():
                from django.core.exceptions import ValidationError
                raise ValidationError({'student': 'Student must be actively enrolled in this offering.'})


class RollNumberSlip(models.Model):
    """Issued roll-number slip, retained as an auditable university record."""
    student = models.ForeignKey(StudentProfile, on_delete=models.PROTECT, related_name='roll_number_slips')
    session = models.ForeignKey(AcademicSession, on_delete=models.PROTECT, related_name='roll_number_slips')
    exam_title = models.CharField(max_length=160)
    venue = models.CharField(max_length=200, blank=True)
    timetable = models.JSONField(default=list, blank=True)
    serial = models.CharField(max_length=60, unique=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                  related_name='issued_roll_number_slips')
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['student', 'session', 'exam_title'],
                                                name='unique_student_exam_roll_slip')]
        ordering = ['student__roll_number', 'exam_title']

    def __str__(self):
        return f'{self.serial} - {self.student.roll_number}'


# --------------------------------------------------------------------------
# Stage 4/5: results, notifications, documents
# --------------------------------------------------------------------------
class ResultRecord(models.Model):
    """Semester result of a student. `dmc_status` is computed from verified
    marks; `notif_status` is what the University notified (blank = same as DMC)."""
    class Notif(models.TextChoices):
        NOT_NOTIFIED = 'Not Notified', _('Not Notified')
        PROVISIONAL = 'Provisional', _('Provisional')
        FINAL = 'Final Notified', _('Final Notified')

    student = models.OneToOneField(StudentProfile, on_delete=models.CASCADE, related_name='result')
    dmc_status = models.CharField(max_length=20, default='Incomplete')
    notif_status = models.CharField(max_length=20, blank=True)
    verified = models.BooleanField(default=False)
    notif_state = models.CharField(max_length=20, choices=Notif.choices, default=Notif.NOT_NOTIFIED)
    prior_cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    prior_credits = models.PositiveSmallIntegerField(default=0)

    class Standing(models.TextChoices):
        """Academic standing carried into the semester (UPR policy 12.1). 'Dropped' is only ever an
        outcome of evaluating a semester, never a state that is carried forward."""
        GOOD = 'Good Standing', _('Good Standing')
        PROBATION_1 = '1st Probation', _('1st Probation')
        LAST_PROBATION = 'Last Probation', _('Last Probation')
        RELEGATED = 'Relegated', _('Relegated (repeating semester)')

    prior_standing = models.CharField(
        max_length=20, choices=Standing.choices, default=Standing.GOOD,
        help_text='Standing the student carries into the current semester, from the previous semester result.')
    relegation_used = models.BooleanField(
        default=False,
        help_text='The student has already been relegated once; policy allows relegation only once.')
    cleared_backlog = models.BooleanField(default=False,
                                          help_text='Student failed earlier and later cleared (Failed-Passed rule).')
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def effective_notif(self):
        return self.notif_status or self.dmc_status

    @property
    def mismatch(self):
        return self.effective_notif != self.dmc_status


class DMC(models.Model):
    class Status(models.TextChoices):
        GENERATED = 'Generated', _('Generated')
        READY = 'Ready for Printing', _('Ready for Printing')
        PRINTED = 'Printed', _('Printed')
        ISSUED = 'Issued', _('Issued')
    FLOW = ['Generated', 'Ready for Printing', 'Printed', 'Issued']

    student = models.OneToOneField(StudentProfile, on_delete=models.CASCADE, related_name='dmc')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.GENERATED)
    label = models.CharField(max_length=12, default='Original')  # Original/Duplicate/Revised
    serial = models.CharField(max_length=40, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class Transcript(models.Model):
    student = models.OneToOneField(StudentProfile, on_delete=models.CASCADE, related_name='transcript')
    issue_type = models.CharField(max_length=12, default='Original')
    serial = models.CharField(max_length=40, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class TranscriptRequest(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='transcript_requests')
    req_type = models.CharField(max_length=12)
    copies = models.PositiveSmallIntegerField(default=1)
    purpose = models.CharField(max_length=60)
    remarks = models.TextField(blank=True)
    status = models.CharField(max_length=20, default='Requested')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']


class Degree(models.Model):
    student = models.OneToOneField(StudentProfile, on_delete=models.CASCADE, related_name='degree')
    print_status = models.CharField(max_length=12, default='Pending')  # Pending/Ready/Printed
    serial = models.CharField(max_length=40, blank=True)
    printed_at = models.DateTimeField(null=True, blank=True)


# --------------------------------------------------------------------------
# Stage 6: fees and penalties
# --------------------------------------------------------------------------
class FeePayment(models.Model):
    """Fee submitted by an affiliated college to the University."""
    class Status(models.TextChoices):
        SUBMITTED = 'Submitted', _('Submitted')
        PENDING = 'Pending', _('Pending')
        OVERDUE = 'Overdue', _('Overdue')

    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name='fee_payments')
    category = models.CharField(max_length=60)
    semester = models.CharField(max_length=30, blank=True)
    session = models.CharField(max_length=60, blank=True)
    financial_year = models.CharField(max_length=15, blank=True)
    amount = models.PositiveIntegerField()
    submitted_on = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)

    class Meta:
        ordering = ['id']


class FeeDeadline(models.Model):
    """College + program-type specific submission deadline."""
    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name='fee_deadlines')
    program_type = models.CharField(max_length=20)       # BS, AD, B.Ed ...
    category = models.CharField(max_length=60)
    current_deadline = models.DateField()
    updated_deadline = models.DateField(null=True, blank=True)

    class Meta:
        unique_together = ('college', 'program_type', 'category')
        ordering = ['id']

    @property
    def effective(self):
        return self.updated_deadline or self.current_deadline


class StudentChallan(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='challans')
    challan_no = models.CharField(max_length=40, unique=True)
    head = models.CharField(max_length=60)
    semester = models.CharField(max_length=30, blank=True)
    session = models.CharField(max_length=60, blank=True)
    amount = models.PositiveIntegerField()
    due_date = models.DateField()
    paid_on = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, default='Unpaid')  # Paid/Unpaid/Waived
    bank = models.CharField(max_length=80, default='Sample Bank Ltd.')
    payment_reference = models.CharField(max_length=100, null=True, blank=True, unique=True)
    payment_submitted_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                    blank=True, related_name='verified_student_challans')

    class Meta:
        ordering = ['id']


class Penalty(models.Model):
    class Status(models.TextChoices):
        IMPOSED = 'Imposed', _('Imposed')
        PAID = 'Paid', _('Paid')
        WAIVED = 'Waived', _('Waived')

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='penalties')
    details = models.CharField(max_length=200)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.IMPOSED)
    compliant = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    @property
    def compliance(self):
        if self.status != self.Status.IMPOSED:
            return 'Compliant'
        return 'Compliant' if self.compliant else 'Non-compliant'

    @property
    def blocks_registration(self):
        return self.status == self.Status.IMPOSED and not self.compliant


# --------------------------------------------------------------------------
# Stage 7: audit trail
# --------------------------------------------------------------------------
class AuditLog(models.Model):
    when = models.DateTimeField(auto_now_add=True, db_index=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                             on_delete=models.SET_NULL, related_name='+')
    user_name = models.CharField(max_length=150)
    role = models.CharField(max_length=40)
    college_code = models.CharField(max_length=50, blank=True)
    activity = models.CharField(max_length=255)
    module = models.CharField(max_length=60)
    reference = models.CharField(max_length=150, blank=True)
    status = models.CharField(max_length=12, default='Success')

    class Meta:
        ordering = ['-when', '-id']


class ResultModificationRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'Pending', _('Pending')
        APPROVED = 'Approved', _('Approved')
        REJECTED = 'Rejected', _('Rejected')

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='result_modification_requests')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                     related_name='submitted_result_modification_requests')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='reviewed_result_modification_requests')
    current_status = models.CharField(max_length=20)
    requested_status = models.CharField(max_length=20)
    reason = models.TextField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
