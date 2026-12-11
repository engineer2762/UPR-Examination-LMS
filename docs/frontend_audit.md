# Frontend Audit Report: UPR Affiliated Colleges Examination & LMS

## 1. Executive Summary & Project Structure
The frontend project is a comprehensive multi-portal interface for the University of Poonch Rawalakot (UPR) Affiliated Colleges Examination and Academic Management System. It is built as static HTML/CSS/JavaScript with responsive tables, modal dialogs, status badges, print/PDF layouts, and simulated workflows.

The project structure is organized as follows:
```
D:\FYP\
├── docs\                              # Documentation & audit records
├── frontend\
│   ├── index.html                     # Portal landing & navigation index
│   ├── README.md                      # Frontend documentation
│   ├── assets\
│   │   ├── css\                       # Stylesheets (4 files)
│   │   ├── images\                    # Static image assets (2 files)
│   │   └── js\                        # Client-side scripts & mock data (18 files)
│   └── templates\
│       ├── base.html                  # Shared layout template / reference
│       ├── login.html                 # Authentication login page
│       ├── documents\                 # Printable document templates (4 files)
│       ├── super_admin\               # University Admin Portal (18 files)
│       ├── college_admin\             # College Admin Portal (14 files)
│       ├── teacher\                   # Teacher Portal (8 files)
│       └── student\                   # Student Portal (13 files)
├── project_files.txt                  # Workspace file list
└── requirements.txt                   # Backend Python dependencies
```

Total HTML templates: **58**  
Total CSS files: **4**  
Total JavaScript files: **18**  
Total Portals: **4**

---

## 2. Portals and Page Inventory

### A. University Admin Portal (`frontend/templates/super_admin/`) — 18 Pages
Centralized university-level administration, examination management, document generation, and control.
1. `administration.html` — System user accounts, role management, and operational controls.
2. `audit_logs.html` — University-wide audit trail recording actions, timestamps, and modules.
3. `award_lists.html` — Award list tracking, review, and verification per college/course.
4. `colleges.html` — Affiliated college registration, profiles, and active status tracking.
5. `college_admins.html` — Assignment and management of affiliated college admin accounts.
6. `cutlists.html` — Examination cut lists generation, validation, and review per college/semester.
7. `dashboard.html` — University overview dashboard with KPI metrics, notices, and quick stats.
8. `degrees.html` — Final degree eligibility verification, serial allocation, and degree printing.
9. `dmc.html` — Detailed Marks Certificate (DMC) generation, batch printing, and verification.
10. `fees.html` — University-wide affiliation, examination, and student fee reconciliation.
11. `fee_schedule.html` — Fee schedule definition, fee deadlines, and late fee configurations.
12. `marks_control.html` — Centralized marks lock/unlock control across colleges and courses.
13. `notifications.html` — Official gazette and result notifications release management.
14. `penalties.html` — Student and college penalties, fines, disciplinary cases, and waiver tracking.
15. `phd_notifications.html` — Specialized notifications and records for postgraduate/PhD candidates.
16. `results.html` — Result verification, gazette review, status conflict resolution, and approval.
17. `roll_number_slips.html` — University roll number slips generation and dispatch tracking.
18. `transcripts.html` — Official multi-semester and final transcript issuing and verification.

### B. College Admin Portal (`frontend/templates/college_admin/`) — 14 Pages
Affiliated college-level operations, student admissions, teacher management, and course handling.
1. `attendance_monitoring.html` — College-wide student attendance tracking (Excluded from backend implementation).
2. `courses.html` — Offered courses, program allocation, and teacher assignments.
3. `cutlists.html` — College cutlist review and exam submission preparation.
4. `dashboard.html` — College administration KPI dashboard, alerts, and college stats.
5. `fee_records.html` — College-level student fee collection, submission status, and challans.
6. `lock_unlock.html` — Course marks entry locking and unlock request status.
7. `marks_monitoring.html` — Review of internal teacher marks submissions and progress tracking.
8. `profile.html` — Affiliated college administrative profile and contact details.
9. `reports.html` — Tabular reports, enrollment summaries, and academic progress exports.
10. `results.html` — College-level semester result display and gazette inspection.
11. `roll_number_slips.html` — Distribution and printing of student roll number slips.
12. `semesters.html` — Active semester planning, section management, and session coordination.
13. `students.html` — Student registration, bio-data, enrollment, and status management.
14. `teachers.html` — College faculty roster, department allocation, and account credentials.

### C. Teacher Portal (`frontend/templates/teacher/`) — 8 Pages
Instructor classroom and assessment workflows.
1. `attendance.html` — Daily class attendance marking (Excluded from backend implementation).
2. `attendance_records.html` — Historical attendance records review (Excluded from backend implementation).
3. `courses.html` — Assigned courses and enrolled student lists.
4. `dashboard.html` — Teacher dashboard displaying assigned courses, deadlines, and pending tasks.
5. `marks_entry.html` — Sessional, quiz, assignment, and terminal marks entry interface.
6. `marks_status.html` — Marks submission status, lock indicators, and submission confirmation.
7. `profile.html` — Teacher faculty profile and personal information.
8. `students.html` — Student roster for assigned courses.

### D. Student Portal (`frontend/templates/student/`) — 13 Pages
Student self-service portal for academic records, registration, and documents.
1. `attendance.html` — Student daily attendance record view (Excluded from backend implementation).
2. `attendance_summary.html` — Subject-wise attendance percentages (Excluded from backend implementation).
3. `courses.html` — Registered courses, credit hours, and instructor details.
4. `dashboard.html` — Student personal dashboard with GPA summary, notices, and registered courses.
5. `dmc.html` — Student DMC view and download request.
6. `fee_record.html` — Fee challan history, dues, paid records, and bank receipts.
7. `marks.html` — Assessment breakdown (quizzes, assignments, mid-terms, sessionals).
8. `password.html` — Student security settings and password update.
9. `profile.html` — Student bio-data, registration details, degree program, and photo.
10. `registration.html` — Semester course enrollment and registration submission.
11. `results.html` — Published semester examination results and grade points.
12. `roll_number_slip.html` — Examination roll number slip viewing and printing.
13. `transcript.html` — Official cumulative transcript view and verification status.

---

## 3. Global & Document Templates

### Global Templates
* `frontend/index.html` — Portal directory and demo role switcher.
* `frontend/templates/base.html` — Master page layout skeleton.
* `frontend/templates/login.html` — Multi-role authentication page.

### Official Document Templates (`frontend/templates/documents/`)
Dedicated printable HTML documents with standard university styling and print CSS:
* `degree_preview.html` — Formal degree certificate layout with registration and conferral details.
* `dmc_preview.html` — Official Detailed Marks Certificate with course breakdown and grading scheme.
* `roll_number_slip.html` — Exam roll number slip with candidate details, course schedule, and instructions.
* `transcript_preview.html` — Comprehensive multi-semester academic transcript layout.

---

## 4. CSS & JavaScript Inventory

### CSS Stylesheets (4 files)
* `frontend/assets/css/style.css` — Core design system, navigation bars, tables, buttons, cards, modals, and responsive layout rules.
* `frontend/assets/css/student.css` — Student portal layout enhancements, stat cards, and student navigation.
* `frontend/assets/css/login.css` — Authentication screen layout and role switchers.
* `frontend/assets/css/print.css` — Specialized `@media print` rules for formal certificates, DMCs, and slips.

### JavaScript Files (18 files)
* `admin.js` — Super admin UI interactions, college/admin table filters, and modal handling.
* `attendance.js` — Mock attendance management logic (Marked excluded from backend scope).
* `components.js` — Shared UI components, toast notifications, dialogs, and table pagination helpers.
* `cutlists.js` — Cut list filtering, generation, and simulated verification routines.
* `dashboard.js` — Metric calculations, charts, and dashboard widgets.
* `data.js` — Primary fictional dataset and relation structures.
* `degrees.js` — Degree eligibility logic, status transitions, and modal triggers.
* `dmc.js` — DMC record search, generation triggers, and document preview launchers.
* `documents.js` — Document preview generators and query parameter passers.
* `fees.js` — Fee category calculation, schedule update handling, and penalty association.
* `lock_control.js` — Locking/unlocking logic for course marks and deadline tracking.
* `main.js` — Global client-side navigation, mobile drawer toggles, and base helpers.
* `marks.js` — Marks validation, total/grade calculation, and draft/submit state management.
* `pdf.js` — Client-side print-to-PDF hooks and document printing triggers.
* `results.js` — Result verification workflows, mismatch flags, and notification state logic.
* `student.js` — Student portal view rendering, fee summary, and document availability gates.
* `teacher_courses.js` — Teacher course listings and student roster bindings.
* `transcripts.js` — Transcript issue status, duplicate/revised handling, and preview calls.

---

## 5. Frontend Sample Data & Mock Files
The frontend operates using client-side mock data:
1. `frontend/assets/js/data.js`:
   * Fictional datasets for Academic Sessions, Years, and 8 Degree Programs (`D.programs`).
   * 6 Affiliated Colleges (`D.colleges`) and associated College Admins (`D.admins`).
   * 11 Faculty Teachers (`D.teachers`) across multiple colleges and departments.
   * 21 Assigned Courses (`D.courses`) with credit hours, theory/practical flags, and lock states.
   * Procedurally generated Student cohort (`D.students`) with roll numbers, registration numbers, parentage, and semesters.
   * Simulated Course Marks and Grading scale (`D.courseMarks`, `D.grade`).
   * Result records with notification states (`D.results`, `D.refreshVer`) and mismatch simulations.
   * Degree eligibility, DMC records, and Transcripts (`D.degrees`, `D.dmc`, `D.transcripts`).
   * College fee payments, Fee schedules, and Penalty records (`D.fees`, `D.sched`, `D.penalties`).
   * Simulated University Audit logs (`D.audit`).
2. `frontend/assets/js/student.js`:
   * Local session state simulator (`sessionStorage.getItem('upr_student_idx')`).
   * Student-level fee breakdown with simulated bank challan IDs.
   * Exam eligibility rules simulation (e.g. active status, registration confirmation, fee payment).
