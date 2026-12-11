"""Tests for the profile-photo network (upload, bootstrap data, slip data, validation)."""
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
