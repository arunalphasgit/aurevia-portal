# AUREVIA - Student Management System

Flask + SQLite + SQLAlchemy + Bootstrap 5 + Chart.js + AOS. Students register and track applications; admins manage records, reports and campus modules.

## Install on Windows (step by step)
1. Install Python 3.10+ from python.org (tick "Add Python to PATH").
2. Unzip this folder, open it in VS Code, open a terminal in the folder `student_management_system`.
3. Create the virtual environment: `python -m venv env1`
4. Activate it: `env1\Scripts\activate`
5. Install packages: `pip install -r requirements.txt`
   (or: `pip install flask flask-sqlalchemy flask-wtf pandas numpy matplotlib openpyxl email-validator`)
6. Run: `python run.py`
7. Open http://127.0.0.1:5000 in your browser. Stop with CTRL + C.

To leave the environment: `deactivate`. To enter again: `env1\Scripts\activate`.



Change the admin account before real use: set the environment variables
`AUREVIA_ADMIN_EMAIL` and `AUREVIA_ADMIN_PASSWORD` BEFORE the first run (PowerShell:
`$env:AUREVIA_ADMIN_PASSWORD="YourStrongPass1"`), delete `instance\student_management.db`, and run again.
To start with no sample students: `$env:AUREVIA_SAMPLE_DATA="0"`.

## Modules
1. **Authentication** - student/admin tabs, hashed passwords, sessions, role-based access, password reset (email + date of birth).
2. **Registration** - validated form, duplicate checks, photo upload (type + content checked), profile editing.
3. **Student dashboard** - live counters, Chart.js charts, recent registrations, quick actions.
4. **Student management** (admin) - search, filter, pagination, view/edit/delete, Excel import/export.
5. **Status checking** - search by registration number, dates, admin remarks; admins update the status.
6. **Reports** - Pandas/NumPy statistics, Chart.js + Matplotlib charts, Excel and PDF downloads.
7. **Campus modules** - Notice board, Events, Courses (admin adds/deletes, students search), contact inbox, profile pictures, colour themes.
Admin also manages departments. Database: `instance/student_management.db` (tables: users, students, applications, departments, item, activity_logs).

## Images
Photos load from Unsplash over the internet. If you are offline a gradient placeholder appears instead.
To use your own, replace the photo IDs in `app/templates` (search for `m.img(` and `m.url(`).

## Troubleshooting
- `python` not found: reinstall Python with "Add to PATH", or use `py` instead.
- `env1\Scripts\activate` blocked in PowerShell: run `Set-ExecutionPolicy -Scope Process Bypass`.
- `ModuleNotFoundError`: the environment is not active; activate it and run `pip install -r requirements.txt`.
- Page looks unstyled / no menu: check your internet (Bootstrap and fonts load from a CDN).
- "session expired" (400): refresh the page and submit again.
- Reset everything: stop the app, delete `instance\student_management.db`, run again.
- Port busy: change `app.run(debug=True, port=5001)` in run.py.


## Home page refresh
The landing page (`app/templates/home.html`) has been redesigned with a responsive hero section, application tracking calls-to-action, live database-backed counters, feature cards, a three-step guide and a final registration call-to-action. Page-specific styling is appended to `app/static/css/style.css`. Existing Flask routes and form workflows are retained.

