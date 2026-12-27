import os, re, uuid
from datetime import datetime, date
from functools import wraps
from flask import session, redirect, url_for, flash, request, current_app
from werkzeug.security import generate_password_hash
from .extensions import db
from .models import User, ActivityLog, Department

COURSES = ["B.A", "B.Sc", "B.Com", "BBA", "BCA", "M.A", "M.Sc", "M.Com", "MCA", "MBA"]
GENDERS = ["Male", "Female", "Other"]
STATUSES = ["Pending", "Under Review", "Approved", "Rejected"]
CATEGORIES = ["General", "Academics", "Facilities", "Technical Support", "Suggestion", "Complaint"]


def current_user():
    uid = session.get("uid")
    return db.session.get(User, uid) if uid else None


def log(action, uid=None):
    db.session.add(ActivityLog(user_id=uid or session.get("uid"), action=action))
    db.session.commit()


def login_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        if not current_user():
            session.clear()
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return f(*a, **k)
    return wrapper


def admin_required(f):
    @wraps(f)
    @login_required
    def wrapper(*a, **k):
        if current_user().role != "admin":
            flash("That area is for administrators only.", "danger")
            return redirect(url_for("students.dashboard"))
        return f(*a, **k)
    return wrapper


def safe_next(url):
    return url if url and url.startswith("/") and not url.startswith("//") else None


def departments():
    return [d.department_name for d in Department.query.order_by(Department.department_name)]


def _image_ok(stream):
    head = stream.read(12)
    stream.seek(0)
    return head[:3] == b"\xff\xd8\xff" or head[:8] == b"\x89PNG\r\n\x1a\n" or (head[:4] == b"RIFF" and head[8:12] == b"WEBP")


def save_photo(file, old=None):
    """Validate and store an uploaded profile photo. Returns (filename, error)."""
    if not file or not file.filename:
        return old, None
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in {"png", "jpg", "jpeg", "webp"} or not _image_ok(file.stream):
        return old, "Upload a real PNG, JPG or WEBP image."
    name = f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], name))
    if old:
        try:
            os.remove(os.path.join(current_app.config["UPLOAD_FOLDER"], old))
        except OSError:
            pass
    return name, None


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def strong_password(p):
    return len(p) >= 8 and re.search(r"[A-Za-z]", p) and re.search(r"\d", p)


def validate_student(f, existing=None, password_required=True):
    """Validate student form data. Returns (errors, cleaned)."""
    from .models import Student
    e, c = {}, {}
    c["full_name"] = f.get("full_name", "").strip()
    if len(c["full_name"]) < 3:
        e["full_name"] = "Enter the full name (at least 3 characters)."
    c["register_number"] = f.get("register_number", "").strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{4,20}", c["register_number"]):
        e["register_number"] = "Use 4-20 letters or numbers, no spaces."
    else:
        dup = Student.query.filter_by(register_number=c["register_number"]).first()
        if dup and (not existing or dup.id != existing.id):
            e["register_number"] = "This registration number is already registered."
    c["email"] = f.get("email", "").strip().lower()
    if not EMAIL_RE.match(c["email"]):
        e["email"] = "Enter a valid email address."
    else:
        dup = User.query.filter_by(email=c["email"]).first()
        if dup and (not existing or dup.id != existing.user_id):
            e["email"] = "This email address is already registered."
    c["phone"] = re.sub(r"[\s-]", "", f.get("phone", ""))
    if not re.fullmatch(r"\+?\d{10,14}", c["phone"]):
        e["phone"] = "Enter a valid phone number (10-14 digits)."
    try:
        c["date_of_birth"] = datetime.strptime(f.get("date_of_birth", ""), "%Y-%m-%d").date()
        age = (date.today() - c["date_of_birth"]).days / 365.25
        if not 15 <= age <= 70:
            e["date_of_birth"] = "Age must be between 15 and 70."
    except ValueError:
        e["date_of_birth"] = "Choose a valid date of birth."
    c["gender"] = f.get("gender", "")
    if c["gender"] not in GENDERS:
        e["gender"] = "Select a gender."
    c["department"] = f.get("department", "")
    if c["department"] not in departments():
        e["department"] = "Select a department."
    c["course"] = f.get("course", "")
    if c["course"] not in COURSES:
        e["course"] = "Select a course."
    try:
        c["year_of_study"] = int(f.get("year_of_study", ""))
        if not 1 <= c["year_of_study"] <= 5:
            raise ValueError
    except ValueError:
        e["year_of_study"] = "Select the year of study."
    c["address"] = f.get("address", "").strip()
    if len(c["address"]) < 10:
        e["address"] = "Enter the full address (at least 10 characters)."
    pw, pw2 = f.get("password", ""), f.get("confirm_password", "")
    if password_required or pw:
        if not strong_password(pw):
            e["password"] = "Use 8+ characters with letters and numbers."
        elif pw != pw2:
            e["confirm_password"] = "Passwords do not match."
        c["password"] = pw
    return e, c


def apply_student(student, c):
    for k in ("full_name", "register_number", "phone", "date_of_birth", "gender", "department", "course", "year_of_study", "address"):
        setattr(student, k, c[k])
    student.user.email = c["email"]
    student.user.username = c["register_number"].lower()
    if c.get("password"):
        student.user.password_hash = generate_password_hash(c["password"])


def stats():
    from .models import Student, Application
    total = Student.query.count()
    by = {s: Application.query.filter_by(status=s).count() for s in STATUSES}
    return dict(total=total, pending=by["Pending"], review=by["Under Review"], approved=by["Approved"], rejected=by["Rejected"],
                active=by["Approved"] + by["Under Review"] + by["Pending"], by_status=by)


def chart_data():
    from .models import Student
    from sqlalchemy import func
    dept = db.session.query(Student.department, func.count(Student.id)).group_by(Student.department).all()
    monthly = {}
    for (d,) in db.session.query(Student.created_at).all():
        monthly[d.strftime("%Y-%m")] = monthly.get(d.strftime("%Y-%m"), 0) + 1
    months = sorted(monthly)
    return dict(dept_labels=[d[0] for d in dept], dept_values=[d[1] for d in dept],
                month_labels=months, month_values=[monthly[m] for m in months], status=stats()["by_status"])
