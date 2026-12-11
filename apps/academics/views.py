"""
Views for Student Management, Course Registration, and Student Portal Pages.
"""

import json
from apps.accounts.photos import photo_url
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import JsonResponse, HttpResponseRedirect
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy, reverse
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView

from apps.accounts.decorators import (
    role_required,
    university_admin_required,
    college_admin_required,
    student_required,
)
from apps.accounts.mixins import (
    RoleRequiredMixin,
    CollegeDataIsolationMixin,
    StudentRequiredMixin,
)
from apps.accounts.models import Role
from apps.academics.forms import (
    StudentCreateForm,
    StudentUpdateForm,
    CourseRegistrationForm,
)
from apps.academics.models import (
    College,
    Program,
    AcademicSession,
    Semester,
    CourseOffering,
    StudentProfile,
    StudentEnrollment,
)

User = get_user_model()


def _working_college(request):
    """Affiliated college a university-level user selected in the portal ('' = all colleges)."""
    if not request.user.is_university_level:
        return ''
    return str(request.session.get('upr_campus') or '').strip().upper()


def _enforce_working_college(request, college_code):
    """With a working college selected, student changes may only touch that college."""
    campus = _working_college(request)
    if campus and college_code != campus:
        raise PermissionDenied(
            f"You are working inside {campus}; this student belongs to {college_code}. "
            "Switch the working college before changing it.")


# ==============================================================================
# Part A: Student Management Views (University Admin & College Admin)
# ==============================================================================

class StudentListView(RoleRequiredMixin, View):
    """
    Lists students with search, filtering, and college-level data isolation.
    College Admin sees only their college; University Admin can access all colleges.
    """
    allowed_roles = (Role.UNIVERSITY_ADMIN, Role.ASSISTANT_CONTROLLER, Role.COLLEGE_ADMIN)
    template_name = 'college_admin/students.html'

    def get_queryset(self):
        user = self.request.user
        qs = StudentProfile.objects.select_related(
            'user', 'college', 'program', 'admission_session', 'current_semester'
        ).all()

        # College data isolation: enforce college_code filter for College Admin
        if user.is_college_admin:
            if not user.college_code:
                return qs.none()
            qs = qs.filter(college__code=user.college_code)
        elif user.is_university_level:
            # University-level users can filter by college query param if provided; a college
            # selected in the portal always wins.
            college_code = _working_college(self.request) or self.request.GET.get('college')
            if college_code:
                qs = qs.filter(college__code=college_code)

        # Search parameter (roll number, registration number, student name, father name)
        search_query = self.request.GET.get('q') or self.request.GET.get('search')
        if search_query:
            search_query = search_query.strip()
            qs = qs.filter(
                Q(roll_number__icontains=search_query) |
                Q(registration_number__icontains=search_query) |
                Q(user__first_name__icontains=search_query) |
                Q(user__last_name__icontains=search_query) |
                Q(father_name__icontains=search_query)
            )

        # Program filter
        program_code = self.request.GET.get('program')
        if program_code:
            qs = qs.filter(program__code=program_code)

        # Semester filter
        semester_num = self.request.GET.get('semester') or self.request.GET.get('sem')
        if semester_num and semester_num.isdigit():
            qs = qs.filter(current_semester__number=int(semester_num))

        # Status filter
        status = self.request.GET.get('status')
        if status:
            qs = qs.filter(status=status)

        return qs.order_by('roll_number')

    def get(self, request, *args, **kwargs):
        students = self.get_queryset()

        # Format students into JSON structure for UI integration
        student_rows = []
        for s in students:
            student_rows.append({
                'id': s.id,
                'roll': s.roll_number,
                'reg': s.registration_number or '—',
                'name': s.user.get_full_name() or s.user.username,
                'father': s.father_name,
                'collegeId': s.college.code,
                'college': s.college.name,
                'progId': s.program.code,
                'program': s.program.name,
                'disc': s.program.discipline or '—',
                'sem': s.current_semester.number if s.current_semester else 1,
                'session': s.admission_session.name if s.admission_session else '—',
                'status': 'Active' if s.status == StudentProfile.Status.ACTIVE else 'Inactive',
                'regStatus': 'Registered' if s.course_enrollments.filter(is_active=True).exists() else 'Pending',
                'pk': s.id,
                'photo': photo_url(s.user),
                'custom': s.custom_data or {},
            })

        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
            return JsonResponse({'success': True, 'count': len(student_rows), 'students': student_rows})

        user_college_code = request.user.college_code if request.user.is_college_admin else ''
        return render(request, self.template_name, {
            'students': students,
            'server_students_json': json.dumps(student_rows),
            'user_college_code': user_college_code,
            'is_college_admin': request.user.is_college_admin,
            'is_super_admin': request.user.is_university_admin,
        })


class StudentCreateView(RoleRequiredMixin, View):
    """
    Creates a new student account and academic profile.
    For College Admin, enforces their own college server-side.
    """
    allowed_roles = (Role.UNIVERSITY_ADMIN, Role.COLLEGE_ADMIN)
    template_name = 'college_admin/student_form.html'

    def get(self, request, *args, **kwargs):
        form = StudentCreateForm(requesting_user=request.user)
        return render(request, self.template_name, {'form': form, 'title': 'Register New Student'})

    def post(self, request, *args, **kwargs):
        form = StudentCreateForm(request.POST, request.FILES, requesting_user=request.user)
        if form.is_valid():
            _enforce_working_college(request, form.cleaned_data['college'].code)
            profile = form.save()
            messages.success(request, f"Student '{profile.roll_number}' successfully registered.")
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f"Student {profile.roll_number} created successfully.",
                    'student_id': profile.id,
                })
            return redirect('academics:student_list')

        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'errors': form.errors}, status=400)

        return render(request, self.template_name, {'form': form, 'title': 'Register New Student'})


class StudentDetailView(RoleRequiredMixin, View):
    """
    Displays full details of a single student.
    Enforces college data isolation for College Admin and ownership check for Students.
    """
    allowed_roles = (Role.UNIVERSITY_ADMIN, Role.ASSISTANT_CONTROLLER, Role.COLLEGE_ADMIN, Role.STUDENT)

    def get(self, request, pk, *args, **kwargs):
        student = get_object_or_404(
            StudentProfile.objects.select_related('user', 'college', 'program', 'current_semester'),
            pk=pk
        )
        if request.user.is_university_level:
            _enforce_working_college(request, student.college.code)

        # Security check: College Admin can only view their own college's students
        if request.user.is_college_admin and student.college.code != request.user.college_code:
            raise PermissionDenied("Access Denied: You cannot view records of students from another college.")

        # Security check: Student can only view their own record
        if request.user.is_student and student.user_id != request.user.id:
            raise PermissionDenied("Access Denied: You cannot view another student's record.")

        enrollments = student.course_enrollments.select_related('course_offering__course', 'course_offering__teacher')

        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
            return JsonResponse({
                'success': True,
                'student': {
                    'id': student.id,
                    'name': student.user.get_full_name() or student.user.username,
                    'email': student.user.email,
                    'father_name': student.father_name,
                    'roll_number': student.roll_number,
                    'registration_number': student.registration_number,
                    'college': student.college.name,
                    'college_code': student.college.code,
                    'program': student.program.name,
                    'program_code': student.program.code,
                    'semester': student.current_semester.number if student.current_semester else None,
                    'status': student.status,
                    'enrollment_count': enrollments.count(),
                }
            })

        return render(request, 'college_admin/student_detail.html', {
            'student': student,
            'enrollments': enrollments,
        })


class StudentUpdateView(RoleRequiredMixin, View):
    """
    Edits an existing student's record.
    College Admin cannot alter college or edit students outside their college.
    """
    allowed_roles = (Role.UNIVERSITY_ADMIN, Role.COLLEGE_ADMIN)
    template_name = 'college_admin/student_form.html'

    def get_student(self, pk):
        student = get_object_or_404(StudentProfile, pk=pk)
        _enforce_working_college(self.request, student.college.code)
        if self.request.user.is_college_admin and student.college.code != self.request.user.college_code:
            raise PermissionDenied("Access Denied: You cannot edit records of students belonging to another college.")
        return student

    def get(self, request, pk, *args, **kwargs):
        student = self.get_student(pk)
        form = StudentUpdateForm(instance=student, requesting_user=request.user)
        return render(request, self.template_name, {
            'form': form,
            'student': student,
            'title': f"Edit Student — {student.roll_number}"
        })

    def post(self, request, pk, *args, **kwargs):
        student = self.get_student(pk)
        form = StudentUpdateForm(request.POST, request.FILES, instance=student, requesting_user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f"Student '{student.roll_number}' updated successfully.")
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': 'Student updated successfully.'})
            return redirect('academics:student_list')

        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'errors': form.errors}, status=400)

        return render(request, self.template_name, {
            'form': form,
            'student': student,
            'title': f"Edit Student — {student.roll_number}"
        })


class StudentDeleteView(RoleRequiredMixin, View):
    """
    Deletes a student account.
    Restricted strictly to UNIVERSITY_ADMIN. College Admins are forbidden from deleting students.
    """
    allowed_roles = (Role.UNIVERSITY_ADMIN,)

    def post(self, request, pk, *args, **kwargs):
        if not request.user.is_university_admin:
            raise PermissionDenied("Access Denied: College Admins are not permitted to delete student records.")

        student = get_object_or_404(StudentProfile, pk=pk)
        _enforce_working_college(request, student.college.code)
        user = student.user
        roll_number = student.roll_number
        student.delete()
        user.delete()

        messages.success(request, f"Student '{roll_number}' successfully removed.")
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'message': f"Student {roll_number} deleted."})
        return redirect('academics:student_list')


# ==============================================================================
# Part B: Student Portal Views (Course Registration, Courses, Dashboard)
# ==============================================================================

class StudentDashboardView(StudentRequiredMixin, View):
    """
    Displays the authenticated student's dashboard with academic overview.
    """
    template_name = 'student/dashboard.html'

    def get(self, request, *args, **kwargs):
        student = getattr(request.user, 'student_profile', None)
        if not student:
            messages.warning(request, "No academic profile linked to this student account. Please contact your college administrator.")
            return render(request, self.template_name, {'student': None})

        # Fetch current session and enrollments
        active_session = AcademicSession.objects.filter(is_current=True).first() or student.admission_session
        enrollments = student.course_enrollments.filter(is_active=True).select_related(
            'course_offering__course', 'course_offering__teacher'
        )
        is_registered = enrollments.exists()

        context = {
            'student': student,
            'active_session': active_session,
            'enrollments': enrollments,
            'enrollment_count': enrollments.count(),
            'is_registered': is_registered,
        }
        return render(request, self.template_name, context)


class StudentCourseRegistrationView(StudentRequiredMixin, View):
    """
    Handles course registration for the authenticated student.
    Enforces college and program context server-side; prevents cross-college and duplicate enrollments.
    """
    template_name = 'student/registration.html'

    def get_student(self):
        return getattr(self.request.user, 'student_profile', None)

    def get(self, request, *args, **kwargs):
        student = self.get_student()
        if not student:
            messages.error(request, "Student profile not found. Please contact administration.")
            return redirect('accounts:student_dashboard')

        # Active academic session
        active_session = AcademicSession.objects.filter(is_current=True).first() or student.admission_session

        # Query available offerings belonging to student's college, program, and current semester
        available_offerings = CourseOffering.objects.filter(
            college=student.college,
            course__program=student.program,
            is_active=True
        ).select_related('course', 'teacher', 'semester', 'session')

        if student.current_semester:
            available_offerings = available_offerings.filter(semester=student.current_semester)

        # Already registered course offering IDs
        registered_offering_ids = set(
            student.course_enrollments.filter(is_active=True).values_list('course_offering_id', flat=True)
        )

        context = {
            'student': student,
            'active_session': active_session,
            'available_offerings': available_offerings,
            'registered_offering_ids': registered_offering_ids,
            'is_already_registered': bool(registered_offering_ids),
        }
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        student = self.get_student()
        if not student:
            raise PermissionDenied("Student profile not found.")

        # Accept selected course IDs from either form submission or JSON body
        if request.content_type == 'application/json':
            try:
                body = json.loads(request.body.decode('utf-8'))
            except (ValueError, TypeError):
                body = {}
            offering_ids = body.get('course_offerings', [])
            confirm_details = body.get('confirm_details', False)
        else:
            offering_ids = request.POST.getlist('course_offerings')
            confirm_details = request.POST.get('confirm_details') in ('on', 'true', '1')

        if not confirm_details:
            msg = "You must confirm that your academic details are reviewed before registration."
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': msg}, status=400)
            messages.error(request, msg)
            return self.get(request, *args, **kwargs)

        if not offering_ids:
            msg = "Please select at least one course to register."
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': msg}, status=400)
            messages.error(request, msg)
            return self.get(request, *args, **kwargs)

        # Validate offering IDs against model
        offerings = CourseOffering.objects.filter(id__in=offering_ids).select_related('college', 'course__program', 'semester')
        if len(offerings) != len(offering_ids):
            msg = "One or more selected courses are invalid or no longer offered."
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': msg}, status=400)
            messages.error(request, msg)
            return self.get(request, *args, **kwargs)

        # Server-side validation against cross-college registration and program mismatch
        for off in offerings:
            if off.college_id != student.college_id:
                raise PermissionDenied(
                    f"Security Violation: Course '{off.course.code}' belongs to college '{off.college.code}', "
                    f"not your college '{student.college.code}'."
                )
            if off.course.program_id != student.program_id:
                raise PermissionDenied(
                    f"Security Violation: Course '{off.course.code}' belongs to program '{off.course.program.code}', "
                    f"not your program '{student.program.code}'."
                )

        # Register courses (ignoring duplicates via get_or_create)
        newly_enrolled = 0
        for off in offerings:
            _, created = StudentEnrollment.objects.get_or_create(
                student=student,
                course_offering=off,
                defaults={'is_active': True}
            )
            if created:
                newly_enrolled += 1

        success_msg = f"Successfully registered for {len(offerings)} course(s)."
        messages.success(request, success_msg)

        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'message': success_msg, 'enrolled_count': len(offerings)})

        return redirect('academics:student_course_list')


class StudentCourseListView(StudentRequiredMixin, View):
    """
    Displays the registered courses for the authenticated student.
    """
    template_name = 'student/courses.html'

    def get(self, request, *args, **kwargs):
        student = getattr(request.user, 'student_profile', None)
        if not student:
            return render(request, self.template_name, {'enrollments': []})

        enrollments = student.course_enrollments.filter(is_active=True).select_related(
            'course_offering__course',
            'course_offering__teacher',
            'course_offering__semester',
            'course_offering__session'
        )

        return render(request, self.template_name, {
            'student': student,
            'enrollments': enrollments,
            'enrollment_count': enrollments.count(),
        })
