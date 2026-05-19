from flask import Blueprint
mentor_bp = Blueprint("mentor", __name__, url_prefix="/mentor")
from . import routes  # noqa
