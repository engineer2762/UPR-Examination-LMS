"""
URL routing for accounts and portal entrypoints.
"""

from django.urls import path
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy
from apps.accounts.forms import VerifiedEmailPasswordResetForm
from apps.accounts.views import (
    LoginView,
    LogoutView,
    RoleRedirectView,
    university_admin_dashboard,
    assistant_controller_dashboard,
    college_admin_dashboard,
    teacher_dashboard,
    student_dashboard,
    profile_page,
    api_profile,
    api_profile_photo,
)

app_name = 'accounts'

urlpatterns = [
    # Authentication
    path('login/', LoginView.as_view(), name='login'),
    path('password-reset/', auth_views.PasswordResetView.as_view(
        form_class=VerifiedEmailPasswordResetForm,
        template_name='registration/password_reset_form.html',
        email_template_name='registration/password_reset_email.html',
        subject_template_name='registration/password_reset_subject.txt',
        success_url=reverse_lazy('accounts:password_reset_done'),
    ), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='registration/password_reset_done.html',
    ), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='registration/password_reset_confirm.html',
        success_url=reverse_lazy('accounts:password_reset_complete'),
    ), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(
        template_name='registration/password_reset_complete.html',
    ), name='password_reset_complete'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('portal-redirect/', RoleRedirectView.as_view(), name='portal_redirect'),
    path('profile/', profile_page, name='profile'),
    path('api/profile/', api_profile, name='api_profile'),
    path('api/profile/photo/', api_profile_photo, name='api_profile_photo'),

    # Protected Portals
    path('portal/super-admin/dashboard/', university_admin_dashboard, name='super_admin_dashboard'),
    path('portal/assistant-controller/dashboard/', assistant_controller_dashboard, name='assistant_controller_dashboard'),
    path('portal/college-admin/dashboard/', college_admin_dashboard, name='college_admin_dashboard'),
    path('portal/teacher/dashboard/', teacher_dashboard, name='teacher_dashboard'),
    path('portal/student/dashboard/', student_dashboard, name='student_dashboard'),
]
