import csv
import io
from flask import render_template, request, current_app, send_file, Response, redirect, url_for, flash
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Student, Placement, Evaluation, LogEntry, Organization, Announcement
from ..decorators import role_required
from ..utils.pdf import generate_logbook_pdf
from ..utils.notifications import notify_at_risk_blast
from . import coordinator_bp

ROLE = "coordinator"


@coordinator_bp.route("/dashboard")
@login_required
@role_required(ROLE)
def dashboard():
    total_students = Student.query.count()
    active_placements = Placement.query.filter_by(status="active").count()
    total_evals = Evaluation.query.count()
    recent_logs = (
        LogEntry.query.order_by(LogEntry.submitted_at.desc()).limit(10).all()
    )
    at_risk = [s for s in Student.query.all() if s.is_at_risk]
    return render_template(
        "coordinator/dashboard.html",
        total_students=total_students,
        active_placements=active_placements,
        total_evals=total_evals,
        recent_logs=recent_logs,
        at_risk=at_risk,
    )


@coordinator_bp.route("/students")
@login_required
@role_required(ROLE)
def students():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 20)
    q = request.args.get("q", "").strip()
    dept = request.args.get("dept", "").strip()

    query = Student.query.join(Student.user)
    if q:
        from ..models import User
        query = query.filter(
            db.or_(
                User.full_name.ilike(f"%{q}%"),
                Student.matric_no.ilike(f"%{q}%"),
            )
        )
    if dept:
        query = query.filter(Student.department == dept)

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    departments = db.session.query(Student.department).distinct().all()
    departments = [d[0] for d in departments]

    return render_template(
        "coordinator/students.html",
        pagination=pagination,
        departments=departments,
        q=q,
        dept=dept,
    )


@coordinator_bp.route("/students/<int:student_id>")
@login_required
@role_required(ROLE)
def student_detail(student_id):
    student = db.get_or_404(Student, student_id)
    log_count = LogEntry.query.filter_by(student_id=student_id).count()
    recent_logs = (
        LogEntry.query.filter_by(student_id=student_id)
        .order_by(LogEntry.entry_date.desc())
        .limit(20).all()
    )
    return render_template(
        "coordinator/student_detail.html",
        student=student,
        log_count=log_count,
        recent_logs=recent_logs,
    )


@coordinator_bp.route("/placements")
@login_required
@role_required(ROLE)
def placements():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 20)
    status_filter = request.args.get("status", "")
    query = Placement.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    pagination = query.order_by(Placement.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template(
        "coordinator/placements.html",
        pagination=pagination,
        status_filter=status_filter,
    )


@coordinator_bp.route("/export/students.csv")
@login_required
@role_required(ROLE)
def export_csv():
    students = Student.query.join(Student.user).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Matric No", "Full Name", "Department", "Level",
                     "Placement Status", "Organization", "Avg Grade", "Progress %"])
    for s in students:
        p = s.placement
        writer.writerow([
            s.matric_no, s.user.full_name, s.department, s.level,
            p.status if p else "—",
            p.organization.name if p else "—",
            s.average_grade or "—",
            s.progress_pct,
        ])
    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=students_export.csv"},
    )


@coordinator_bp.route("/at-risk/notify", methods=["POST"])
@login_required
@role_required(ROLE)
def notify_at_risk():
    at_risk = [s for s in Student.query.all() if s.is_at_risk]
    notify_at_risk_blast(at_risk)
    flash(f"Alert sent to {len(at_risk)} at-risk student(s) and their mentors.", "success")
    return redirect(url_for("coordinator.dashboard"))


@coordinator_bp.route("/announcements")
@login_required
@role_required(ROLE)
def announcements():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 20)
    pagination = Announcement.query.order_by(Announcement.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template("coordinator/announcements.html", pagination=pagination)


@coordinator_bp.route("/announcements/new", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def new_announcement():
    from ..admin.forms import AnnouncementForm
    form = AnnouncementForm()
    if form.validate_on_submit():
        ann = Announcement(
            title=form.title.data.strip(),
            body=form.body.data,
            created_by=current_user.id,
            is_active=form.is_active.data,
        )
        db.session.add(ann)
        db.session.commit()
        flash("Announcement published.", "success")
        return redirect(url_for("coordinator.announcements"))
    return render_template("coordinator/announcement_form.html", form=form)


@coordinator_bp.route("/students/<int:student_id>/logbook.pdf")
@login_required
@role_required(ROLE)
def student_pdf(student_id):
    student = db.get_or_404(Student, student_id)
    buf = generate_logbook_pdf(student, student.log_entries, student.evaluations)
    filename = f"logbook_{student.matric_no.replace('/', '-')}.pdf"
    return send_file(buf, mimetype="application/pdf", download_name=filename, as_attachment=True)
