"""
models.py — SQLAlchemy database models for InternTrack.

Each class maps to one table. Relationships between tables are declared here
so SQLAlchemy can automatically JOIN them when needed.
"""
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from .extensions import db

# ── Role constants ─────────────────────────────────────────────────────────────
# These strings are stored in the users.role column to identify each user type.
ROLE_STUDENT = "student"
ROLE_MENTOR = "mentor"
ROLE_COORDINATOR = "coordinator"
ROLE_ADMIN = "admin"
ALL_ROLES = [ROLE_STUDENT, ROLE_MENTOR, ROLE_COORDINATOR, ROLE_ADMIN]

# ── Status constants ───────────────────────────────────────────────────────────
# Log entry lifecycle: submitted → viewed → approved
LOG_SUBMITTED = "submitted"
LOG_VIEWED    = "viewed"
LOG_APPROVED  = "approved"

# Placement lifecycle: pending → active → completed
PLACEMENT_PENDING   = "pending"
PLACEMENT_ACTIVE    = "active"
PLACEMENT_COMPLETED = "completed"


# ── User ──────────────────────────────────────────────────────────────────────
class User(UserMixin, db.Model):
    """
    Represents every person who can log in: students, mentors, coordinators,
    and admins. The 'role' column determines which dashboard they see.
    """
    __tablename__ = "users"

    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(64),  unique=True, nullable=False, index=True)
    email         = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name     = db.Column(db.String(128), nullable=False)
    role          = db.Column(db.String(20),  nullable=False, default=ROLE_STUDENT)
    is_active     = db.Column(db.Boolean, default=True, nullable=False)
    theme         = db.Column(db.String(10), default="system")  # light | dark | system
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    last_login    = db.Column(db.DateTime)

    # One user → one student profile (only populated when role == "student")
    student_profile    = db.relationship("Student",    back_populates="user", uselist=False)
    # All evaluations this user has submitted as a mentor
    mentor_evaluations = db.relationship("Evaluation", back_populates="mentor",
                                         foreign_keys="Evaluation.mentor_id")
    audit_logs         = db.relationship("AuditLog",   back_populates="actor")

    def set_password(self, password):
        """Hash and store the password — never stored in plain text."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Return True if the plain-text password matches the stored hash."""
        return check_password_hash(self.password_hash, password)

    # Convenience role-check properties used in templates and route guards
    @property
    def is_student(self):
        return self.role == ROLE_STUDENT

    @property
    def is_mentor(self):
        return self.role == ROLE_MENTOR

    @property
    def is_coordinator(self):
        return self.role == ROLE_COORDINATOR

    @property
    def is_admin(self):
        return self.role == ROLE_ADMIN

    def __repr__(self):
        return f"<User {self.username} [{self.role}]>"


# ── Organization ──────────────────────────────────────────────────────────────
class Organization(db.Model):
    """
    A company or institution where students do their SIWES placement.
    Admins create these records; students are then placed into them.
    """
    __tablename__ = "organizations"

    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(200), nullable=False)
    address       = db.Column(db.String(300))
    sector        = db.Column(db.String(100))           # e.g. "Technology", "Finance"
    contact_name  = db.Column(db.String(128))
    contact_email = db.Column(db.String(120))
    contact_phone = db.Column(db.String(30))
    is_active     = db.Column(db.Boolean, default=True)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    # All placements ever made at this organization
    placements = db.relationship("Placement", back_populates="organization")

    def __repr__(self):
        return f"<Organization {self.name}>"


# ── Student ───────────────────────────────────────────────────────────────────
class Student(db.Model):
    """
    Extra profile data for users with role == 'student'.
    Linked 1-to-1 with the User table via user_id.
    """
    __tablename__ = "students"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    matric_no  = db.Column(db.String(30), unique=True, nullable=False, index=True)
    department = db.Column(db.String(100), nullable=False)
    level      = db.Column(db.String(10), default="300")   # academic level, e.g. "300"
    phone      = db.Column(db.String(20))

    # Back-link to the User row for this student
    user       = db.relationship("User",      back_populates="student_profile")
    # All placements (past and current); most recent first
    placements = db.relationship("Placement", back_populates="student",
                                  order_by="Placement.created_at.desc()")
    # Daily log entries; most recent first
    log_entries = db.relationship("LogEntry", back_populates="student",
                                   order_by="LogEntry.entry_date.desc()")
    # Weekly mentor evaluations; highest week number first
    evaluations = db.relationship("Evaluation", back_populates="student",
                                   order_by="Evaluation.week_number.desc()")

    # ── Placement helpers ─────────────────────────────────────────────────────

    @property
    def placement(self):
        """Return the current active placement, or the most recent one if none is active."""
        for p in self.placements:
            if p.status == PLACEMENT_ACTIVE:
                return p
        return self.placements[0] if self.placements else None

    @property
    def active_placement(self):
        """Return the active placement only, or None."""
        for p in self.placements:
            if p.status == PLACEMENT_ACTIVE:
                return p
        return None

    # ── Computed statistics ───────────────────────────────────────────────────

    @property
    def days_since_last_log(self):
        """How many days since the student last submitted a log entry.
        Returns None if no logs have been submitted yet."""
        recent = (
            LogEntry.query.filter_by(student_id=self.id)
            .order_by(LogEntry.entry_date.desc())
            .first()
        )
        if not recent:
            return None
        return (date.today() - recent.entry_date).days

    @property
    def progress_pct(self):
        """Percentage of the 24-week SIWES programme covered by log entries.
        Counts distinct ISO weeks that have at least one log, capped at 100%."""
        dates = (
            db.session.query(LogEntry.entry_date)
            .filter(LogEntry.student_id == self.id)
            .all()
        )
        # isocalendar()[:2] gives (year, week) — used to count unique weeks
        weeks = len(set(d[0].isocalendar()[:2] for d in dates))
        return min(int((weeks / 24) * 100), 100)

    @property
    def average_grade(self):
        """Mean of all non-null mentor grades on a 1–10 scale.
        Returns None if no graded evaluations exist."""
        grades = [e.grade for e in self.evaluations if e.grade is not None]
        return round(sum(grades) / len(grades), 1) if grades else None

    @property
    def is_at_risk(self):
        """True if the student hasn't logged in 3+ days OR has an average grade below 5."""
        days = self.days_since_last_log
        avg  = self.average_grade
        return (days is not None and days >= 3) or (avg is not None and avg < 5)

    def __repr__(self):
        return f"<Student {self.matric_no}>"


# ── Placement ─────────────────────────────────────────────────────────────────
class Placement(db.Model):
    """
    Assigns a student to an organization under a mentor's supervision.
    A student can have multiple placements over time (e.g. if reassigned).
    Status flow: pending → active → completed.
    """
    __tablename__ = "placements"

    id              = db.Column(db.Integer, primary_key=True)
    student_id      = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    organization_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False)
    mentor_id       = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    start_date      = db.Column(db.Date)
    end_date        = db.Column(db.Date)
    role_title      = db.Column(db.String(100))        # e.g. "Software Development Intern"
    status          = db.Column(db.String(20), default=PLACEMENT_PENDING)
    approved_by     = db.Column(db.Integer, db.ForeignKey("users.id"))  # admin who approved
    approved_at     = db.Column(db.DateTime)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)

    student      = db.relationship("Student",      back_populates="placements")
    organization = db.relationship("Organization", back_populates="placements")
    # foreign_keys needed because two FKs point to users (mentor and approver)
    mentor       = db.relationship("User", foreign_keys=[mentor_id])
    approver     = db.relationship("User", foreign_keys=[approved_by])

    def __repr__(self):
        return f"<Placement student={self.student_id} org={self.organization_id}>"


# ── LogEntry ──────────────────────────────────────────────────────────────────
class LogEntry(db.Model):
    """
    A student's daily activity record. One entry per student per calendar date
    (enforced by the unique constraint). Mentors review and approve entries.
    """
    __tablename__ = "log_entries"
    __table_args__ = (
        # Prevent a student from submitting two logs on the same date
        db.UniqueConstraint("student_id", "entry_date", name="uq_student_date"),
    )

    id           = db.Column(db.Integer, primary_key=True)
    student_id   = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    entry_date   = db.Column(db.Date,    nullable=False, default=date.today)
    content      = db.Column(db.Text,    nullable=False)
    status       = db.Column(db.String(20), default=LOG_SUBMITTED)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    viewed_at    = db.Column(db.DateTime)   # set when mentor marks as viewed
    approved_at  = db.Column(db.DateTime)   # set when mentor approves

    student = db.relationship("Student", back_populates="log_entries")

    @property
    def is_locked(self):
        """Once a mentor has viewed or approved the entry, the student can no longer edit it."""
        return self.status in (LOG_VIEWED, LOG_APPROVED)

    @property
    def week_number(self):
        """ISO week number (1–53) derived from the entry date."""
        return self.entry_date.isocalendar()[1]

    def __repr__(self):
        return f"<LogEntry {self.entry_date} student={self.student_id}>"


# ── Evaluation ────────────────────────────────────────────────────────────────
class Evaluation(db.Model):
    """
    A mentor's weekly assessment of a student. One evaluation per student
    per ISO week per year (enforced by the unique constraint).
    """
    __tablename__ = "evaluations"
    __table_args__ = (
        # One evaluation per student per week per year — mentors can edit but not duplicate
        db.UniqueConstraint("student_id", "week_number", "year", name="uq_student_week_year"),
    )

    id           = db.Column(db.Integer, primary_key=True)
    student_id   = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    mentor_id    = db.Column(db.Integer, db.ForeignKey("users.id"),    nullable=False)
    week_number  = db.Column(db.Integer, nullable=False)
    year         = db.Column(db.Integer, nullable=False,
                             default=lambda: date.today().isocalendar()[0])
    grade        = db.Column(db.Integer)    # score out of 10
    attendance   = db.Column(db.Boolean)    # True = present, False = absent
    comments     = db.Column(db.Text)
    evaluated_at = db.Column(db.DateTime, default=datetime.utcnow)

    student = db.relationship("Student", back_populates="evaluations")
    mentor  = db.relationship("User",    back_populates="mentor_evaluations")

    def __repr__(self):
        return f"<Evaluation week={self.week_number} student={self.student_id} grade={self.grade}>"


# ── Announcement ──────────────────────────────────────────────────────────────
class Announcement(db.Model):
    """
    A notice broadcast to all logged-in users via the navigation sidebar.
    Created by coordinators or admins; toggled active/inactive without deleting.
    """
    __tablename__ = "announcements"

    id         = db.Column(db.Integer, primary_key=True)
    title      = db.Column(db.String(200), nullable=False)
    body       = db.Column(db.Text,        nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active  = db.Column(db.Boolean, default=True)   # False = hidden from users

    author = db.relationship("User")

    def __repr__(self):
        return f"<Announcement {self.title}>"


# ── PlacementRequest ──────────────────────────────────────────────────────────
# Status constants for placement requests
PREQ_PENDING  = "pending"
PREQ_APPROVED = "approved"
PREQ_REJECTED = "rejected"


class PlacementRequest(db.Model):
    """
    A student's self-submitted request to be placed at a specific organization.
    The coordinator reviews it and either approves (creating a Placement) or rejects it.
    """
    __tablename__ = "placement_requests"

    id            = db.Column(db.Integer, primary_key=True)
    student_id    = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    org_name      = db.Column(db.String(200), nullable=False)
    org_address   = db.Column(db.String(300))
    contact_name  = db.Column(db.String(128))
    contact_email = db.Column(db.String(120))
    role_title    = db.Column(db.String(100))
    start_date    = db.Column(db.Date)
    end_date      = db.Column(db.Date)
    status        = db.Column(db.String(20), default=PREQ_PENDING)
    notes         = db.Column(db.Text)        # coordinator's review notes
    submitted_at  = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_by   = db.Column(db.Integer, db.ForeignKey("users.id"))
    reviewed_at   = db.Column(db.DateTime)

    student  = db.relationship("Student", backref="placement_requests")
    reviewer = db.relationship("User", foreign_keys=[reviewed_by])

    def __repr__(self):
        return f"<PlacementRequest {self.student_id} {self.org_name}>"


# ── AuditLog ──────────────────────────────────────────────────────────────────
class AuditLog(db.Model):
    """
    Immutable record of significant actions performed in the system
    (login, register, placement changes, etc.). Used by admins for auditing.
    """
    __tablename__ = "audit_log"

    id          = db.Column(db.Integer, primary_key=True)
    actor_id    = db.Column(db.Integer, db.ForeignKey("users.id"))
    action      = db.Column(db.String(100), nullable=False)   # e.g. "login", "edit_user"
    target_type = db.Column(db.String(50))    # what kind of object was affected, e.g. "user"
    target_id   = db.Column(db.Integer)       # the affected object's primary key
    detail      = db.Column(db.Text)          # free-form extra context
    ip_address  = db.Column(db.String(45))
    timestamp   = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    actor = db.relationship("User", back_populates="audit_logs")

    def __repr__(self):
        return f"<AuditLog {self.action} by={self.actor_id}>"
