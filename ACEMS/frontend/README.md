# UPR Affiliated Colleges – Examination & LMS Management System (Frontend Prototype)

Frontend only: HTML5, CSS3, Bootstrap 5 and Vanilla JavaScript. All records are fictional sample data. Changes are temporary and are not saved to a server or permanent database.

## Run
Open `index.html` in a browser (internet is required for Bootstrap / Bootstrap Icons CDN), then select one of the four portal experiences. Login is a role simulation only; it is not authentication. Real authentication, role permissions, validation, persistence and audit enforcement must be implemented in the backend.

## Portals
- Controller of Examinations / University Admin
- College Admin
- Teacher
- Student

## Requirement-focused modules
- Student course registration form with mandatory review/confirmation and course selection
- College, program, semester, academic session, course and teacher assignment management
- Separate semester-wise, discipline-wise, theory and practical cutlists
- Teacher-assigned sessional marks entry, validation, submission and status monitoring
- University-level marks lock/unlock and scheduled lock controls; College Admin cannot override a central lock
- Result status verification, notifications, award lists and PhD semester-number notifications
- Penalty records and compliance verification
- College-specific fee deadlines, separate B.Ed schedule, fee submission records and financial-year reports
- Roll number slip access and print/download preview
- Transcript, Duplicate / Revised transcript and DMC generation/preview/print
- Degree printing workflow using a placeholder format pending the Degree Section's approved design
- Audit log views for examination-related actions

## Important scope notes
- Attendance, attendance percentages, attendance taking and attendance monitoring have been removed because they are not included in the supplied Controller of Examinations requirements.
- Standalone profile and password-recovery pages have been removed because they are not specified functional requirements.
- The student registration form is a frontend demonstration. Server-side completeness checks, eligibility rules, penalty enforcement and permanent registration saving are not connected.
- All other modules are frontend demonstrations using sample data. No Django backend, database, production authentication, real PDF service, or real authorization is included.
- PDF/print previews use the browser print dialog ("Save as PDF", A4).
