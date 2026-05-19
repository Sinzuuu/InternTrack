# InternTrack

**SIWES Industrial Training Supervision Platform**
Bingham University, Karu — Nasarawa State, Nigeria

A web-based framework for managing SIWES (Student Industrial Work Experience Scheme) supervision — daily logs, weekly evaluations, PDF report generation, placement assignments, and email notifications.

---

## Roles

| Role | Access |
|---|---|
| **Student** | Submit daily logs, view evaluations, download PDF logbook |
| **Industry Mentor** | Review logs, submit weekly evaluations (1–10 grade) |
| **Institutional Coordinator** | Read-only overview, at-risk detection, CSV/PDF export |
| **Admin** | Full CRUD: users, organizations, placements, audit log |

---

## Local Setup (Windows + Anaconda)

### 1. Clone / unzip the project

```bash
cd C:\Users\YourName\Projects
# unzip InternTrack.zip here, or cd into the folder
cd interntrack
```

### 2. Create and activate a conda environment

```bash
conda create -n interntrack python=3.11 -y
conda activate interntrack
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set environment variables (optional for dev)

Create a `.env` file in the project root (optional — defaults work out of the box):

```env
FLASK_ENV=development
SECRET_KEY=change-me-before-production
# Email — leave blank to suppress sending in dev
MAIL_USERNAME=
MAIL_PASSWORD=
```

### 5. Run the app

```bash
python app.py
```

Visit **http://127.0.0.1:5000**

### 6. Seed demo data (optional but recommended)

```bash
python seed.py
```

This creates 9 accounts, 3 organizations, 5 placements, sample logs and evaluations.

**Demo credentials** (password: `password123`):

| Username | Role |
|---|---|
| `admin` | Admin |
| `coordinator1` | Coordinator |
| `mentor1` | Industry Mentor |
| `mentor2` | Industry Mentor |
| `sati_victor` | Student |
| `amaka_obi` | Student |
| `ibrahim_yusuf` | Student |
| `grace_dangana` | Student (at-risk) |
| `emeka_eze` | Student (at-risk, low grades) |

---

## Deploying to Render

### 1. Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/interntrack.git
git push -u origin main
```

### 2. Create a Web Service on Render

1. Go to [render.com](https://render.com) → New → **Web Service**
2. Connect your GitHub repo
3. Configure:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
   - **Environment:** Python 3

### 3. Set environment variables on Render

| Key | Value |
|---|---|
| `FLASK_ENV` | `production` |
| `SECRET_KEY` | (generate a long random string) |
| `DATABASE_URL` | (Render Postgres URL — add a Postgres service) |
| `MAIL_SERVER` | `smtp.gmail.com` |
| `MAIL_PORT` | `587` |
| `MAIL_USE_TLS` | `true` |
| `MAIL_USERNAME` | your Gmail address |
| `MAIL_PASSWORD` | your Gmail App Password |
| `MAIL_DEFAULT_SENDER` | same as MAIL_USERNAME |

### 4. Add a Postgres database (recommended for production)

1. Render dashboard → New → **PostgreSQL**
2. Copy the **Internal Database URL**
3. Add it as `DATABASE_URL` in your web service environment variables
4. Render auto-fixes `postgres://` → `postgresql://` via the config

### 5. Run seed on first deploy (optional)

In Render's Shell tab for your service:

```bash
python seed.py
```

---

## Project Structure

```
interntrack/
├── app.py                  Entry point
├── config.py               Dev / Prod configuration
├── requirements.txt
├── seed.py                 Demo data
├── instance/               SQLite DB (dev only, gitignored)
└── interntrack/
    ├── __init__.py         App factory (explicit template_folder)
    ├── extensions.py       db, login_manager, mail
    ├── models.py           7 SQLAlchemy models
    ├── decorators.py       role_required()
    ├── auth/               Login, register, logout
    ├── student/            Dashboard, logs CRUD, evaluations, PDF
    ├── mentor/             Dashboard, student review, evaluate
    ├── coordinator/        Dashboard, students, placements, CSV/PDF
    ├── admin/              Users, orgs, placements, audit log
    ├── main/               Landing page, theme toggle endpoint
    ├── utils/
    │   ├── pdf.py          ReportLab logbook generator
    │   └── notifications.py Flask-Mail email helpers
    ├── static/
    │   ├── css/
    │   │   ├── theme.css   PRD v1.2 light + dark design tokens
    │   │   └── app.css     Full component library
    │   └── js/
    │       ├── theme.js    FOUC prevention, OS detection, persistence
    │       └── app.js      Flash dismiss, mobile sidebar, confirmations
    └── templates/
        ├── base.html       FOUC guard, fonts, CSS/JS links
        ├── layout.html     Authenticated shell (sidebar + topbar)
        ├── index.html      Public landing page
        ├── auth/           login.html, register.html
        ├── student/        dashboard, logs, log_form, evaluations
        ├── mentor/         dashboard, student_detail, evaluate, my_evaluations
        ├── coordinator/    dashboard, students, student_detail, placements
        ├── admin/          dashboard, users, user_form, organizations,
        │                   organization_form, placements, placement_form, audit
        ├── errors/         403, 404, 500
        └── partials/       _form_field.html (WTForms macros)
```

---

## Known Notes

- **FOUC prevention**: An inline `<script>` in `<head>` sets `data-theme` before CSS loads, preventing a flash of the wrong theme.
- **Template resolution**: The app factory passes an explicit `template_folder` path to `Flask()` — this fixes the `TemplateNotFound` error that occurs on Windows/Anaconda when the factory lives inside a sub-package.
- **PDFs always use light palette**: ReportLab uses fixed brand colours regardless of the user's UI theme (per PRD §13.2).
- **Email suppression**: In development, if `MAIL_USERNAME` is not set, `MAIL_SUPPRESS_SEND` is automatically `True`. Emails are logged to the console instead.
- **Soft-delete**: Users are never deleted from the database — only deactivated — to preserve historical records.

---

*Built for Sati Joseph Victor — BHU/22/04/05/0106 — Final Year Project, Department of Computer Science, Bingham University, December 2025.*
