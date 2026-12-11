"""Tests for: public admission, fees, documents, notice attachments/receipts, department heads, attendance
corrections/shortage/slip rule, student photos, bulk Excel import, custom-field exports."""
import io
import shutil
import tempfile

from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings

from apps.academics.models import (AdmissionApplication, ApplicationDocument, AttendanceEntry, College, CustomField,
                                   Department, Notice, StudentProfile)
from apps.exams import services as S
from apps.exams.tests import Base
from apps.exams.test_affiliation import SA, User

PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF'
PNG_BAD = b'not really a png at all'


def png_bytes(side=220, fmt='PNG'):
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (side, side), (200, 30, 30)).save(buf, fmt)
    return buf.getvalue()


class TmpPrivate(Base):
    def setUp(self):
        super().setUp()
        self._tmp = tempfile.mkdtemp()
        self._ov = override_settings(PRIVATE_MEDIA_ROOT=self._tmp, MEDIA_ROOT=self._tmp + '/m')
        self._ov.enable()
        cache.clear()

    def tearDown(self):
        self._ov.disable()
        shutil.rmtree(self._tmp, ignore_errors=True)
        super().tearDown()


def apply_payload(**kw):
    d = dict(name='Online Student', father='Online Father', cnic='82101-1234567-1', phone='0300 1234567',
             email='', college='PVDC', program='BSCS', session='Fall 2026', obt='700', total='1100', website='')
    d.update(kw)
    return d


class PublicApplyTests(TmpPrivate):
    def test_pages_are_public(self):
        self.client.logout()
        for u in ('/apply/', '/apply/status/'):
            self.assertEqual(self.client.get(u).status_code, 200)

    def test_valid_application_creates_online_record_with_tracking_code(self):
        r = self.client.post('/apply/', apply_payload())
        self.assertEqual(r.status_code, 200)
        a = AdmissionApplication.objects.get(cnic='82101-1234567-1')
        self.assertEqual((a.source, a.status, a.college.code), ('ONLINE', 'APPLIED', 'PVDC'))
        self.assertTrue(a.tracking_code.startswith('AP') and len(a.tracking_code) == 10)
        self.assertContains(r, a.tracking_code)

    def test_validation_errors(self):
        for bad in (dict(cnic='123'), dict(phone='1'), dict(obt='2000'), dict(obt='x'), dict(email='nope'),
                    dict(program='BED'), dict(college='NOPE'), dict(name=''), dict(website='bot')):
            r = self.client.post('/apply/', apply_payload(**bad))
            self.assertEqual(r.status_code, 400, bad)
        self.assertFalse(AdmissionApplication.objects.filter(cnic='82101-1234567-1').exists())

    def test_duplicate_cnic_rejected(self):
        self.assertEqual(self.client.post('/apply/', apply_payload()).status_code, 200)
        self.assertEqual(self.client.post('/apply/', apply_payload()).status_code, 400)

    @override_settings(APPLY_RATE_LIMIT=2)
    def test_rate_limit(self):
        codes = [self.client.post('/apply/', apply_payload(cnic=f'82101-12345{i:02d}-1')).status_code for i in range(4)]
        self.assertEqual(codes[:2], [200, 200])
        self.assertEqual(codes[2], 429)

    def test_documents_validated_and_stored_privately(self):
        ok = SimpleUploadedFile('cnic.pdf', PDF, content_type='application/pdf')
        r = self.client.post('/apply/', dict(apply_payload(), doc_cnic=ok))
        self.assertEqual(r.status_code, 200)
        a = AdmissionApplication.objects.get(cnic='82101-1234567-1')
        d = a.documents.get()
        self.assertTrue(d.file.path.startswith(self._tmp) and '/m/' not in d.file.path)
        fake = SimpleUploadedFile('x.pdf', PNG_BAD, content_type='application/pdf')
        r = self.client.post('/apply/', dict(apply_payload(cnic='82101-7654321-1'), doc_cnic=fake))
        self.assertEqual(r.status_code, 400)
        exe = SimpleUploadedFile('x.exe', PDF)
        self.assertEqual(self.client.post('/apply/', dict(apply_payload(cnic='82101-7654322-1'), doc_cert=exe)).status_code, 400)
        big = SimpleUploadedFile('b.pdf', PDF + b'0' * (3 * 1024 * 1024))
        self.assertEqual(self.client.post('/apply/', dict(apply_payload(cnic='82101-7654323-1'), doc_cert=big)).status_code, 400)

    def test_status_lookup_needs_code_and_cnic(self):
        self.client.post('/apply/', apply_payload())
        a = AdmissionApplication.objects.get(cnic='82101-1234567-1')
        r = self.client.post('/apply/status/', {'tracking': a.tracking_code, 'cnic': '8210112345671'})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Applied')
        for bad in ({'tracking': a.tracking_code, 'cnic': '82101-0000000-1'}, {'tracking': 'APZZZZZZ', 'cnic': a.cnic}):
            self.assertEqual(self.client.post('/apply/status/', bad).status_code, 404)

    def test_form_only_lists_affiliated_programs(self):
        r = self.client.get('/apply/')
        import json
        progs = json.loads(r.context['programs_json'])
        self.assertIn('BSCS', {p['code'] for p in progs['PVDC']})
        self.assertNotIn('BED', {p['code'] for p in progs['PVDC']})


class FeeAndDocumentTests(TmpPrivate):
    def _set_fee(self, fee=500):
        pk = College.objects.get(code='PVDC').pk
        r, j = self.act(self.login(SA), 'college_save', pk=pk, name='Poonch Valley Degree College', code='PVDC',
                        loc='Rawalakot', fee=fee)
        self.assertTrue(j['ok'], j)

    def test_fee_blocks_selection_until_paid(self):
        self._set_fee(500)
        c = self.login('pvdc.admin')
        r, j = self.act(c, 'admission_save', name='Fee Payer', progId='BSCS', session='Fall 2026', obt=1000, total=1100)
        self.assertTrue(j['ok'])
        a = AdmissionApplication.objects.get(applicant_name='Fee Payer')
        self.assertEqual((a.fee_status, str(a.fee_amount)), ('UNPAID', '500.00'))
        self.assertTrue(a.challan_no.startswith('CH-'))
        r, j = self.act(c, 'admission_decide', id=a.id, decision='Selected')
        self.assertEqual(r.status_code, 400)
        self.assertIn('fee', j['error'])
        self.act(c, 'admission_merit', progId='BSCS', session='Fall 2026', seats=5)
        a.refresh_from_db()
        self.assertEqual(a.status, 'APPLIED')                                   # unpaid skipped by merit list
        self.assertTrue(self.act(c, 'admission_fee_mark', id=a.id, paid=True)[1]['ok'])
        self.assertTrue(self.act(c, 'admission_decide', id=a.id, decision='Selected')[1]['ok'])

    def test_negative_or_bad_fee_rejected(self):
        pk = College.objects.get(code='PVDC').pk
        for bad in (-5, 'abc', 99999999):
            r, j = self.act(self.login(SA), 'college_save', pk=pk, name='Poonch Valley Degree College', code='PVDC', loc='x', fee=bad)
            self.assertEqual(r.status_code, 400, bad)

    def _upload(self, client, app_id, name='c.pdf', data=PDF, kind='CNIC'):
        return client.post(f'/api/admissions/{app_id}/documents/', {'kind': kind, 'file': SimpleUploadedFile(name, data)})

    def test_document_upload_download_and_isolation(self):
        c = self.login('pvdc.admin')
        a = AdmissionApplication.objects.filter(college__code='PVDC').first()
        r = self._upload(c, a.id)
        self.assertEqual(r.status_code, 200)
        d = ApplicationDocument.objects.get(application=a)
        r = c.get(f'/api/admissions/document/{d.id}/')
        self.assertEqual((r.status_code, r['X-Content-Type-Options']), (200, 'nosniff'))
        self.assertIn('attachment', r['Content-Disposition'])
        self.assertEqual(self.login(SA).get(f'/api/admissions/document/{d.id}/').status_code, 200)
        self.assertEqual(self.login('hmdc.admin').get(f'/api/admissions/document/{d.id}/').status_code, 403)
        self.assertEqual(self.login('t01').get(f'/api/admissions/document/{d.id}/').status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(f'/api/admissions/document/{d.id}/').status_code, 401)

    def test_upload_rules(self):
        c = self.login('pvdc.admin')
        a = AdmissionApplication.objects.filter(college__code='PVDC').first()
        self.assertEqual(self._upload(c, a.id, 'x.pdf', PNG_BAD).status_code, 400)
        self.assertEqual(self._upload(c, a.id, 'x.html', b'<script>').status_code, 400)
        self.assertEqual(self._upload(c, a.id, kind='WEIRD').status_code, 400)
        for _ in range(6):
            self._upload(c, a.id)
        self.assertEqual(self._upload(c, a.id).status_code, 400)                   # 6 per application max
        other = AdmissionApplication.objects.filter(college__code='HMDC').first()
        self.assertEqual(self._upload(c, other.id).status_code, 403)
        self.assertEqual(self._upload(self.login(SA), a.id).status_code, 403)       # university admin is read-only

    def test_delete_document(self):
        c = self.login('pvdc.admin')
        a = AdmissionApplication.objects.filter(college__code='PVDC').first()
        self._upload(c, a.id)
        d = ApplicationDocument.objects.get(application=a)
        self.assertEqual(self.act(self.login('hmdc.admin'), 'admission_doc_delete', id=d.id)[0].status_code, 403)
        self.assertTrue(self.act(c, 'admission_doc_delete', id=d.id)[1]['ok'])
        self.assertFalse(ApplicationDocument.objects.filter(application=a).exists())

    def test_admit_returns_credentials_and_emails(self):
        c = self.login('pvdc.admin')
        self.act(c, 'admission_save', name='Mail Student', progId='BSCS', session='Fall 2026', obt=1050, total=1100, email='ms@gmail.com')
        a = AdmissionApplication.objects.get(applicant_name='Mail Student')
        self.act(c, 'admission_decide', id=a.id, decision='Selected')
        r, j = self.act(c, 'admission_admit', id=a.id)
        self.assertTrue(j['ok'], j)
        self.assertTrue(j['emailed'] and j['password'] and j['roll'])
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(j['password'], mail.outbox[0].body)
        self.assertTrue(self.client_login_ok(j['roll'], j['password']))
        # no email address -> not emailed, credentials still returned
        self.act(c, 'admission_save', name='No Mail', progId='BSCS', session='Fall 2026', obt=1000, total=1100)
        b = AdmissionApplication.objects.get(applicant_name='No Mail')
        self.act(c, 'admission_decide', id=b.id, decision='Selected')
        j2 = self.act(c, 'admission_admit', id=b.id)[1]
        self.assertFalse(j2['emailed'])
        self.assertTrue(j2['password'])

    def client_login_ok(self, user, pw):
        from django.test import Client
        return Client().login(username=user, password=pw)


class NoticeExtrasTests(TmpPrivate):
    def _notice(self, client, **kw):
        base = dict(title='With file', body='b', audience='Everyone')
        base.update(kw)
        self.assertTrue(self.act(client, 'notice_save', **base)[1]['ok'])
        return Notice.objects.get(title=base['title'])

    def test_attachment_visibility(self):
        c = self.login('pvdc.admin')
        n = self._notice(c)
        r = c.post(f'/api/notices/{n.id}/attachments/', {'file': SimpleUploadedFile('rules.pdf', PDF)})
        self.assertEqual(r.status_code, 200)
        at = n.attachments.get()
        self.assertEqual(self.login('PVDC-BSCS-25-001').get(f'/api/notices/attachment/{at.id}/').status_code, 200)
        self.assertEqual(self.login('t01').get(f'/api/notices/attachment/{at.id}/').status_code, 200)
        self.assertEqual(self.login('hmdc.admin').get(f'/api/notices/attachment/{at.id}/').status_code, 404)  # other college
        n.is_published = False
        n.save()
        self.assertEqual(self.login('PVDC-BSCS-25-001').get(f'/api/notices/attachment/{at.id}/').status_code, 404)

    def test_upload_permissions_and_limits(self):
        c = self.login('pvdc.admin')
        n = self._notice(c)
        up = lambda cl, nid, data=PDF, name='a.pdf': cl.post(f'/api/notices/{nid}/attachments/', {'file': SimpleUploadedFile(name, data)})
        self.assertEqual(up(c, n.id, PNG_BAD).status_code, 400)
        self.assertEqual(up(self.login('PVDC-BSCS-25-001'), n.id).status_code, 403)
        glob = Notice.objects.get(title='Fall 2026 admissions open')                 # university notice
        self.assertEqual(up(c, glob.id).status_code, 403)                            # CA cannot touch it
        for _ in range(5):
            up(c, n.id)
        self.assertEqual(up(c, n.id).status_code, 400)
        at = n.attachments.first()
        self.assertEqual(self.act(self.login('hmdc.admin'), 'notice_attach_delete', id=at.id)[0].status_code, 403)
        self.assertTrue(self.act(c, 'notice_attach_delete', id=at.id)[1]['ok'])

    def test_read_receipts(self):
        n = Notice.objects.get(title='Fall 2026 admissions open')
        st = self.login('PVDC-BSCS-25-001')
        d = st.get('/api/bootstrap/').json()
        self.assertFalse([x for x in d['notices'] if x['id'] == n.id][0]['read'])
        self.assertTrue(self.act(st, 'notice_read', ids=[n.id])[1]['ok'])
        self.assertTrue([x for x in st.get('/api/bootstrap/').json()['notices'] if x['id'] == n.id][0]['read'])
        self.act(st, 'notice_read', ids=[n.id])                                       # idempotent
        d = self.login('pvdc.admin').get('/api/bootstrap/').json()
        self.assertEqual([x for x in d['notices'] if x['id'] == n.id][0]['readCount'], 1)
        # cannot mark a notice you cannot see (other college's student-only notice)
        hidden = Notice.objects.get(title='PVDC: mid-term schedule')
        h = self.login('hmdc.admin')
        self.act(h, 'notice_read', ids=[hidden.id])
        self.assertFalse(hidden.reads.exists())


class DepartmentHeadTests(Base):
    def test_head_and_catalog(self):
        c = self.login(SA)
        dep = Department.objects.get(code='CS')
        r, j = self.act(c, 'department_save', pk=dep.pk, name=dep.name, code='CS', faculty=dep.faculty.code,
                        head='Dr. Test Head', headDesig='Professor')
        self.assertTrue(j['ok'], j)
        d = c.get('/api/bootstrap/').json()
        row = [x for x in d['departments'] if x['id'] == 'CS'][0]
        self.assertEqual((row['head'], row['headDesig']), ('Dr. Test Head', 'Professor'))
        cat = [x for x in d['catalog'] if x['dept'] == 'CS']
        self.assertTrue(cat and all('code' in x and 'cr' in x for x in cat))
        self.assertTrue(all(x['deptName'] for x in d['catalog']))
        self.assertEqual(self.login('t01').get('/api/bootstrap/').json()['catalog'], [])


class AttendanceExtrasTests(Base):
    def _course(self):
        d = self.login('t01').get('/api/bootstrap/').json()
        return [x for x in d['courses'] if x['rolls']][0]

    def _submit(self, day, absent_roll=None, lecture='L1'):
        cl = self.login('t01')
        c = self._course()
        ents = {r: {'st': 'Absent' if r == absent_roll else 'Present', 'rem': ''} for r in c['rolls']}
        self.assertTrue(self.act(cl, 'attendance_submit', code=c['code'], date=day, lecture=lecture, entries=ents)[1]['ok'])
        return c

    def test_correction_flow(self):
        c = self._submit('2026-11-02', absent_roll=self._course()['rolls'][0])
        roll = c['rolls'][0]
        cl = self.login('t01')
        sid = cl.get('/api/bootstrap/').json()['attRecords'][0]['id']
        r, j = self.act(cl, 'attendance_correct_request', session=sid, roll=roll, status='Present', reason='Was in class')
        self.assertTrue(j['ok'], j)
        self.assertEqual(self.act(cl, 'attendance_correct_request', session=sid, roll=roll, status='Present', reason='again')[0].status_code, 400)
        self.assertEqual(self.act(cl, 'attendance_correct_request', session=sid, roll=c['rolls'][1], status='Present', reason='same')[0].status_code, 400)
        corr = cl.get('/api/bootstrap/').json()['attCorr']
        self.assertEqual((corr[0]['old'], corr[0]['new'], corr[0]['status']), ('Absent', 'Present', 'Pending'))
        cid = corr[0]['id']
        self.assertEqual(self.act(cl, 'attendance_correct_decide', id=cid, decision='Approved')[0].status_code, 403)   # teacher cannot decide
        self.assertEqual(self.act(self.login('hmdc.admin'), 'attendance_correct_decide', id=cid, decision='Approved')[0].status_code, 403)
        ca = self.login('pvdc.admin')
        self.assertEqual(self.act(ca, 'attendance_correct_decide', id=cid, decision='Maybe')[0].status_code, 400)
        self.assertTrue(self.act(ca, 'attendance_correct_decide', id=cid, decision='Approved')[1]['ok'])
        self.assertEqual(AttendanceEntry.objects.get(session_id=sid, student__roll_number=roll).status, 'P')
        self.assertEqual(self.act(ca, 'attendance_correct_decide', id=cid, decision='Rejected')[0].status_code, 400)  # final

    def test_reject_leaves_entry_unchanged_and_other_teacher_blocked(self):
        c = self._submit('2026-11-02', absent_roll=self._course()['rolls'][0])
        roll = c['rolls'][0]
        sid = self.login('t01').get('/api/bootstrap/').json()['attRecords'][0]['id']
        self.act(self.login('t01'), 'attendance_correct_request', session=sid, roll=roll, status='Leave', reason='medical')
        cid = self.login('t01').get('/api/bootstrap/').json()['attCorr'][0]['id']
        self.act(self.login('pvdc.admin'), 'attendance_correct_decide', id=cid, decision='Rejected', note='no proof')
        self.assertEqual(AttendanceEntry.objects.get(session_id=sid, student__roll_number=roll).status, 'A')
        other = User.objects.filter(role='TEACHER').exclude(username='t01').first()
        if other:
            self.client.logout()
            r, _ = self.act(self.login(other.username), 'attendance_correct_request', session=sid, roll=roll, status='Present', reason='x')
            self.assertEqual(r.status_code, 404)

    def test_shortage_report_and_csv(self):
        c = self._submit('2026-11-02', absent_roll=self._course()['rolls'][0], lecture='L1')
        self._submit('2026-11-03', absent_roll=c['rolls'][0], lecture='L2')
        roll = c['rolls'][0]
        for who in ('pvdc.admin', 't01', SA):
            d = self.login(who).get('/api/bootstrap/').json()
            self.assertIn(roll, [x['roll'] for x in d['attShort']], who)
        self.assertNotIn(roll, [x['roll'] for x in self.login('hmdc.admin').get('/api/bootstrap/').json()['attShort']])
        body = self.login('pvdc.admin').get('/api/export/shortage.csv').content.decode()
        self.assertIn(roll, body)
        self.assertEqual(self.login('t01').get('/api/export/shortage.csv').status_code, 403)
        self.assertEqual(self.login(roll).get('/api/bootstrap/').json()['attShort'], [])

    @override_settings(ATTENDANCE_MIN_LECTURES=2, ATTENDANCE_MIN_PERCENT=75)
    def test_attendance_blocks_roll_slip(self):
        c = self._submit('2026-11-02', absent_roll=self._course()['rolls'][0], lecture='L1')
        roll = c['rolls'][0]
        stu = StudentProfile.objects.get(roll_number=roll)
        self.assertIn(c['code'], S.attendance_shortfalls(stu) or [c['code']]) if False else None
        self.assertEqual(S.attendance_shortfalls(stu), [])                      # only 1 lecture held: rule not applied yet
        self._submit('2026-11-03', absent_roll=roll, lecture='L2')
        self.assertEqual(S.attendance_shortfalls(stu), [c['code']])
        info = S.slip_info(StudentProfile.objects.get(pk=stu.pk))
        self.assertIn('attendance is below 75%', info['why'])
        self.assertFalse(info['eligible'])

    @override_settings(ATTENDANCE_MIN_PERCENT=0, ATTENDANCE_MIN_LECTURES=1)
    def test_attendance_rule_can_be_disabled(self):
        c = self._submit('2026-11-02', absent_roll=self._course()['rolls'][0])
        self.assertEqual(S.attendance_shortfalls(StudentProfile.objects.get(roll_number=c['rolls'][0])), [])


class PhotoAndImportTests(TmpPrivate):
    def _xlsx(self, rows, header=None):
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.append(header or ['Name', 'Father Name', 'Email', 'Program Code', 'Session', 'Semester', 'Roll Number'])
        for r in rows:
            ws.append(r)
        b = io.BytesIO()
        wb.save(b)
        return b.getvalue()

    def _post(self, client, data, name='s.xlsx'):
        return client.post('/api/students/import/', {'file': SimpleUploadedFile(name, data)})

    def test_photo_upload_rules(self):
        sp = StudentProfile.objects.filter(college__code='PVDC').first()
        c = self.login('pvdc.admin')
        r = c.post(f'/api/students/{sp.pk}/photo/', {'photo': SimpleUploadedFile('p.png', png_bytes())})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()['photo'])
        sp.user.refresh_from_db()
        self.assertTrue(sp.user.profile_photo.name.endswith('.jpg'))                # re-encoded
        self.assertEqual(c.post(f'/api/students/{sp.pk}/photo/', {'photo': SimpleUploadedFile('p.png', PNG_BAD)}).status_code, 400)
        self.assertEqual(c.post(f'/api/students/{sp.pk}/photo/', {'photo': SimpleUploadedFile('s.png', png_bytes(40))}).status_code, 400)
        other = StudentProfile.objects.filter(college__code='HMDC').first()
        self.assertEqual(c.post(f'/api/students/{other.pk}/photo/', {'photo': SimpleUploadedFile('p.png', png_bytes())}).status_code, 403)
        self.assertEqual(self.login('t01').post(f'/api/students/{sp.pk}/photo/', {'photo': SimpleUploadedFile('p.png', png_bytes())}).status_code, 403)
        self.assertEqual(self.login(SA).post(f'/api/students/{other.pk}/photo/', {'photo': SimpleUploadedFile('p.png', png_bytes())}).status_code, 200)
        r = c.post(f'/api/students/{sp.pk}/photo/', {'remove': '1'})
        self.assertEqual(r.status_code, 200)
        sp.user.refresh_from_db()
        self.assertFalse(sp.user.profile_photo)

    def test_import_creates_students_and_reports_errors(self):
        data = self._xlsx([
            ['Import One', 'Father One', 'one@gmail.com', 'BSCS', 'Fall 2026', 1, ''],
            ['Import Two', '', '', 'BSMT', 'Fall 2026', '', 'PVDC-CUSTOM-01'],
            ['Wrong Program', '', '', 'BED', 'Fall 2026', 1, ''],          # not affiliated
            ['Bad Session', '', '', 'BSCS', 'Fall 1999', 1, ''],
            ['Bad Sem', '', '', 'BSCS', 'Fall 2026', 'abc', ''],
            ['', '', '', 'BSCS', 'Fall 2026', 1, ''],                       # no name
            ['Bad Mail', '', 'nope', 'BSCS', 'Fall 2026', 1, ''],
        ])
        r = self._post(self.login('pvdc.admin'), data)
        j = r.json()
        self.assertEqual((r.status_code, len(j['created']), len(j['errors'])), (200, 2, 5), j)
        self.assertTrue(StudentProfile.objects.filter(roll_number='PVDC-CUSTOM-01', college__code='PVDC').exists())
        self.assertTrue(all(x['password'] for x in j['created']))
        self.assertEqual(sorted(e['row'] for e in j['errors']), [4, 5, 6, 7, 8])
        self.assertTrue(Client_login(j['created'][0]['roll'], j['created'][0]['password']))
        j2 = self._post(self.login('pvdc.admin'), self._xlsx([['Dup', '', '', 'BSMT', 'Fall 2026', 1, 'PVDC-CUSTOM-01']])).json()
        self.assertEqual(len(j2['errors']), 1)                                # duplicate roll number

    def test_import_security(self):
        c = self.login('pvdc.admin')
        self.assertEqual(self._post(c, b'hello', 'x.xlsx').status_code, 400)                 # not a zip/xlsx
        self.assertEqual(self._post(c, self._xlsx([]), 'x.csv').status_code, 400)            # wrong extension
        self.assertEqual(self._post(c, self._xlsx([], header=['A', 'B'])).status_code, 400)  # missing columns
        self.assertEqual(self._post(c, b'PK' + b'0' * (2 * 1024 * 1024 + 5)).status_code, 400)
        many = self._xlsx([[f'S{i}', '', '', 'BSCS', 'Fall 2026', 1, ''] for i in range(501)])
        self.assertEqual(self._post(c, many).status_code, 400)
        for who in (SA, 't01', 'PVDC-BSCS-25-001'):
            self.assertEqual(self._post(self.login(who), self._xlsx([])).status_code, 403, who)
        self.assertEqual(self.login(SA).get('/api/students/import-template.xlsx').status_code, 403)

    def test_formula_cells_are_not_executed(self):
        data = self._xlsx([['=1+1', '', '', 'BSCS', 'Fall 2026', 1, '']])
        j = self._post(self.login('pvdc.admin'), data).json()
        self.assertEqual(len(j['created']), 0)                                 # formula is read as an empty cell, never evaluated
        self.assertEqual(len(j['errors']), 1)
        self.assertFalse(User.objects.filter(first_name='2').exists())

    def test_template_download(self):
        r = self.login('pvdc.admin').get('/api/students/import-template.xlsx')
        self.assertEqual(r.status_code, 200)
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(r.content))
        self.assertEqual([c.value for c in wb['Students'][1]], ['Name', 'Father Name', 'Email', 'Program Code', 'Session', 'Semester', 'Roll Number'])
        self.assertIn('Instructions', wb.sheetnames)


def Client_login(user, pw):
    from django.test import Client
    return Client().login(username=user, password=pw)


class CustomColumnExportTests(Base):
    def test_students_and_teachers_csv_include_custom_fields(self):
        c = self.login('pvdc.admin')
        self.act(c, 'customfield_save', label='Blood Group', entity='STUDENT', kind='TEXT')
        self.act(c, 'customfield_save', label='Qualification', entity='TEACHER', kind='TEXT')
        sp = StudentProfile.objects.filter(college__code='PVDC').first()
        f = CustomField.objects.get(label='Blood Group')
        self.act(c, 'customvalues_save', entity='STUDENT', pk=sp.pk, values={str(f.id): 'O+'})
        t = User.objects.get(username='t01')
        f2 = CustomField.objects.get(label='Qualification')
        self.act(c, 'customvalues_save', entity='TEACHER', pk=t.pk, values={str(f2.id): 'MPhil'})
        body = c.get('/api/export/students.csv').content.decode()
        self.assertIn('Blood Group', body.splitlines()[0])
        self.assertIn(sp.roll_number, body)
        self.assertIn('O+', body)
        self.assertNotIn('HMDC-', body)                                         # scoped to own college
        tb = c.get('/api/export/teachers.csv').content.decode()
        self.assertIn('Qualification', tb.splitlines()[0])
        self.assertIn('MPhil', tb)
        self.assertEqual(self.login('t01').get('/api/export/students.csv').status_code, 403)


class NewPagesRenderTests(Base):
    def test_new_pages_render_for_their_roles(self):
        cases = (
            (SA, 'super_admin', ['department_courses', 'student_cards', 'attendance_shortage', 'attendance_corrections', 'admissions', 'notice_board']),
            ('pvdc.admin', 'college_admin', ['department_courses', 'student_cards', 'attendance_shortage', 'attendance_corrections', 'students', 'teachers', 'admissions']),
            ('t01', 'teacher', ['attendance_shortage', 'attendance_corrections', 'attendance_records']),
        )
        for user, folder, pages in cases:
            c = self.login(user)
            for p in pages:
                self.assertEqual(c.get(f'/templates/{folder}/{p}.html').status_code, 200, f'{folder}/{p}')
        self.assertEqual(self.login('t01').get('/templates/college_admin/student_cards.html').status_code, 403)

    def test_login_links_to_public_apply(self):
        self.client.logout()
        self.assertContains(self.client.get('/login/'), '/apply/')
