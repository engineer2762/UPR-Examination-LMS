from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.academics.models import (
    College,
    AcademicSession,
    Program,
    Semester,
    CourseOffering,
    StudentProfile,
    StudentEnrollment,
)


class MarksLockControl(models.Model):
    """
    Central and college-level lock management for marks entry.
    Super Admins set deadlines and master locks; College Admins can submit unlock requests.
    """
    class LockStatus(models.TextChoices):
        UNLOCKED = 'Unlocked', _('Unlocked')
        LOCKED = 'Locked', _('Locked')
        REQUESTED = 'Requested', _('Unlock Requested')
        EXPIRED = 'Expired', _('Expired')

    session = models.ForeignKey(
        AcademicSession,
        on_delete=models.CASCADE,
        related_name='lock_controls',
        verbose_name=_('Academic Session')
    )
    college = models.ForeignKey(
        College,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='marks_locks',
        verbose_name=_('College (Blank for University-Wide)')
    )
    program = models.ForeignKey(
        Program,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='marks_locks',
        verbose_name=_('Program (Optional)')
    )
    semester = models.ForeignKey(
        Semester,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='marks_locks',
        verbose_name=_('Semester (Optional)')
    )
    course_offering = models.ForeignKey(
        CourseOffering,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='marks_locks',
        verbose_name=_('Course Offering (Optional)')
    )

    is_locked = models.BooleanField(default=False, verbose_name=_('Is Locked'))
    deadline = models.DateTimeField(null=True, blank=True, verbose_name=_('Submission Deadline'))
    
    unlock_requested = models.BooleanField(default=False, verbose_name=_('Unlock Requested'))
    unlock_reason = models.TextField(blank=True, verbose_name=_('Unlock Reason'))
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='requested_marks_unlocks',
        verbose_name=_('Requested By')
    )
    requested_at = models.DateTimeField(null=True, blank=True, verbose_name=_('Requested At'))

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Marks Lock Control')
        verbose_name_plural = _('Marks Lock Controls')
        ordering = ['-created_at']

    def __str__(self):
        target = self.college.code if self.college else 'University-Wide'
        prog = f" - {self.program.code}" if self.program else ""
        return f"{self.session.name} [{target}{prog}] Lock: {self.is_locked}"

    @property
    def is_expired(self):
        if self.deadline and timezone.now() > self.deadline:
            return True
        return False

    @property
    def status_label(self):
        if self.unlock_requested:
            return self.LockStatus.REQUESTED
        if self.is_locked:
            return self.LockStatus.LOCKED
        if self.is_expired:
            return self.LockStatus.EXPIRED
        return self.LockStatus.UNLOCKED

    def is_open(self):
        if self.is_locked:
            return False
        if self.is_expired:
            return False
        return True
