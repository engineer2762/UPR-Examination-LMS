# Remaining work

All items from the earlier remaining-work list are now implemented. What is left is deployment checking and optional polish.

## Must do before real use
1. **PostgreSQL**: run `python manage.py migrate` and the test suite on your real database (this was verified on SQLite only).
2. **Email**: set `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` and the SMTP values in `.env` so admitted students receive their login details. Without it the dialog still shows the password.
3. **Private files**: make sure `private_media/` exists on the server, is writable by the app, is **not** served by the web server, and is included in backups.
4. **Production serving**: in production (`DEBUG=False`) uploaded profile photos under `/media/` must be served by your web server (nginx/Apache); Django only serves media in development.
5. Open every new page once on your own browser and phone and press Ctrl+F5 after deploying (JavaScript changed).

## Optional improvements (not requested, not built)
* SMS notification of tracking codes; online fee payment gateway for the application fee.
* Excel import for teachers and courses; scheduled email digest of attendance shortage.
* Per-department dashboards for heads of department (the head is currently a name on the department, not a login).
* Notice attachments are limited to PDF/JPG/PNG (no Word/Excel) by design, to keep uploads safe.

## Design notes
* Campus selection is per login session.
* The 6 demo colleges are fictional; `python manage.py seed_affiliated_colleges` adds the real colleges (no programs/admins assigned).
* Main Campus, Mong Campus and Sub Campus Haveli of the main LMS are intentionally not modelled: this system is for affiliated colleges only.
* The roll-slip attendance rule only applies after 8 lectures and can be tuned or disabled in `.env`.
