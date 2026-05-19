import csv
import io
from datetime import datetime, date
from flask import render_template, redirect, url_for, flash, request, abort, current_app, Response
from flask_login import login_required, current_user
from ..extensions import db
from ..models import (
    User, Student, Organization, Placement, AuditLog, Announcement, PlacementRequest,
    ROLE_MENTOR, ROLE_STUDENT, ROLE_COORDINATOR, ROLE_ADMIN, PREQ_APPROVED, PREQ_REJECTED
)
from ..decorators import role_required
from ..utils.notifications import notify_placement_assigned
from .forms import UserForm, OrganizationForm, PlacementForm, AnnouncementForm, BulkPlacementForm
from . import admin_bp

ROLE = "admin"


def _audit(action, detail=None, target_type=None, target_id=None):
    log = AuditLog(
        actor_id=current_user.id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        detail=detail,
        ip_address=request.remote_addr,
    )
    db.session.add(log)


@admin_bp.route("/dashboard")
@login_required
@role_required(ROLE)
def dashboard():
    stats = {
        "users": User.query.count(),
        "students": Student.query.count(),
        "orgs": Organization.query.count(),
        "active_placements": Placement.query.filter_by(status="active").count(),
    }
    recent_audit = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(10).all()
    return render_template("admin/dashboard.html", stats=stats, recent_audit=recent_audit)


# ── Users ─────────────────────────────────────────────────────────────────────
@admin_bp.route("/users")
@login_required
@role_required(ROLE)
def users():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 20)
    q = request.args.get("q", "").strip()
    role_filter = request.args.get("role", "")
    query = User.query
    if q:
        query = query.filter(
            db.or_(User.full_name.ilike(f"%{q}%"), User.username.ilike(f"%{q}%"))
        )
    if role_filter:
        query = query.filter_by(role=role_filter)
    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template("admin/users.html", pagination=pagination, q=q, role_filter=role_filter)


@admin_bp.route("/users/new", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def new_user():
    form = UserForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash("Username already taken.", "danger")
            return render_template("admin/user_form.html", form=form, mode="new")
        user = User(
            full_name=form.full_name.data.strip(),
            username=form.username.data.strip(),
            email=form.email.data.strip().lower(),
            role=form.role.data,
            is_active=form.is_active.data,
        )
        if form.password.data:
            user.set_password(form.password.data)
        else:
            user.set_password("changeme123")
        db.session.add(user)
        db.session.flush()
        if user.role == ROLE_STUDENT:
            student = Student(user_id=user.id, matric_no="PENDING", department="TBD")
            db.session.add(student)
        _audit("create_user", f"username={user.username}", "user", user.id)
        db.session.commit()
        flash(f"User {user.username} created.", "success")
        return redirect(url_for("admin.users"))
    return render_template("admin/user_form.html", form=form, mode="new")


@admin_bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def edit_user(user_id):
    user = db.get_or_404(User, user_id)
    form = UserForm(obj=user)
    if form.validate_on_submit():
        user.full_name = form.full_name.data.strip()
        user.username = form.username.data.strip()
        user.email = form.email.data.strip().lower()
        user.role = form.role.data
        user.is_active = form.is_active.data
        if form.password.data:
            user.set_password(form.password.data)
        _audit("edit_user", f"username={user.username}", "user", user.id)
        db.session.commit()
        flash("User updated.", "success")
        return redirect(url_for("admin.users"))
    return render_template("admin/user_form.html", form=form, mode="edit", user=user)


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required
@role_required(ROLE)
def toggle_user(user_id):
    user = db.get_or_404(User, user_id)
    user.is_active = not user.is_active
    _audit(
        "deactivate_user" if not user.is_active else "activate_user",
        f"username={user.username}", "user", user.id
    )
    db.session.commit()
    flash(f"User {'activated' if user.is_active else 'deactivated'}.", "info")
    return redirect(url_for("admin.users"))


# ── Organizations ─────────────────────────────────────────────────────────────
@admin_bp.route("/organizations")
@login_required
@role_required(ROLE)
def organizations():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 20)
    pagination = Organization.query.order_by(Organization.name).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template("admin/organizations.html", pagination=pagination)


@admin_bp.route("/organizations/new", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def new_organization():
    form = OrganizationForm()
    if form.validate_on_submit():
        org = Organization(
            name=form.name.data.strip(),
            address=form.address.data,
            sector=form.sector.data,
            contact_name=form.contact_name.data,
            contact_email=form.contact_email.data,
            contact_phone=form.contact_phone.data,
            is_active=form.is_active.data,
        )
        db.session.add(org)
        _audit("create_org", f"name={org.name}")
        db.session.commit()
        flash("Organization added.", "success")
        return redirect(url_for("admin.organizations"))
    return render_template("admin/organization_form.html", form=form, mode="new")


@admin_bp.route("/organizations/<int:org_id>/edit", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def edit_organization(org_id):
    org = db.get_or_404(Organization, org_id)
    form = OrganizationForm(obj=org)
    if form.validate_on_submit():
        org.name = form.name.data.strip()
        org.address = form.address.data
        org.sector = form.sector.data
        org.contact_name = form.contact_name.data
        org.contact_email = form.contact_email.data
        org.contact_phone = form.contact_phone.data
        org.is_active = form.is_active.data
        _audit("edit_org", f"name={org.name}", "organization", org.id)
        db.session.commit()
        flash("Organization updated.", "success")
        return redirect(url_for("admin.organizations"))
    return render_template("admin/organization_form.html", form=form, mode="edit", org=org)


# ── Placements ────────────────────────────────────────────────────────────────
@admin_bp.route("/placements")
@login_required
@role_required(ROLE)
def placements():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 20)
    pagination = Placement.query.order_by(Placement.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template("admin/placements.html", pagination=pagination)


@admin_bp.route("/placements/new", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def new_placement():
    form = PlacementForm()
    # Populate choices
    form.student_id.choices = [
        (s.id, f"{s.user.full_name} ({s.matric_no})")
        for s in Student.query.join(Student.user).order_by(User.full_name).all()
    ]
    form.organization_id.choices = [
        (o.id, o.name)
        for o in Organization.query.filter_by(is_active=True).order_by(Organization.name).all()
    ]
    form.mentor_id.choices = [
        (u.id, u.full_name)
        for u in User.query.filter_by(role=ROLE_MENTOR, is_active=True).order_by(User.full_name).all()
    ]
    if form.validate_on_submit():
        placement = Placement(
            student_id=form.student_id.data,
            organization_id=form.organization_id.data,
            mentor_id=form.mentor_id.data,
            role_title=form.role_title.data,
            start_date=form.start_date.data,
            end_date=form.end_date.data,
            status=form.status.data,
            approved_by=current_user.id,
            approved_at=datetime.utcnow(),
        )
        db.session.add(placement)
        _audit("create_placement", f"student={form.student_id.data}", "placement")
        db.session.commit()
        notify_placement_assigned(placement)
        flash("Placement created and student notified.", "success")
        return redirect(url_for("admin.placements"))
    return render_template("admin/placement_form.html", form=form, mode="new")


@admin_bp.route("/placements/<int:placement_id>/edit", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def edit_placement(placement_id):
    placement = db.get_or_404(Placement, placement_id)
    form = PlacementForm(obj=placement)
    form.student_id.choices = [
        (s.id, f"{s.user.full_name} ({s.matric_no})")
        for s in Student.query.join(Student.user).order_by(User.full_name).all()
    ]
    form.organization_id.choices = [
        (o.id, o.name)
        for o in Organization.query.filter_by(is_active=True).order_by(Organization.name).all()
    ]
    form.mentor_id.choices = [
        (u.id, u.full_name)
        for u in User.query.filter_by(role=ROLE_MENTOR, is_active=True).order_by(User.full_name).all()
    ]
    if form.validate_on_submit():
        placement.student_id = form.student_id.data
        placement.organization_id = form.organization_id.data
        placement.mentor_id = form.mentor_id.data
        placement.role_title = form.role_title.data
        placement.start_date = form.start_date.data
        placement.end_date = form.end_date.data
        placement.status = form.status.data
        _audit("edit_placement", f"id={placement.id}", "placement", placement.id)
        db.session.commit()
        flash("Placement updated.", "success")
        return redirect(url_for("admin.placements"))
    return render_template("admin/placement_form.html", form=form, mode="edit", placement=placement)


# ── Audit Log ─────────────────────────────────────────────────────────────────
@admin_bp.route("/audit")
@login_required
@role_required(ROLE)
def audit():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 50)
    q_actor = request.args.get("actor", "").strip()
    q_action = request.args.get("action", "").strip()
    q_date = request.args.get("date", "").strip()
    query = AuditLog.query
    if q_actor:
        query = query.join(AuditLog.actor).filter(User.username.ilike(f"%{q_actor}%"))
    if q_action:
        query = query.filter(AuditLog.action.ilike(f"%{q_action}%"))
    if q_date:
        try:
            d = date.fromisoformat(q_date)
            query = query.filter(db.func.date(AuditLog.timestamp) == d)
        except ValueError:
            pass
    pagination = query.order_by(AuditLog.timestamp.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template(
        "admin/audit.html", pagination=pagination,
        q_actor=q_actor, q_action=q_action, q_date=q_date,
    )


# ── Announcements ─────────────────────────────────────────────────────────────
@admin_bp.route("/announcements")
@login_required
@role_required(ROLE)
def announcements():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 20)
    pagination = Announcement.query.order_by(Announcement.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template("admin/announcements.html", pagination=pagination)


@admin_bp.route("/announcements/new", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def new_announcement():
    form = AnnouncementForm()
    if form.validate_on_submit():
        ann = Announcement(
            title=form.title.data.strip(),
            body=form.body.data,
            created_by=current_user.id,
            is_active=form.is_active.data,
        )
        db.session.add(ann)
        _audit("create_announcement", f"title={ann.title}")
        db.session.commit()
        flash("Announcement published.", "success")
        return redirect(url_for("admin.announcements"))
    return render_template("admin/announcement_form.html", form=form, mode="new")


@admin_bp.route("/announcements/<int:ann_id>/toggle", methods=["POST"])
@login_required
@role_required(ROLE)
def toggle_announcement(ann_id):
    ann = db.get_or_404(Announcement, ann_id)
    ann.is_active = not ann.is_active
    _audit("toggle_announcement", f"id={ann.id} active={ann.is_active}")
    db.session.commit()
    flash(f"Announcement {'published' if ann.is_active else 'unpublished'}.", "info")
    return redirect(url_for("admin.announcements"))


# ── Bulk Placement Upload ─────────────────────────────────────────────────────
@admin_bp.route("/placements/bulk-upload", methods=["GET", "POST"])
@login_required
@role_required(ROLE)
def bulk_placement():
    form = BulkPlacementForm()
    results = None
    if form.validate_on_submit():
        stream = io.StringIO(form.csv_file.data.stream.read().decode("utf-8"))
        reader = csv.DictReader(stream)
        results = {"created": 0, "skipped": 0, "errors": []}
        for i, row in enumerate(reader, start=2):
            try:
                matric = row.get("matric_no", "").strip()
                student = Student.query.filter_by(matric_no=matric).first()
                if not student:
                    results["errors"].append(f"Row {i}: student '{matric}' not found")
                    results["skipped"] += 1
                    continue
                if student.placement:
                    results["errors"].append(f"Row {i}: {matric} already has a placement — skipped")
                    results["skipped"] += 1
                    continue
                org = db.session.get(Organization, int(row.get("organization_id", 0)))
                mentor = db.session.get(User, int(row.get("mentor_id", 0)))
                if not org or not mentor:
                    results["errors"].append(f"Row {i}: invalid organization_id or mentor_id")
                    results["skipped"] += 1
                    continue
                sd = row.get("start_date", "").strip()
                ed = row.get("end_date", "").strip()
                placement = Placement(
                    student_id=student.id,
                    organization_id=org.id,
                    mentor_id=mentor.id,
                    role_title=row.get("role_title", "").strip() or None,
                    start_date=date.fromisoformat(sd) if sd else None,
                    end_date=date.fromisoformat(ed) if ed else None,
                    status=row.get("status", "pending").strip() or "pending",
                    approved_by=current_user.id,
                    approved_at=datetime.utcnow(),
                )
                db.session.add(placement)
                results["created"] += 1
            except Exception as exc:
                results["errors"].append(f"Row {i}: {exc}")
                results["skipped"] += 1
        db.session.commit()
        _audit("bulk_placement", f"created={results['created']} skipped={results['skipped']}")
    return render_template("admin/bulk_placement.html", form=form, results=results)


@admin_bp.route("/placements/bulk-upload/template.csv")
@login_required
@role_required(ROLE)
def bulk_placement_template():
    header = "matric_no,organization_id,mentor_id,role_title,start_date,end_date,status\n"
    sample = "BHU/22/04/05/0001,1,2,Software Intern,2025-01-06,2025-06-27,active\n"
    return Response(
        header + sample,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=placement_template.csv"},
    )


# ── Placement Requests ────────────────────────────────────────────────────────
@admin_bp.route("/placement-requests")
@login_required
@role_required(ROLE)
def placement_requests():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("ITEMS_PER_PAGE", 20)
    status_filter = request.args.get("status", "")
    query = PlacementRequest.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    pagination = query.order_by(PlacementRequest.submitted_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template(
        "admin/placement_requests.html", pagination=pagination, status_filter=status_filter
    )


@admin_bp.route("/placement-requests/<int:req_id>/review", methods=["POST"])
@login_required
@role_required(ROLE)
def review_placement_request(req_id):
    req = db.get_or_404(PlacementRequest, req_id)
    action = request.form.get("action")
    notes = request.form.get("notes", "").strip()
    if action in ("approve", "reject"):
        req.status = PREQ_APPROVED if action == "approve" else PREQ_REJECTED
        req.notes = notes or None
        req.reviewed_by = current_user.id
        req.reviewed_at = datetime.utcnow()
        _audit(f"{action}_placement_request", f"req_id={req.id}", "placement_request", req.id)
        db.session.commit()
        flash(f"Request {req.status}.", "success")
    return redirect(url_for("admin.placement_requests"))
