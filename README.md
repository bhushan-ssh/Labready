# LabReady

[![Checks](https://github.com/bhushan-ssh/Labready/actions/workflows/checks.yml/badge.svg)](https://github.com/bhushan-ssh/Labready/actions/workflows/checks.yml)

A web app for tracking broken PCs in college computer labs.

Students often find a PC that won't start, has no operating system or has no
internet, then switch seats without telling anyone. LabReady is being built so
they can report it quickly, and everyone can see which PCs work before a
practical starts.

## Status

In development. Students can log in, see a map of each lab, report a problem
and confirm a fix. Lab staff can filter problems, assign them, record repairs
and print a QR code for each PC. They can also add upcoming
practicals to see whether a lab has enough working PCs, and problems in those labs
move to the top of the repair list. A dashboard shows open problems, average repair
time, common problems and the PCs that fail most.

## How it works

- A PC's condition (working, partly working, unusable) is worked out from its open issues.
- Reporting a problem that is already open counts as "I have this too".
- Issues move through Reported, Assigned, In progress, Fixed and Confirmed, and can be reopened.
- Every status change is saved in the issue's history.

## API

All endpoints need login except `csrf`, `login` and `signup`. Login uses Django sessions,
so POST requests must send the CSRF token in the `X-CSRFToken` header.

| Method | URL | Purpose |
|---|---|---|
| GET | `/api/auth/csrf/` | Get the CSRF cookie |
| POST | `/api/auth/login/` | Log in |
| GET, POST | `/api/auth/signup/` | Check if sign-up is open, or create a student account |
| POST | `/api/auth/logout/` | Log out |
| GET | `/api/auth/me/` | Current user and role |
| GET | `/api/staff/` | People who can be assigned issues (staff only) |
| GET | `/api/labs/` | Labs with counts of working and broken PCs |
| GET | `/api/labs/<id>/` | Lab map with each PC's condition |
| GET | `/api/labs/<id>/qr-codes/` | QR codes for every PC in a lab (staff only) |
| GET | `/api/stats/` | Dashboard numbers for the last 7, 30 or 90 `days` (staff only) |
| GET, POST | `/api/practicals/` | Upcoming practicals with lab readiness; adding is staff only |
| DELETE | `/api/practicals/<id>/` | Remove a practical (staff only) |
| GET | `/api/computers/<qr_token>/` | One PC with its open and past issues |
| GET | `/api/issues/` | Issues; filter by `status` (or `open`), `category`, `lab` or `mine` |
| POST | `/api/issues/` | Report an issue, or join one that is already open |
| GET | `/api/issues/<id>/` | One issue with its history |
| POST | `/api/issues/<id>/status/` | Move an issue to its next status |

Students only list issues they reported or also have, and never see people's names.

## Tech

Python, Django and Django REST Framework. MySQL is the main database, and
SQLite works as a quick fallback for local development. The frontend uses
React, React Router and Vite with plain CSS.

## Run it locally (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python scripts\setup_mysql.py
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py createsuperuser
.venv\Scripts\python manage.py runserver
```

In a second terminal, start the frontend:

```powershell
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173/. The admin panel is at http://127.0.0.1:8000/admin/

Student sign-up is closed until `SIGNUP_EMAIL_DOMAINS` is set in `backend/.env`.
Email addresses are not verified yet, so this only discourages outside sign-ups.

To add sample labs, PCs and problems, run `.venv\Scripts\python manage.py seed_demo`
in `backend`. It creates `demo_student` and `demo_assistant`, both with the
password `labready-demo`. It only runs in debug mode.

`setup_mysql.py` needs a running MySQL server. It asks for the MySQL root
password, creates the database and a limited login, and saves the settings in
`backend/.env`. To use SQLite instead, skip it, copy `.env.example` to `.env`
and leave `DB_NAME` empty.

Run the backend tests with `.venv\Scripts\python manage.py test` in `backend`, and
the frontend tests with `npm test` in `frontend`. GitHub runs both on every push.

## Put it online

The `Dockerfile` builds one container that serves both the API and the React app.
Use any host that runs Docker containers, with a MySQL 8 database, and set:

| Variable | Value |
|---|---|
| `DJANGO_SECRET_KEY` | A long random value |
| `DJANGO_ALLOWED_HOSTS` | Your domain, e.g. `labready.example.com` |
| `SITE_URL` | Your full address, e.g. `https://labready.example.com` |
| `BEHIND_PROXY` | `true` if the host adds HTTPS for you, as most do |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Your MySQL details |
| `SIGNUP_EMAIL_DOMAINS` | Your college's email domain |

Leave `DJANGO_DEBUG` unset and never run `seed_demo` there. The container updates
the database tables when it starts. Run `python manage.py createsuperuser` in it
once, then add your labs and PCs in the admin panel. Print the QR codes last, as
they contain `SITE_URL`.
