from flask import Blueprint
coordinator_bp = Blueprint("coordinator", __name__, url_prefix="/coordinator")
from . import routes  # noqa
