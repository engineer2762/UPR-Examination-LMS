"""Generate the thin HTML shells of the LMS-aligned pages (each page's logic lives in frontend/assets/js/lms_pages.js).
Run from the project root:  python tools/gen_lms_pages.py   (existing hand-written pages are never overwritten)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / 'frontend' / 'templates'
ADMIN = ('super_admin', 'college_admin')
# file: (title, breadcrumb group, description, JS function)
PAGES = {
    'university_registration.html': ('University Registration', 'Students', 'University registration numbers of the college students.', 'universityRegistration'),
    'course_registration.html': ('Course Registration (UGS)', 'Students', 'Course registration status of every student.', 'courseRegistration'),
    'strength_program.html': ('Student Strength Report (Program Wise)', 'Students', 'Number of students per programme and semester.', 'strengthProgram'),
    'strength_session.html': ('Student Strength Report (Session Wise)', 'Students', 'Number of students per admission session and programme.', 'strengthSession'),
    'afc_strength.html': ('AFC Student Strength Report', 'Students', 'Student strength of the affiliated colleges by programme and semester.', 'afcStrength'),
    'register_courses.html': ('Register Courses for Students', 'Students', 'Register a student in the courses offered for the current semester.', 'registerCourses'),
    'students_bulk_update.html': ('Bulk Update — Students', 'Students', 'Change status, semester or category of many students at once.', 'studentsBulk'),
    'admission_report.html': ('Admission Report', 'Admissions', 'Applications, selections and admissions per programme and session.', 'admissionReport'),
    'entry_test.html': ('Entry Test', 'Admissions', 'Record the entry test marks of the candidates.', 'entryTest'),
    'admission_fee_eligibility.html': ('Update Fee / Eligibility', 'Admissions', 'Mark application fee paid and verify the eligibility of candidates.', 'admissionFeeEligibility'),
    'merit_list.html': ('Merit List', 'Admissions', 'Ranked candidates per programme and session.', 'meritList'),
    'admission_challan.html': ('New Admission Challan', 'Admissions', 'Issue and print admission fee challans (fees come from Custom Fields).', 'admissionChallan'),
    'student_categories.html': ('Student Categories', 'Admissions', 'Categories used for candidates and students.', 'studentCategories'),
    'admissions_bulk_update.html': ('Bulk Update — Admissions', 'Admissions', 'Update fee, eligibility or category of many candidates at once.', 'admissionsBulk'),
    'admission_detailed_report.html': ('Admission Detailed Report', 'Reports', 'Every application with merit, test, fee and status.', 'admissionDetailed'),
    'admission_passed_out_report.html': ('Admission Passed Out Report', 'Reports', 'Graduated students by admission session.', 'passedOut'),
    'programmes.html': ('Programmes', 'Academics', 'Programmes offered.', 'programmes'),
    'sessions.html': ('Sessions', 'Academics', 'Academic sessions.', 'sessions'),
    'offered_courses.html': ('Offer Courses', 'Academics', 'Courses offered this session with their teachers.', 'offeredCourses'),
    'offered_courses_report.html': ('Offered Courses Report', 'Reports', 'All offered courses with teacher, credit hours and enrolment.', 'offeredReport'),
    'enrollment_report.html': ('Enrollment Report', 'Academics', 'Enrolled versus expected students for every course.', 'enrollmentReport'),
    'enrollment_applications.html': ('Enrollment Applications', 'Academics', 'Course registration applications of students.', 'enrollmentApps'),
    'enrollment_applications_report.html': ('Enrollment Applications Report', 'Academics', 'Summary of registration applications.', 'enrollmentAppsReport'),
    'workload_report.html': ('Workload Report', 'Reports', 'Courses, credit hours and students per teacher.', 'workload'),
    'classroom.html': ('Classroom', 'Academics', 'Class information, students and lectures.', 'classroom'),
    'fee_management.html': ('Fee Management', 'Accounts', 'Issue semester fee challans in bulk from the fee structure.', 'feeManagement'),
    'fee_reports.html': ('Fee Reports', 'Accounts', 'All student fee challans with their status.', 'feeReports'),
    'income_reports.html': ('Income Reports', 'Accounts', 'Fees received from students and applicants.', 'incomeReports'),
    'fee_structure.html': ('Fee Structure', 'Accounts', 'Fee head amounts per programme and semester.', 'feeStructure'),
    'feeheads.html': ('Fee Heads', 'Accounts', 'Heads under which fees are charged.', 'feeHeads'),
    'attendance_report.html': ('Attendance Report', 'Attendance', 'Attendance percentage of every student in every course.', 'attendanceReport'),
    'degree_assessment.html': ('Degree Programme Assessment', 'Examination', 'Results summary of every degree programme.', 'degreeAssessment'),
    'assessment.html': ('Assessment', 'Examination', 'Marks submission and results per course.', 'assessment'),
    'rooms.html': ('Rooms', 'Examination', 'Examination rooms and their capacity.', 'rooms'),
    'datesheet.html': ('Datesheet', 'Examination', 'Examination date sheet.', 'datesheet'),
    'promotion_rules.html': ('Promotion Rules', 'Examination', 'Promotion, probation and graduation rules of the university.', 'promotionRules'),
    'degree_applications.html': ('Convocation / Degree Applications', 'Examination', 'Applications for convocation and degrees.', 'degreeApplications'),
    'evaluation_report.html': ('Teacher / Course Evaluation Report', 'Reports', 'Anonymous student ratings of courses and teachers.', 'evaluationReport'),
    'survey_report.html': ('Survey Graduating Student Report', 'Reports', 'Exit survey of graduating students.', 'surveyReport'),
}
EXTRA = {  # (folder, file): spec  — pages that exist for only some roles
    ('super_admin', 'students.html'): ('Students', 'Students', 'Students of the working college.', 'lmsStudents'),
    ('college_admin', 'campuses.html'): ('Campuses', 'Dashboard', 'Your college.', 'campusPage'),
    ('teacher', 'evaluation.html'): ('Course Evaluation Results', 'Reports', 'Anonymous student ratings of your courses.', 'evaluationReport'),
    ('teacher', 'offered_courses_report.html'): PAGES['offered_courses_report.html'],
    ('teacher', 'workload_report.html'): PAGES['workload_report.html'],
    ('teacher', 'classroom.html'): PAGES['classroom.html'],
    ('student', 'evaluation.html'): ('Course Evaluation', 'Academics', 'Rate your courses and teachers.', 'sEvaluation'),
    ('student', 'survey.html'): ('Graduating Student Survey', 'Academics', 'Exit survey for final-semester students.', 'sSurvey'),
    ('super_admin', 'dashboard.html'): ('Dashboard', '', 'Overview of the working college.', 'lmsDashboard'),
    ('college_admin', 'dashboard.html'): ('Dashboard', '', 'Overview of your college.', 'lmsDashboard'),
}
TPL = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | UPR Examination &amp; LMS</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
<link href="../../assets/css/style.css" rel="stylesheet">
<link href="../../assets/css/forms.css" rel="stylesheet">
<link href="../../assets/css/print.css" rel="stylesheet" media="print">
</head>
<body data-root="../../" data-role="{role}">
<div id="app-navbar"></div>
<aside id="app-sidebar"></aside>
<main class="upr-main">
  <nav aria-label="breadcrumb"><ol class="breadcrumb"><li class="breadcrumb-item"><a href="dashboard.html">Home</a></li>{crumb}<li class="breadcrumb-item active">{title}</li></ol></nav>
  <h1 class="page-title">{title}</h1>
  <p class="page-desc">{desc}</p>
{body}
</main>
<footer id="app-footer"></footer>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
<script src="../../assets/js/main.js"></script>
<script src="../../assets/js/data.js"></script>
<script src="../../assets/js/components.js"></script>
<script src="../../assets/js/documents.js"></script>
<script src="../../assets/js/admin.js"></script>
<script src="../../assets/js/affiliation.js"></script>
<script src="../../assets/js/extras.js"></script>
<script src="../../assets/js/lms_pages.js"></script>
<script>UPR.pages.{fn}()</script>
</body>
</html>
'''


def write(folder, name, spec, overwrite=False):
    path = ROOT / folder / name
    if path.exists() and not overwrite:
        return False
    title, group, desc, fn = spec
    body = '<div id="cards"></div>' if fn == 'lmsDashboard' else '<div id="pageBody"></div>'
    crumb = f'<li class="breadcrumb-item">{group}</li>' if group and group != 'Dashboard' else ''
    path.write_text(TPL.format(title=title, role=folder, crumb=crumb, desc=desc, body=body, fn=fn), encoding='utf-8')
    return True


def main():
    n = 0
    for name, spec in PAGES.items():
        for folder in ADMIN:
            n += write(folder, name, spec)
    for (folder, name), spec in EXTRA.items():
        n += write(folder, name, spec, overwrite=name == 'dashboard.html')
    # pages the college admin lacks that already exist for the university admin (read-only copies)
    for name in ('faculties.html', 'departments.html'):
        src, dst = ROOT / 'super_admin' / name, ROOT / 'college_admin' / name
        if src.exists() and not dst.exists():
            dst.write_text(src.read_text(encoding='utf-8').replace('data-role="super_admin"', 'data-role="college_admin"'), encoding='utf-8')
            n += 1
    print(n, 'page(s) written')


if __name__ == '__main__':
    main()
