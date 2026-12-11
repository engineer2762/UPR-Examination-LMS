@echo off
REM Starts the UPR LMS the correct way. Do NOT open frontend\index.html or
REM templates\login.html by double-clicking - the pages only work through Django.
cd /d "%~dp0"
call .venv-pg\Scripts\activate.bat
python manage.py check
if errorlevel 1 (
  echo.
  echo Django check failed - read the message above ^(usually PostgreSQL not running or wrong DB_PASSWORD in .env^).
  pause
  exit /b 1
)
python manage.py migrate
echo.
echo Open this address in your browser:  http://127.0.0.1:8000/
python manage.py runserver 127.0.0.1:8000
pause
