from flask import Blueprint, jsonify
from .models import Student, Department
from .utils import current_user

api = Blueprint("api", __name__, url_prefix="/api")


@api.get("/departments")
def departments():
    return jsonify([{"name": d.department_name, "about": d.description}
                    for d in Department.query.all()])


@api.get("/students")
def students():
    user = current_user()
    if not user or user.role != "admin":
        return jsonify(error="Admin login required"), 401
    return jsonify([{"register_number": s.register_number, "name": s.full_name,
                     "department": s.department, "course": s.course}
                    for s in Student.query.all()])