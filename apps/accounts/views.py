"""
Authentication views and protected portal entrypoints for UPR Examination & LMS.
"""

import json
from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie

from apps.accounts.decorators import (
    university_admin_required,
    assistant_controller_required,
    college_admin_required,
    teacher_required,
    student_required,
)
from apps.accounts.photos import PhotoError, photo_url, process_profile_photo


def csrf_failure(request, reason=''):
    """Friendly replacement for Django's raw 403 page.

    A CSRF failure almost always means the page was open for a long time, came from
    the browser cache/back button, or the browser holds an old cookie. Send the
    person back to a freshly rendered login page instead of a dead-end error.
    """
    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json':
        return JsonResponse({'success': False, 'error': 'Your session expired. Reload the page and try again.'}, status=403)
    try:
        messages.error(request, 'Your page was out of date. Please sign in again.')
    except Exception:
        pass
    return redirect('accounts:login')


@method_decorator(never_cache, name='dispatch')
@method_decorator(ensure_csrf_cookie, name='dispatch')
class LoginView(View):
    """
    Renders the unified login page and handles credential verification for all four portals.
    Supports both traditional form POST and modern AJAX/JSON fetch submissions.
    """
    template_name = 'login.html'

    def get(self, request, *args, **kwargs):
        # If user is already authenticated, redirect straight to their dashboard
        if request.user.is_authenticated:
            return redirect(request.user.get_portal_dashboard_url())
        portal_roles = {'super_admin', 'assistant_controller', 'college_admin', 'teacher', 'student'}
        portal = request.GET.get('portal', 'super_admin')
        return render(request, self.template_name, {
            'portal_role': portal if portal in portal_roles else '',
        })

    def post(self, request, *args, **kwargs):
        # Extract credentials from either JSON payload or standard form data
        is_json = request.content_type == 'application/json'
        if is_json:
            try:
                data = json.loads(request.body.decode('utf-8'))
            except (ValueError, TypeError):
                data = {}
            username = data.get('username', '').strip()
            password = data.get('password', '')
            remember = data.get('remember', False)
            requested_portal = str(data.get('portal_role', '')).strip()
        else:
            username = request.POST.get('username', '').strip()
            password = request.POST.get('password', '')
            remember = request.POST.get('remember') in ('on', 'true', '1')
            requested_portal = request.POST.get('portal_role', '').strip()

        # Fallback check if inputs used 'uname' instead of 'username'
        if not username and not is_json:
            username = request.POST.get('uname', '').strip()

        if not username or not password:
            error_msg = "Please provide both username/email/roll number and password."
            if is_json or request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': error_msg}, status=400)
            messages.error(request, error_msg)
            return render(request, self.template_name, {
                'error': error_msg, 'uname': username, 'portal_role': requested_portal,
            })

        # Authenticate via custom backend
        user = authenticate(request, username=username, password=password)

        if user is not None:
            portal_roles = {
                'super_admin': 'UNIVERSITY_ADMIN',
                'assistant_controller': 'ASSISTANT_CONTROLLER',
                'college_admin': 'COLLEGE_ADMIN',
                'teacher': 'TEACHER',
                'student': 'STUDENT',
            }
            expected_role = portal_roles.get(requested_portal)
            if expected_role and user.role != expected_role:
                error_msg = 'These credentials are not authorized for the selected portal. Choose the portal assigned to your account.'
                if is_json or request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({'success': False, 'error': error_msg}, status=403)
                messages.error(request, error_msg)
                return render(request, self.template_name, {
                    'error': error_msg,
                    'uname': username,
                    'portal_role': requested_portal,
                })

            if not user.is_active:
                error_msg = "Your account is currently disabled. Please contact the university administrator."
                if is_json or request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({'success': False, 'error': error_msg}, status=403)
                messages.error(request, error_msg)
                return render(request, self.template_name, {
                    'error': error_msg, 'uname': username, 'portal_role': requested_portal,
                })

            # Establish Django session
            auth_login(request, user)

            # Session expiry handling
            if not remember:
                request.session.set_expiry(0)  # Session expires on browser close
            else:
                request.session.set_expiry(1209600)  # 2 weeks default

            # Determine redirect destination
            # Always enter the dashboard assigned to the authenticated account role.
            redirect_url = user.get_portal_dashboard_url()

            if is_json or request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'redirect_url': redirect_url,
                    'user': {
                        'username': user.username,
                        'role': user.role,
                        'name': user.get_full_name() or user.username,
                    }
                })

            return redirect(redirect_url)

        # Invalid credentials
        error_msg = "Invalid username or password. Please verify your credentials and try again."
        if is_json or request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': error_msg}, status=401)

        messages.error(request, error_msg)
        return render(request, self.template_name, {
            'error': error_msg, 'uname': username, 'portal_role': requested_portal,
        })


@method_decorator(csrf_exempt, name='dispatch')
class LogoutView(View):
    """
    Clears the user session and redirects to the login screen.
    """
    def _login_url_for_user(self, user):
        portal = {
            'UNIVERSITY_ADMIN': 'super_admin',
            'ASSISTANT_CONTROLLER': 'assistant_controller',
            'COLLEGE_ADMIN': 'college_admin',
            'TEACHER': 'teacher',
            'STUDENT': 'student',
        }.get(getattr(user, 'role', ''))
        return '/login/' + (f'?portal={portal}' if portal else '')

    def get(self, request, *args, **kwargs):
        login_url = self._login_url_for_user(request.user)
        auth_logout(request)
        return redirect(login_url)

    def post(self, request, *args, **kwargs):
        login_url = self._login_url_for_user(request.user)
        auth_logout(request)
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'redirect_url': login_url})
        return redirect(login_url)


class RoleRedirectView(View):
    """
    Directs authenticated users to their authorized portal dashboard.
    """
    def get(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        return redirect(request.user.get_portal_dashboard_url())


def profile_page(request):
    if not request.user.is_authenticated:
        return redirect(f'/login/?next={request.path}')
    return render(request, 'profile.html')


def api_profile(request):
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'Authentication required.'}, status=401)
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'POST is required.'}, status=405)

    user = request.user
    first_name = request.POST.get('first_name', '').strip()
    last_name = request.POST.get('last_name', '').strip()
    email = request.POST.get('email', '').strip()
    if not first_name:
        return JsonResponse({'ok': False, 'error': 'First name is required.'}, status=400)
    if len(first_name) > 150 or len(last_name) > 150:
        return JsonResponse({'ok': False, 'error': 'Names must be 150 characters or fewer.'}, status=400)
    if not email:
        return JsonResponse({'ok': False, 'error': 'A Gmail address is required.'}, status=400)
    from apps.accounts.email_verification import EmailAddressError, validate_google_email
    try:
        email = validate_google_email(email)
    except EmailAddressError as exc:
        return JsonResponse({'ok': False, 'error': str(exc)}, status=400)
    if user.__class__.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
        return JsonResponse({'ok': False, 'error': 'That email address is already in use.'}, status=400)

    photo = request.FILES.get('photo')
    if photo:
        try:
            photo = process_profile_photo(photo, user.username)
        except PhotoError as exc:
            return JsonResponse({'ok': False, 'error': str(exc)}, status=400)

    old_photo = user.profile_photo
    user.first_name = first_name
    user.last_name = last_name
    update_fields = ['first_name', 'last_name']
    if photo:
        user.profile_photo = photo
        update_fields.append('profile_photo')
    elif request.POST.get('remove_photo') == '1':
        user.profile_photo = ''
        update_fields.append('profile_photo')
    user.save(update_fields=update_fields)

    if (photo or request.POST.get('remove_photo') == '1') and old_photo:
        old_photo.delete(save=False)

    email_changed = user.email.casefold() != email.casefold()
    user.email = email
    if email_changed:
        user.email_verified = False
    user.save(update_fields=['email', 'email_verified'])

    from apps.exams.services import audit
    audit(user, 'Updated own profile', 'Profile', user.username)
    email_message = 'Email updated. Gmail address format was checked; the specific inbox was not verified.'
    return JsonResponse({
        'ok': True,
        'message': f'Profile updated. {email_message}',
        'name': user.get_full_name() or user.username,
        'email': user.email,
        'email_verified': user.email_verified,
        'photo': photo_url(user),
    })


def api_profile_photo(request):
    """Upload, replace or remove the signed-in user's own profile photo (students included)."""
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'Authentication required.'}, status=401)
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'POST is required.'}, status=405)

    user = request.user
    upload = request.FILES.get('photo')
    remove = request.POST.get('remove') == '1'
    if not upload and not remove:
        return JsonResponse({'ok': False, 'error': 'Choose a photo to upload.'}, status=400)

    old_name = user.profile_photo.name if user.profile_photo else ''
    storage = user.profile_photo.storage
    if upload:
        try:
            processed = process_profile_photo(upload, user.username)
        except PhotoError as exc:
            return JsonResponse({'ok': False, 'error': str(exc)}, status=400)
        user.profile_photo.save(processed.name, processed, save=False)
    else:
        user.profile_photo = ''
    user.save(update_fields=['profile_photo'])
    if old_name and old_name != (user.profile_photo.name if user.profile_photo else ''):
        try:
            storage.delete(old_name)
        except OSError:
            pass

    from apps.exams.services import audit
    audit(user, 'Updated profile photo' if upload else 'Removed profile photo', 'Profile', user.username)
    return JsonResponse({
        'ok': True,
        'message': 'Photo updated.' if upload else 'Photo removed.',
        'photo': photo_url(user),
    })


# ------------------------------------------------------------------------------
# Protected Portal Dashboard Views
# ------------------------------------------------------------------------------
# The portal dashboards are served by the frontend page router at
# /templates/<portal>/dashboard.html. These legacy URLs keep their server-side
# role check and then forward to the canonical page.

@university_admin_required()
def university_admin_dashboard(request):
    return redirect('/templates/super_admin/dashboard.html')


@assistant_controller_required
def assistant_controller_dashboard(request):
    return redirect('/templates/assistant_controller/dashboard.html')


@college_admin_required
def college_admin_dashboard(request):
    return redirect('/templates/college_admin/dashboard.html')


@teacher_required
def teacher_dashboard(request):
    return redirect('/templates/teacher/dashboard.html')


@student_required
def student_dashboard(request):
    return redirect('/templates/student/dashboard.html')
