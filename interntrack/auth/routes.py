"""
auth/routes.py — Login, registration, and logout.

All routes live under the 'auth' blueprint (no URL prefix).
"""
from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from ..extensions import db
from ..models import User, Student, AuditLog, ROLE_STUDENT, ROLE_MENTOR
from .forms import LoginForm, RegisterForm
from . import auth_bp


def _audit(action, actor=None, detail=None):
    """Write a record to the audit log table for security/history tracking."""
    log = AuditLog(
        actor_id=actor.id if actor else None,
        action=action,
        detail=detail,
        ip_address=request.remote_addr,
    )
    db.session.add(log)


# ── Login ─────────────────────────────────────────────────────────────────────
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """
    Show the login form (GET) or authenticate the user (POST).
    Accepts either username or email in the identity field.
    On success, redirects to the user's role-specific dashboard.
    """
    if current_user.is_authenticated:
        # Already logged in — send straight to their dashboard
        return redirect(_role_home())

    form = LoginForm()
    if form.validate_on_submit():
        identity = form.identity.data.strip()

        # Look up by username OR email so either works as a login identifier
        user = User.query.filter(
            (User.username == identity) | (User.email == identity)
        ).first()

        # Validate password and check the account hasn't been deactivated
        if user and user.check_password(form.password.data) and user.is_active:
            login_user(user, remember=form.remember.data)
            user.last_login = datetime.utcnow()
            _audit("login", user)
            db.session.commit()

            # Honour the 'next' query param so users land where they intended
            nxt = request.args.get("next")
            return redirect(nxt or _role_home())

        flash("Invalid credentials or account disabled.", "danger")

    return render_template("auth/login.html", form=form)


# ── Register ──────────────────────────────────────────────────────────────────
@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """
    Self-registration for new users.
    Students must also supply a matric number and department.
    On success, the user is redirected to login (not auto-logged-in).
    """
    if current_user.is_authenticated:
        return redirect(_role_home())

    form = RegisterForm()
    if form.validate_on_submit():
        # Create the base User record
        user = User(
            full_name=form.full_name.data.strip(),
            username=form.username.data.strip(),
            email=form.email.data.strip().lower(),
            role=form.role.data,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()  # flush to get user.id before creating the Student row

        # Students need an extra profile row in the students table
        if form.role.data == ROLE_STUDENT:
            if not form.matric_no.data or not form.department.data:
                flash("Students must provide matric number and department.", "danger")
                db.session.rollback()
                return render_template("auth/register.html", form=form)

            student = Student(
                user_id=user.id,
                matric_no=form.matric_no.data.strip().upper(),
                department=form.department.data.strip(),
            )
            db.session.add(student)

        _audit("register", user, f"role={user.role}")
        db.session.commit()
        flash("Account created! Please sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


# ── Logout ────────────────────────────────────────────────────────────────────
@auth_bp.route("/logout")
@login_required
def logout():
    """Log the current user out and redirect them to the login page."""
    _audit("logout", current_user)
    db.session.commit()
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))


# ── Helpers ───────────────────────────────────────────────────────────────────
def _role_home():
    """Return the URL for the dashboard that matches the current user's role."""
    from ..models import ROLE_STUDENT, ROLE_MENTOR, ROLE_COORDINATOR, ROLE_ADMIN
    destinations = {
        ROLE_STUDENT:     "student.dashboard",
        ROLE_MENTOR:      "mentor.dashboard",
        ROLE_COORDINATOR: "coordinator.dashboard",
        ROLE_ADMIN:       "admin.dashboard",
    }
    return url_for(destinations.get(current_user.role, "main.index"))
