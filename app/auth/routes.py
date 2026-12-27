import hmac, secrets
from flask import current_app
import os
import random
import smtplib
from email.message import EmailMessage
from datetime import datetime
import requests
from twilio.rest import Client
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from ..extensions import db
from ..models import User, Student, Application
from ..utils import (validate_student, apply_student, save_photo, departments, COURSES, GENDERS, log, current_user,
                     safe_next, strong_password)

bp = Blueprint("auth", __name__)


def home_for(user):
    return url_for("admin.dashboard") if user.role == "admin" else url_for("students.dashboard")


def robot_digest(value):
    return hmac.new(current_app.config["SECRET_KEY"].encode(), str(value).encode(), "sha256").hexdigest()


def new_robot_question():
    a, b = secrets.randbelow(8) + 2, secrets.randbelow(8) + 2
    session["robot"] = robot_digest(a + b)
    return f"{a} + {b}"


def check_robot():
    expected = session.pop("robot", "")
    answer = request.form.get("robot_answer", "").strip()
    return bool(request.form.get("not_robot")) and hmac.compare_digest(expected, robot_digest(answer))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(home_for(current_user()))
    role = request.form.get("role", request.args.get("role", "student"))
    if request.method == "POST":
        if not check_robot():
            flash("Robot check failed. Tick the box and solve the sum again.", "danger")
            return redirect(request.full_path)
        ident = request.form.get("identifier", "").strip().lower()
        user = User.query.filter((User.email == ident) | (User.username == ident)).first()
        if user and user.role == role and check_password_hash(user.password_hash, request.form.get("password", "")):
            session.clear()
            session["uid"] = user.id
            session.permanent = True
            log(f"{user.role.title()} signed in", user.id)
            flash(f"Welcome back, {user.student.full_name.split()[0] if user.student else 'Admin'}!", "success")
            return redirect(safe_next(request.args.get("next")) or home_for(user))
        flash("Incorrect details for this account type. Check your email/registration number, password and selected role.", "danger")
    return render_template("login.html", role=role, question=new_robot_question())


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user():
        return redirect(home_for(current_user()))
    v, e = {}, {}
    if request.method == "POST":
        v = request.form
        e, c = validate_student(v)
        photo, perr = save_photo(request.files.get("profile_photo"))
        if perr:
            e["profile_photo"] = perr

        if not check_robot():
            e["recaptcha"] = "Robot check failed. Tick the box and solve the sum again."

        if not e:
            user = User(username=c["register_number"].lower(), email=c["email"], role="student",
                        password_hash=generate_password_hash(c["password"]))
            s = Student(user=user, profile_photo=photo)
            apply_student(s, c)
            s.application = Application(status="Pending")
            db.session.add(s)
            db.session.commit()
            log("Student registered", user.id)
            session.clear()
            session["uid"] = user.id
            flash("Registration successful! Your application is now Pending review.", "success")
            return redirect(url_for("students.dashboard"))
        flash("Please fix the highlighted fields.", "danger")
    return render_template("register.html", v=v, e=e, departments=departments(), courses=COURSES, genders=GENDERS,
                           question=new_robot_question())


@bp.route("/logout", methods=["POST", "GET"])
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.home"))


@bp.route("/forgot-password", methods=["GET", "POST"])
def forgot():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        dob = request.form.get("date_of_birth", "")
        pw, pw2 = request.form.get("password", ""), request.form.get("confirm_password", "")
        user = User.query.filter_by(email=email, role="student").first()
        ok = user and user.student and user.student.date_of_birth.strftime("%Y-%m-%d") == dob
        if not ok:
            flash("We couldn't verify those details. Check your email and date of birth.", "danger")
        elif not strong_password(pw) or pw != pw2:
            flash("Passwords must match and have 8+ characters with letters and numbers.", "danger")
        else:
            user.password_hash = generate_password_hash(pw)
            db.session.commit()
            log("Password reset", user.id)
            flash("Password updated. You can sign in now.", "success")
            return redirect(url_for("auth.login"))
    return render_template("forgot.html")