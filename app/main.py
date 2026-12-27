from flask import Blueprint, render_template, request, redirect, url_for, flash
from .extensions import db
from .models import Student, Department, Item
from .utils import stats, EMAIL_RE

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    return render_template("home.html", s=stats(), dept_count=Department.query.count(),
                           planets=[(d.department_name, Student.query.filter_by(department=d.department_name).count())
                                    for d in Department.query.order_by(Department.department_name)])


@bp.route("/about")
def about():
    return render_template("about.html")


@bp.route("/contact", methods=["GET", "POST"])
def contact():
    v, e = {}, {}
    if request.method == "POST":
        v = request.form
        name, email, subject, msg = (v.get(k, "").strip() for k in ("name", "email", "subject", "message"))
        if len(name) < 2: e["name"] = "Enter your name."
        if not EMAIL_RE.match(email): e["email"] = "Enter a valid email."
        if len(subject) < 3: e["subject"] = "Enter a subject."
        if len(msg) < 10: e["message"] = "Write at least 10 characters."
        if not e:
            db.session.add(Item(kind="inbox", title=f"{subject} - {name}"[:150], body=f"{msg}\n{email}"))
            db.session.commit()
            flash("Message sent! Our team will reply to you shortly.", "success")
            return redirect(url_for("main.contact"))
        flash("Please fix the highlighted fields.", "danger")
    return render_template("contact.html", v=v, e=e)
