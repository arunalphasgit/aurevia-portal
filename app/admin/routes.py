import io
from datetime import datetime, date
import pandas as pd
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file
from werkzeug.security import generate_password_hash
from ..extensions import db
from ..models import Student, Application, Department, User, ActivityLog
from ..utils import (admin_required, validate_student, apply_student, save_photo, departments, COURSES, GENDERS, STATUSES,
                     stats, chart_data, log)

bp = Blueprint("admin", __name__, url_prefix="/admin")
COLS = ["register_number", "full_name", "email", "phone", "date_of_birth", "gender", "department", "course", "year_of_study", "address"]


@bp.route("/")
@admin_required
def dashboard():
    recent = Student.query.order_by(Student.created_at.desc()).limit(6).all()
    pending = Student.query.join(Application).filter(Application.status.in_(["Pending", "Under Review"])).order_by(Student.created_at).limit(6).all()
    logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(6).all()
    return render_template("admin_dashboard.html", s=stats(), charts=chart_data(), recent=recent, pending=pending, logs=logs)


def _query():
    q, dept, course, status = (request.args.get(k, "").strip() for k in ("q", "department", "course", "status"))
    query = Student.query.join(Application)
    if q:
        like = f"%{q}%"
        query = query.filter(Student.full_name.ilike(like) | Student.register_number.ilike(like))
    if dept: query = query.filter(Student.department == dept)
    if course: query = query.filter(Student.course == course)
    if status: query = query.filter(Application.status == status)
    return query.order_by(Student.created_at.desc())


@bp.route("/students")
@admin_required
def students():
    page = request.args.get("page", 1, type=int)
    pg = _query().paginate(page=page, per_page=8, error_out=False)
    args = {k: v for k, v in request.args.items() if k != "page" and v}
    return render_template("students.html", pg=pg, args=args, departments=departments(), courses=COURSES, statuses=STATUSES)


@bp.route("/students/<int:sid>", methods=["GET", "POST"])
@admin_required
def student(sid):
    st = db.get_or_404(Student, sid)
    v, e = None, {}
    if request.method == "POST":
        v = request.form
        e, c = validate_student(v, existing=st, password_required=False)
        photo, perr = save_photo(request.files.get("profile_photo"), st.profile_photo)
        if perr:
            e["profile_photo"] = perr
        if not e:
            apply_student(st, c)
            st.profile_photo = photo
            db.session.commit()
            log(f"Edited student {st.register_number}")
            flash("Student details updated.", "success")
            return redirect(url_for("admin.student", sid=sid))
        flash("Please fix the highlighted fields.", "danger")
    return render_template("profile.html", st=st, v=v, e=e, admin=True, action=url_for("admin.student", sid=sid),
                           departments=departments(), courses=COURSES, genders=GENDERS, statuses=STATUSES)


@bp.route("/students/<int:sid>/status", methods=["POST"])
@admin_required
def set_status(sid):
    st = db.get_or_404(Student, sid)
    status = request.form.get("status")
    if status not in STATUSES:
        flash("Choose a valid status.", "danger")
    else:
        st.application.status = status
        if "remarks" in request.form:
            st.application.admin_remarks = request.form.get("remarks", "").strip() or None
        st.application.updated_at = datetime.now()
        db.session.commit()
        log(f"Set {st.register_number} to {status}")
        flash(f"{st.full_name} is now {status}.", "success")
    return redirect(request.form.get("back") or url_for("admin.student", sid=sid))


@bp.route("/students/<int:sid>/delete", methods=["POST"])
@admin_required
def delete(sid):
    st = db.get_or_404(Student, sid)
    name, reg = st.full_name, st.register_number
    db.session.delete(st.user)  # cascades to student + application
    db.session.commit()
    log(f"Deleted student {reg}")
    flash(f"{name} was deleted.", "success")
    return redirect(url_for("admin.students"))


def _excel(df, name):
    buf = io.BytesIO()
    df.to_excel(buf, index=False, sheet_name="Students")
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name=name,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@bp.route("/students/export")
@admin_required
def export():
    rows = [dict(register_number=s.register_number, full_name=s.full_name, email=s.email, phone=s.phone,
                 date_of_birth=s.date_of_birth, gender=s.gender, department=s.department, course=s.course,
                 year_of_study=s.year_of_study, address=s.address, status=s.application.status,
                 admin_remarks=s.application.admin_remarks, submitted_at=s.application.submitted_at.strftime("%Y-%m-%d"))
            for s in _query().all()]
    return _excel(pd.DataFrame(rows), "aurevia_students.xlsx")


@bp.route("/students/template")
@admin_required
def template():
    sample = {c: "" for c in COLS}
    sample.update(register_number="AUR2026900", full_name="Sample Student", email="sample@example.com", phone="9876543210",
                  date_of_birth="2004-05-21", gender="Female", department="Computer Science", course="B.Tech",
                  year_of_study=1, address="12, Main Road, Coimbatore, Tamil Nadu")
    return _excel(pd.DataFrame([sample]), "aurevia_import_template.xlsx")


@bp.route("/students/import", methods=["POST"])
@admin_required
def import_students():
    f = request.files.get("file")
    if not f or not f.filename.lower().endswith(".xlsx"):
        flash("Choose an .xlsx file to import.", "danger")
        return redirect(url_for("admin.students"))
    try:
        df = pd.read_excel(f, dtype=str).fillna("")
    except Exception:
        flash("That file couldn't be read. Download the template and try again.", "danger")
        return redirect(url_for("admin.students"))
    missing = [c for c in COLS if c not in df.columns]
    if missing:
        flash("Missing columns: " + ", ".join(missing), "danger")
        return redirect(url_for("admin.students"))
    added, skipped = 0, []
    for i, row in df.iterrows():
        data = {k: str(row[k]).strip() for k in COLS}
        data["date_of_birth"] = data["date_of_birth"][:10]
        data["password"] = data["confirm_password"] = "Student@123"
        try:
            data["year_of_study"] = str(int(float(data["year_of_study"])))
        except ValueError:
            pass
        errs, c = validate_student(data)
        if errs:
            skipped.append(f"row {i + 2}: {next(iter(errs.values()))}")
            continue
        u = User(username=c["register_number"].lower(), email=c["email"], role="student", password_hash=generate_password_hash(c["password"]))
        s = Student(user=u)
        apply_student(s, c)
        s.application = Application(status="Pending")
        db.session.add(s)
        db.session.commit()
        added += 1
    log(f"Imported {added} students")
    flash(f"Imported {added} student(s). Default password: Student@123." + (f" Skipped {len(skipped)}: " + "; ".join(skipped[:3]) if skipped else ""),
          "success" if added else "warning")
    return redirect(url_for("admin.students"))


@bp.route("/departments", methods=["GET", "POST"])
@admin_required
def departments_page():
    if request.method == "POST":
        name, desc = request.form.get("department_name", "").strip(), request.form.get("description", "").strip()
        if len(name) < 3:
            flash("Enter a department name (at least 3 characters).", "danger")
        elif Department.query.filter(db.func.lower(Department.department_name) == name.lower()).first():
            flash("That department already exists.", "warning")
        else:
            db.session.add(Department(department_name=name, description=desc[:255]))
            db.session.commit()
            log(f"Added department {name}")
            flash("Department added.", "success")
        return redirect(url_for("admin.departments_page"))
    rows = [(d, Student.query.filter_by(department=d.department_name).count()) for d in Department.query.order_by(Department.department_name)]
    return render_template("departments.html", rows=rows)


@bp.route("/departments/<int:did>/delete", methods=["POST"])
@admin_required
def delete_department(did):
    d = db.get_or_404(Department, did)
    if Student.query.filter_by(department=d.department_name).count():
        flash("This department still has students, so it can't be deleted.", "warning")
    else:
        db.session.delete(d)
        db.session.commit()
        flash("Department deleted.", "success")
    return redirect(url_for("admin.departments_page"))
