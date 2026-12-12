"""JSON API (bootstrap + actions) and the frontend page server."""
import csv
import json
from pathlib import Path

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from apps.accounts.photos import photo_url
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
    from apps.academics.models import College
    camp = request.session.get('upr_campus', '') if u.role == 'UNIVERSITY_ADMIN' else ''
    code = u.college_code or camp
    cname = College.objects.filter(code=code).values_list('name', flat=True).first() if code else ''
    if u.role == 'STUDENT' and not cname:
        sp = getattr(u, 'student_profile', None)
        cname = sp.college.name if sp else ''
    return JsonResponse({'authenticated': True, 'username': u.username, 'role': u.role,
                         'folder': ROLE_FOLDER.get(u.role, ''), 'name': u.get_full_name() or u.username,
                         'college': u.college_code, 'collegeName': cname, 'email': u.email,
                         'photo': photo_url(u),
                         'email_verified': u.email_verified})


@require_GET
def api_bootstrap(request):
    if not request.user.is_authenticated:
        return _unauth()
    return JsonResponse(bootstrap.build(request.user, request.session.get('upr_campus', '')))


def _safe_cell(v):
    """Neutralise spreadsheet formula injection in exported CSV cells."""
    v = '' if v is None else str(v)
    return "'" + v if v[:1] in ('=', '+', '-', '@', '\t', '\r') else v


@require_GET
def api_export(request, kind):
    """CSV exports. Rows come from bootstrap.build(), so they carry the same role/college scoping as the API."""
    if not request.user.is_authenticated:
        return _unauth()
    if request.user.role not in ('UNIVERSITY_ADMIN', 'COLLEGE_ADMIN'):
        raise PermissionDenied
    d = bootstrap.build(request.user, request.session.get('upr_campus', ''))
    if kind == 'admissions':
        head = ['College', 'Program', 'Session', 'Merit Rank', 'Applicant', 'Father', 'CNIC', 'Marks', 'Total', 'Merit %', 'Status', 'Roll No.']
        rows, rank = [], {}
        for a in sorted(d['admissions'], key=lambda a: (a['collegeId'], a['progId'], a['session'], -a['merit'])):
            k = (a['collegeId'], a['progId'], a['session'])
            rank[k] = rank.get(k, 0) + 1
            rows.append([a['college'], a['program'], a['session'], rank[k], a['name'], a['father'], a['cnic'],
                         a['obt'], a['total'], a['merit'], a['status'], a['roll']])
    elif kind == 'attendance':
        head = ['College', 'Course', 'Title', 'Date', 'Lecture', 'Total', 'Present', 'Absent', 'Leave']
        rows = [[a['college'], a['code'], a['title'], a['date'], a['lecture'], a['total'], a['present'], a['absent'], a['leave']]
                for a in d['attRecords']]
    elif kind == 'shortage':
        head = ['College', 'Roll No.', 'Student', 'Course', 'Title', 'Lectures Held', 'Present', 'Attendance %']
        rows = [[a['college'], a['roll'], a['name'], a['code'], a['title'], a['held'], a['present'], a['pct']] for a in d['attShort']]
    elif kind in ('students', 'teachers'):
        ent = 'STUDENT' if kind == 'students' else 'TEACHER'
        cf = [f for f in d['customFields'] if f['entity'] == ent and f['status'] == 'Active']
        if kind == 'students':
            head = ['College', 'Roll No.', 'Registration No.', 'Name', 'Father', 'Program', 'Semester', 'Status'] + [f['label'] for f in cf]
            rows = [[r['college'], r['roll'], r['reg'], r['name'], r['father'], r['program'], r['sem'], r['status']] +
                    [(r.get('custom') or {}).get(str(f['id']), '') for f in cf] for r in d['students']]
        else:
            head = ['College', 'Teacher ID', 'Name', 'Email', 'Department', 'Designation', 'Joined', 'Status'] + [f['label'] for f in cf]
            rows = [[r['college'], r['id'], r['name'], r['email'], r['dept'], r['desig'], r['joined'], r['status']] +
                    [(r.get('custom') or {}).get(str(f['id']), '') for f in cf] for r in d['teachers']]
    else:
        raise Http404()
    resp = HttpResponse(content_type='text/csv; charset=utf-8')
    resp['Content-Disposition'] = f'attachment; filename="{kind}.csv"'
    w = csv.writer(resp)
    w.writerow(head)
    for r in rows:
        w.writerow([_safe_cell(c) for c in r])
    return resp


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
    if folder not in FOLDER_ROLE or not page.endswith('.html'):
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
