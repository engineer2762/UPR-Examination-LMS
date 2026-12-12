"""
Django Admin integration for Academic Structure models.
"""

from django.contrib import admin
from apps.academics.models import (
    College,
    Faculty,
    Department,
    AdmissionApplication,
    Notice,
    AcademicSession,
    Program,
    CollegeProgram,
    Semester,
    Course,
    CourseOffering,
    StudentProfile,
    StudentEnrollment,
)


@admin.register(College)
class CollegeAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'location', 'contact_number', 'email', 'is_active')
    list_filter = ('is_active', 'location')
    search_fields = ('code', 'name', 'location', 'email')
    ordering = ('name',)


@admin.register(AcademicSession)
class AcademicSessionAdmin(admin.ModelAdmin):
    list_display = ('name', 'academic_year', 'start_date', 'end_date', 'status', 'is_current')
    list_filter = ('status', 'is_current')
    search_fields = ('name', 'academic_year')
    ordering = ('-start_date', 'name')


class CollegeProgramInline(admin.TabularInline):
    model = CollegeProgram
    extra = 1


class SemesterInline(admin.TabularInline):
    model = Semester
    extra = 1


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'degree_type', 'duration_years', 'total_semesters', 'discipline', 'is_active')
    list_filter = ('degree_type', 'is_active', 'discipline')
    search_fields = ('code', 'name', 'discipline')
    inlines = [SemesterInline, CollegeProgramInline]
    ordering = ('name',)


@admin.register(CollegeProgram)
class CollegeProgramAdmin(admin.ModelAdmin):
    list_display = ('college', 'program', 'is_active', 'affiliation_date')
    list_filter = ('college', 'program', 'is_active')
    search_fields = ('college__code', 'college__name', 'program__code', 'program__name')


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ('program', 'number', 'title')
    list_filter = ('program',)
    search_fields = ('program__code', 'program__name', 'title')
    ordering = ('program', 'number')


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'title', 'program', 'semester', 'credit_hours', 'course_type', 'is_active')
    list_filter = ('program', 'course_type', 'is_active', 'semester__number')
    search_fields = ('code', 'title', 'program__code', 'program__name')
    ordering = ('program', 'semester', 'code')


class StudentEnrollmentInline(admin.TabularInline):
    model = StudentEnrollment
    extra = 0
    raw_id_fields = ('student',)


@admin.register(CourseOffering)
class CourseOfferingAdmin(admin.ModelAdmin):
    list_display = ('college', 'course', 'session', 'semester', 'teacher', 'section', 'is_active')
    list_filter = ('college', 'session', 'semester__number', 'is_active')
    search_fields = (
        'college__code', 'college__name', 'course__code', 'course__title',
        'teacher__username', 'teacher__first_name', 'teacher__last_name'
    )
    raw_id_fields = ('teacher',)
    inlines = [StudentEnrollmentInline]
    ordering = ('college', 'session', 'course')


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('roll_number', 'registration_number', 'user', 'college', 'program', 'current_semester', 'status')
    list_filter = ('college', 'program', 'status', 'admission_session')
    search_fields = (
        'roll_number', 'registration_number', 'father_name',
        'user__username', 'user__first_name', 'user__last_name', 'user__email'
    )
    raw_id_fields = ('user',)
    ordering = ('roll_number',)


@admin.register(StudentEnrollment)
class StudentEnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course_offering', 'is_active', 'enrolled_at')
    list_filter = ('is_active', 'course_offering__college', 'course_offering__session')
    search_fields = (
        'student__roll_number', 'student__user__username',
        'course_offering__course__code', 'course_offering__course__title'
    )
    raw_id_fields = ('student', 'course_offering')
    ordering = ('student', 'course_offering')


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'is_active')
    search_fields = ('code', 'name')


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'faculty', 'is_active')
    list_filter = ('faculty', 'is_active')
    search_fields = ('code', 'name')


@admin.register(AdmissionApplication)
class AdmissionApplicationAdmin(admin.ModelAdmin):
    list_display = ('applicant_name', 'college', 'program', 'session', 'marks_obtained', 'marks_total', 'status')
    list_filter = ('college', 'program', 'session', 'status')
    search_fields = ('applicant_name', 'father_name', 'cnic')
    raw_id_fields = ('student',)


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ('title', 'college', 'audience', 'is_published', 'created_at')
    list_filter = ('college', 'audience', 'is_published')


# ---- LMS-aligned college modules --------------------------------------------------------------
from .models_lms import (CourseEvaluation, DateSheetEntry, DegreeApplication, EnrollmentApplication, ExamRoom, FeeHead,  # noqa: E402
                         FeeStructure, GraduateSurvey, StudentCategory, SystemSetting)

for _m in (SystemSetting, StudentCategory, ExamRoom, DateSheetEntry, FeeHead, FeeStructure, DegreeApplication,
           EnrollmentApplication, CourseEvaluation, GraduateSurvey):
    admin.site.register(_m)
