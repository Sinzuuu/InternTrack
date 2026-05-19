"""
student/routes.py — All routes accessible to logged-in students.

URL prefix: /student  (set in student/__init__.py)
Every route is protected by @login_required and @role_required("student").
"""
from datetime import date
from flask import (
    render_template, redirect, url_for, flash, request, abort,
    send_file, current_app
)
from flask_login import login_required, current_user
from ..extensions import db
from ..models import LogEntry, Evaluation, LOG_SUBMITTED, LOG_VIEWED, PlacementRequest
from ..decorators import role_required
from ..utils.notifications import notify_log_submitted
from ..utils.pdf import generate_logbook_pdf
from .forms import LogEntryForm, StudentProfileForm, PlacementRequestForm
from . import student_bp

ROLE = "student"


def _get_student():
    """
    Retrieve the Student profile for the currently logged-in user.
    Aborts with 403 if the user somehow has no student profile row.
    """
    s = current_user.student_profile
    if not s:
        abort(403)
    return s


# ── Dashboard ─────────────────────────────────────────────────────────────────
@student_bp.route("/dashboard")
@login_required
@role_required(ROLE)
def dashboard():
    """
    Student home page — shows a summary of recent log entries,
    recent evaluations, and overall placement progress.
    """
    student = _get_student()

    # Fetch only the 5 most recent logs with a direct query (avoids loading all)
    recent_logs = (
        LogEntry.query.filter_by(student_id=student.id)
        .order_by(LogEntry.entry_date.desc())
        .limit(5).all()
    )
    # Slice the pre-sorted relationship list for the 3 most recent evaluations
    recent_evals = student.evaluations[:3]

    return render_template(
        "student/dashboard.html",
        student=student,
        recent_logs=recent_logs,
        recent_evals=recent_evals,
    )


# ── Log entries ───────────────────────────────────────────────────────────────
@student_bp.route("/logs")
@login_required
@role_required(ROLE)
def logs():
    """Paginated list of all the student's log entries, newest first."""
    student = _get_student()
    page     = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 20)
    pagination = (
        LogEntry.query.filter_by(student_id=student.id)
        .order_by(LogEntry.entry_date.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    return render_template("student/logs.html", pagination=pagination, student=student)


@student_bp.route("/logs/new", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def new_log():
    """
    Create a new log entry for a chosen date.
    Rejects duplicate entries for the same date (one log per day per student).
    Notifies the mentor by email after saving.
    """
    student = _get_student()
    form = LogEntryForm()
    if form.validate_on_submit():
        # Guard against duplicates before inserting
        existing = LogEntry.query.filter_by(
            student_id=student.id, entry_date=form.entry_date.data
        ).first()
        if existing:
            flash("You already have a log entry for that date.", "warning")
            return render_template("student/log_form.html", form=form, mode="new")

        entry = LogEntry(
            student_id=student.id,
            entry_date=form.entry_date.data,
            content=form.content.data,
            status=LOG_SUBMITTED,
        )
        db.session.add(entry)
        db.session.commit()
        notify_log_submitted(student, entry)   # email the mentor
        flash("Log entry submitted!", "success")
        return redirect(url_for("student.logs"))

    return render_template("student/log_form.html", form=form, mode="new")


@student_bp.route("/logs/<int:log_id>/edit", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def edit_log(log_id):
    """
    Edit an existing log entry.
    Editing is blocked once a mentor has viewed or approved the entry (is_locked).
    """
    student = _get_student()
    entry   = db.get_or_404(LogEntry, log_id)

    # Prevent students from editing other students' logs
    if entry.student_id != student.id:
        abort(403)

    if entry.is_locked:
        flash("This log entry has been reviewed and cannot be edited.", "warning")
        return redirect(url_for("student.logs"))

    form = LogEntryForm(obj=entry)
    if form.validate_on_submit():
        entry.entry_date = form.entry_date.data
        entry.content    = form.content.data
        db.session.commit()
        flash("Log entry updated.", "success")
        return redirect(url_for("student.logs"))

    return render_template("student/log_form.html", form=form, mode="edit", entry=entry)


@student_bp.route("/logs/<int:log_id>/delete", methods=["POST"])
@login_required
@role_required(ROLE)
def delete_log(log_id):
    """
    Permanently delete a log entry.
    Blocked if the entry has been reviewed (is_locked) to protect the audit trail.
    """
    student = _get_student()
    entry   = db.get_or_404(LogEntry, log_id)

    if entry.student_id != student.id:
        abort(403)

    if entry.is_locked:
        flash("Reviewed logs cannot be deleted.", "warning")
        return redirect(url_for("student.logs"))

    db.session.delete(entry)
    db.session.commit()
    flash("Log entry deleted.", "info")
    return redirect(url_for("student.logs"))


# ── Evaluations ───────────────────────────────────────────────────────────────
@student_bp.route("/evaluations")
@login_required
@role_required(ROLE)
def evaluations():
    """Show the student's full evaluation history from their mentor."""
    student = _get_student()
    evals   = student.evaluations    # sorted by week_number desc via relationship
    return render_template("student/evaluations.html", student=student, evals=evals)


# ── Profile ───────────────────────────────────────────────────────────────────
@student_bp.route("/profile", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def edit_profile():
    """Allow the student to update their phone number and department."""
    student = _get_student()
    form    = StudentProfileForm(obj=student)
    if form.validate_on_submit():
        student.phone      = form.phone.data
        student.department = form.department.data
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("student.dashboard"))
    return render_template("student/profile.html", form=form, student=student)


# ── Placement requests ────────────────────────────────────────────────────────
@student_bp.route("/placement-requests")
@login_required
@role_required(ROLE)
def my_placement_requests():
    """List all placement requests the student has submitted."""
    student = _get_student()
    reqs = (
        PlacementRequest.query.filter_by(student_id=student.id)
        .order_by(PlacementRequest.submitted_at.desc())
        .all()
    )
    return render_template("student/placement_requests.html", reqs=reqs, student=student)


@student_bp.route("/placement-requests/new", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def new_placement_request():
    """
    Submit a new placement request for coordinator review.
    Blocked if the student already has an active placement.
    """
    student = _get_student()

    # Don't allow a second request while already placed
    if student.active_placement:
        flash("You already have an active placement.", "warning")
        return redirect(url_for("student.dashboard"))

    form = PlacementRequestForm()
    if form.validate_on_submit():
        req = PlacementRequest(
            student_id=student.id,
            org_name=form.org_name.data.strip(),
            org_address=form.org_address.data,
            contact_name=form.contact_name.data,
            contact_email=form.contact_email.data,
            role_title=form.role_title.data,
            start_date=form.start_date.data,
            end_date=form.end_date.data,
        )
        db.session.add(req)
        db.session.commit()
        flash("Placement request submitted. Your coordinator will review it.", "success")
        return redirect(url_for("student.my_placement_requests"))

    return render_template("student/placement_request_form.html", form=form, student=student)


# ── PDF export ────────────────────────────────────────────────────────────────
@student_bp.route("/logbook.pdf")
@login_required
@role_required(ROLE)
def download_pdf():
    """Generate and download the student's full logbook as a PDF."""
    student  = _get_student()
    buf      = generate_logbook_pdf(
        student=student,
        log_entries=student.log_entries,
        evaluations=student.evaluations,
    )
    filename = f"logbook_{student.matric_no.replace('/', '-')}.pdf"
    return send_file(buf, mimetype="application/pdf", download_name=filename, as_attachment=True)
