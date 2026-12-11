"""JSON API (bootstrap + actions) and the frontend page server."""
import json
from pathlib import Path

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from apps.exams import actions, bootstrap

ROLE_FOLDER = {'UNIVERSITY_ADMIN': 'super_admin', 'COLLEGE_ADMIN': 'college_admin',
               'TEACHER': 'teacher', 'STUDENT': 'student'}
FOLDER_ROLE = {v: k for k, v in ROLE_FOLDER.items()}
ATTENDANCE_PAGES = {'attendance.html', 'attendance_monitoring.html', 'attendance_records.html',
                    'attendance_summary.html'}


def _unauth():
    return JsonResponse({'authenticated': False, 'error': 'Authentication required.'}, status=401)


@require_GET
@ensure_csrf_cookie
def api_me(request):
    u = request.user
    if not u.is_authenticated:
        return _unauth()
    return JsonResponse({'authenticated': True, 'username': u.username, 'role': u.role,
                         'folder': ROLE_FOLDER.get(u.role, ''), 'name': u.get_full_name() or u.username,
                         'college': u.college_code, 'email': u.email,
                         'photo': u.profile_photo.url if u.profile_photo else '',
                         'email_verified': u.email_verified})


@require_GET
def api_bootstrap(request):
    if not request.user.is_authenticated:
        return _unauth()
    return JsonResponse(bootstrap.build(request.user))


@require_POST
def api_action(request):
    if not request.user.is_authenticated:
        return _unauth()
    try:
        body = json.loads(request.body.decode('utf-8') or '{}')
    except ValueError:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON.'}, status=400)
    name = body.pop('action', '')
    try:
        res = actions.dispatch(request.user, name, body, request=request)
    except actions.ActionError as e:
        return JsonResponse({'ok': False, 'error': str(e)}, status=e.status)
    except (KeyError, ValueError, TypeError) as e:
        return JsonResponse({'ok': False, 'error': f'Invalid request: {e}'}, status=400)
    return JsonResponse(dict(res, ok=True))


@require_POST
def api_password(request):
    from django.contrib.auth import update_session_auth_hash
    from django.contrib.auth.password_validation import validate_password
    from django.core.exceptions import ValidationError
    if not request.user.is_authenticated:
        return _unauth()
    try:
        b = json.loads(request.body.decode('utf-8') or '{}')
    except ValueError:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON.'}, status=400)
    u = request.user
    if not u.check_password(b.get('current', '')):
        return JsonResponse({'ok': False, 'error': 'Your current password is incorrect.'}, status=400)
    if b.get('new') != b.get('confirm'):
        return JsonResponse({'ok': False, 'error': 'New passwords do not match.'}, status=400)
    try:
        validate_password(b.get('new', ''), u)
    except ValidationError as e:
        return JsonResponse({'ok': False, 'errors': list(e.messages)}, status=400)
    u.set_password(b['new'])
    u.save(update_fields=['password'])
    update_session_auth_hash(request, u)
    actions.S.audit(u, 'Changed password', 'Profile', u.username)
    return JsonResponse({'ok': True})


@ensure_csrf_cookie
def frontend_page(request, folder, page):
    """Serve a frontend template for the logged-in user's portal only."""
    if folder == 'documents':
        if not request.user.is_authenticated:
            return redirect(f'/login/?next={request.path}')
        return render(request, f'documents/{page}')
    if folder not in FOLDER_ROLE or not page.endswith('.html') or page in ATTENDANCE_PAGES:
        raise Http404()
    if not request.user.is_authenticated:
        return redirect(f'/login/?next={request.path}')
    if request.user.role != FOLDER_ROLE[folder]:
        raise PermissionDenied('Access Denied: this page belongs to a different portal.')
    try:
        return render(request, f'{folder}/{page}')
    except Exception as e:  # TemplateDoesNotExist
        if e.__class__.__name__ == 'TemplateDoesNotExist':
            raise Http404()
        raise
