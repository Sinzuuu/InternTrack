from flask import render_template, redirect, url_for, request, jsonify
from flask_login import current_user, login_required
from ..extensions import db
from ..models import ROLE_STUDENT, ROLE_MENTOR, ROLE_COORDINATOR, ROLE_ADMIN
from . import main_bp


@main_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(_role_home())
    return render_template("index.html")


@main_bp.route("/theme", methods=["POST"])
@login_required
def set_theme():
    theme = request.json.get("theme", "system")
    if theme not in ("light", "dark", "system"):
        return jsonify({"ok": False}), 400
    current_user.theme = theme
    db.session.commit()
    return jsonify({"ok": True, "theme": theme})


def _role_home():
    destinations = {
        ROLE_STUDENT: "student.dashboard",
        ROLE_MENTOR: "mentor.dashboard",
        ROLE_COORDINATOR: "coordinator.dashboard",
        ROLE_ADMIN: "admin.dashboard",
    }
    return url_for(destinations.get(current_user.role, "main.index"))
