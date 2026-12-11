# Frontend to Django Backend Mapping

## 1. Scope & Guidelines
This document maps each existing frontend page and template to its required Django backend architecture.
* **Attendance Exclusion**: All attendance features (`attendance.html`, `attendance_monitoring.html`, `attendance_records.html`, `attendance_summary.html`) are **EXCLUDED** from the Django backend scope as instructed. The frontend files will remain untouched.
* **File Preservation**: Existing frontend HTML, CSS, and JS files will be preserved.
* **Integration Strategy**: Static client-side mock loops (currently reading from `data.js`) will be replaced with server-rendered Django templates (DTL) and/or Django REST Framework endpoints with CSRF protection and role-based permissions.

---

## 2. Core Backend Domain Models Overview
* **Authentication & RBAC**: `CustomUser` (Super Admin, College Admin, Teacher, Student), `UserProfile`.
* **Institutional Setup**: `College`, `Department`, `Session`, `Program`, `Semester`.
* **Academics & Faculty**: `Course`, `CourseOffering`, `TeacherAssignment`, `StudentEnrollment`.
* **Examinations & Grading**: `MarksEntry` (Quizzes, Assignments, Midterm, Terminal, Practical), `MarksLockControl`, `Result`, `ResultNotification`, `AwardList`, `Cutlist`.
* **Document Issuance**: `RollNumberSlip`, `DMC`, `Transcript`, `DegreeCertificate`, `DocumentAudit`.
* **Finance & Compliance**: `FeeCategory`, `FeeSchedule`, `CollegeFeePayment`, `StudentChallan`, `Penalty`.
* **System Operations**: `SystemAuditLog`.

---

## 3. Page-by-Page Backend Mapping

### A. Global & Authentication Pages
| Page File | Target Django View / Endpoint | Key Models Involved | Operations & Logic | Required Permissions | Integration / Modification Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `frontend/index.html` | `LandingView` / `portal_index` | `Session`, `Announcement` | Public landing page, portal redirection based on role session. | Public | Replace static portal switcher with dynamic auth-aware redirects. |
| `frontend/templates/login.html` | `AuthLoginView` (`/accounts/login/`) | `CustomUser`, `SystemAuditLog` | Credential validation, multi-role session initialization, redirect to role dashboard. | Public | Add Django CSRF token, standard Django auth form bindings, error messages. |
| `frontend/templates/base.html` | `templates/base.html` | `CustomUser`, `UserProfile` | Master layout inheriting user context, role navigation menus, and university metadata. | Authenticated | Convert hardcoded header/sidebar links to Django template tags (`{% url %}`). |

---

### B. University Admin Portal (`frontend/templates/super_admin/`)
| Page File | Target Django View / Endpoint | Key Models Involved | Operations & Logic | Required Permissions | Integration / Modification Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `dashboard.html` | `SuperAdminDashboardView` | `College`, `StudentEnrollment`, `ResultNotification`, `SystemAuditLog` | Aggregate university statistics, pending approvals, critical deadline alerts. | Super Admin | Replace mock counts with ORM aggregations (`Count`, `Sum`). |
| `colleges.html` | `CollegeListView`, `CollegeCreateUpdateView` | `College`, `Program` | CRUD affiliated colleges, view status (Active/Inactive), link programs. | Super Admin | Bind college data table to queryset; wire modal forms to POST endpoints. |
| `college_admins.html` | `CollegeAdminManagementView` | `CustomUser`, `College` | Provision and assign college administrator credentials and permissions. | Super Admin | Add account creation/activation form with auto-generated secure credentials. |
| `administration.html` | `SystemAdministrationView` | `CustomUser`, `Group`, `Permission` | Manage internal university staff roles, permission groups, and system toggles. | Super Admin | Wire user role allocation table and system configurations. |
| `fee_schedule.html` | `FeeScheduleView` | `FeeSchedule`, `FeeCategory`, `Program` | Configure submission deadlines, late fee grace periods, and category schedules. | Super Admin | Replace static schedule table with live `FeeSchedule` CRUD operations. |
| `fees.html` | `UniversityFeeReconciliationView` | `CollegeFeePayment`, `StudentChallan`, `College` | View university-wide fee reconciliation, filter by session/college, approve payments. | Super Admin | Bind status filters and fee verification actions to backend status transitions. |
| `marks_control.html` | `CentralMarksControlView` | `MarksLockControl`, `CourseOffering`, `College` | Master lock/unlock control for marks entry across colleges; set cut-off deadlines. | Super Admin | Connect lock/unlock buttons to bulk status update endpoints. |
| `award_lists.html` | `UniversityAwardListView` | `MarksEntry`, `CourseOffering`, `College` | Review submitted teacher award lists, verify terminal/internal marks breakdown. | Super Admin | Replace static list with course-wise submitted award list viewer. |
| `cutlists.html` | `UniversityCutlistView` | `Cutlist`, `StudentEnrollment`, `College` | Review, validate, and finalize examination cut lists received from affiliated colleges. | Super Admin | Wire cut list validation actions, filtering by session, college, and program. |
| `roll_number_slips.html` | `UniversityRollNumberSlipView` | `RollNumberSlip`, `StudentEnrollment` | Generate university-wide roll number slips in bulk, track issuance status. | Super Admin | Implement bulk generation job and link to document preview engine. |
| `results.html` | `UniversityResultVerificationView` | `Result`, `MarksEntry`, `ResultNotification` | Result tabulation, gazette preview, cross-checking discrepancies and mismatches. | Super Admin | Replace simulated mismatch logic with live calculations comparing marks vs grades. |
| `notifications.html` | `ResultNotificationManagementView` | `ResultNotification`, `Result` | Draft, approve, and officially publish provisional and final result notifications. | Super Admin | Implement status workflow: `Draft` -> `Provisional` -> `Final Notified`. |
| `phd_notifications.html`| `PostgraduateNotificationView` | `ResultNotification`, `StudentEnrollment` | Specialized notification publishing for MPhil/PhD thesis and defense records. | Super Admin | Filter for postgraduate enrollments; support thesis evaluation grading fields. |
| `dmc.html` | `UniversityDMCManagementView` | `DMC`, `Result`, `DocumentAudit` | Issue, verify, print, and track original and duplicate Detailed Marks Certificates. | Super Admin | Wire DMC generation, status transitions (`Generated`, `Printed`, `Issued`). |
| `transcripts.html` | `UniversityTranscriptView` | `Transcript`, `Result`, `DocumentAudit` | Issue cumulative and final official transcripts, record serial tracking. | Super Admin | Connect serial number assignment and transcript printing status updates. |
| `degrees.html` | `UniversityDegreeView` | `DegreeCertificate`, `Result`, `DocumentAudit` | Verify degree eligibility for graduating students, manage degree printing queue. | Super Admin | Connect eligibility verification checks and degree serial number assignment. |
| `penalties.html` | `UniversityPenaltyView` | `Penalty`, `CustomUser`, `College` | Impose, track, waive, or clear examination and administrative penalties/fines. | Super Admin | Implement penalty lifecycle management with audit logging. |
| `audit_logs.html` | `SystemAuditLogView` | `SystemAuditLog` | Paginated, searchable historical log of all critical system transactions. | Super Admin | Connect to automated Django signals/middleware logging user actions. |

---

### C. College Admin Portal (`frontend/templates/college_admin/`)
| Page File | Target Django View / Endpoint | Key Models Involved | Operations & Logic | Required Permissions | Integration / Modification Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `dashboard.html` | `CollegeAdminDashboardView` | `StudentEnrollment`, `CourseOffering`, `CollegeFeePayment` | Display college-specific metrics (enrolled students, courses, submission statuses). | College Admin | Scope queries strictly to `request.user.college`. |
| `profile.html` | `CollegeProfileView` | `College` | View and edit college contact details, address, authorized signatory info. | College Admin | Connect form to update college profile data. |
| `semesters.html` | `CollegeSemesterView` | `Semester`, `Session`, `Program` | View active academic semesters and program offerings for the college. | College Admin | Populate active semester list filtered by college affiliated programs. |
| `teachers.html` | `CollegeTeacherManagementView` | `CustomUser`, `TeacherAssignment`, `Department` | Register faculty, assign departments, and maintain faculty user accounts. | College Admin | Wire teacher registration modal and credential dispatch. |
| `students.html` | `CollegeStudentManagementView` | `CustomUser`, `StudentEnrollment`, `Program` | Register students, import rosters, manage student enrollment status. | College Admin | Replace mock list with college-scoped student roster and add/edit forms. |
| `courses.html` | `CollegeCourseAllocationView` | `CourseOffering`, `Course`, `TeacherAssignment` | Allocate offered courses to teachers for each program and semester section. | College Admin | Connect course allocation form to assign teacher to `CourseOffering`. |
| `marks_monitoring.html` | `CollegeMarksMonitoringView` | `MarksEntry`, `CourseOffering` | Track internal teacher marks entry progress and review before final submission. | College Admin | Replace mock progress bars with real-time marks entry completion rates. |
| `lock_unlock.html` | `CollegeLockRequestView` | `MarksLockControl` | View marks lock status; submit unlock requests to the University Admin. | College Admin | Implement unlock request workflow targeting university admin review. |
| `cutlists.html` | `CollegeCutlistView` | `Cutlist`, `StudentEnrollment` | Prepare and submit examination cut lists to the University Controller Office. | College Admin | Connect cut list compilation engine and submission button. |
| `roll_number_slips.html` | `CollegeRollNumberSlipView` | `RollNumberSlip`, `StudentEnrollment` | Access, filter, and print roll number slips released by the university. | College Admin | Bind slip availability to university release status and fee clearance. |
| `fee_records.html` | `CollegeFeeRecordView` | `CollegeFeePayment`, `StudentChallan` | Track college fee payments to university and student challan statuses. | College Admin | Connect fee submission records and challan verification uploads. |
| `results.html` | `CollegeResultView` | `ResultNotification`, `Result` | Inspect officially published results and gazettes for college students. | College Admin | Show only notified results for students enrolled in the college. |
| `reports.html` | `CollegeReportView` | `StudentEnrollment`, `MarksEntry`, `Result` | Generate college enrollment summaries, pass percentage analytics, and export CSV/PDF. | College Admin | Implement backend reporting querysets and export handlers. |
| `attendance_monitoring.html` | *None* | *None* | **[EXCLUDED FROM BACKEND IMPLEMENTATION]** Kept as static frontend page. | *N/A* | Retain template without Django backend models or endpoints. |

---

### D. Teacher Portal (`frontend/templates/teacher/`)
| Page File | Target Django View / Endpoint | Key Models Involved | Operations & Logic | Required Permissions | Integration / Modification Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `dashboard.html` | `TeacherDashboardView` | `CourseOffering`, `TeacherAssignment`, `MarksLockControl` | Summary of assigned courses, submission deadlines, and lock states. | Teacher | Query courses where `teacher == request.user`. |
| `profile.html` | `TeacherProfileView` | `CustomUser`, `UserProfile` | View and edit personal profile, department, and contact information. | Teacher | Bind profile view and update form. |
| `courses.html` | `TeacherCourseListView` | `CourseOffering`, `TeacherAssignment` | View list of assigned courses for current semester, syllabus details. | Teacher | Display assigned offerings with links to marks entry and student rosters. |
| `students.html` | `TeacherStudentRosterView` | `StudentEnrollment`, `CourseOffering` | View student list enrolled in each assigned course. | Teacher | Scope student enrollment query to assigned course offerings. |
| `marks_entry.html` | `TeacherMarksEntryView` | `MarksEntry`, `MarksLockControl`, `StudentEnrollment` | Interactive marks sheet for Quizzes, Assignments, Midterm, and Terminal marks. | Teacher | Replace mock input handlers with REST API / Django form saving draft/submitted marks; check lock status before save. |
| `marks_status.html` | `TeacherMarksStatusView` | `MarksEntry`, `MarksLockControl` | Overview of submission statuses (Draft, Submitted, Locked) across all courses. | Teacher | Bind live status cards and lock indicators. |
| `attendance.html` | *None* | *None* | **[EXCLUDED FROM BACKEND IMPLEMENTATION]** Kept as static frontend page. | *N/A* | Retain template without Django backend models or endpoints. |
| `attendance_records.html`| *None* | *None* | **[EXCLUDED FROM BACKEND IMPLEMENTATION]** Kept as static frontend page. | *N/A* | Retain template without Django backend models or endpoints. |

---

### E. Student Portal (`frontend/templates/student/`)
| Page File | Target Django View / Endpoint | Key Models Involved | Operations & Logic | Required Permissions | Integration / Modification Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `dashboard.html` | `StudentDashboardView` | `StudentEnrollment`, `Result`, `StudentChallan` | Student academic overview, latest GPA/CGPA, exam notices, registered courses. | Student | Scope data strictly to `student == request.user`. |
| `profile.html` | `StudentProfileView` | `CustomUser`, `StudentEnrollment`, `College` | View verified student registration info, program, session, and photo. | Student | Read-only profile view with personal contact update options. |
| `password.html` | `StudentPasswordChangeView` | `CustomUser` | Update student account password. | Student | Integrate standard Django `PasswordChangeView`. |
| `registration.html` | `StudentRegistrationView` | `StudentEnrollment`, `CourseOffering` | Semester course registration and verification of offered subjects. | Student | Connect registration submission and enrollment status tracking. |
| `courses.html` | `StudentCourseListView` | `StudentEnrollment`, `CourseOffering` | View list of actively enrolled courses, credit hours, and instructors. | Student | Populate from confirmed `StudentEnrollment` records. |
| `marks.html` | `StudentMarksView` | `MarksEntry`, `MarksLockControl` | View internal assessment marks only if submitted and published. | Student | Filter marks: hide internal components if not marked submitted/released. |
| `results.html` | `StudentResultView` | `Result`, `ResultNotification` | View semester examination results once officially notified by university. | Student | Gate result visibility behind `is_notified=True` and absence of holds. |
| `fee_record.html` | `StudentFeeRecordView` | `StudentChallan`, `FeeSchedule` | View semester challans, payment deadlines, paid status, and download challan PDF. | Student | Query student challans; replace mock records with live fee statuses. |
| `roll_number_slip.html` | `StudentRollNumberSlipView` | `RollNumberSlip`, `StudentChallan` | View and print examination roll number slip if fee cleared and approved. | Student | Apply business rule: block slip if fee unpaid or status inactive; link to printable layout. |
| `dmc.html` | `StudentDMCView` | `DMC`, `Result` | View Detailed Marks Certificate status and download official preview if issued. | Student | Check issuance status (`Printed`/`Issued`) before enabling preview/download. |
| `transcript.html` | `StudentTranscriptView` | `Transcript`, `Result` | View multi-semester transcript status and cumulative academic standing. | Student | Enable view only for permitted degree stages with no pending holds. |
| `attendance.html` | *None* | *None* | **[EXCLUDED FROM BACKEND IMPLEMENTATION]** Kept as static frontend page. | *N/A* | Retain template without Django backend models or endpoints. |
| `attendance_summary.html`| *None* | *None* | **[EXCLUDED FROM BACKEND IMPLEMENTATION]** Kept as static frontend page. | *N/A* | Retain template without Django backend models or endpoints. |

---

### F. Official Document Templates (`frontend/templates/documents/`)
| Document Template | Target Django View / Service | Key Models Involved | Generation Logic & Security | Required Permissions | Integration / Modification Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `roll_number_slip.html` | `DocumentRollNumberSlipView` | `RollNumberSlip`, `StudentEnrollment`, `CourseOffering` | Render individual student roll number slip with candidate photo, venue, and course timetable. | Super Admin, College Admin, Student | Replace hardcoded mock student variables with template context variables; preserve print CSS. |
| `dmc_preview.html` | `DocumentDMCView` | `DMC`, `Result`, `MarksEntry`, `Program` | Official Detailed Marks Certificate with security barcode/serial, semester course grades, GPA/CGPA. | Super Admin, College Admin, Student (if issued) | Convert mock course loops to `{% for course in dmc.courses %}`; integrate verified controller signature placeholder. |
| `transcript_preview.html` | `DocumentTranscriptView` | `Transcript`, `Result`, `StudentEnrollment` | Multi-semester comprehensive transcript with total credit hours, CGPA, and official remarks. | Super Admin, College Admin, Student (if issued) | Map dynamic semester grouping from backend academic history. |
| `degree_preview.html` | `DocumentDegreeView` | `DegreeCertificate`, `Result`, `Program` | Official convocation / degree certificate with degree title, distinction honors, and issue date. | Super Admin | Bind verified graduate records; restrict access strictly to university examination branch. |

---

## 4. Summary of Pages Requiring Frontend Integration / Modification
1. **Forms & Modals**: All create/edit modals across Admin, College, and Teacher pages currently trigger client-side JavaScript alerts. These will be updated to submit via Django forms or AJAX REST calls with CSRF tokens.
2. **Dynamic Data Binding**: Hardcoded tables reading from `DATA` in `data.js` will receive Django context variables (`{% for item in items %}`) or fetch JSON from Django REST endpoints.
3. **Session & Auth State**: `sessionStorage.getItem('upr_student_idx')` and `D.ME` switches will be replaced by standard Django session cookies and request authentication (`request.user`).
4. **Attendance Navigation**: Links pointing to attendance pages will remain operational in the UI, but will display an informational notice or remain disconnected from backend endpoints.
