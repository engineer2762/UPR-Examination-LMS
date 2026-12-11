"""Populate the database with a deterministic demo dataset.

Usage:  python manage.py seed_demo [--reset]
Default password for every demo account: Upr@12345
"""
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.conf import settings

from apps.academics.models import (
    AcademicSession, AdmissionApplication, College, CollegeProgram, Course, CourseOffering, Department, Faculty,
    Notice, CustomField, Program,
    Semester, StudentEnrollment, StudentProfile,
)
from apps.exams import services as S
from apps.exams.models import (
    AuditLog, CourseLock, DMC, Degree, FeeDeadline, FeePayment, MarksEntry,
    MarksSheet, Penalty, ResultRecord, StudentChallan, Transcript,
)

User = get_user_model()
PASSWORD = 'Upr@12345'

PROGRAMS = [  # code, name, degree_type, years, semesters, discipline
    ('BSCS', 'BS Computer Science', 'BS', 4, 8, 'Computer Science'),
    ('BSMT', 'BS Mathematics', 'BS', 4, 8, 'Mathematics'),
    ('BSEN', 'BS English', 'BS', 4, 8, 'English'),
    ('ADCM', 'AD Commerce', 'AD', 2, 4, 'Commerce'),
    ('BED', 'B.Ed (Hons) Elementary', 'BED', 4, 8, 'Education'),
    ('PHRM', 'Pharm-D', 'PHARMD', 5, 10, 'Pharmacy'),
    ('MPHY', 'MPhil Physics', 'MPHIL', 2, 4, 'Physics'),
    ('PHCH', 'PhD Chemistry', 'PHD', 3, 6, 'Chemistry'),
]
COLLEGES = [  # code, name, loc, contact, address, programs, active
    ('PVDC', 'Poonch Valley Degree College', 'Rawalakot', '05824-000101', 'Main Road, Rawalakot, Azad Kashmir', ['BSCS', 'BSMT', 'ADCM'], True),
    ('HMDC', 'Hajira Model Degree College', 'Hajira', '05824-000102', 'College Road, Hajira, Azad Kashmir', ['BSEN', 'BSCS', 'ADCM'], True),
    ('AGDC', 'Abbaspur Girls Degree College', 'Abbaspur', '05824-000103', 'Bazaar Road, Abbaspur, Azad Kashmir', ['BSEN', 'BSMT', 'BED'], True),
    ('TCOE', 'Trarkhel College of Education', 'Trarkhel', '05824-000104', 'University Link Road, Trarkhel, Azad Kashmir', ['BED'], True),
    ('BHSC', 'Bagh Heights Science College', 'Bagh', '05823-000105', 'Science Avenue, Bagh, Azad Kashmir', ['BSCS', 'BSMT', 'PHRM'], False),
    ('SMPC', 'Sudhnoti Model Postgraduate College', 'Pallandri', '05824-000106', 'Postgraduate Block, Pallandri, Azad Kashmir', ['MPHY', 'PHCH'], True),
]
ADMINS = [('pvdc.admin', 'Tariq Mehmood', 'PVDC', True), ('hmdc.admin', 'Saima Khalid', 'HMDC', True),
          ('agdc.admin', 'Nadia Farooq', 'AGDC', True), ('tcoe.admin', 'Imran Aslam', 'TCOE', True),
          ('bhsc.admin', 'Kamran Yousaf', 'BHSC', False), ('smpc.admin', 'Rubina Akhtar', 'SMPC', True)]
TEACHERS = [('t01', 'Ayesha Raza', 'PVDC', 'Computer Science'), ('t02', 'Bilal Hussain', 'PVDC', 'Computer Science'),
            ('t03', 'Farah Naz', 'PVDC', 'Mathematics'), ('t04', 'Zeeshan Ali', 'PVDC', 'Commerce'),
            ('t05', 'Hamid Khan', 'HMDC', 'English'), ('t06', 'Sana Iqbal', 'HMDC', 'Computer Science'),
            ('t07', 'Mehwish Tariq', 'AGDC', 'English'), ('t08', 'Rabia Sultan', 'AGDC', 'Mathematics'),
            ('t09', 'Asad Mirza', 'TCOE', 'Education'), ('t10', 'Usman Ghani', 'BHSC', 'Computer Science'),
            ('t11', 'Khurram Shahzad', 'SMPC', 'Physics')]
# code, title, prog, sem, cr, type, college, teacher, lock(L/S/''), base(D/S)
COURSES = [
    ('CS-301', 'Data Structures', 'BSCS', 3, 3, 'THEORY', 'PVDC', 't01', '', 'D'),
    ('CS-301L', 'Data Structures Lab', 'BSCS', 3, 1, 'PRACTICAL', 'PVDC', 't01', '', 'S'),
    ('CS-502', 'Operating Systems', 'BSCS', 5, 3, 'THEORY', 'PVDC', 't01', 'L', 'D'),
    ('CS-501', 'Database Systems', 'BSCS', 5, 3, 'THEORY', 'PVDC', 't02', 'S', 'D'),
    ('CS-801', 'Software Project Management', 'BSCS', 8, 3, 'THEORY', 'PVDC', 't02', '', 'S'),
    ('MT-201', 'Calculus II', 'BSMT', 2, 3, 'THEORY', 'PVDC', 't03', '', 'D'),
    ('MT-202', 'Linear Algebra', 'BSMT', 2, 3, 'THEORY', 'PVDC', 't03', 'L', 'S'),
    ('CM-201', 'Business Finance', 'ADCM', 2, 3, 'THEORY', 'PVDC', 't04', '', 'D'),
    ('EN-401', 'Literary Criticism', 'BSEN', 4, 3, 'THEORY', 'HMDC', 't05', '', 'S'),
    ('CS-101', 'Programming Fundamentals', 'BSCS', 1, 3, 'THEORY', 'HMDC', 't06', 'L', 'D'),
    ('CM-401', 'Auditing', 'ADCM', 4, 3, 'THEORY', 'HMDC', 't05', '', 'D'),
    ('EN-601', 'Modern Poetry', 'BSEN', 6, 3, 'THEORY', 'AGDC', 't07', '', 'S'),
    ('MT-801', 'Functional Analysis', 'BSMT', 8, 3, 'THEORY', 'AGDC', 't08', 'S', 'D'),
    ('ED-801', 'Educational Leadership', 'BED', 8, 3, 'THEORY', 'AGDC', 't07', '', 'S'),
    ('ED-401', 'Curriculum Studies', 'BED', 4, 3, 'THEORY', 'TCOE', 't09', 'L', 'D'),
    ('ED-802', 'Teaching Practicum', 'BED', 8, 2, 'PRACTICAL', 'TCOE', 't09', '', 'S'),
    ('CS-701', 'Machine Learning', 'BSCS', 7, 3, 'THEORY', 'BHSC', 't10', '', 'D'),
    ('MT-301', 'Differential Equations', 'BSMT', 3, 3, 'THEORY', 'BHSC', 't10', 'S', 'S'),
    ('PH-1001', 'Clinical Pharmacy', 'PHRM', 10, 3, 'THEORY', 'BHSC', 't10', '', 'D'),
    ('PHY-693', 'Research Seminar', 'MPHY', 3, 1, 'THEORY', 'SMPC', 't11', '', 'S'),
    ('CHE-802', 'Advanced Spectroscopy', 'PHCH', 2, 3, 'THEORY', 'SMPC', 't11', '', 'D'),
]
GROUPS = [('PVDC', 'BSCS', 3, 5), ('PVDC', 'BSCS', 5, 4), ('PVDC', 'BSCS', 8, 2), ('PVDC', 'BSMT', 2, 4),
          ('PVDC', 'ADCM', 2, 3), ('HMDC', 'BSEN', 4, 4), ('HMDC', 'BSCS', 1, 3), ('HMDC', 'ADCM', 4, 2),
          ('AGDC', 'BSEN', 6, 3), ('AGDC', 'BSMT', 8, 3), ('AGDC', 'BED', 8, 2), ('TCOE', 'BED', 4, 3),
          ('TCOE', 'BED', 8, 3), ('BHSC', 'BSCS', 7, 3), ('BHSC', 'BSMT', 3, 3), ('BHSC', 'PHRM', 10, 2),
          ('SMPC', 'MPHY', 3, 3), ('SMPC', 'PHCH', 2, 3), ('SMPC', 'PHCH', 4, 2)]
FN = ['Ali', 'Hina', 'Usman', 'Maryam', 'Bilal', 'Sana', 'Hamza', 'Iqra', 'Fahad', 'Noor', 'Zain', 'Areeba',
      'Talha', 'Laiba', 'Saad', 'Mehak', 'Daniyal', 'Aiman', 'Rizwan', 'Komal', 'Adeel', 'Rida', 'Shahid',
      'Samina', 'Waqas', 'Anum', 'Kashif', 'Zoya', 'Naveed', 'Amna']
FA = ['Mushtaq', 'Rashid', 'Javed', 'Akram', 'Nazir', 'Saleem', 'Farooq', 'Zafar', 'Anwar', 'Latif', 'Hameed',
      'Ibrahim', 'Naseer', 'Shabbir', 'Sadiq', 'Munir', 'Riaz', 'Basharat', 'Habib', 'Iqbal', 'Yaqoob', 'Aslam',
      'Tahir', 'Majeed']
SN = ['Khan', 'Mirza', 'Abbasi', 'Raja', 'Butt', 'Malik', 'Awan', 'Qureshi', 'Sheikh', 'Chaudhry']
FEE_CATS = ['Semester-wise Fees', 'Session-wise Fees', 'Subject-wise Fees', 'Degree Fees',
            'DMC Verification Fees', 'English Proficiency Fees']


class Command(BaseCommand):
    help = 'Seed the database with demo colleges, users, courses, students, marks and documents.'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='Delete existing demo data first.')

    @transaction.atomic
    def handle(self, *args, **opts):
        if not settings.DEBUG:
            raise CommandError('Demo data can only be seeded when DJANGO_DEBUG=True.')
        if opts['reset']:
            self.stdout.write('Resetting data ...')
            for m in (AuditLog, TranscriptModel(), Degree, DMC, ResultRecord, Penalty, StudentChallan, FeePayment,
                      FeeDeadline, MarksEntry, MarksSheet, CourseLock, StudentEnrollment, StudentProfile,
                      CourseOffering, Course, Semester, CollegeProgram, AdmissionApplication, Notice, CustomField, Department,
                      Faculty, Program, College, AcademicSession):
                m.objects.all().delete()
            User.objects.all().delete()
        if College.objects.exists():
            self.stdout.write(self.style.WARNING('Data already present; use --reset to rebuild.'))
            return
        pwd = make_password(PASSWORD)
        self.pwd = pwd

        sessions = {}
        for name, yr, st, en, status, cur in [
                ('Fall 2026', '2026-2027', date(2026, 9, 1), date(2027, 1, 31), 'ACTIVE', True),
                ('Spring 2026', '2025-2026', date(2026, 2, 1), date(2026, 7, 15), 'ACTIVE', False),
                ('Fall 2025', '2025-2026', date(2025, 9, 1), date(2026, 1, 31), 'CLOSED', False),
                ('Spring 2027', '2026-2027', date(2027, 2, 1), date(2027, 7, 15), 'UPCOMING', False)]:
            sessions[name] = AcademicSession.objects.create(name=name, academic_year=yr, start_date=st,
                                                            end_date=en, status=status, is_current=cur)
        progs, sems = {}, {}
        for code, name, dt, yrs, n, disc in PROGRAMS:
            p = Program.objects.create(code=code, name=name, degree_type=dt, duration_years=yrs,
                                       total_semesters=n, discipline=disc)
            progs[code] = p
            for i in range(1, n + 1):
                sems[(code, i)] = Semester.objects.create(program=p, number=i, title=f'Semester {i}')
        colleges = {}
        for code, name, loc, contact, addr, pl, active in COLLEGES:
            colleges[code] = College.objects.create(code=code, name=name, location=loc, contact_number=contact,
                                                    address=addr, email=f'{code.lower()}@example.edu.pk',
                                                    is_active=active)
            for pc in pl:
                CollegeProgram.objects.create(college=colleges[code], program=progs[pc], is_active=True)

        # ---- faculties / departments (Faculty -> Department -> Program), affiliation details, admissions, notices
        fac = {c: Faculty.objects.create(code=c, name=n) for c, n in
               [('FSC', 'Faculty of Sciences'), ('FSS', 'Faculty of Social Sciences & Humanities'),
                ('FED', 'Faculty of Education'), ('FPH', 'Faculty of Pharmacy')]}
        depts = {}
        for code, name, fc in [('CS', 'Department of Computer Science', 'FSC'), ('MT', 'Department of Mathematics', 'FSC'),
                               ('PH', 'Department of Physics', 'FSC'), ('CH', 'Department of Chemistry', 'FSC'),
                               ('EN', 'Department of English', 'FSS'), ('CM', 'Department of Commerce', 'FSS'),
                               ('ED', 'Department of Education', 'FED'), ('PM', 'Department of Pharmacy', 'FPH')]:
            depts[code] = Department.objects.create(code=code, name=name, faculty=fac[fc])
        for dc, hn, hd in [('CS', 'Dr. Imran Khan', 'Chairperson'), ('MT', 'Dr. Saima Naz', 'Professor'),
                           ('EN', 'Dr. Tariq Mehmood', 'Associate Professor')]:
            Department.objects.filter(code=dc).update(head_name=hn, head_designation=hd)
        for pc, dc in {'BSCS': 'CS', 'BSMT': 'MT', 'BSEN': 'EN', 'ADCM': 'CM', 'BED': 'ED', 'PHRM': 'PM',
                       'MPHY': 'PH', 'PHCH': 'CH'}.items():
            progs[pc].department = depts[dc]
            progs[pc].save(update_fields=['department'])
        for i, (cc, col) in enumerate(colleges.items(), 1):
            col.gender_type = 'GIRLS' if cc == 'AGDC' else 'COED'
            col.affiliation_number = f'UPR/AFF/{2015 + i}/{100 + i}'
            col.affiliation_date = date(2015 + i, 6, 1)
            col.save(update_fields=['gender_type', 'affiliation_number', 'affiliation_date'])
        fall = sessions['Fall 2026']
        for n, (nm, fa, cc, pc, ob) in enumerate([
                ('Hamza Aziz', 'Aziz Khan', 'PVDC', 'BSCS', 842), ('Mariam Bibi', 'Rafique Ahmed', 'PVDC', 'BSCS', 910),
                ('Usama Tahir', 'Tahir Mahmood', 'PVDC', 'BSMT', 768), ('Iqra Shaheen', 'Shaheen Akhtar', 'HMDC', 'BSEN', 801),
                ('Saad Farooq', 'Farooq Ali', 'HMDC', 'BSCS', 735)], 1):
            AdmissionApplication.objects.create(college=colleges[cc], program=progs[pc], session=fall,
                                                applicant_name=nm, father_name=fa, cnic=f'82101-{1000000 + n}-1',
                                                marks_obtained=ob, marks_total=1100)
        Notice.objects.create(title='Fall 2026 admissions open', audience='ALL',
                              body='Admissions for Fall 2026 are open in all affiliated colleges. Colleges must submit merit lists to the university.')
        Notice.objects.create(college=colleges['PVDC'], title='PVDC: mid-term schedule', audience='STUDENTS',
                              body='Mid-term examinations begin next week. Collect your roll number slip from the college office.')

        # ---- users
        self.mkuser('controller.upr', 'Controller', 'of Examinations', 'UNIVERSITY_ADMIN', superuser=True)
        self.mkuser('asst.controller', 'Assistant', 'Controller', 'ASSISTANT_CONTROLLER', active=True,
                    email='assistant.controller@example.edu.pk', dept='Examinations')
        for u, name, col, active in ADMINS:
            first, last = name.split(' ', 1)
            self.mkuser(u, first, last, 'COLLEGE_ADMIN', college=col, active=active,
                        email=f'{first}.{last}@example.edu.pk'.lower())
        teachers = {}
        for u, name, col, dept in TEACHERS:
            first, last = name.split(' ', 1)
            teachers[u] = self.mkuser(u, first, last, 'TEACHER', college=col, active=True,
                                      email=name.lower().replace(' ', '.') + '@example.edu.pk', dept=dept)
        teachers['t08'].is_active = False
        teachers['t08'].save()

        # ---- courses & offerings
        offerings = {}
        for code, title, pc, sem, cr, ctype, col, tch, lock, base in COURSES:
            course = Course.objects.create(code=code, title=title, program=progs[pc], semester=sems[(pc, sem)],
                                           credit_hours=cr, course_type=ctype)
            off = CourseOffering.objects.create(
                college=colleges[col], course=course, session=sessions['Fall 2026' if sem % 2 else 'Spring 2026'],
                semester=sems[(pc, sem)], teacher=teachers[tch], section='A')
            offerings[code] = (off, lock, base)
            S.ensure_sheets(off)
            lk = S.ensure_lock(off)
            if lock == 'L':
                lk.is_locked = lk.central = True
            elif lock == 'S':
                lk.sched_date, lk.sched_type = date(2026, 12, 15), 'Lock'
            lk.save()

        # ---- students
        k, cnt, students = 0, {}, []
        for col, pc, sem, n in GROUPS:
            for j in range(n):
                key = col + pc
                cnt[key] = cnt.get(key, 0) + 1
                yr = 27 - -(-sem // 2)
                sur = SN[(k * 3 + j) % 10]
                roll = f'{col}-{pc}-{yr}-{cnt[key]:03d}'
                reg = f'UPR-20{yr}-{pc}-{k + 101:04d}'
                user = self.mkuser(roll, FN[k % len(FN)], sur, 'STUDENT', college=col, reg=reg)
                prof = StudentProfile.objects.create(
                    user=user, college=colleges[col], program=progs[pc],
                    admission_session=sessions['Fall 2025'], current_semester=sems[(pc, sem)],
                    roll_number=roll, registration_number=reg, father_name=f'{FA[(k * 7) % len(FA)]} {sur}',
                    status='INACTIVE' if k % 13 == 12 else 'ACTIVE')
                prof._registered = k % 9 != 8
                prof._k = k
                students.append(prof)
                k += 1
        for p in students:
            if not p._registered:
                continue
            for code, (off, lock, base) in offerings.items():
                if off.college_id == p.college_id and off.course.program_id == p.program_id \
                        and off.semester_id == p.current_semester_id:
                    StudentEnrollment.objects.create(student=p, course_offering=off)

        # ---- marks
        for code, (off, lock, base) in offerings.items():
            studs = S.enrolled_students(off)
            for ti, sheet in enumerate(off.marks_sheets.order_by('id')):
                for i, st in enumerate(studs):
                    k = st._k if hasattr(st, '_k') else st.id
                    if base == 'S' or (ti == 0 and i < len(studs) // 2):
                        frac = 0.22 + ((k * 7 + len(code) * 3 + ti * 5) % 13) / 15.0
                        val = round(min(1, frac) * sheet.total_marks * 2) / 2
                        MarksEntry.objects.create(sheet=sheet, student=st, obtained=Decimal(str(val)))
                if base == 'S':
                    sheet.status = 'Submitted'
                    sheet.submitted_by = off.teacher
                    sheet.save()

        # ---- results, documents, fees, penalties
        fc = 0
        for i, p in enumerate(students):
            S.ensure_documents(p)
            rr = p.result
            if S.is_final(p):
                rr.cleared_backlog = (fc % 3 == 1)
                fc += 1
            rr.prior_cgpa, rr.prior_credits = Decimal('2.80') + Decimal(i % 5) / 10, 60
            rr.save()
            S.refresh_result(p)
            rr = ResultRecord.objects.get(pk=rr.pk)
            rr.notif_state = 'Provisional' if i % 4 == 3 else ('Not Notified' if i % 10 == 9 else 'Final Notified')
            if i % 8 == 5:
                rr.notif_status = 'Passed' if rr.dmc_status != 'Passed' else 'Promoted'
            rr.verified = (not rr.mismatch) and i % 3 != 0
            rr.save()
            d = p.dmc
            d.status = ['Generated', 'Ready for Printing', 'Printed', 'Issued'][i % 4]
            d.serial = f'DMC-2026-{i + 1:05d}'
            d.save()
            t = p.transcript
            t.issue_type = 'Duplicate' if i % 11 == 4 else ('Revised' if i % 17 == 3 else 'Original')
            t.serial = f'TR-2026-{i + 1:05d}'
            t.save()
        dk = 0
        for p in students:
            if hasattr(p, 'degree'):
                dg = p.degree
                dg.print_status = ['Pending', 'Ready', 'Printed'][dk % 3] if S.degree_eligible(p) else 'Pending'
                dg.serial = f'DEG-2026-{dk + 1:05d}'
                dg.save()
                dk += 1
        tuition = {'BS': 28000, 'AD': 22000, 'B.Ed': 26000, 'Pharm-D': 45000, 'MPhil': 60000, 'PhD': 70000}
        for i, p in enumerate(students):
            sem_l = f'Semester {S.sem_no(p)}'
            sess = 'Fall 2026' if S.sem_no(p) % 2 else 'Spring 2026'
            rows = [('Semester-wise Fees', 9000, date(2026, 9, 15), 'Paid', date(2026, 9, 10)),
                    ('Session-wise Fees', 4500, date(2026, 10, 5), 'Paid', date(2026, 10, 2)),
                    ('Subject-wise Fees', 2500, date(2026, 12, 10), 'Unpaid' if i % 3 == 1 else 'Paid', date(2026, 11, 20)),
                    ('Examination Fee', 3000, date(2026, 11, 1), 'Paid' if i % 7 != 6 else 'Unpaid', date(2026, 10, 28))]
            if i % 4 == 0:
                rows.append(('Degree Fees', 6000, date(2026, 12, 5), 'Unpaid', None))
            if i % 5 == 0:
                rows.append(('DMC Verification Fees', 1500, date(2026, 12, 5), 'Paid', date(2026, 11, 18)))
            if i % 6 == 0:
                rows.append(('English Proficiency Fees', 2000, date(2026, 12, 5), 'Unpaid', None))
            for n, (head, amt, due, st, paid) in enumerate(rows, 1):
                StudentChallan.objects.create(
                    student=p, challan_no=f'CH-{p.roll_number.replace("-", "")[:10]}-{i + 1:03d}-{n:02d}',
                    head=head, semester=sem_l, session=sess, amount=amt, due_date=due,
                    paid_on=paid if st == 'Paid' else None, status=st)
        n = 0
        for i, p in enumerate(students):
            if i % 4 != 1:
                continue
            st = ['Imposed', 'Paid', 'Waived'][n % 3]
            Penalty.objects.create(
                student=p, status=st, compliant=(st != 'Imposed' and True) or (n % 5 == 0),
                details=['Late fee submission penalty', 'Unfair means case', 'Late registration penalty',
                         'Other examination penalty'][n % 4])
            n += 1
        clist = list(colleges.values())
        for i in range(30):
            col, st = clist[i % 6], ['Submitted', 'Pending', 'Overdue', 'Submitted'][i % 4]
            FeePayment.objects.create(
                college=col, category=FEE_CATS[(i * 5 + i // 6) % 6], semester=f'Semester {1 + i % 8}',
                session=['Fall 2026', 'Spring 2026'][i % 2], financial_year=['2025-26', '2026-27'][i % 2],
                amount=5000 + ((i * 1750) % 24000),
                submitted_on=date(2026, 1 + i % 11, 5 + i % 20) if st == 'Submitted' else None, status=st)
        n = 0
        for cc, pts in {'PVDC': ['BS', 'AD'], 'HMDC': ['BS', 'AD'], 'AGDC': ['BS', 'B.Ed'],
                        'TCOE': ['B.Ed'], 'BHSC': ['BS']}.items():
            for pt in pts:
                cats = ['Session-wise Fees', 'Degree Fees', 'DMC Verification Fees'] if pt == 'B.Ed' else \
                    ['Semester-wise Fees', 'Degree Fees', 'DMC Verification Fees']
                for cat in cats:
                    n += 1
                    FeeDeadline.objects.create(college=colleges[cc], program_type=pt, category=cat,
                                               current_deadline=date(2026, 12, 10 + n % 15))
        ctrl = User.objects.get(username='controller.upr')
        for act, mod, ref, col in [('Verified result status', 'Result Verification', 'AGDC-BSMT-25-001', 'AGDC'),
                                   ('Generated DMC', 'DMC', 'PVDC-BSCS-25-001', 'PVDC'),
                                   ('Updated fee deadline', 'Fee Schedule', 'HMDC / BS / Degree Fees', 'HMDC')]:
            S.audit(ctrl, act, mod, ref, col)
        self.stdout.write(self.style.SUCCESS(
            f'Seeded {len(students)} students, {len(offerings)} course offerings. Password for all: {PASSWORD}'))

    def mkuser(self, username, first, last, role, college='', reg=None, active=True, superuser=False,
               email='', dept=''):
        u = User(username=username, first_name=first, last_name=last, role=role, college_code=college,
                 registration_number=reg, is_active=active, email=email, department=dept)
        if superuser:
            u.is_staff = u.is_superuser = True
            u.staff_role = 'CONTROLLER'
        u.password = self.pwd
        u.save()
        return u


def TranscriptModel():
    from apps.exams.models import Transcript
    return Transcript
