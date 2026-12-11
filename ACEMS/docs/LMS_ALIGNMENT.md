# Alignment with main LMS (lms.upr.edu.pk) — Phase 1

## Requirements read from the main-LMS screenshots
| Main LMS element | Requirement | Status |
|---|---|---|
| Header "University of Poonch Rawalakot / Main Campus" | Header shows selected campus/college | Done (`campusName`, `UPR.setCampus`) |
| Dark sidebar, red active item, grouped menus: Dashboard, Campuses, Students, Admissions, Academics, Accounts, Employees, Attendance, Examination, Custom Fields, Notice Board, Reports | Same menu structure per role | Done for Super Admin and College Admin (only modules with real pages) |
| Coloured tiles: Students, Employees, Offer Courses, Print Course Registration, Fee Challans, Fee Entries, Campuses, Faculties, Departments, Programs | Tile dashboard with live counts | Done |
| "Assigned Courses" with Semester dropdown | Semester-filtered course table on dashboard | Done |
| Campus list (#, Campus, Id, Address, Phone, Select Campus/College) | New Campuses page | Done: `templates/super_admin/campuses.html` |

## Files changed
- `frontend/assets/css/style.css` – LMS theme (appended block), navbar/sidebar sizes and colours, tile styles
- `frontend/assets/js/main.js` – new MENUS, campus helpers, header campus label
- `frontend/assets/js/dashboard.js` – Super Admin / College Admin tile dashboards + Assigned Courses
- `frontend/assets/js/admin.js` – `P.campuses` (campus selection)
- `frontend/templates/super_admin/campuses.html` – new page (served automatically by `frontend_page`)
- Backup of old assets: `_backup_before_lms_alignment_assets/`

## Remaining (next process)
1. Admissions module (applications, merit lists, admission to student) – models + pages.
2. Faculties and Departments models (Faculty -> Department -> Program) and make those tiles real; currently they link to colleges/programs.
3. Employees module beyond teachers/college admins (designation, department, joining date).
4. Attendance, Custom Fields, Notice Board (notifications page exists; needs create/publish form).
5. Campus type field (Main / Sub / Affiliated) and phone/address fields on `College` + migration; server-side campus scoping in `bootstrap.build` (campus is currently a client-side filter only).
6. Teacher and Student portals: apply same menu grouping.
7. Run `python manage.py check` / tests on your PostgreSQL machine (not run here: no database in my environment).


> **Phase 2 is complete for items 2, 5 (server-side scoping, affiliation fields), 6 and a first version of 1 and Notice Board.** See `PHASE2_CHANGES.md` and `REMAINING_WORK.md`.

> **Part 2 update:** Employees, Attendance, Custom Fields, Print Course Registration, seat limits, CSV export and notice expiry are now implemented. See `PHASE2_CHANGES.md` and `REMAINING_WORK.md`.
