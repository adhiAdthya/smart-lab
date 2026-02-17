from flask import Blueprint

student_bp = Blueprint("student", __name__, template_folder="../../templates")

from app.student import routes  # noqa: F401, E402
