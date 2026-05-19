from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, abort, current_app
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Student, Placement, LogEntry, Evaluation, PLACEMENT_ACTIVE, LOG_VIEWED, LOG_APPROVED
from ..decorators import role_required
from ..utils.notifications import notify_evaluation_submitted, notify_log_approved
from .forms import EvaluationForm
from . import mentor_bp

ROLE = "mentor"


def _my_students():
    """Return Student objects assigned to the current mentor."""
    return (
        Student.query
        .join(Placement, Placement.student_id == Student.id)
        .filter(Placement.mentor_id == current_user.id, Placement.status == PLACEMENT_ACTIVE)
        .all()
    )


@mentor_bp.route("/dashboard")
@login_required
@role_required(ROLE)
def dashboard():
    students = _my_students()
    pending_logs = (
        LogEntry.query
        .join(Student, Student.id == LogEntry.student_id)
        .join(Placement, Placement.student_id == Student.id)
        .filter(
            Placement.mentor_id == current_user.id,
            Placement.status == PLACEMENT_ACTIVE,
            LogEntry.status == "submitted",
        )
        .order_by(LogEntry.submitted_at.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "mentor/dashboard.html",
        students=students,
        pending_logs=pending_logs,
    )


@mentor_bp.route("/students/<int:student_id>")
@login_required
@role_required(ROLE)
def student_detail(student_id):
    from datetime import date, timedelta
    student = db.get_or_404(Student, student_id)
    # Verify this mentor actively supervises this student
    placement = Placement.query.filter_by(
        student_id=student.id, mentor_id=current_user.id, status=PLACEMENT_ACTIVE
    ).first_or_404()
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 20)
    logs_pagination = (
        LogEntry.query.filter_by(student_id=student.id)
        .order_by(LogEntry.entry_date.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    return render_template(
        "mentor/student_detail.html",
        student=student,
        placement=placement,
        logs_pagination=logs_pagination,
        today=date.today(),
        timedelta=timedelta,
    )


@mentor_bp.route("/logs/<int:log_id>/review", methods=["POST"])
@login_required
@role_required(ROLE)
def review_log(log_id):
    entry = db.get_or_404(LogEntry, log_id)
    placement = Placement.query.filter_by(
        student_id=entry.student_id, mentor_id=current_user.id
    ).first_or_404()
    if entry.status == "submitted":
        entry.status = LOG_VIEWED
        entry.viewed_at = datetime.utcnow()
        db.session.commit()
    return redirect(request.referrer or url_for("mentor.student_detail", student_id=entry.student_id))


@mentor_bp.route("/students/<int:student_id>/evaluate", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def evaluate(student_id):
    student = db.get_or_404(Student, student_id)
    placement = Placement.query.filter_by(
        student_id=student.id, mentor_id=current_user.id, status=PLACEMENT_ACTIVE
    ).first_or_404()

    # Determine current week and year
    from datetime import date
    iso = date.today().isocalendar()
    week_no = iso[1]
    year_no = iso[0]

    existing = Evaluation.query.filter_by(
        student_id=student.id, mentor_id=current_user.id, week_number=week_no, year=year_no
    ).first()

    form = EvaluationForm(obj=existing)
    if form.validate_on_submit():
        if existing:
            existing.grade = form.grade.data
            existing.attendance = form.attendance.data
            existing.comments = form.comments.data
            existing.evaluated_at = datetime.utcnow()
            ev = existing
        else:
            ev = Evaluation(
                student_id=student.id,
                mentor_id=current_user.id,
                week_number=week_no,
                year=year_no,
                grade=form.grade.data,
                attendance=form.attendance.data,
                comments=form.comments.data,
            )
            db.session.add(ev)
        db.session.commit()
        notify_evaluation_submitted(ev)
        flash(f"Week {week_no} evaluation submitted.", "success")
        return redirect(url_for("mentor.student_detail", student_id=student.id))

    return render_template(
        "mentor/evaluate.html",
        form=form,
        student=student,
        week_no=week_no,
        existing=existing,
    )


@mentor_bp.route("/students/<int:student_id>/approve-all", methods=["POST"])
@login_required
@role_required(ROLE)
def approve_all_logs(student_id):
    student = db.get_or_404(Student, student_id)
    Placement.query.filter_by(
        student_id=student.id, mentor_id=current_user.id, status=PLACEMENT_ACTIVE
    ).first_or_404()
    viewed_logs = LogEntry.query.filter_by(
        student_id=student.id, status=LOG_VIEWED
    ).all()
    now = datetime.utcnow()
    for entry in viewed_logs:
        entry.status = LOG_APPROVED
        entry.approved_at = now
        notify_log_approved(student, entry)
    db.session.commit()
    flash(f"Approved {len(viewed_logs)} log entr{'y' if len(viewed_logs) == 1 else 'ies'}.", "success")
    return redirect(url_for("mentor.student_detail", student_id=student.id))


@mentor_bp.route("/evaluations")
@login_required
@role_required(ROLE)
def my_evaluations():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 20)
    pagination = (
        Evaluation.query.filter_by(mentor_id=current_user.id)
        .order_by(Evaluation.evaluated_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    return render_template("mentor/my_evaluations.html", pagination=pagination)
