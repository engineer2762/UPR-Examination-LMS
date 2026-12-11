"""Public admission pages, secure file transfer, photo upload and bulk Excel import."""
import io
import json
import re
from datetime import date

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.academics.models import (
    AcademicSession, AdmissionApplication, ApplicationDocument, College, CollegeProgram, Notice, NoticeAttachment,
    Program, StudentProfile,
)
from apps.accounts.photos import PhotoError, process_profile_photo
from apps.exams import services as S
from apps.exams import student_admin as SAD
from apps.exams.uploads import UploadError, check_upload

CNIC_RE = re.compile(r'^\d{5}-?\d{7}-?\d$')
MAX_DOCS_PER_APPLICATION = 6
MAX_ATTACH_PER_NOTICE = 5
MAX_IMPORT_ROWS = 500
MAX_IMPORT_BYTES = 2 * 1024 * 1024


def _json_err(msg, status=400):
    return JsonResponse({'ok': False, 'error': msg}, status=status)


def _role(request):
    return request.user.role if request.user.is_authenticated else None


def _rate_limited(request, bucket):
    """Per-IP hourly limit for the public endpoints (REMOTE_ADDR only: X-Forwarded-For is spoofable)."""
    key = f'{bucket}:{request.META.get("REMOTE_ADDR", "?")}'
    n = cache.get(key, 0)
    if n >= settings.APPLY_RATE_LIMIT:
        return True
    cache.set(key, n + 1, 3600)
    return False


def _normalize_cnic(v):
    d = re.sub(r'\D', '', v or '')
    return f'{d[:5]}-{d[5:12]}-{d[12]}' if len(d) == 13 else ''


# ===================================================================== public: apply + status
def _apply_context():
    progs = {}
    for cp in CollegeProgram.objects.filter(is_active=True, college__is_active=True, program__is_active=True) \
            .select_related('college', 'program'):
        progs.setdefault(cp.college.code, []).append({'code': cp.program.code, 'name': cp.program.name})
    colleges = [{'code': c.code, 'name': c.name, 'fee': float(c.application_fee)}
                for c in College.objects.filter(is_active=True, code__in=progs.keys()).order_by('name')]
    sessions = list(AcademicSession.objects.order_by('-start_date').values_list('name', flat=True)[:4])
    return {'colleges': colleges, 'programs_json': json.dumps(progs), 'sessions': sessions}


@require_http_methods(['GET', 'POST'])
def apply_form(request):
    ctx = _apply_context()
    ctx['mode'] = 'form'
    if request.method == 'GET':
        return render(request, 'apply.html', ctx)
    ctx['values'] = request.POST
    if request.POST.get('website'):                       # honeypot: real people leave this empty
        return render(request, 'apply.html', dict(ctx, error='Submission rejected.'), status=400)
    if _rate_limited(request, 'apply'):
        return render(request, 'apply.html', dict(ctx, error='Too many applications from this connection. Try again later.'), status=429)
    P = request.POST
    try:
        name, father = P.get('name', '').strip(), P.get('father', '').strip()
        if not name or not father:
            raise ValueError('Your name and your father\'s name are required.')
        cnic = _normalize_cnic(P.get('cnic'))
        if not cnic:
            raise ValueError('Enter a valid 13-digit CNIC / B-Form number.')
        phone = re.sub(r'[^\d+ -]', '', P.get('phone', ''))[:30]
        if len(re.sub(r'\D', '', phone)) < 10:
            raise ValueError('Enter a valid phone number.')
        email = P.get('email', '').strip()
        if not email or not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
            raise ValueError('Enter a valid email address. It will be your Student Portal login.')
        college = College.objects.filter(code=P.get('college'), is_active=True).first()
        prog = Program.objects.filter(code=P.get('program'), is_active=True).first()
        sess = AcademicSession.objects.filter(name=P.get('session')).first()
        if not (college and prog and sess):
            raise ValueError('Choose a college, program and session.')
        if not CollegeProgram.objects.filter(college=college, program=prog, is_active=True).exists():
            raise ValueError(f'{college.name} is not affiliated to offer {prog.name}.')
        try:
            obt, tot = int(P.get('obt', '')), int(P.get('total') or 1100)
        except ValueError:
            raise ValueError('Marks must be whole numbers.')
        if tot <= 0 or tot > 5000 or obt < 0 or obt > tot:
            raise ValueError('Obtained marks must be between 0 and the total marks.')
        if AdmissionApplication.objects.filter(college=college, program=prog, session=sess, cnic=cnic).exists():
            raise ValueError('An application with this CNIC already exists for this program. Use "Check status".')
        files = []
        for field, kind in (('doc_cnic', 'CNIC'), ('doc_matric', 'MATRIC'), ('doc_cert', 'INTER')):
            f = request.FILES.get(field)
            if f:
                ctype, safe = check_upload(f)
                files.append((kind, f, ctype, safe))
        photo = request.FILES.get('doc_photo')
        if not photo:
            raise ValueError('A passport-size photograph is required. Please upload your photo.')
        processed = process_profile_photo(photo, 'applicant')
        files.append(('PHOTO', processed, 'image/jpeg', processed.name))
    except (ValueError, UploadError, PhotoError) as e:
        return render(request, 'apply.html', dict(ctx, error=str(e)), status=400)
    with transaction.atomic():
        a = AdmissionApplication(college=college, program=prog, session=sess, applicant_name=name[:150],
                                 father_name=father[:150], cnic=cnic, email=email, phone=phone, marks_obtained=obt,
                                 marks_total=tot, source='ONLINE', fee_amount=college.application_fee,
                                 fee_status='UNPAID' if college.application_fee else 'PAID',
                                 fee_paid_on=None if college.application_fee else date.today())
        a.full_clean(exclude=['student'])
        a.save()
        for kind, f, ctype, safe in files:
            d = ApplicationDocument(application=a, kind=kind, original_name=safe, content_type=ctype, size=f.size)
            d.file.save(safe, f, save=False)
            d.save()
    S.audit(None, 'Online admission application', 'Admissions', a.tracking_code, college=college.code)
    return render(request, 'apply.html', {'mode': 'done', 'app': a, 'college': college})


@require_http_methods(['GET', 'POST'])
def apply_status(request):
    if request.method == 'GET':
        return render(request, 'apply.html', {'mode': 'status'})
    if _rate_limited(request, 'applystatus'):
        return render(request, 'apply.html', {'mode': 'status', 'error': 'Too many lookups. Try again later.'}, status=429)
    code = request.POST.get('tracking', '').strip().upper()
    cnic = _normalize_cnic(request.POST.get('cnic'))
    a = AdmissionApplication.objects.select_related('college', 'program', 'session').filter(tracking_code=code, cnic=cnic).first() \
        if code and cnic else None
    if a is None:                                         # same message for wrong code / wrong CNIC: no enumeration
        return render(request, 'apply.html', {'mode': 'status', 'error': 'No application matches those details.'}, status=404)
    return render(request, 'apply.html', {'mode': 'result', 'app': a})


# ===================================================================== admission documents
def _own_app_or_403(request, app):
    r = _role(request)
    if r == 'UNIVERSITY_ADMIN':
        return
    if r == 'COLLEGE_ADMIN' and app.college.code == request.user.college_code:
        return
    raise PermissionDenied


def _send_file(f, name, ctype):
    resp = FileResponse(f.open('rb'), content_type=ctype, as_attachment=True, filename=name)
    resp['X-Content-Type-Options'] = 'nosniff'
    resp['Cache-Control'] = 'private, no-store'
    return resp


@require_POST
def api_admission_upload(request, pk):
    if _role(request) != 'COLLEGE_ADMIN':
        return _json_err('Only the college admin can attach documents.', 403)
    a = AdmissionApplication.objects.select_related('college').filter(pk=pk).first()
    if a is None:
        raise Http404
    _own_app_or_403(request, a)
    if a.status == 'ADMITTED':
        return _json_err('Documents of an admitted applicant cannot be changed.')
    if a.documents.count() >= MAX_DOCS_PER_APPLICATION:
        return _json_err(f'At most {MAX_DOCS_PER_APPLICATION} documents per application.')
    kind = request.POST.get('kind', 'OTHER')
    if kind not in dict(ApplicationDocument.Kind.choices):
        return _json_err('Invalid document type.')
    try:
        f = request.FILES.get('file')
        ctype, safe = check_upload(f)
    except UploadError as e:
        return _json_err(str(e))
    d = ApplicationDocument(application=a, kind=kind, original_name=safe, content_type=ctype, size=f.size)
    d.file.save(safe, f, save=False)
    d.save()
    S.audit(request.user, 'Uploaded application document', 'Admissions', a.applicant_name)
    return JsonResponse({'ok': True, 'message': 'Document uploaded.'})


@require_GET
def api_admission_document(request, pk):
    if not request.user.is_authenticated:
        return _json_err('Authentication required.', 401)
    d = ApplicationDocument.objects.select_related('application__college').filter(pk=pk).first()
    if d is None:
        raise Http404
    _own_app_or_403(request, d.application)
    return _send_file(d.file, d.original_name, d.content_type)


# ===================================================================== notice attachments
def notice_visible(user, n):
    if user.role in ('UNIVERSITY_ADMIN', 'ASSISTANT_CONTROLLER'):
        return True
    if n.college_id and n.college.code != user.college_code:
        return False
    if user.role == 'COLLEGE_ADMIN':
        return True
    if not n.is_published or (n.expires_on and n.expires_on < date.today()):
        return False
    return n.audience in (('ALL', 'STUDENTS') if user.role == 'STUDENT' else ('ALL', 'STAFF'))


@require_POST
def api_notice_upload(request, pk):
    if _role(request) not in ('UNIVERSITY_ADMIN', 'ASSISTANT_CONTROLLER', 'COLLEGE_ADMIN'):
        return _json_err('Only administrators can attach files.', 403)
    n = Notice.objects.select_related('college').filter(pk=pk).first()
    if n is None:
        raise Http404
    if request.user.role == 'COLLEGE_ADMIN' and (n.college_id is None or n.college.code != request.user.college_code):
        return _json_err('You can only attach files to your own college notices.', 403)
    campus = str(request.session.get('upr_campus') or '').strip().upper() \
        if request.user.role in ('UNIVERSITY_ADMIN', 'ASSISTANT_CONTROLLER') else ''
    if campus and (n.college_id is None or n.college.code != campus):
        return _json_err(f'You are working inside {campus}; you can only attach files to {campus} notices.', 403)
    if n.attachments.count() >= MAX_ATTACH_PER_NOTICE:
        return _json_err(f'At most {MAX_ATTACH_PER_NOTICE} attachments per notice.')
    try:
        f = request.FILES.get('file')
        ctype, safe = check_upload(f)
    except UploadError as e:
        return _json_err(str(e))
    at = NoticeAttachment(notice=n, original_name=safe, content_type=ctype, size=f.size)
    at.file.save(safe, f, save=False)
    at.save()
    S.audit(request.user, 'Attached file to notice', 'Notice Board', n.title[:60])
    return JsonResponse({'ok': True, 'message': 'Attachment uploaded.'})


@require_GET
def api_notice_attachment(request, pk):
    if not request.user.is_authenticated:
        return _json_err('Authentication required.', 401)
    at = NoticeAttachment.objects.select_related('notice__college').filter(pk=pk).first()
    if at is None or not notice_visible(request.user, at.notice):
        raise Http404
    return _send_file(at.file, at.original_name, at.content_type)


# ===================================================================== student photo (admin upload)
@require_POST
def api_student_photo(request, pk):
    if _role(request) not in ('UNIVERSITY_ADMIN', 'COLLEGE_ADMIN'):
        return _json_err('Access denied.', 403)
    sp = StudentProfile.objects.select_related('user', 'college').filter(pk=pk).first()
    if sp is None:
        raise Http404
    if request.user.role == 'COLLEGE_ADMIN' and sp.college.code != request.user.college_code:
        return _json_err('Security violation: you cannot access another college\'s data.', 403)
    campus = str(request.session.get('upr_campus') or '').strip().upper() if request.user.role == 'UNIVERSITY_ADMIN' else ''
    if campus and sp.college.code != campus:
        return _json_err(f'You are working inside {campus}; this student belongs to {sp.college.code}.', 403)
    u = sp.user
    old = u.profile_photo.name if u.profile_photo else ''
    storage = u.profile_photo.storage
    if request.POST.get('remove') == '1':
        u.profile_photo = ''
    else:
        try:
            processed = process_profile_photo(request.FILES.get('photo'), u.username) if request.FILES.get('photo') else None
        except PhotoError as e:
            return _json_err(str(e))
        if processed is None:
            return _json_err('Choose a photo to upload.')
        u.profile_photo.save(processed.name, processed, save=False)
    u.save(update_fields=['profile_photo'])
    if old and old != (u.profile_photo.name if u.profile_photo else ''):
        try:
            storage.delete(old)
        except OSError:
            pass
    S.audit(request.user, 'Updated student photo', 'Students', sp.roll_number)
    from apps.accounts.photos import photo_url
    return JsonResponse({'ok': True, 'message': 'Photo saved.', 'photo': photo_url(u)})


# ===================================================================== bulk student import (Excel)
IMPORT_HEADERS = ['Name', 'Father Name', 'Email', 'Program Code', 'Session', 'Semester', 'Roll Number']


@require_GET
def api_student_import_template(request):
    if _role(request) != 'COLLEGE_ADMIN':
        return _json_err('Only the college admin can import students.', 403)
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = 'Students'
    ws.append(IMPORT_HEADERS)
    col = College.objects.filter(code=request.user.college_code).first()
    codes = list(CollegeProgram.objects.filter(college=col, is_active=True).values_list('program__code', flat=True)) if col else []
    sess = AcademicSession.objects.order_by('-start_date').values_list('name', flat=True).first() or ''
    ws.append(['Ayesha Khan', 'Khan Muhammad', 'ayesha@gmail.com', codes[0] if codes else 'BSCS', sess, 1, ''])
    info = wb.create_sheet('Instructions')
    for line in ('Name, Program Code and Session are required.',
                 'Program Code must be a program your college is affiliated to offer: ' + ', '.join(codes),
                 'Session must match an existing academic session name exactly (e.g. ' + sess + ').',
                 'Semester defaults to 1. Roll Number is generated when left empty.',
                 f'At most {MAX_IMPORT_ROWS} rows per file. Delete the example row before uploading.'):
        info.append([line])
    buf = io.BytesIO()
    wb.save(buf)
    resp = HttpResponse(buf.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resp['Content-Disposition'] = 'attachment; filename="student_import_template.xlsx"'
    return resp


@require_POST
def api_student_import(request):
    if _role(request) != 'COLLEGE_ADMIN':
        return _json_err('Only the college admin can import students.', 403)
    f = request.FILES.get('file')
    if f is None:
        return _json_err('Choose an .xlsx file.')
    if f.size > MAX_IMPORT_BYTES:
        return _json_err('The file must be 2 MB or smaller.')
    if not (f.name or '').lower().endswith('.xlsx') or f.read(2) != b'PK':
        return _json_err('Upload an Excel .xlsx file (use the template).')
    f.seek(0)
    from openpyxl import load_workbook
    try:
        wb = load_workbook(f, read_only=True, data_only=True)
        rows = list(wb.worksheets[0].iter_rows(values_only=True))
    except Exception:
        return _json_err('This file could not be read as an Excel workbook.')
    if not rows:
        return _json_err('The sheet is empty.')
    head = [str(h or '').strip().lower() for h in rows[0]]
    need = ['name', 'program code', 'session']
    if any(h not in head for h in need):
        return _json_err('Missing required columns. Download the template and keep its header row.')
    ix = {h: head.index(h) for h in head if h}
    body = [r for r in rows[1:] if any(c not in (None, '') for c in r)]
    if len(body) > MAX_IMPORT_ROWS:
        return _json_err(f'At most {MAX_IMPORT_ROWS} rows per import.')
    college = College.objects.filter(code=request.user.college_code).first()
    if college is None:
        return _json_err('Your account has no college.', 403)
    allowed = {cp.program.code: cp.program for cp in CollegeProgram.objects.filter(college=college, is_active=True).select_related('program')}
    sessions = {s.name: s for s in AcademicSession.objects.all()}
    created, errors = [], []

    def cell(r, name):
        i = ix.get(name)
        v = r[i] if i is not None and i < len(r) else None
        return '' if v is None else str(v).strip()

    for n, r in enumerate(body, start=2):
        try:
            prog, sess = allowed.get(cell(r, 'program code').upper()), sessions.get(cell(r, 'session'))
            if prog is None:
                raise SAD.StudentCreateError(f'Program "{cell(r, "program code")}" is not offered by your college.')
            if sess is None:
                raise SAD.StudentCreateError(f'Session "{cell(r, "session")}" does not exist.')
            sem = cell(r, 'semester') or '1'
            sem_no = int(float(sem))
            email = cell(r, 'email')
            if not email or not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
                raise SAD.StudentCreateError('A valid email address is required.')
            with transaction.atomic():
                prof, pw = SAD.create_student(college, prog, sess, cell(r, 'name'), cell(r, 'father name'), email,
                                              cell(r, 'roll number'), sem_no, registration=cell(r, 'registration number'))
            created.append({'row': n, 'name': prof.user.get_full_name(), 'roll': prof.roll_number, 'password': pw,
                            'program': prog.code, 'email': email})
        except (SAD.StudentCreateError, ValueError) as e:
            errors.append({'row': n, 'error': str(e) if not str(e).startswith('invalid literal') else 'Semester must be a number.'})
    S.audit(request.user, f'Bulk student import ({len(created)} created, {len(errors)} failed)', 'Students', college.code)
    return JsonResponse({'ok': True, 'message': f'{len(created)} student(s) created, {len(errors)} row(s) failed.',
                         'created': created, 'errors': errors})
