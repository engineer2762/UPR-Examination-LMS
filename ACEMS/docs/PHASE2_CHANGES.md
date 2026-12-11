# Phase 2 — Affiliated-College alignment with the main LMS (lms.upr.edu.pk)

This system is **only for the colleges affiliated with the University of Poonch Rawalakot**. The main LMS lists
Main Campus, Mong Campus and Sub Campus Haveli *as well as* the affiliated colleges; this project deliberately
keeps **only the affiliated colleges** (the rows under "Affiliated Colleges" in the screenshot).

## What was changed

| Area | Change |
|---|---|
| Campus list page | Renamed **Affiliated Colleges**. Columns: #, College, Code, Id, Type, Address, Phone, Affiliation No., Status, **Select College**. "All Affiliated Colleges" button clears the selection. |
| Header | Super Admin header now reads **All Affiliated Colleges** (was "Main Campus") or the selected college. |
| Campus scoping | **Server-side.** Selection is stored in the Django session (`campus_select` action). `/api/bootstrap/` then returns only that college's students, courses, cut lists, fees, challans, audit rows, teachers, result requests and admissions. The college list itself is never filtered, so the picker always works. Previously this was a client-side filter only. |
| College model | New fields: `gender_type` (Boys / Girls / Co-Education), `affiliation_number`, `affiliation_date`. Editable in Manage Colleges. |
| Faculties & Departments | New models `Faculty` -> `Department` -> `Program.department`. New pages `faculties.html`, `departments.html`; Program form has a Department field. Dashboard tiles are now live (they previously pointed at the colleges page). |
| Admissions | New `AdmissionApplication` model. College Admin page `admissions.html`: add/edit applications (only for programs the college is **affiliated** to offer), **Generate Merit List** (top N by merit), Select / Reject, **Admit as student** (creates the student user, roll number `COLLEGE-PROGRAM-YY-NNN`, Semester 1, one-time temporary password). University Admin gets a read-only view. |
| Notice Board | New `Notice` model + `notice_board.html` for all four roles. University admin posts to all colleges or one; college admin posts only to their own college (forced server-side); teachers and students read notices for their own college and audience. |
| Teacher / Student menus | Regrouped like the main LMS: Dashboard, Academics, Examination, (Accounts), Notice Board. |
| Seed data | `seed_demo` now also creates faculties, departments, program links, affiliation details, 5 sample applications and 2 notices. New command **`python manage.py seed_affiliated_colleges`** loads the real colleges from the screenshot (Kahuta, Abbaspur boys/girls, Hajira boys/girls, Muhammadan Science College Hajira, Bagh PG College). It is idempotent and creates no users. |
| Django admin | Faculty, Department, AdmissionApplication, Notice registered. |

## Files

New: `apps/academics/migrations/0003_faculties_admissions_notices.py`, `apps/exams/test_affiliation.py`,
`apps/exams/management/commands/seed_affiliated_colleges.py`, `frontend/assets/js/affiliation.js`,
`frontend/templates/super_admin/{faculties,departments,admissions,notice_board}.html`,
`frontend/templates/college_admin/{admissions,notice_board}.html`,
`frontend/templates/{teacher,student}/notice_board.html`, `docs/PHASE2_CHANGES.md`, `docs/REMAINING_WORK.md`.

Modified: `apps/academics/models.py`, `apps/academics/admin.py`, `apps/exams/bootstrap.py`, `apps/exams/actions.py`,
`apps/exams/views.py`, `apps/exams/management/commands/seed_demo.py`, `frontend/assets/js/{main,admin,dashboard}.js`,
`frontend/templates/super_admin/campuses.html`.

## Part 2 — remaining work completed

| Area | Change |
|---|---|
| Employees | Teachers have **designation** and **joining date** (`accounts` migration 0005). New University Admin page **All Employees** (college admins + teachers, honours the selected college). |
| Admissions seats | `CollegeProgram.seats` = approved intake. **Approved Seats** button (college admin). Selecting beyond the limit is refused; the merit list uses the stored seats when none are typed. Program/Session dropdowns now default to the ones that have pending applications. |
| CSV export | `/api/export/admissions.csv` (merit-ranked) and `/api/export/attendance.csv`, University/College admin only, scoped like the API. Cells starting with `= + - @` are neutralised against spreadsheet formula injection. |
| Notice Board | Optional **expiry date**; expired notices are hidden from teachers/students (admins still see them). |
| Attendance | **Now persistent** (`AttendanceSession` / `AttendanceEntry`, migration academics 0004). Teacher submits per lecture for every enrolled student; final once submitted; no future dates; only the course's own teacher. Students get attendance history + per-course summary (75% warning). College and University admins get Attendance Monitoring + CSV. The attendance pages are no longer blocked. |
| Custom Fields | `CustomField` definitions (university-wide or per college; student or teacher; text/number/date/choice; required) and values stored per record. Page: **Custom Fields**. Duplicate labels are refused. A college admin can only define fields for their own college and fill values for their own students/teachers. |
| Print Course Registration | Printable registration card per student (University and College admin). The dashboard tile now opens it. |
| Bug fix | Admissions/Notice pages read `D.role`, which does not exist, so college-admin buttons were hidden. They now read the page's `data-role`. |
| Stale tests fixed | Four tests that failed before this work were out of date with product changes (Gmail-only email, `to` required on result requests, university-issued roll slips, password required on student create). Updated to current behaviour; no application code was changed for them. |

New files in Part 2: `apps/academics/migrations/0004_*.py`, `apps/accounts/migrations/0005_*.py`,
`frontend/templates/{super_admin,college_admin}/custom_fields.html`, `registration_print.html`,
`frontend/templates/super_admin/{employees,attendance_monitoring}.html`.

## Verification (final)
* **141 tests pass** (`python manage.py test --debug-mode`, SQLite, Django 6.1.3). `check` clean, `makemigrations --check` clean.
* **Browser-tested** in headless Chromium against a seeded server, with **zero JavaScript errors** across all four roles (about 40 pages): campus picker (select + reset), add faculty, add custom field + fill-values form, approved seats, merit list, admit-as-student (roll number `PVDC-BSCS-26-001` created), registration card content, posting a notice (college admin -> student sees it, student has no manage buttons), teacher attendance submit (becomes "Submitted"), student attendance history + summary, University Admin admissions read-only.
* **Not run:** PostgreSQL (SQLite only here) and Safari/Firefox (Chromium only). Bootstrap was served from a local copy because the sandbox cannot reach the CDN.

## Part 3 — everything that was left is now built

| Area | What was added |
|---|---|
| **Online admission (public)** | `/apply/` needs no login: choose an affiliated college, a program that college is approved to offer, enter marks and optional documents. The applicant gets a **tracking code** and, if the college charges a fee, a **challan number**. `/apply/status/` shows the status after entering tracking code **and** CNIC (same error for any mismatch, so codes cannot be guessed). Protections: honeypot field, per-IP hourly limit (`APPLY_RATE_LIMIT`), CNIC format check, duplicate CNIC per program/session blocked, files validated by real content (PDF/JPG/PNG, 3 MB). The login page links to both pages. |
| **Application fee** | Each college has an **application fee** (Manage Colleges). New applications are *Unpaid* until the college admin marks them paid; unpaid applicants cannot be selected and are skipped by the merit list. Printable fee challan. |
| **Application documents** | College admin attaches/removes CNIC, certificates, photo (max 6 per application). Stored in `private_media/` (outside the web root) and downloadable only through a permission-checked view by that college's admin or the university admin; sent as attachment with `nosniff`. |
| **Admit credentials** | Admitting now shows a **persistent dialog** (copy / print slip) with the roll number and one-time password, and **emails** them when the applicant gave an address (works with the SMTP settings in `.env`; console backend in development). |
| **Bulk Excel import** | College admin: Students -> *Import students (Excel)*. Template download, up to 500 rows / 2 MB, per-row validation (affiliated program, session, semester, email, duplicate roll numbers), partial success report, downloadable one-time login list. Formula cells are never evaluated. |
| **Student photos & ID cards** | *ID Cards & Photos* page: upload/replace/remove each student's photo (validated, re-encoded to JPEG), print one ID card or all cards of a program. |
| **Department heads & courses** | Head name/designation on departments; **Department Courses** page lists every course of a department's programs by semester. |
| **Notice attachments & receipts** | Up to 5 attachments per notice (same private storage; visible only to people who can see the notice). Readers get a **New** badge that clears once read; administrators see **Read by N**. |
| **Attendance extras** | **Shortage report** (below the minimum %) for teacher / college admin / university admin with CSV. **Correction requests**: teacher asks, college admin approves or rejects (approval updates the record; every step is audited). **Roll-slip rule**: after `ATTENDANCE_MIN_LECTURES` lectures, attendance below `ATTENDANCE_MIN_PERCENT` makes a student ineligible for the slip (set the percentage to 0 to disable). |
| **Custom fields everywhere** | Active custom fields appear as columns and in the profile pop-up of the student and teacher tables, and in `students.csv` / `teachers.csv` exports. |
| Fixes | `seed_demo --reset` now clears custom fields; seed adds department heads. New migration `academics/0005` (also back-fills tracking codes for existing applications). |

New files in Part 3: `apps/exams/views_extra.py`, `uploads.py`, `student_admin.py`, `apps/academics/storage.py`,
`apps/academics/migrations/0005_*.py`, `apps/exams/test_complete.py`, `frontend/assets/js/extras.js`,
`frontend/templates/apply.html`, and pages `department_courses`, `student_cards`, `attendance_shortage`, `attendance_corrections` (per role).

### Final verification
* **172 automated tests pass** (`python manage.py test --debug-mode`, SQLite, Django 6.1.3); `check` and `makemigrations --check` clean.
* **Browser-tested** in headless Chromium against a seeded server with **zero JavaScript errors**: public apply + status lookup; document upload/link; fee-paid -> select -> admit; credentials dialog (and the new student then logged in with them); notice + attachment, student sees **New** then it clears; photo upload and ID-card print; Excel import (1 created, 1 rejected row reported, login CSV offered); custom-field column; department courses with head; teacher attendance -> shortage -> correction request -> college admin approves.
* **Not run:** PostgreSQL, real SMTP sending, Firefox/Safari, phone-size layouts. Bootstrap was served from a local copy because the sandbox cannot reach the CDN.

## How to apply on your machine

```powershell
.\.venv-pg\Scripts\Activate.ps1
python manage.py migrate                      # applies academics 0003-0005, accounts 0005
python manage.py seed_affiliated_colleges     # optional: real colleges from the screenshot
python manage.py runserver 127.0.0.1:8000
```
Hard-refresh the browser (Ctrl+F5) once: `main.js` and `admin.js` changed.

## Part 2 — remaining work completed

| Area | Change |
|---|---|
| Employees | Teachers have **designation** and **joining date** (`accounts` migration 0005). New University Admin page **All Employees** (college admins + teachers, honours the selected college). |
| Admissions seats | `CollegeProgram.seats` = approved intake. **Approved Seats** button (college admin). Selecting beyond the limit is refused; the merit list uses the stored seats when none are typed. Program/Session dropdowns now default to the ones that have pending applications. |
| CSV export | `/api/export/admissions.csv` (merit-ranked) and `/api/export/attendance.csv`, University/College admin only, scoped like the API. Cells starting with `= + - @` are neutralised against spreadsheet formula injection. |
| Notice Board | Optional **expiry date**; expired notices are hidden from teachers/students (admins still see them). |
| Attendance | **Now persistent** (`AttendanceSession` / `AttendanceEntry`, migration academics 0004). Teacher submits per lecture for every enrolled student; final once submitted; no future dates; only the course's own teacher. Students get attendance history + per-course summary (75% warning). College and University admins get Attendance Monitoring + CSV. The attendance pages are no longer blocked. |
| Custom Fields | `CustomField` definitions (university-wide or per college; student or teacher; text/number/date/choice; required) and values stored per record. Page: **Custom Fields**. Duplicate labels are refused. A college admin can only define fields for their own college and fill values for their own students/teachers. |
| Print Course Registration | Printable registration card per student (University and College admin). The dashboard tile now opens it. |
| Bug fix | Admissions/Notice pages read `D.role`, which does not exist, so college-admin buttons were hidden. They now read the page's `data-role`. |
| Stale tests fixed | Four tests that failed before this work were out of date with product changes (Gmail-only email, `to` required on result requests, university-issued roll slips, password required on student create). Updated to current behaviour; no application code was changed for them. |

New files in Part 2: `apps/academics/migrations/0004_*.py`, `apps/accounts/migrations/0005_*.py`,
`frontend/templates/{super_admin,college_admin}/custom_fields.html`, `registration_print.html`,
`frontend/templates/super_admin/{employees,attendance_monitoring}.html`.

## Verification (final)
* **141 tests pass** (`python manage.py test --debug-mode`, SQLite, Django 6.1.3). `check` clean, `makemigrations --check` clean.
* **Browser-tested** in headless Chromium against a seeded server, with **zero JavaScript errors** across all four roles (about 40 pages): campus picker (select + reset), add faculty, add custom field + fill-values form, approved seats, merit list, admit-as-student (roll number `PVDC-BSCS-26-001` created), registration card content, posting a notice (college admin -> student sees it, student has no manage buttons), teacher attendance submit (becomes "Submitted"), student attendance history + summary, University Admin admissions read-only.
* **Not run:** PostgreSQL (SQLite only here) and Safari/Firefox (Chromium only). Bootstrap was served from a local copy because the sandbox cannot reach the CDN.

## How to apply on your machine

```powershell
.\.venv-pg\Scripts\Activate.ps1
python manage.py migrate                      # applies academics 0003-0005, accounts 0005
python manage.py seed_affiliated_colleges     # optional: real colleges from the screenshot
python manage.py runserver 127.0.0.1:8000
```
Hard-refresh the browser (Ctrl+F5) once: `main.js` and `admin.js` changed.

## Verification (run in my sandbox on SQLite, Django 6.1.3)
* `manage.py check` clean; `makemigrations --check` reports no changes.
* 19 new tests (`apps/exams/test_affiliation.py`) all pass: campus scoping, faculty/department/program link, affiliated-program enforcement for admissions, merit + admit flow, cross-college isolation, role gates, notice visibility, page rendering.
* Regression: exams + accounts 92 tests, academics 33 tests. **4 tests fail, and they failed identically before any change** (see below). No new failures.
* Not run: PostgreSQL (no database in the sandbox) and a real browser. The JS passes `node --check` and the pages render with HTTP 200, but I have not clicked through the UI. Please do a visual pass.

## Tests that already failed before Phase 2 (not caused by this work)
`ProfileAndPasswordTests.test_profile_email`, `ResultTests.test_modify_rules`, `StudentTests.test_roll_slip_eligibility`
(apps.exams) and `Stage4StudentManagementTests.test_super_admin_can_create_student_in_any_college` (apps.academics).
They look date-dependent (the seed uses fixed 2026 dates and today is December 2026) but I did not investigate.
Run the suite with `python manage.py test --debug-mode`: without `--debug-mode` the runner forces DEBUG off and `seed_demo` refuses to run.
