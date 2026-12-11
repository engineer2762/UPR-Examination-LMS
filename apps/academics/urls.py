"""
URL routing for Academics: Student Management and Course Registration.
"""

from django.urls import path
from apps.academics.views import (
    StudentListView,
    StudentCreateView,
    StudentDetailView,
    StudentUpdateView,
    StudentDeleteView,
    StudentDashboardView,
    StudentCourseRegistrationView,
    StudentCourseListView,
)

app_name = 'academics'

urlpatterns = [
    # Student Management (College Admin & University Admin)
    path('students/', StudentListView.as_view(), name='student_list'),
    path('students/create/', StudentCreateView.as_view(), name='student_create'),
    path('students/<int:pk>/', StudentDetailView.as_view(), name='student_detail'),
    path('students/<int:pk>/edit/', StudentUpdateView.as_view(), name='student_update'),
    path('students/<int:pk>/delete/', StudentDeleteView.as_view(), name='student_delete'),

    # Student Portal (Self-Service)
    path('student/dashboard/', StudentDashboardView.as_view(), name='student_dashboard'),
    path('student/registration/', StudentCourseRegistrationView.as_view(), name='student_course_registration'),
    path('student/courses/', StudentCourseListView.as_view(), name='student_course_list'),

    # Legacy / Relative HTML path aliases to match existing template links
    path('college_admin/students.html', StudentListView.as_view(), name='legacy_college_students'),
    path('student/dashboard.html', StudentDashboardView.as_view(), name='legacy_student_dashboard'),
    path('student/registration.html', StudentCourseRegistrationView.as_view(), name='legacy_student_registration'),
    path('student/courses.html', StudentCourseListView.as_view(), name='legacy_student_courses'),
]
