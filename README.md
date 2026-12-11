> See `docs/BACKEND_COMPLETION.md` for PostgreSQL setup, initial administrator creation, architecture and test commands. Demo data is disabled in production.

# University of Poonch Rawalakot (UPR)
## Affiliated Colleges Examination & LMS

A centralized Examination Management & Learning Management System designed for the University of Poonch Rawalakot (UPR) and its network of affiliated colleges. The system supports five distinct portals:
1. **University Admin (Super Admin / Controller) Portal**
2. **Assistant Controller (Examinations) Portal** - see `docs/ASSISTANT_CONTROLLER.md`
3. **College Admin Portal**
4. **Teacher Portal**
5. **Student Portal**

---

## Project Structure
```
D:\FYP\
├── apps\                      # Modular Django applications (core, accounts, etc.)
│   └── core\                  # Core configurations and shared utilities
├── docs\                      # Architecture, audit, and implementation trackers
├── frontend\                  # Existing frontend project
│   ├── assets\                # Static CSS, JS, and image assets
│   ├── templates\             # Portal HTML templates
│   └── index.html             # Static portal directory
├── media\                     # Uploaded user media (documents, photos, challans)
├── upr_core\                  # Django project configuration (settings, urls, wsgi)
├── .env.example               # Template environment configuration file
├── .gitignore                 # Git ignore rules
├── manage.py                  # Django management script
├── README.md                  # Project documentation & setup instructions
└── requirements.txt           # Python backend dependencies
```

---

## Installation & Setup Guide

### 1. Prerequisites
* Python 3.13 (the PostgreSQL driver wheel in this project targets Python 3.13)
* PostgreSQL 14+
* Git

### 2. Virtual Environment Setup
Ensure the Python virtual environment is activated:
```bash
# Windows (PowerShell)
py -3.13 -m venv .venv-pg
.\.venv-pg\Scripts\Activate.ps1

# Windows (Command Prompt)
.\.venv-pg\Scripts\activate.bat

# Linux / macOS
python3.13 -m venv .venv-pg
source .venv-pg/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Environment Configuration
Copy the sample environment file to `.env`:
```bash
Copy-Item .env.example .env
```
Open `.env` and set your credentials:
* **Django Settings**: Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, and `DJANGO_ALLOWED_HOSTS`.
* **Database Settings**: Set `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` for PostgreSQL. PostgreSQL is required; the application will not silently use SQLite. Create the configured database if it does not exist, for example `CREATE DATABASE upr_lms_db;` in `psql`.

### 5. Run System Verification
Run Django's built-in system check to verify settings and database connectivity:
```bash
python manage.py check
```

### 6. Apply Database Migrations
```bash
python manage.py migrate
```

To carry the existing `db.sqlite3` records into a newly created, empty PostgreSQL database, run this once after PostgreSQL migrations:
```bash
python manage.py transfer_sqlite_to_postgres
```
The command backs up SQLite as `db.before_postgres.sqlite3` before upgrading/exporting its schema and loading its records. It refuses to merge into a PostgreSQL database that already has application data.

### 7. Run the Development Server
```bash
python manage.py runserver
```
Visit `http://127.0.0.1:8000/` in your browser.
The Django administration panel is accessible at `http://127.0.0.1:8000/admin/`.

For isolated test runs without PostgreSQL, opt in explicitly:
```powershell
$env:DJANGO_USE_SQLITE_FOR_TESTS = "1"
python manage.py test
Remove-Item Env:DJANGO_USE_SQLITE_FOR_TESTS
```

---

## Documentation Links
* [Frontend Audit](docs/frontend_audit.md)
* [Frontend to Backend Mapping](docs/frontend_backend_mapping.md)
* [Implementation Tracker](docs/implementation_tracker.md)
* [Phase 2 changes (affiliated colleges)](docs/PHASE2_CHANGES.md)
* [Remaining work](docs/REMAINING_WORK.md)
* [Assistant Controller portal](docs/ASSISTANT_CONTROLLER.md)
