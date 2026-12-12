"""
Academic Structure and Core Database Models for UPR Examination & LMS.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _


class College(models.Model):
    """
    Official affiliated college identity, status, and campus details.
    """
    code = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text=_('Unique official college abbreviation / code (e.g. PVDC, HMDC, AGDC).')
    )
    name = models.CharField(
        max_length=255,
        help_text=_('Full official name of the affiliated college.')
    )
    location = models.CharField(
        max_length=150,
        blank=True,
        help_text=_('City or district location (e.g. Rawalakot, Hajira, Bagh).')
    )
    contact_number = models.CharField(
        max_length=50,
        blank=True,
        help_text=_('Official telephone or mobile contact number.')
    )
    email = models.EmailField(
        blank=True,
        help_text=_('Official institutional contact email address.')
    )
    address = models.TextField(
        blank=True,
        help_text=_('Physical campus street address.')
    )
    academic_session = models.ForeignKey(
        'AcademicSession', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='colleges', help_text=_('Academic session assigned to this college.')
    )
    class GenderType(models.TextChoices):
        BOYS = 'BOYS', _('Boys')
        GIRLS = 'GIRLS', _('Girls')
        COED = 'COED', _('Co-Education')

    application_fee = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text=_('Admission application fee in PKR. 0 = no fee (applications count as paid).')
    )
    gender_type = models.CharField(
        max_length=10, choices=GenderType.choices, default=GenderType.COED,
        help_text=_('Boys / Girls / Co-education college.')
    )
    affiliation_number = models.CharField(
        max_length=60, blank=True,
        help_text=_('Official university affiliation letter / notification number.')
    )
    affiliation_date = models.DateField(
        null=True, blank=True,
        help_text=_('Date the university granted affiliation to this college.')
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_('Designates whether this affiliated college is currently operational.')
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('College')
        verbose_name_plural = _('Colleges')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class AcademicSession(models.Model):
    """
    University academic session designation (e.g. Fall 2026, Spring 2026).
    """
    class Status(models.TextChoices):
        UPCOMING = 'UPCOMING', _('Upcoming')
        ACTIVE = 'ACTIVE', _('Active')
        CLOSED = 'CLOSED', _('Closed')

    name = models.CharField(
        max_length=100,
        unique=True,
        help_text=_('Official session designation name (e.g. Fall 2026, Spring 2026).')
    )
    academic_year = models.CharField(
        max_length=50,
        blank=True,
        help_text=_('Academic financial/calendar year designation (e.g. 2025-2026).')
    )
    start_date = models.DateField(
        null=True,
        blank=True,
        help_text=_('Commencement date of the academic session.')
    )
    end_date = models.DateField(
        null=True,
        blank=True,
        help_text=_('Conclusion date of the academic session.')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        help_text=_('Operational status of this academic session.')
    )
    is_current = models.BooleanField(
        default=False,
        help_text=_('Designates if this is currently the ongoing active university session.')
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Academic Session')
        verbose_name_plural = _('Academic Sessions')
        ordering = ['-start_date', 'name']

    def __str__(self):
        current_badge = " [Current]" if self.is_current else ""
        return f"{self.name}{current_badge}"

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError({'end_date': _('Session end date cannot be earlier than start date.')})


class Faculty(models.Model):
    """University faculty (e.g. Faculty of Computing). Faculty -> Department -> Program."""
    code = models.CharField(max_length=20, unique=True, db_index=True)
    name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Faculty')
        verbose_name_plural = _('Faculties')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class Department(models.Model):
    """Academic department that belongs to a faculty and owns degree programs."""
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, related_name='departments')
    head_name = models.CharField(max_length=150, blank=True, help_text=_('Head of department (name).'))
    head_designation = models.CharField(max_length=100, blank=True, help_text=_('e.g. Professor / Chairperson.'))
    code = models.CharField(max_length=20, unique=True, db_index=True)
    name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Department')
        verbose_name_plural = _('Departments')
        ordering = ['faculty__name', 'name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class Program(models.Model):
    """
    Academic degree program (e.g. BSCS, BSMT, BED, Pharm-D).
    """
    class DegreeType(models.TextChoices):
        BS = 'BS', _('BS (4-Year)')
        AD = 'AD', _('Associate Degree (2-Year)')
        BED = 'BED', _('B.Ed (Hons) (4-Year)')
        PHARMD = 'PHARMD', _('Pharm-D (5-Year)')
        MPHIL = 'MPHIL', _('MPhil (2-Year)')
        PHD = 'PHD', _('PhD (3-Year)')
        OTHER = 'OTHER', _('Other')

    code = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        help_text=_('Program abbreviation code (e.g. BSCS, BSMT, BED).')
    )
    name = models.CharField(
        max_length=200,
        help_text=_('Full degree program name (e.g. BS Computer Science).')
    )
    degree_type = models.CharField(
        max_length=20,
        choices=DegreeType.choices,
        default=DegreeType.BS,
        help_text=_('Degree classification and structure.')
    )
    duration_years = models.PositiveSmallIntegerField(
        default=4,
        help_text=_('Standard program duration in academic years.')
    )
    total_semesters = models.PositiveSmallIntegerField(
        default=8,
        help_text=_('Standard total number of semesters required for graduation.')
    )
    discipline = models.CharField(
        max_length=100,
        blank=True,
        help_text=_('Academic discipline / subject domain (e.g. Computer Science, Mathematics).')
    )
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='programs',
        help_text=_('Department that owns this program.')
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_('Designates whether this program is actively offered.')
    )
    colleges = models.ManyToManyField(
        College,
        through='CollegeProgram',
        related_name='programs',
        blank=True,
        help_text=_('Affiliated colleges approved to offer this degree program.')
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Academic Program')
        verbose_name_plural = _('Academic Programs')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class CollegeProgram(models.Model):
    """
    Explicit through-model linking Colleges to the specific Programs they are affiliated to offer.
    """
    college = models.ForeignKey(
        College,
        on_delete=models.CASCADE,
        related_name='college_program_affiliations'
    )
    program = models.ForeignKey(
        Program,
        on_delete=models.CASCADE,
        related_name='program_college_affiliations'
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_('Affiliation/offering active status.')
    )
    affiliation_date = models.DateField(
        null=True,
        blank=True,
        help_text=_('Date when university granted affiliation for this program.')
    )
    seats = models.PositiveIntegerField(
        default=0, help_text=_('Approved intake (seats) per session. 0 = not set / no limit.')
    )

    class Meta:
        verbose_name = _('College Program Affiliation')
        verbose_name_plural = _('College Program Affiliations')
        unique_together = ('college', 'program')
        ordering = ['college', 'program']

    def __str__(self):
        return f"{self.college.code} — {self.program.code}"


class Semester(models.Model):
    """
    Curriculum stage/semester for a specific Program (e.g. BSCS Semester 3).
    """
    program = models.ForeignKey(
        Program,
        on_delete=models.CASCADE,
        related_name='semesters',
        help_text=_('Program this semester belongs to.')
    )
    number = models.PositiveSmallIntegerField(
        help_text=_('Semester ordinal number (1, 2, 3, ...).')
    )
    title = models.CharField(
        max_length=100,
        blank=True,
        help_text=_('Optional descriptive title (e.g. Semester 1, 1st Semester).')
    )

    class Meta:
        verbose_name = _('Semester')
        verbose_name_plural = _('Semesters')
        unique_together = ('program', 'number')
        ordering = ['program', 'number']

    def __str__(self):
        title_str = f": {self.title}" if self.title else ""
        return f"{self.program.code} — Semester {self.number}{title_str}"

    def clean(self):
        super().clean()
        if self.program_id and self.number > self.program.total_semesters:
            raise ValidationError(
                {'number': _(f'Semester number {self.number} exceeds program maximum of {self.program.total_semesters}.')}
            )


class Course(models.Model):
    """
    Subject / Course definition within an academic program and semester curriculum.
    """
    class CourseType(models.TextChoices):
        THEORY = 'THEORY', _('Theory')
        PRACTICAL = 'PRACTICAL', _('Practical / Lab')

    code = models.CharField(
        max_length=30,
        unique=True,
        db_index=True,
        help_text=_('Unique university course code (e.g. CS-301, MT-201, CS-301L).')
    )
    title = models.CharField(
        max_length=200,
        help_text=_('Course title (e.g. Data Structures, Linear Algebra).')
    )
    program = models.ForeignKey(
        Program,
        on_delete=models.CASCADE,
        related_name='courses',
        help_text=_('Degree program this course belongs to.')
    )
    semester = models.ForeignKey(
        Semester,
        on_delete=models.CASCADE,
        related_name='courses',
        help_text=_('Curriculum semester where this course is normally taught.')
    )
    credit_hours = models.PositiveSmallIntegerField(
        default=3,
        help_text=_('Assigned credit hours (e.g. 1, 2, 3, 4).')
    )
    course_type = models.CharField(
        max_length=20,
        choices=CourseType.choices,
        default=CourseType.THEORY,
        help_text=_('Classification: Theory or Practical/Lab.')
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_('Whether this course is actively in the curriculum.')
    )

    class Meta:
        verbose_name = _('Course')
        verbose_name_plural = _('Courses')
        ordering = ['program', 'semester', 'code']

    def __str__(self):
        return f"{self.code} — {self.title} ({self.credit_hours} Cr)"

    def clean(self):
        super().clean()
        if self.semester_id and self.program_id and self.semester.program_id != self.program_id:
            raise ValidationError({'semester': _('Selected semester must belong to the selected program.')})


class CourseOffering(models.Model):
    """
    Course Offering and Teacher Assignment:
    Links an offered course at a specific college in an academic session to an assigned instructor.
    This serves as the core authority structure for subsequent marks entry access control.
    """
    college = models.ForeignKey(
        College,
        on_delete=models.CASCADE,
        related_name='course_offerings',
        help_text=_('College where this course offering is scheduled.')
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='offerings',
        help_text=_('Course being taught.')
    )
    session = models.ForeignKey(
        AcademicSession,
        on_delete=models.CASCADE,
        related_name='course_offerings',
        help_text=_('Academic session during which this offering takes place.')
    )
    semester = models.ForeignKey(
        Semester,
        on_delete=models.CASCADE,
        related_name='course_offerings',
        help_text=_('Curriculum semester stage.')
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_course_offerings',
        limit_choices_to={'role': 'TEACHER'},
        help_text=_('Assigned faculty teacher authorized to input marks.')
    )
    section = models.CharField(
        max_length=20,
        default='A',
        help_text=_('Class section designation (e.g. A, B, Morning, Evening).')
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_('Active status of this offering section.')
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Course Offering / Teacher Assignment')
        verbose_name_plural = _('Course Offerings / Teacher Assignments')
        unique_together = ('college', 'course', 'session', 'section')
        ordering = ['college', 'session', 'course']

    def __str__(self):
        teacher_label = self.teacher.get_full_name() or self.teacher.username if self.teacher else _('Unassigned')
        return f"{self.college.code} | {self.course.code} | {self.session.name} (Sec {self.section}) — {teacher_label}"

    def clean(self):
        super().clean()
        # Ensure college has affiliation for the course program
        if self.college_id and self.course_id:
            affiliation_exists = CollegeProgram.objects.filter(
                college=self.college,
                program=self.course.program,
                is_active=True
            ).exists()
            if not affiliation_exists:
                raise ValidationError({
                    'course': _(f"{self.college.name} is not affiliated to offer {self.course.program.name}.")
                })

        # Ensure assigned user has TEACHER role
        if self.teacher:
            if getattr(self.teacher, 'role', None) != 'TEACHER':
                raise ValidationError({'teacher': _('Assigned user must possess the TEACHER role.')})
            # If teacher has a college_code, verify college alignment
            if self.teacher.college_code and self.teacher.college_code != self.college.code:
                raise ValidationError({
                    'teacher': _(
                        f"Teacher is assigned to college '{self.teacher.college_code}', "
                        f"and cannot be assigned to an offering at '{self.college.code}'."
                    )
                })


class StudentProfile(models.Model):
    custom_data = models.JSONField(default=dict, blank=True, help_text=_('Values of college/university custom fields.'))
    category = models.ForeignKey('StudentCategory', on_delete=models.SET_NULL, null=True, blank=True, related_name='students')

    """
    Student Academic Record Groundwork:
    Links an authenticated student user to their college, degree program, admission session,
    and current academic standing.
    """
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', _('Active')
        INACTIVE = 'INACTIVE', _('Inactive')
        SUSPENDED = 'SUSPENDED', _('Suspended')
        COMPLETED = 'COMPLETED', _('Completed / Graduated')

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='student_profile',
        limit_choices_to={'role': 'STUDENT'},
        help_text=_('Associated user account.')
    )
    college = models.ForeignKey(
        College,
        on_delete=models.CASCADE,
        related_name='student_profiles',
        help_text=_('Affiliated college where student is enrolled.')
    )
    program = models.ForeignKey(
        Program,
        on_delete=models.CASCADE,
        related_name='student_profiles',
        help_text=_('Degree program enrolled.')
    )
    admission_session = models.ForeignKey(
        AcademicSession,
        on_delete=models.CASCADE,
        related_name='admitted_students',
        help_text=_('Academic session when student was admitted.')
    )
    current_semester = models.ForeignKey(
        Semester,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='currently_enrolled_students',
        help_text=_('Current semester stage.')
    )
    roll_number = models.CharField(
        max_length=60,
        unique=True,
        db_index=True,
        help_text=_('College roll number identifier (e.g. PVDC-BSCS-24-001).')
    )
    registration_number = models.CharField(
        max_length=60,
        blank=True,
        null=True,
        db_index=True,
        help_text=_('Official university registration number (e.g. UPR-2024-BSCS-0101).')
    )
    father_name = models.CharField(
        max_length=150,
        blank=True,
        help_text=_('Father or guardian name.')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        help_text=_('Student academic standing status.')
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Student Academic Profile')
        verbose_name_plural = _('Student Academic Profiles')
        ordering = ['roll_number']

    def __str__(self):
        name = self.user.get_full_name() or self.user.username
        return f"{self.roll_number} — {name} ({self.program.code})"

    def clean(self):
        super().clean()
        if self.user_id and getattr(self.user, 'role', None) != 'STUDENT':
            raise ValidationError({'user': _('Associated user must possess the STUDENT role.')})
        # Keep user registration number in sync if present
        if self.registration_number and self.user_id and not self.user.registration_number:
            self.user.registration_number = self.registration_number
            self.user.save(update_fields=['registration_number'])


class StudentEnrollment(models.Model):
    """
    Groundwork linking an active StudentProfile to a specific CourseOffering.
    """
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name='course_enrollments',
        help_text=_('Enrolled student.')
    )
    course_offering = models.ForeignKey(
        CourseOffering,
        on_delete=models.CASCADE,
        related_name='student_enrollments',
        help_text=_('Course offering section enrolled.')
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_('Active enrollment status.')
    )
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Student Course Enrollment')
        verbose_name_plural = _('Student Course Enrollments')
        unique_together = ('student', 'course_offering')
        ordering = ['student', 'course_offering']

    def __str__(self):
        return f"{self.student.roll_number} enrolled in {self.course_offering.course.code}"


class AdmissionApplication(models.Model):
    """Admission application received by an affiliated college for one of its affiliated programs."""
    class Status(models.TextChoices):
        APPLIED = 'APPLIED', _('Applied')
        SELECTED = 'SELECTED', _('Selected')
        REJECTED = 'REJECTED', _('Rejected')
        ADMITTED = 'ADMITTED', _('Admitted')

    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name='admission_applications')
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name='admission_applications')
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name='admission_applications')
    applicant_name = models.CharField(max_length=150)
    father_name = models.CharField(max_length=150, blank=True)
    cnic = models.CharField(max_length=20, blank=True, help_text=_('CNIC / B-Form number.'))
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    marks_obtained = models.PositiveIntegerField(default=0, help_text=_('Marks in the qualifying exam.'))
    marks_total = models.PositiveIntegerField(default=1100)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.APPLIED, db_index=True)
    student = models.OneToOneField(StudentProfile, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='admission_application')
    remarks = models.CharField(max_length=255, blank=True)
    tracking_code = models.CharField(max_length=16, blank=True, db_index=True, help_text=_('Given to the applicant to check status.'))
    source = models.CharField(max_length=10, default='CLERK', choices=[('CLERK', 'Entered by college'), ('ONLINE', 'Applied online')])
    fee_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    fee_status = models.CharField(max_length=8, default='PAID', choices=[('PAID', 'Paid'), ('UNPAID', 'Unpaid')])
    fee_paid_on = models.DateField(null=True, blank=True)
    challan_no = models.CharField(max_length=24, blank=True)
    entry_test_marks = models.PositiveIntegerField(null=True, blank=True, help_text=_('Entry test marks obtained.'))
    entry_test_total = models.PositiveIntegerField(default=100)
    eligible = models.BooleanField(default=True, help_text=_('Eligibility verified by the college.'))
    category = models.ForeignKey('StudentCategory', on_delete=models.SET_NULL, null=True, blank=True, related_name='applications')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Admission Application')
        verbose_name_plural = _('Admission Applications')
        ordering = ['college', 'program', '-marks_obtained', 'created_at']

    def __str__(self):
        return f"{self.applicant_name} -> {self.college.code} / {self.program.code} ({self.status})"

    def save(self, *args, **kwargs):
        import secrets
        if not self.tracking_code:
            self.tracking_code = 'AP' + secrets.token_hex(4).upper()
        super().save(*args, **kwargs)
        if not self.challan_no and self.fee_amount:
            type(self).objects.filter(pk=self.pk).update(challan_no=f'CH-{self.college_id:03d}-{self.pk:06d}')
            self.challan_no = f'CH-{self.college_id:03d}-{self.pk:06d}'

    @property
    def merit(self):
        """Merit percentage (0-100) from the qualifying exam."""
        return round(100.0 * self.marks_obtained / self.marks_total, 2) if self.marks_total else 0.0

    def clean(self):
        super().clean()
        if self.marks_total and self.marks_obtained > self.marks_total:
            raise ValidationError({'marks_obtained': _('Obtained marks cannot exceed total marks.')})
        if self.college_id and self.program_id and not CollegeProgram.objects.filter(
                college=self.college, program=self.program, is_active=True).exists():
            raise ValidationError({'program': _('This college is not affiliated to offer the selected program.')})


class Notice(models.Model):
    """Notice Board entry published by the university (all colleges) or by one college."""
    college = models.ForeignKey(College, on_delete=models.CASCADE, null=True, blank=True, related_name='notices',
                                help_text=_('Empty = visible to every affiliated college.'))
    title = models.CharField(max_length=200)
    body = models.TextField()
    audience = models.CharField(max_length=20, default='ALL',
                                choices=[('ALL', 'Everyone'), ('STAFF', 'College admins & teachers'),
                                         ('STUDENTS', 'Students')])
    posted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')
    is_published = models.BooleanField(default=True)
    expires_on = models.DateField(null=True, blank=True, help_text=_('Hidden from readers after this date.'))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class AttendanceSession(models.Model):
    """One lecture of one course offering. Once created (submitted) it is final."""
    offering = models.ForeignKey(CourseOffering, on_delete=models.CASCADE, related_name='attendance_sessions')
    date = models.DateField()
    lecture = models.CharField(max_length=60, blank=True, default='Lecture 1')
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-submitted_at']
        constraints = [models.UniqueConstraint(fields=['offering', 'date', 'lecture'], name='uniq_att_lecture')]

    def __str__(self):
        return f"{self.offering_id} {self.date} {self.lecture}"


class AttendanceEntry(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'P', _('Present')
        ABSENT = 'A', _('Absent')
        LEAVE = 'L', _('Leave')

    session = models.ForeignKey(AttendanceSession, on_delete=models.CASCADE, related_name='entries')
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='attendance_entries')
    status = models.CharField(max_length=1, choices=Status.choices, default=Status.PRESENT)
    remark = models.CharField(max_length=200, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['session', 'student'], name='uniq_att_entry')]


class CustomField(models.Model):
    """Extra data field defined by the university (all colleges) or one affiliated college."""
    class Entity(models.TextChoices):
        STUDENT = 'STUDENT', _('Student')
        TEACHER = 'TEACHER', _('Teacher')

    class Kind(models.TextChoices):
        TEXT = 'TEXT', _('Text')
        NUMBER = 'NUMBER', _('Number')
        DATE = 'DATE', _('Date')
        CHOICE = 'CHOICE', _('Choice')

    college = models.ForeignKey(College, on_delete=models.CASCADE, null=True, blank=True, related_name='custom_fields',
                                help_text=_('Empty = applies to every affiliated college.'))
    entity = models.CharField(max_length=10, choices=Entity.choices, default=Entity.STUDENT)
    label = models.CharField(max_length=80)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.TEXT)
    choices = models.CharField(max_length=300, blank=True, help_text=_('Comma-separated options for Choice fields.'))
    required = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['entity', 'label']

    def __str__(self):
        return f"{self.get_entity_display()}: {self.label}"


from .storage import get_private_storage  # noqa: E402


class ApplicationDocument(models.Model):
    """Scanned document uploaded for an admission application (CNIC, certificates, photo)."""
    class Kind(models.TextChoices):
        CNIC = 'CNIC', _('CNIC / B-Form')
        MATRIC = 'MATRIC', _('Matric certificate')
        INTER = 'INTER', _('Intermediate certificate')
        PHOTO = 'PHOTO', _('Photograph')
        OTHER = 'OTHER', _('Other')

    application = models.ForeignKey(AdmissionApplication, on_delete=models.CASCADE, related_name='documents')
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.OTHER)
    file = models.FileField(storage=get_private_storage, upload_to='admissions/%Y/%m/')
    original_name = models.CharField(max_length=120)
    content_type = models.CharField(max_length=40)
    size = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['uploaded_at']


class NoticeAttachment(models.Model):
    notice = models.ForeignKey(Notice, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(storage=get_private_storage, upload_to='notices/%Y/%m/')
    original_name = models.CharField(max_length=120)
    content_type = models.CharField(max_length=40)
    size = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['uploaded_at']


class NoticeRead(models.Model):
    """Read receipt: one row per (notice, user)."""
    notice = models.ForeignKey(Notice, on_delete=models.CASCADE, related_name='reads')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['notice', 'user'], name='uniq_notice_read')]


class AttendanceCorrection(models.Model):
    """Teacher asks to change one student's status in a submitted lecture; the college admin decides."""
    class Status(models.TextChoices):
        PENDING = 'PENDING', _('Pending')
        APPROVED = 'APPROVED', _('Approved')
        REJECTED = 'REJECTED', _('Rejected')

    entry = models.ForeignKey(AttendanceEntry, on_delete=models.CASCADE, related_name='corrections')
    new_status = models.CharField(max_length=1, choices=AttendanceEntry.Status.choices)
    reason = models.CharField(max_length=255)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+')
    requested_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-requested_at']

from .models_lms import (  # noqa: E402,F401
    SystemSetting, StudentCategory, ExamRoom, DateSheetEntry, FeeHead, FeeStructure, DegreeApplication,
    EnrollmentApplication, CourseEvaluation, GraduateSurvey,
)
