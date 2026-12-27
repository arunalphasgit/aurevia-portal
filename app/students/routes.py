from flask import Blueprint, render_template, request, redirect, url_for, flash
from werkzeug.security import generate_password_hash
from ..extensions import db
from ..models import Student, Application
from ..utils import (login_required, current_user, validate_student, apply_student, save_photo, departments, COURSES,
                     GENDERS, stats, chart_data, log, STATUSES)

bp = Blueprint("students", __name__, url_prefix="/student")


@bp.route("/dashboard")
@login_required
def dashboard():
    u = current_user()
    if u.role == "admin":
        return redirect(url_for("admin.dashboard"))
    recent = Student.query.order_by(Student.created_at.desc()).limit(6).all()
    return render_template("dashboard.html", me=u.student, s=stats(), charts=chart_data(), recent=recent)


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    u = current_user()
    if u.role == "admin":
        return redirect(url_for("admin.students"))
    st = u.student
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
            log("Profile updated")
            flash("Profile updated successfully.", "success")
            return redirect(url_for("students.profile"))
        flash("Please fix the highlighted fields.", "danger")
    return render_template("profile.html", st=st, v=v, e=e, admin=False, action=url_for("students.profile"),
                           departments=departments(), courses=COURSES, genders=GENDERS, statuses=STATUSES)


@bp.route("/status")
def status():
    reg = request.args.get("reg", "").strip().upper()
    if not reg and current_user() and current_user().student:
        reg = current_user().student.register_number
    st = Student.query.filter_by(register_number=reg).first() if reg else None
    return render_template("status.html", reg=reg, st=st, searched=bool(request.args.get("reg")) or bool(reg))
