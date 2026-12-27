import os, random
from sqlalchemy import inspect, text
from datetime import datetime, timedelta, date
from flask import Flask, render_template
from werkzeug.security import generate_password_hash
from .extensions import db, csrf
from .models import User, Student, Application, Department
from .utils import current_user, STATUSES

DEPARTMENTS = [
    ("Computer Science", "Programming, data science and software."),
    ("Computer Applications", "Web, mobile and business applications."),
    ("Mathematics", "Algebra, statistics and applied mathematics."),
    ("Physics", "Theory and laboratory work in physics."),
    ("English", "Literature, language and communication."),
    ("Business Administration", "Management, marketing and finance."),
    ("Commerce", "Accounting, taxation and banking."),
]


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object("config.Config")
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Secret key is generated once and kept in /instance (never committed)
    key_file = os.path.join(app.instance_path, "secret.key")
    if not os.path.exists(key_file):
        with open(key_file, "wb") as fh:
            fh.write(os.urandom(32).hex().encode())
    with open(key_file, "rb") as fh:
        app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", fh.read().decode())

    db.init_app(app)
    csrf.init_app(app)

    from .main import bp as main_bp
    from .auth.routes import bp as auth_bp
    from .students.routes import bp as students_bp
    from .admin.routes import bp as admin_bp
    from .reports.routes import bp as reports_bp
    from .hub import bp as hub_bp
    from .api import api

    for b in (main_bp, auth_bp, students_bp, admin_bp, reports_bp, hub_bp):
        app.register_blueprint(b)

    app.register_blueprint(api)

    @app.context_processor
    def inject():
        return dict(
            current_user=current_user(),
            now=datetime.now(),
            m=app.jinja_env.get_template('_macros.html').module
        )

    @app.errorhandler(404)
    def e404(e):
        return render_template("error.html", code=404, msg="We couldn't find that page."), 404

    @app.errorhandler(403)
    def e403(e):
        return render_template("error.html", code=403, msg="You don't have access to this page."), 403

    @app.errorhandler(413)
    def e413(e):
        return render_template("error.html", code=413, msg="That file is too large. Maximum size is 2 MB."), 413

    @app.errorhandler(400)
    def e400(e):
        return render_template("error.html", code=400, msg="Your session expired or the form was invalid. Go back, refresh and try again."), 400

    @app.errorhandler(500)
    def e500(e):
        db.session.rollback()
        return render_template("error.html", code=500, msg="Something went wrong on our side."), 500

    with app.app_context():
        db.create_all()
        if "photo" not in [c["name"] for c in inspect(db.engine).get_columns("users")]:
            db.session.execute(text("ALTER TABLE users ADD COLUMN photo VARCHAR(200)"))
            db.session.commit()
        init_data(app)
    return app


def init_data(app):
    if Department.query.count() == 0:
        db.session.add_all(Department(department_name=n, description=d) for n, d in DEPARTMENTS)
        db.session.commit()
    if not User.query.filter_by(role="admin").first():
        db.session.add(User(
            username="admin",
            email=app.config["ADMIN_EMAIL"].lower(),
            role="admin",
            password_hash=generate_password_hash(app.config["ADMIN_PASSWORD"])
        ))
        db.session.commit()
    if app.config["LOAD_SAMPLE_DATA"] and Student.query.count() == 0:
        seed_students()


def seed_students():
    random.seed(7)
    names = [
        ("Arjun Krishnan", "Male"), ("Priya Lakshmi", "Female"), ("Karthik Subramanian", "Male"), ("Divya Bharathi", "Female"),
        ("Mohammed Faizal", "Male"), ("Ananya Raghavan", "Female"), ("Vignesh Kumar", "Male"), ("Harini Selvam", "Female"),
        ("Rahul Nair", "Male"), ("Sneha Iyer", "Female"), ("Surya Prakash", "Male"), ("Keerthana Rajan", "Female"),
        ("Dinesh Babu", "Male"), ("Meena Sundaram", "Female"), ("Naveen Chandran", "Male"), ("Pooja Venkatesh", "Female"),
        ("Aravind Pillai", "Male"), ("Nandhini Murugan", "Female"), ("Sanjay Gopal", "Male"), ("Revathi Natarajan", "Female"),
        ("Ibrahim Khan", "Male"), ("Lavanya Devi", "Female"), ("Gokul Raj", "Male"), ("Swetha Anand", "Female")
    ]
    depts = [d[0] for d in DEPARTMENTS]
    courses = {
        "Computer Science": ["B.Sc", "M.Sc"],
        "Computer Applications": ["BCA", "MCA"],
        "Mathematics": ["B.Sc", "M.Sc"],
        "Physics": ["B.Sc", "M.Sc"],
        "English": ["B.A", "M.A"],
        "Business Administration": ["BBA", "MBA"],
        "Commerce": ["B.Com", "M.Com"]
    }
    weights = ["Approved"] * 9 + ["Pending"] * 6 + ["Under Review"] * 5 + ["Rejected"] * 4
    for i, (name, gender) in enumerate(names, 1):
        dept = random.choice(depts)
        reg = f"AUR2026{i:03d}"
        created = datetime.now() - timedelta(days=random.randint(0, 210), hours=random.randint(0, 20))
        status = weights[i - 1]
        u = User(
            username=reg.lower(),
            email=f"{name.split()[0].lower()}{i}@aurevia.edu",
            role="student",
            password_hash=generate_password_hash("Student@123"),
            created_at=created
        )
        s = Student(
            user=u,
            register_number=reg,
            full_name=name,
            phone=f"98{random.randint(10000000, 99999999)}",
            date_of_birth=date(random.randint(1999, 2006), random.randint(1, 12), random.randint(1, 28)),
            gender=gender,
            department=dept,
            course=random.choice(courses[dept]),
            year_of_study=random.randint(1, 4),
            address=f"{random.randint(1, 99)}, Gandhi Road, Coimbatore, Tamil Nadu 6410{random.randint(10, 99)}",
            created_at=created
        )
        remarks = {
            "Approved": "Documents verified. Welcome to AUREVIA!",
            "Rejected": "Incomplete documents. Please re-apply.",
            "Under Review": "Verification in progress.",
            "Pending": None
        }[status]
        s.application = Application(
            status=status,
            admin_remarks=remarks,
            submitted_at=created,
            updated_at=created + timedelta(days=1 if status != "Pending" else 0)
        )
        db.session.add(s)
    db.session.commit()