# Assistant Controller (Examinations) portal

A fifth portal that sits **below the Super Admin (Controller)** and **above the College Admin**.
Role code: `ASSISTANT_CONTROLLER` (login portal key `assistant_controller`, pages in
`frontend/templates/assistant_controller/`).

## Who can do what

| Area | Super Admin (Controller) | Assistant Controller | College Admin |
|---|---|---|---|
| Audit trail (data and page) | **Yes - only role** | No | No |
| Offer courses, assign teachers | Yes (selected college) | Yes (selected college) | Own college |
| Lock / unlock / schedule marks | Yes | Yes | Own-college semester lock only (central lock always wins) |
| Cut-list review, result verify / resolve / modify | Yes | Yes | Submits cut lists; requests result changes |
| Roll slips, DMC, transcripts, degrees, penalties | Yes | Yes | No |
| Notice board | Yes | Yes | Own college |
| Fees, admissions, custom fields | Yes | **No** | Own college |
| Colleges, programs, sessions, faculties, departments | Yes | **No** | No |
| Create College Admins / Assistant Controllers | Yes | **No** | No |

The Assistant Controller never receives audit, fee, admission, challan or account data from
`/api/bootstrap/`, and the matching actions and pages return HTTP 403.

## Selected-college rule

Controller and Assistant Controller can pick one affiliated college on **Campuses -> Select Affiliated College**
(stored in the server session as `upr_campus`). While a college is selected:

* data sent to the portal is limited to that college;
* every write is checked on the server and refused with HTTP 403 if it touches another college
  (bulk lock / schedule, cut lists, results, slips, DMC, transcripts, degrees, penalties, notices,
  student pages, fee actions);
* a notice or custom field is always created for the selected college, never university-wide;
* university-wide changes (programs, sessions, faculties, departments, new college, Assistant Controller
  accounts) are refused until **All Affiliated Colleges** is chosen again;
* **Offer Courses** requires a selected college and only offers programs that college is affiliated to.

With no college selected, central operations (for example locking courses of several colleges at once) work as before.

## Setup

```
python manage.py migrate                 # applies accounts 0006 (new role choice)
```

Create the first Assistant Controller as Super Admin: **Employees -> Assistant Controllers -> Create**.
A random one-time password is shown once after saving. `python manage.py seed_demo` (DEBUG only) also creates
`asst.controller` / `Upr@12345` for local testing.

## Tests

`apps/exams/test_assistant_controller.py` (24 tests): role/portal routing, audit privacy, account management,
action permissions, the selected-college rule and course offering.

```
set DJANGO_USE_SQLITE_FOR_TESTS=1
python manage.py test apps --debug-mode
```
