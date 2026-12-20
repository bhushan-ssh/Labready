# LabReady

A web app for tracking broken PCs in college computer labs.

Students often find a PC that won't start, has no operating system or has no
internet, then switch seats without telling anyone. LabReady is being built so
they can report it quickly, and everyone can see which PCs work before a
practical starts.

## Status

In development. The database models and repair rules are done. The REST API and
React frontend are not built yet.

## How it works

- A PC's condition (working, partly working, unusable) is worked out from its open issues.
- Reporting a problem that is already open counts as "I have this too".
- Issues move through Reported, Assigned, In progress, Fixed and Confirmed, and can be reopened.
- Every status change is saved in the issue's history.

## Tech

Python, Django and Django REST Framework. SQLite is the default for local
development. MySQL settings are included but not tested yet. React is planned
for the frontend.

## Run it locally (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
$env:DJANGO_DEBUG = "true"
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py createsuperuser
.venv\Scripts\python manage.py runserver
```

Then open http://127.0.0.1:8000/admin/

Run the tests with `.venv\Scripts\python manage.py test`.
