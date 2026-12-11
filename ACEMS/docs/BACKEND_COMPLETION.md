# Backend completion report

The Django backend provides role scoped access to PostgreSQL. Portal access requires a Django-authenticated
session; if the API or database is unavailable, pages stop instead of loading offline sample records.

PostgreSQL is the required application database. Configure connection details in the ignored `.env` file.
Never commit that file or share its database password. The transfer command refuses to merge into a
PostgreSQL database that already contains application data.
The cutlist workflow is persisted (`cutlist_submit`, `cutlist_review`), roll slips are eligibility checked
and issued with serials, and student challan payment references require university verification.

## Quick start (Windows PowerShell / any OS)
```
py -3.13 -m venv .venv-pg
.venv-pg/Scripts/activate                  # Windows; use bin/activate on Linux/macOS
pip install -r requirements.txt
Copy-Item .env.example .env                # PowerShell
# Set DB_NAME, DB_USER, DB_PASSWORD, DB_HOST and DB_PORT in .env first
python manage.py migrate
python manage.py createsuperuser            # create the first real university administrator
python manage.py runserver
```
Open http://127.0.0.1:8000/ and sign in with the administrator credentials created above. Use the
university administrator portal to enter the institution's actual colleges, programs, sessions and users.
Student accounts require an individually chosen initial password. Do not transfer or seed sample data into
the production database. `seed_demo` is limited to `DJANGO_DEBUG=True` development environments.

## Architecture
* `apps/accounts`, `apps/academics` – unchanged from earlier stages (users, colleges, programs, students, enrollments).
* **`apps/exams` (new)** – marks, locks, results, DMC / transcripts / degrees, fees, penalties, audit log.
  * `models.py` – database tables.   `services.py` – grading, result rules, eligibility, audit.
  * `bootstrap.py` – builds the data each portal needs, **scoped by role on the server**
    (University: all; College Admin: own college; Teacher: own courses; Student: self only).
  * `actions.py` – every write operation (one function per action) with role check, college isolation,
    validation and audit logging. `views.py` – `/api/me/`, `/api/bootstrap/`, `/api/action/`, `/api/password/`
    and the page router `/templates/<portal>/<page>.html` (login + role required).
* Frontend: `main.js` reads the authenticated session, `data.js` loads `/api/bootstrap/`, and each page script calls
  `UPR.act(action, payload)` (CSRF-protected) for writes; the page then reloads with saved data. Demo/offline
  data is not loaded by application routes.

## Business rules implemented (server-side)
* Marks: Draft -> Submitted; values 0..max; submit needs every student; locked/submitted sheets cannot be edited;
  only the assigned teacher; Quiz/Assignment/Sessional (theory) or Practical/Assignment (practical).
* Grading from submitted marks (A >= 85 ... D >= 50, F < 50), GPA / CGPA; result status
  Passed / Promoted / Failed / Failed-Passed / Incomplete is **computed**, never typed in.
* Locking: central (University) lock beats College Admin lock; scheduled lock/unlock runs automatically on its date.
* Results: mismatch must be resolved before verification; College Admin cannot change a finally-notified result
  (must send a request); degree printing only for eligible students.
* Registration: blocked by unresolved penalty, inactive status, or courses outside the student's college/program/semester.
* Roll-number slip eligibility from status + registration + exam-fee challan + penalties.
* Fees: validation, per-college deadlines (changing one college/program never changes others), college isolation.
* Audit trail written for every action; password change keeps the session; CSRF enforced. Profile email changes
  validate address syntax and require Google's Gmail domains. A domain check cannot prove that an individual
  inbox exists; password reset still requires access to the mailbox to complete.

## Notes
* Out of scope (as in the original README): attendance pages are not routed.
* Before production deployment, set `DEBUG=False`, a private `SECRET_KEY`, valid `ALLOWED_HOSTS`, secure HTTPS
  cookie settings and PostgreSQL credentials; serve static assets with a production web server or static host.
