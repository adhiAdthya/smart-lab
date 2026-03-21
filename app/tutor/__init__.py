from flask import Blueprint

tutor_bp = Blueprint("tutor", __name__, template_folder="../../templates")

from app.tutor import routes  # noqa: F401, E402
