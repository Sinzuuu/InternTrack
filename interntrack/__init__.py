"""
__init__.py — Application factory for InternTrack.

Calling create_app() builds and returns the configured Flask application.
Using a factory function (instead of a global app object) makes it easy to
run different configurations for development, production, and testing.
"""
from pathlib import Path
from flask import Flask
from .extensions import db, login_manager, mail, csrf
from .models import User
from config import config_map

PACKAGE_DIR = Path(__file__).resolve().parent


def create_app(env="default"):
    """
    Build the Flask app for the given environment name.
    env must be one of the keys in config.config_map ('development', 'production').
    """
    app = Flask(
        __name__,
        # Explicit paths prevent TemplateNotFound errors on Windows / Anaconda
        template_folder=str(PACKAGE_DIR / "templates"),
        static_folder=str(PACKAGE_DIR / "static"),
    )
    app.config.from_object(config_map[env])

    # ── Extensions ────────────────────────────────────────────────────────────
    # Bind each Flask extension to this app instance
    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        """Tell Flask-Login how to reload a user object from the session cookie."""
        return db.session.get(User, int(user_id))

    # ── Blueprints ────────────────────────────────────────────────────────────
    # Each blueprint groups the routes for one section of the app.
    # Importing here (inside the factory) avoids circular import problems.
    from .main        import main_bp
    from .auth        import auth_bp
    from .student     import student_bp
    from .mentor      import mentor_bp
    from .coordinator import coordinator_bp
    from .admin       import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(mentor_bp)
    app.register_blueprint(coordinator_bp)
    app.register_blueprint(admin_bp)

    # ── Error handlers ────────────────────────────────────────────────────────
    # Render a friendly HTML page instead of the default browser error screen
    from flask import render_template

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    # ── Jinja globals & context processors ───────────────────────────────────
    from datetime import datetime
    from flask_login import current_user as _cu

    @app.template_global()
    def current_year():
        """Inject the current year into every template (used in the footer)."""
        return datetime.utcnow().year

    @app.template_global()
    def page_url(endpoint, page, params=None):
        """
        Build a URL for a paginated route without using **kwargs in Jinja2.
        Jinja2 doesn't support dict unpacking (**) in template expressions,
        so we do the unpacking here in Python and return the finished URL string.
        """
        from flask import url_for
        kw = dict(params or {})
        if page is not None:
            kw["page"] = page
        return url_for(endpoint, **kw)

    @app.context_processor
    def inject_globals():
        """
        Runs before every template render and adds shared variables to the
        template context so every page can show announcements and at-risk counts
        without each individual route having to fetch them.
        """
        ctx = {}
        if not _cu.is_authenticated:
            return ctx  # nothing to inject for logged-out visitors

        from .models import Announcement, Student

        # Active announcements shown in the sidebar for all logged-in users
        ctx["active_announcements"] = (
            Announcement.query.filter_by(is_active=True)
            .order_by(Announcement.created_at.desc())
            .limit(10)
            .all()
        )

        # At-risk badge in the nav — only coordinators and admins see this
        if _cu.is_coordinator or _cu.is_admin:
            from datetime import date as _date, timedelta as _td
            from sqlalchemy import func as _func
            from .models import LogEntry as _LE, Evaluation as _EV

            # Students whose most recent log is 3+ days old (stale loggers)
            _stale_cutoff = _date.today() - _td(days=3)
            _latest_log_sq = (
                db.session.query(_LE.student_id, _func.max(_LE.entry_date).label("last_date"))
                .group_by(_LE.student_id).subquery()
            )
            _stale_sq = (
                db.session.query(_latest_log_sq.c.student_id)
                .filter(_latest_log_sq.c.last_date <= _stale_cutoff).subquery()
            )

            # Students whose average mentor grade is below 5
            _low_grade_sq = (
                db.session.query(_EV.student_id)
                .filter(_EV.grade.isnot(None))
                .group_by(_EV.student_id)
                .having(_func.avg(_EV.grade) < 5).subquery()
            )

            # Count students who fall into either category (done in SQL, not Python loops)
            ctx["at_risk_count"] = (
                db.session.query(_func.count(Student.id))
                .filter(db.or_(Student.id.in_(_stale_sq), Student.id.in_(_low_grade_sq)))
                .scalar() or 0
            )

        return ctx

    # ── Database initialisation ───────────────────────────────────────────────
    # Create any tables that don't exist yet (safe to call on every startup).
    # Does NOT drop or alter existing tables — run migrate.py for schema changes.
    with app.app_context():
        db.create_all()

    return app
