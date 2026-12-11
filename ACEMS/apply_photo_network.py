#!/usr/bin/env python3
"""
UPR FYP - student photo network updater.

Run from the project root (the folder that contains manage.py):

    python apply_photo_network.py

What it does
  * every profile photo is validated and stored as a clean square JPEG
  * students can upload / change / remove their own photo from the dashboard and profile page
  * photo shows in the navbar (all portals), dashboard, admin/teacher lists
  * photo is printed on the Roll Number Slip (preview, print AND PDF download) and the Transcript
  * safe to re-run: files already updated are skipped; originals are copied to
    _backup_before_photo_update/ first.
"""
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path.cwd()
BACKUP = ROOT / '_backup_before_photo_update'

if not (ROOT / 'manage.py').exists() or not (ROOT / 'apps' / 'accounts').is_dir():
    sys.exit('ERROR: run this from the project root (the folder that contains manage.py).')


# ----------------------------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------------------------
def read(path):
    raw = (ROOT / path).read_bytes().decode('utf-8')
    crlf = '\r\n' in raw
    return raw.replace('\r\n', '\n'), crlf


def write(path, text, crlf):
    if crlf:
        text = text.replace('\n', '\r\n')
    (ROOT / path).write_bytes(text.encode('utf-8'))


def backup(path):
    src = ROOT / path
    if not src.exists():
        return
    dst = BACKUP / path
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


results = {'applied': 0, 'skipped': 0, 'failed': 0}


def edit(path, old, new, label=''):
    """Replace `old` (must occur exactly once) with `new`."""
    text, crlf = read(path)
    old = old.replace('\r\n', '\n')
    new = new.replace('\r\n', '\n')
    if new in text:
        results['skipped'] += 1
        print(f'  skip   {path}  ({label or "already applied"})')
        return
    n = text.count(old)
    if n != 1:
        results['failed'] += 1
        print(f'  FAILED {path}  ({label}): expected 1 match, found {n}')
        return
    backup(path)
    write(path, text.replace(old, new), crlf)
    results['applied'] += 1
    print(f'  ok     {path}  ({label})')


def append(path, marker, block):
    text, crlf = read(path)
    if marker in text:
        results['skipped'] += 1
        print(f'  skip   {path}  (already applied)')
        return
    backup(path)
    if not text.endswith('\n'):
        text += '\n'
    write(path, text + block, crlf)
    results['applied'] += 1
    print(f'  ok     {path}  (appended)')


def regex_lines(path, needle, pattern, repl, expect, label):
    text, crlf = read(path)
    lines = text.split('\n')
    hit = 0
    done = 0
    for i, line in enumerate(lines):
        if needle in line:
            if repl in line:
                done += 1
                continue
            new_line, k = re.subn(pattern, repl, line)
            if k:
                lines[i] = new_line
                hit += 1
    if done >= expect and not hit:
        results['skipped'] += 1
        print(f'  skip   {path}  ({label}: already applied)')
        return
    if hit != expect:
        results['failed'] += 1
        print(f'  FAILED {path}  ({label}): expected {expect} lines, changed {hit}')
        return
    backup(path)
    write(path, '\n'.join(lines), crlf)
    results['applied'] += 1
    print(f'  ok     {path}  ({label})')


def newfile(path, content):
    target = ROOT / path
    if target.exists():
        if target.read_text(encoding='utf-8').replace('\r\n', '\n') == content:
            results['skipped'] += 1
            print(f'  skip   {path}  (already present)')
            return
        backup(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding='utf-8', newline='\n')
    results['applied'] += 1
    print(f'  ok     {path}  (new file)')


# ----------------------------------------------------------------------------------------------
# 1. NEW FILES
# ----------------------------------------------------------------------------------------------
PHOTOS_PY = r'''"""Profile-photo helpers shared by every upload path.

* process_profile_photo(): validates a real JPEG / PNG / WebP image, fixes phone rotation,
  centre-crops it to a square and re-encodes it as a JPEG (max 600 x 600). Storing one
  format means the browser, the print view and the PDF slip can all use the same file.
* photo_url(): the public URL with a cache-busting version, or '' when there is no photo.
"""
import io
import re
import uuid

from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MIN_SIDE = 150
OUTPUT_SIDE = 600
MAX_PIXELS = 40_000_000
BAD_IMAGE = 'Choose a valid JPEG, PNG or WebP image.'


class PhotoError(ValueError):
    """Raised with a message that is safe to show to the user."""


def process_profile_photo(upload, basename='photo'):
    if upload.size > MAX_UPLOAD_BYTES:
        raise PhotoError('Profile photos must be 5 MB or smaller.')
    try:
        upload.seek(0)
        probe = Image.open(upload)
        if probe.format not in ('JPEG', 'PNG', 'WEBP'):
            raise PhotoError(BAD_IMAGE)
        if probe.width * probe.height > MAX_PIXELS:
            raise PhotoError('That image is too large. Use a photo under 40 megapixels.')
        probe.verify()
        upload.seek(0)
        img = Image.open(upload)
        img = ImageOps.exif_transpose(img)
        if img.width < MIN_SIDE or img.height < MIN_SIDE:
            raise PhotoError(f'The photo is too small. Use at least {MIN_SIDE} x {MIN_SIDE} pixels.')
        if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
            rgba = img.convert('RGBA')
            flat = Image.new('RGB', rgba.size, (255, 255, 255))
            flat.paste(rgba, mask=rgba.split()[-1])
            img = flat
        else:
            img = img.convert('RGB')
        side = min(OUTPUT_SIDE, img.width, img.height)
        img = ImageOps.fit(img, (side, side), method=Image.LANCZOS, centering=(0.5, 0.35))
    except PhotoError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise PhotoError(BAD_IMAGE)
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=88, optimize=True)
    safe = re.sub(r'[^A-Za-z0-9_-]+', '-', str(basename)).strip('-') or 'photo'
    return ContentFile(buf.getvalue(), name=f'{safe}-{uuid.uuid4().hex[:8]}.jpg')


def photo_url(user):
    """Public URL of the user's photo (with ?v= so a new upload shows immediately), or ''."""
    field = getattr(user, 'profile_photo', None)
    if not field:
        return ''
    try:
        url = field.url
        if not field.storage.exists(field.name):
            return ''
    except Exception:
        return ''
    try:
        return f'{url}?v={int(field.storage.get_modified_time(field.name).timestamp())}'
    except Exception:
        return url
'''

NORMALIZE_CMD = r'''"""Convert every existing profile photo to the standard square JPEG.

    python manage.py normalize_profile_photos

Photos uploaded before the photo update may be PNG / WebP / non-square. Roll number slip PDFs
embed JPEG only, so run this once. Photos that are already JPEG are left untouched.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from PIL import Image

from apps.accounts.photos import PhotoError, process_profile_photo


class Command(BaseCommand):
    help = 'Convert existing profile photos to square JPEG.'

    def handle(self, *args, **opts):
        done = skipped = failed = 0
        for user in get_user_model().objects.exclude(profile_photo=''):
            field = user.profile_photo
            try:
                with field.open('rb') as fh:
                    fmt = Image.open(fh).format
                if fmt == 'JPEG':
                    skipped += 1
                    continue
                field.open('rb')
                processed = process_profile_photo(field.file, user.username)
                old = field.name
                field.close()
                user.profile_photo.save(processed.name, processed, save=False)
                user.save(update_fields=['profile_photo'])
                user.profile_photo.storage.delete(old)
                done += 1
            except (PhotoError, OSError, ValueError) as exc:
                failed += 1
                self.stderr.write(f'{user.username}: {exc}')
        self.stdout.write(self.style.SUCCESS(f'Converted {done}, already JPEG {skipped}, failed {failed}.'))
'''

TEST_PY = r'''"""Tests for the profile-photo network (upload, bootstrap data, slip data, validation)."""
import io
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, override_settings
from PIL import Image

from apps.academics.models import StudentProfile
from apps.accounts.photos import photo_url
from apps.exams.tests import Base

User = get_user_model()
STUDENT = 'PVDC-BSCS-25-001'


def image_bytes(fmt='PNG', size=(400, 300), mode='RGB'):
    buf = io.BytesIO()
    Image.new(mode, size, (30, 90, 160) if mode == 'RGB' else (30, 90, 160, 120)).save(buf, fmt)
    return buf.getvalue()


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(prefix='upr-photo-test-'))
class PhotoNetworkTests(Base):
    def upload(self, client, data, name='me.png', ctype='image/png'):
        return client.post('/api/profile/photo/', {'photo': SimpleUploadedFile(name, data, content_type=ctype)})

    def test_student_uploads_png_and_it_is_stored_as_square_jpeg(self):
        c = self.login(STUDENT)
        r = self.upload(c, image_bytes('PNG', (400, 300), 'RGBA'))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()['photo'])
        user = User.objects.get(username=STUDENT)
        self.assertTrue(user.profile_photo.name.endswith('.jpg'))
        with user.profile_photo.open('rb') as fh:
            img = Image.open(fh)
            self.assertEqual(img.format, 'JPEG')
            self.assertEqual(img.width, img.height)
        self.assertEqual(c.get('/api/me/').json()['photo'], photo_url(user))

    def test_photo_reaches_student_bootstrap_and_controller_bootstrap(self):
        self.upload(self.login(STUDENT), image_bytes())
        user = User.objects.get(username=STUDENT)
        mine = self.login(STUDENT).get('/api/bootstrap/').json()['students']
        self.assertEqual(len(mine), 1)
        self.assertEqual(mine[0]['photo'], photo_url(user))
        all_rows = self.login('controller.upr').get('/api/bootstrap/').json()['students']
        roll = StudentProfile.objects.get(user=user).roll_number
        row = [s for s in all_rows if s['roll'] == roll][0]
        self.assertEqual(row['photo'], photo_url(user))
        others = [s for s in all_rows if s['photo'] and s['roll'] != roll]
        self.assertEqual(others, [])

    def test_replace_deletes_old_file_and_remove_clears(self):
        c = self.login(STUDENT)
        self.upload(c, image_bytes())
        user = User.objects.get(username=STUDENT)
        first = user.profile_photo.name
        self.upload(c, image_bytes('JPEG'), 'b.jpg', 'image/jpeg')
        user.refresh_from_db()
        self.assertNotEqual(user.profile_photo.name, first)
        self.assertFalse(user.profile_photo.storage.exists(first))
        r = c.post('/api/profile/photo/', {'remove': '1'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['photo'], '')
        user.refresh_from_db()
        self.assertFalse(user.profile_photo)
        self.assertEqual(c.get('/api/me/').json()['photo'], '')

    def test_rejects_fake_tiny_and_empty_requests(self):
        c = self.login(STUDENT)
        self.assertEqual(self.upload(c, b'<script>alert(1)</script>', 'x.jpg', 'image/jpeg').status_code, 400)
        self.assertEqual(self.upload(c, image_bytes('PNG', (60, 60))).status_code, 400)
        self.assertEqual(self.upload(c, image_bytes('GIF'), 'a.gif', 'image/gif').status_code, 400)
        self.assertEqual(c.post('/api/profile/photo/', {}).status_code, 400)
        self.assertFalse(User.objects.get(username=STUDENT).profile_photo)

    def test_auth_and_method_rules(self):
        self.assertEqual(Client().post('/api/profile/photo/', {}).status_code, 401)
        self.assertEqual(self.login(STUDENT).get('/api/profile/photo/').status_code, 405)

    def test_every_role_can_manage_own_photo(self):
        for username in ('t01', 'controller.upr'):
            r = self.upload(self.login(username), image_bytes())
            self.assertEqual(r.status_code, 200, username)
'''

newfile('apps/accounts/photos.py', PHOTOS_PY)
newfile('apps/accounts/management/__init__.py', '')
newfile('apps/accounts/management/commands/__init__.py', '')
newfile('apps/accounts/management/commands/normalize_profile_photos.py', NORMALIZE_CMD)
newfile('apps/accounts/test_photos.py', TEST_PY)


# ----------------------------------------------------------------------------------------------
# 2. BACKEND EDITS
# ----------------------------------------------------------------------------------------------
print('\nBackend')

# --- accounts/views.py
edit('apps/accounts/views.py',
     "    student_required,\n)\n",
     "    student_required,\n)\nfrom apps.accounts.photos import PhotoError, photo_url, process_profile_photo\n",
     'import photo helpers')

edit('apps/accounts/views.py',
     r'''    photo = request.FILES.get('photo')
    if photo:
        if photo.size > 5 * 1024 * 1024:
            return JsonResponse({'ok': False, 'error': 'Profile photos must be 5 MB or smaller.'}, status=400)
        ext = photo.name.rsplit('.', 1)[-1].lower() if '.' in photo.name else ''
        header = photo.read(12)
        photo.seek(0)
        valid = (
            (ext in ('jpg', 'jpeg') and header.startswith(b'\xff\xd8\xff')) or
            (ext == 'png' and header.startswith(b'\x89PNG\r\n\x1a\n')) or
            (ext == 'webp' and header[:4] == b'RIFF' and header[8:12] == b'WEBP')
        )
        if not valid:
            return JsonResponse({'ok': False, 'error': 'Choose a valid JPEG, PNG or WebP image.'}, status=400)
''',
     r'''    photo = request.FILES.get('photo')
    if photo:
        try:
            photo = process_profile_photo(photo, user.username)
        except PhotoError as exc:
            return JsonResponse({'ok': False, 'error': str(exc)}, status=400)
''',
     'profile page: use shared photo processing')

edit('apps/accounts/views.py',
     "        'photo': user.profile_photo.url if user.profile_photo else '',\n",
     "        'photo': photo_url(user),\n",
     'profile page: cache-busted url')

edit('apps/accounts/views.py',
     "# ------------------------------------------------------------------------------\n# Protected Portal Dashboard Views",
     r'''def api_profile_photo(request):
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
# Protected Portal Dashboard Views''',
     'new endpoint api_profile_photo')

# --- accounts/urls.py
edit('apps/accounts/urls.py',
     "    api_profile,\n)",
     "    api_profile,\n    api_profile_photo,\n)",
     'import view')
edit('apps/accounts/urls.py',
     "    path('api/profile/', api_profile, name='api_profile'),",
     "    path('api/profile/', api_profile, name='api_profile'),\n"
     "    path('api/profile/photo/', api_profile_photo, name='api_profile_photo'),",
     'route /api/profile/photo/')

# --- exams/views.py (/api/me/)
edit('apps/exams/views.py',
     "from apps.exams import actions, bootstrap\n",
     "from apps.accounts.photos import photo_url\nfrom apps.exams import actions, bootstrap\n",
     'import photo_url')
edit('apps/exams/views.py',
     "'photo': u.profile_photo.url if u.profile_photo else '',",
     "'photo': photo_url(u),",
     '/api/me/ cache-busted photo')

# --- exams/bootstrap.py (student + teacher data)
edit('apps/exams/bootstrap.py',
     "from apps.exams import services as S\n",
     "from apps.accounts.photos import photo_url\nfrom apps.exams import services as S\n",
     'import photo_url')
edit('apps/exams/bootstrap.py',
     "'collegeId': p.college.code, 'college': p.college.name, 'progId': p.program.code,",
     "'photo': photo_url(p.user),\n                'collegeId': p.college.code, 'college': p.college.name, 'progId': p.program.code,",
     'photo on every student row')
edit('apps/exams/bootstrap.py',
     "'dept': u.department, 'email': u.email,",
     "'photo': photo_url(u), 'dept': u.department, 'email': u.email,",
     'photo on teacher rows')

# --- academics/forms.py (admin-created / admin-edited students use the same processing)
edit('apps/academics/forms.py',
     r'''def validate_profile_photo(photo):
    """Accept only real JPEG / PNG / WebP images up to 5 MB."""
    if photo.size > MAX_PHOTO_BYTES:
        raise ValidationError(_('Profile photos must be 5 MB or smaller.'))
    ext = photo.name.rsplit('.', 1)[-1].lower() if '.' in photo.name else ''
    header = photo.read(12)
    photo.seek(0)
    valid = (
        (ext in ('jpg', 'jpeg') and header.startswith(b'\xff\xd8\xff')) or
        (ext == 'png' and header.startswith(b'\x89PNG\r\n\x1a\n')) or
        (ext == 'webp' and header[:4] == b'RIFF' and header[8:12] == b'WEBP')
    )
    if not valid:
        raise ValidationError(_('Choose a valid JPEG, PNG or WebP image.'))
    return photo
''',
     r'''def validate_profile_photo(photo):
    """Accept only real JPEG / PNG / WebP images up to 5 MB; store them as a square JPEG."""
    from apps.accounts.photos import PhotoError, process_profile_photo
    try:
        return process_profile_photo(photo)
    except PhotoError as exc:
        raise ValidationError(str(exc))
''',
     'admin forms: same photo processing')


# ----------------------------------------------------------------------------------------------
# 3. FRONTEND EDITS
# ----------------------------------------------------------------------------------------------
print('\nFrontend')

# --- style.css
append('frontend/assets/css/style.css', '.upr-av{',
       r'''
/* profile photo avatar (initials show until / unless the image loads) */
.upr-av{position:relative;display:inline-flex;align-items:center;justify-content:center;flex:none;border-radius:50%;overflow:hidden;background:#dbe7f5;color:#1f4f86;vertical-align:middle;line-height:1;user-select:none}
.upr-av b{font-weight:600}
.upr-av img{position:absolute;top:0;left:0;width:100%;height:100%;object-fit:cover;display:block}
''')

# --- main.js : helpers available on every page
edit('frontend/assets/js/main.js',
     "  function buildNavbar(u){",
     r'''  /* ---- profile photo helpers: avatar markup, upload / remove, live refresh of every copy on the page ---- */
  UPR.initials=function(n){var p=String(n||'').trim().split(/\s+/).filter(Boolean);return ((p[0]||'?').charAt(0)+(p.length>1?p[p.length-1].charAt(0):'')).toUpperCase()};
  UPR.avatar=function(url,name,size){size=size||32;
    return '<span class="upr-av" style="width:'+size+'px;height:'+size+'px;font-size:'+Math.round(size*0.4)+'px" title="'+esc(name||'')+'"><b>'+esc(UPR.initials(name))+'</b>'+(url?'<img src="'+esc(url)+'" alt="" loading="lazy" onerror="this.remove()">':'')+'</span>'};
  UPR.setMyPhoto=function(url){
    if(SESSION)SESSION.photo=url||'';
    var av=document.querySelector('.upr-navbar .avatar');if(av)av.innerHTML=url?'<img src="'+esc(url)+'" alt="">':'<i class="bi bi-person-fill"></i>';
    document.querySelectorAll('[data-my-photo]').forEach(function(el){el.innerHTML=UPR.avatar(url,SESSION&&SESSION.name,+el.getAttribute('data-my-photo')||96)});
    if(SESSION&&SESSION.folder==='student'&&window.DATA&&window.DATA.students&&window.DATA.students[0])window.DATA.students[0].photo=url||''};
  UPR.sendPhoto=function(fd,done){var x=new XMLHttpRequest();x.open('POST','/api/profile/photo/');
    x.setRequestHeader('X-CSRFToken',(cookie('upr_csrftoken')||cookie('csrftoken')));x.setRequestHeader('X-Requested-With','XMLHttpRequest');
    x.onload=function(){var r={};try{r=JSON.parse(x.responseText)}catch(e){}if(x.status===401){location.href='/login/';return}done(x.status>=200&&x.status<300&&!!r.ok,r)};
    x.onerror=function(){done(false,{error:'Could not reach the server. Please try again.'})};x.send(fd)};
  UPR.photoCard=function(host,o){o=o||{};var has=!!(SESSION&&SESSION.photo);
    host.innerHTML='<div class="d-flex align-items-center gap-3 flex-wrap"><div data-my-photo="'+(o.size||96)+'"></div><div class="flex-grow-1" style="min-width:220px">'+
      '<div class="fw-semibold">'+esc(o.title||'My photo')+'</div>'+
      '<div class="small text-muted mb-2">'+esc(o.hint||'Use a clear, front-facing photo with a plain background (JPEG, PNG or WebP, up to 5 MB). It is printed on your roll number slip and transcript.')+'</div>'+
      '<input type="file" class="d-none" accept="image/jpeg,image/png,image/webp">'+
      '<button type="button" class="btn btn-sm btn-primary me-2" data-pick><i class="bi bi-camera me-1"></i><span>'+(has?'Change photo':'Upload photo')+'</span></button>'+
      '<button type="button" class="btn btn-sm btn-outline-danger" data-drop'+(has?'':' hidden')+'><i class="bi bi-trash me-1"></i>Remove</button>'+
      '<div class="small mt-2" data-msg></div></div></div>';
    var inp=host.querySelector('input[type=file]'),pick=host.querySelector('[data-pick]'),drop=host.querySelector('[data-drop]'),msg=host.querySelector('[data-msg]');
    function say(t,cls){msg.className='small mt-2 '+cls;msg.textContent=t}
    function busy(b){pick.disabled=b;drop.disabled=b}
    function refresh(url){UPR.setMyPhoto(url);pick.querySelector('span').textContent=url?'Change photo':'Upload photo';drop.hidden=!url;if(o.onChange)o.onChange(url)}
    UPR.setMyPhoto(SESSION&&SESSION.photo||'');
    pick.onclick=function(){inp.click()};
    inp.onchange=function(){var f=inp.files&&inp.files[0];inp.value='';if(!f)return;
      if(!/^image\/(jpeg|png|webp)$/.test(f.type)){say('Choose a JPEG, PNG or WebP image.','text-danger');return}
      if(f.size>5*1024*1024){say('The photo must be 5 MB or smaller.','text-danger');return}
      var fd=new FormData();fd.append('photo',f);busy(true);say('Uploading...','text-muted');
      UPR.sendPhoto(fd,function(ok,r){busy(false);if(!ok){say(r.error||'The photo could not be saved.','text-danger');return}say(r.message||'Photo updated.','text-success');refresh(r.photo)})};
    drop.onclick=function(){UPR.confirm({title:'Remove photo',message:'Remove your profile photo? Your roll number slip and transcript will show an empty photo box until you upload a new one.',type:'danger',yes:'Remove'},function(){
      var fd=new FormData();fd.append('remove','1');busy(true);
      UPR.sendPhoto(fd,function(ok,r){busy(false);if(!ok){say(r.error||'The photo could not be removed.','text-danger');return}say('Photo removed.','text-success');refresh('')})})}};

  function buildNavbar(u){''',
     'avatar + photo upload helpers')

# --- student dashboard template
edit('frontend/templates/student/dashboard.html',
     '<div id="cards"></div><div id="alerts"></div>',
     '<div id="profileHero"></div><div id="cards"></div><div id="alerts"></div>',
     'photo card placeholder')

# --- student.js : dashboard hero + profile page
edit('frontend/assets/js/student.js',
     " var docsAvail=[dm.ok,tr.ok,sl.ok].filter(Boolean).length;",
     r''' var hero=U.$('#profileHero');
 if(hero){hero.innerHTML='<div class="card mb-3"><div class="card-body"><div class="row g-3 align-items-center"><div class="col-lg-6" id="heroPhoto"></div><div class="col-lg-6"><div class="h5 mb-1">Welcome, '+esc(S.name)+'</div><div class="text-muted">Roll No. <b>'+esc(S.roll)+'</b> &middot; '+esc(S.program)+' &middot; Semester '+esc(S.sem)+'</div><div class="small text-muted">'+esc(S.college)+'</div><div id="heroPhotoWarn" class="alert alert-warning py-2 mt-2 mb-0 small"'+(S.photo?' hidden':'')+'><i class="bi bi-exclamation-triangle me-1"></i>No photo on file. Please upload one: it is printed on your roll number slip and transcript.</div></div></div></div></div>';
  U.photoCard(U.$('#heroPhoto'),{size:96,onChange:function(url){var w=U.$('#heroPhotoWarn');if(w)w.hidden=!!url}})}
 var docsAvail=[dm.ok,tr.ok,sl.ok].filter(Boolean).length;''',
     'dashboard photo card')

edit('frontend/assets/js/student.js',
     "['Status',B(S.status)]]))};",
     r'''['Status',B(S.status)]]));
 var box=U.$('#profileBox');if(box){var h=document.createElement('div');h.className='mb-4 pb-3 border-bottom';box.insertBefore(h,box.firstChild);U.photoCard(h,{size:110})}};''',
     'profile page photo card')

edit('frontend/templates/student/profile.html',
     'Your student details. These details are read-only; contact your college administration for corrections.',
     'Your student details are read-only; contact your college administration for corrections. You can change your own photo below.',
     'profile description')

# --- documents.js : roll slip + transcript (preview / print)
edit('frontend/assets/js/documents.js',
     r'''<div class="doc-photo"><span>Student<br>Photograph</span></div></div>''',
     r'''<div class="doc-photo">'+(s.photo?'<img src="'+esc(s.photo)+'" alt="Student photograph">':'<span>Student<br>Photograph</span>')+'</div></div>''',
     'roll number slip photo')

edit('frontend/assets/js/documents.js',
     "(o.photo?'<img src=\"'+o.photo+'\" alt=\"Student photograph\">':'<span>Photograph<br>1 × 1 in</span>')",
     "((o.photo||s.photo)?'<img src=\"'+esc(o.photo||s.photo)+'\" alt=\"Student photograph\">':'<span>Photograph<br>1 × 1 in</span>')",
     'transcript photo (manual upload still overrides)')

# --- pdf.js : real photo inside the downloaded PDF
edit('frontend/assets/js/pdf.js',
     "function Doc(title){this.title=title||'Document';this.pages=[];this.addPage()}",
     "function Doc(title){this.title=title||'Document';this.pages=[];this.imgs=[];this.addPage()}",
     'image list')

edit('frontend/assets/js/pdf.js',
     r'''Doc.prototype.photo=function(x,y){this.rect(x,y,72,72,{fill:'#2f6db5',stroke:'#1f4f86',lw:0.75});
  this.text(x,y+26,'Photograph',{sz:7.5,al:'c',w:72,col:'#ffffff'});this.text(x,y+36,'1 \u00D7 1 in',{sz:7.5,al:'c',w:72,col:'#ffffff'})};''',
     r'''/* student photograph: the server stores every photo as a JPEG, which a PDF can embed as-is (DCTDecode) */
var PHOTOS={};
function jpegInfo(b){if(b.length<4||b.charCodeAt(0)!==255||b.charCodeAt(1)!==216)return null;var i=2,n=b.length,m;
  while(i+9<n){if(b.charCodeAt(i)!==255){i++;continue}m=b.charCodeAt(i+1);
    if(m===255){i++;continue}
    if(m>=192&&m<=207&&m!==196&&m!==200&&m!==204)return {h:(b.charCodeAt(i+5)<<8)|b.charCodeAt(i+6),w:(b.charCodeAt(i+7)<<8)|b.charCodeAt(i+8),c:b.charCodeAt(i+9)};
    if(m===216||m===1||(m>=208&&m<=215)){i+=2;continue}
    i+=2+((b.charCodeAt(i+2)<<8)|b.charCodeAt(i+3))}
  return null}
U.photoBytes=function(url){if(!url)return null;if(Object.prototype.hasOwnProperty.call(PHOTOS,url))return PHOTOS[url];var res=null;
  try{var x=new XMLHttpRequest();x.open('GET',url,false);x.overrideMimeType('text/plain; charset=x-user-defined');x.send();
    if(x.status===200){var t=x.responseText,parts=[],i,j,k=8192,chunk,a;
      for(i=0;i<t.length;i+=k){chunk=t.substr(i,k);a=new Array(chunk.length);for(j=0;j<chunk.length;j++)a[j]=chunk.charCodeAt(j)&255;parts.push(String.fromCharCode.apply(null,a))}
      var b=parts.join(''),inf=jpegInfo(b);if(inf&&inf.w&&inf.h&&(inf.c===1||inf.c===3)){inf.d=b;res=inf}}}catch(e){}
  PHOTOS[url]=res;return res};
Doc.prototype.photo=function(x,y,url){var im=url?U.photoBytes(url):null;
  if(im){var k=this.imgs.indexOf(im);if(k<0){k=this.imgs.length;this.imgs.push(im)}
    var sc=Math.max(72/im.w,72/im.h),dw=im.w*sc,dh=im.h*sc,dx=x+(72-dw)/2,dy=y+(72-dh)/2;
    this.s.push('q '+n2(x)+' '+n2(H-y-72)+' 72 72 re W n '+n2(dw)+' 0 0 '+n2(dh)+' '+n2(dx)+' '+n2(H-dy-dh)+' cm /Im'+(k+1)+' Do Q');
    this.rect(x,y,72,72,{stroke:'#1f4f86',lw:0.75});return}
  this.rect(x,y,72,72,{fill:'#2f6db5',stroke:'#1f4f86',lw:0.75});
  this.text(x,y+26,'Photograph',{sz:7.5,al:'c',w:72,col:'#ffffff'});this.text(x,y+36,'1 \u00D7 1 in',{sz:7.5,al:'c',w:72,col:'#ffffff'})};''',
     'embed JPEG photo')

edit('frontend/assets/js/pdf.js',
     "Doc.prototype.infoBlock=function(pairs){var y0=this.y;this.kv(pairs,M,CW-72-14*PT,2);var y1=this.y;this.photo(W-M-72,y0);",
     "Doc.prototype.infoBlock=function(pairs,photoUrl){var y0=this.y;this.kv(pairs,M,CW-72-14*PT,2);var y1=this.y;this.photo(W-M-72,y0,photoUrl);",
     'infoBlock accepts photo')

regex_lines('frontend/assets/js/pdf.js', 'd.infoBlock([', r'\]\);\s*$', '],s.photo);', 2,
            'transcript + slip pass s.photo')

edit('frontend/assets/js/pdf.js',
     "  var kids=[];for(i=0;i<n;i++)kids.push((6+2*i)+' 0 R');",
     "  var kids=[];for(i=0;i<n;i++)kids.push((6+2*i)+' 0 R');\n"
     "  var xo=this.imgs.length?' /XObject << '+this.imgs.map(function(m,k){return '/Im'+(k+1)+' '+(7+2*n+k)+' 0 R'}).join(' ')+' >>':'';",
     'PDF: image resource names')
edit('frontend/assets/js/pdf.js',
     "/F3 5 0 R >> >> /Contents '+(7+2*i)+' 0 R >>';",
     "/F3 5 0 R >>'+xo+' >> /Contents '+(7+2*i)+' 0 R >>';",
     'PDF: page resources')
edit('frontend/assets/js/pdf.js',
     "var info=6+2*n;objs[info]='<< /Title ('+enc(this.title)+') /Producer (UPR Student Portal) >>';",
     r'''var info=6+2*n;objs[info]='<< /Title ('+enc(this.title)+') /Producer (UPR Student Portal) >>';
  var last=info;this.imgs.forEach(function(m,k){objs[info+1+k]='<< /Type /XObject /Subtype /Image /Width '+m.w+' /Height '+m.h+' /ColorSpace /'+(m.c===1?'DeviceGray':'DeviceRGB')+' /BitsPerComponent 8 /Filter /DCTDecode /Length '+m.d.length+' >>\nstream\n'+m.d+'\nendstream';last=info+1+k});''',
     'PDF: image objects')
edit('frontend/assets/js/pdf.js',
     "for(i=1;i<=info;i++){off[i]=out.length;",
     "for(i=1;i<=last;i++){off[i]=out.length;",
     'PDF: write all objects')
edit('frontend/assets/js/pdf.js',
     "out+='xref\\n0 '+(info+1)+'",
     "out+='xref\\n0 '+(last+1)+'",
     'PDF: xref size')
edit('frontend/assets/js/pdf.js',
     "for(i=1;i<=info;i++)out+=('0000000000'+off[i])",
     "for(i=1;i<=last;i++)out+=('0000000000'+off[i])",
     'PDF: xref rows')
edit('frontend/assets/js/pdf.js',
     "<< /Size '+(info+1)+' /Root",
     "<< /Size '+(last+1)+' /Root",
     'PDF: trailer size')

# --- admin.js : photo in student list / detail / slip list / teacher list
edit('frontend/assets/js/admin.js',
     "skeys:['roll','reg','name','father','program'],cols:[{sr:1,t:'Sr. No.'},",
     "skeys:['roll','reg','name','father','program'],cols:[{sr:1,t:'Sr. No.'},{t:'Photo',f:function(r){return U.avatar(r.photo,r.name,34)}},",
     'students list photo column')
edit('frontend/assets/js/admin.js',
     "U.detail('Student Profile',[['Student Name',esc(r.name)],",
     "U.detail('Student Profile',[['Photo',U.avatar(r.photo,r.name,96)],['Student Name',esc(r.name)],",
     'student detail photo')
edit('frontend/assets/js/admin.js',
     "skeys:['roll','name','college','program'],cols:[{t:'Roll Number',k:'roll'}",
     "skeys:['roll','name','college','program'],cols:[{t:'Photo',f:function(r){return r.photo?U.avatar(r.photo,r.name,34):'<span class=\"badge text-bg-warning\" title=\"This student has not uploaded a photo\">No photo</span>'}},{t:'Roll Number',k:'roll'}",
     'roll slip list: photo / no-photo flag')
edit('frontend/assets/js/admin.js',
     "cols:[{sr:1,t:'Sr. No.'},{t:'Teacher Name',k:'name'}",
     "cols:[{sr:1,t:'Sr. No.'},{t:'Photo',f:function(r){return U.avatar(r.photo,r.name,34)}},{t:'Teacher Name',k:'name'}",
     'teachers list photo column')

# --- teacher_courses.js : photo in teacher's student list
edit('frontend/assets/js/teacher_courses.js',
     "roll:s.roll,name:s.name,father:s.father,program:s.program,sem:s.sem,status:s.status}",
     "roll:s.roll,photo:s.photo,name:s.name,father:s.father,program:s.program,sem:s.sem,status:s.status}",
     'teacher student rows carry photo')
edit('frontend/assets/js/teacher_courses.js',
     "cols:[{sr:1,t:'Sr. No.'},{t:'Course',k:'course'},{t:'Roll Number',k:'roll'}",
     "cols:[{sr:1,t:'Sr. No.'},{t:'Photo',f:function(r){return U.avatar(r.photo,r.name,34)}},{t:'Course',k:'course'},{t:'Roll Number',k:'roll'}",
     'teacher student list photo column')


# ----------------------------------------------------------------------------------------------
print(f"\nDone: {results['applied']} changed, {results['skipped']} already up to date, {results['failed']} FAILED.")
if results['failed']:
    print('Some edits did not match (your files differ from the zip I was given). Nothing was half-written;')
    print('the failed items above were skipped. Send me the FAILED lines and I will adjust.')
    sys.exit(1)
if BACKUP.exists():
    print(f'Originals saved in: {BACKUP}')
print('\nNext:')
print('  python manage.py check')
print('  python manage.py normalize_profile_photos     (one time: converts old photos to JPEG)')
print('  python manage.py runserver')