"""
seed.py — Populate InternTrack with demo data.

Usage:
    python seed.py

Safe to re-run: skips records that already exist.
"""
import os
import sys
from datetime import date, timedelta, datetime
import random

# ── Bootstrap app ─────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))
from interntrack import create_app
from interntrack.extensions import db
from interntrack.models import (
    User, Student, Organization, Placement, LogEntry, Evaluation, AuditLog,
    ROLE_STUDENT, ROLE_MENTOR, ROLE_COORDINATOR, ROLE_ADMIN,
    LOG_SUBMITTED, LOG_VIEWED, LOG_APPROVED,
    PLACEMENT_ACTIVE,
)

app = create_app("development")


def seed():
    with app.app_context():
        db.create_all()

        # ── Organizations ─────────────────────────────────────────────────────
        orgs_data = [
            dict(name="nHub Nigeria", address="No. 1 Yakubu Gowon Way, Jos, Plateau State",
                 sector="Technology", contact_name="Dr. Danjuma Talle",
                 contact_email="info@nhub.ng", contact_phone="+234 803 000 0001"),
            dict(name="Zenith Bank Plc – Jos Branch", address="45 Ahmadu Bello Way, Jos",
                 sector="Finance & Banking", contact_name="Mr. Abdullahi Musa",
                 contact_email="jos@zenithbank.com", contact_phone="+234 803 000 0002"),
            dict(name="NASENI Electronics Dev. Institute", address="Km 10 Kubwa Expressway, Abuja",
                 sector="Electronics / Engineering", contact_name="Engr. Blessing Onuoha",
                 contact_email="edi@naseni.gov.ng", contact_phone="+234 803 000 0003"),
        ]
        orgs = []
        for od in orgs_data:
            existing = Organization.query.filter_by(name=od["name"]).first()
            if existing:
                orgs.append(existing)
            else:
                org = Organization(**od)
                db.session.add(org)
                db.session.flush()
                orgs.append(org)
        print(f"  ✔ Organizations: {len(orgs)}")

        # ── Users ─────────────────────────────────────────────────────────────
        def make_user(username, full_name, email, role, password="password123"):
            u = User.query.filter_by(username=username).first()
            if u:
                return u
            u = User(username=username, full_name=full_name, email=email, role=role)
            u.set_password(password)
            db.session.add(u)
            db.session.flush()
            return u

        admin       = make_user("admin",       "Dr. Adamu S. Usman",          "admin@binghamuniversity.edu.ng",       ROLE_ADMIN)
        coordinator = make_user("coordinator1","Mrs. Oluwatoyin Adeyemo",      "coordinator@binghamuniversity.edu.ng", ROLE_COORDINATOR)
        mentor1     = make_user("mentor1",     "Mr. Danjuma Talle",            "danjuma.talle@nhub.ng",                ROLE_MENTOR)
        mentor2     = make_user("mentor2",     "Mr. Abdullahi Musa",           "abdullahi.musa@zenithbank.com",        ROLE_MENTOR)

        students_raw = [
            ("sati_victor",  "Sati Joseph Victor",   "s.victor@student.binghamuniversity.edu.ng",   "BHU/22/04/05/0106", "Computer Science"),
            ("amaka_obi",    "Amaka Chinyere Obi",   "a.obi@student.binghamuniversity.edu.ng",      "BHU/22/04/05/0107", "Computer Science"),
            ("ibrahim_yusuf","Ibrahim Lawal Yusuf",  "i.yusuf@student.binghamuniversity.edu.ng",    "BHU/22/04/05/0108", "Information Technology"),
            ("grace_dangana","Grace Dangana",         "g.dangana@student.binghamuniversity.edu.ng",  "BHU/22/04/05/0109", "Computer Science"),
            ("emeka_eze",    "Emeka Chibuike Eze",   "e.eze@student.binghamuniversity.edu.ng",      "BHU/22/04/05/0110", "Cyber Security"),
        ]

        student_users = []
        student_profiles = []
        for username, full_name, email, matric, dept in students_raw:
            u = make_user(username, full_name, email, ROLE_STUDENT)
            s = Student.query.filter_by(user_id=u.id).first()
            if not s:
                s = Student(user_id=u.id, matric_no=matric, department=dept, level="300")
                db.session.add(s)
                db.session.flush()
            student_users.append(u)
            student_profiles.append(s)

        print(f"  ✔ Users: {User.query.count()}")
        print(f"  ✔ Students: {len(student_profiles)}")

        # ── Placements ────────────────────────────────────────────────────────
        start = date(2025, 6, 2)
        end   = date(2025, 11, 28)

        assignments = [
            # (student_idx, org_idx, mentor, role_title)
            (0, 0, mentor1, "Data Analysis Intern"),
            (1, 0, mentor1, "Frontend Development Intern"),
            (2, 1, mentor2, "IT Support Intern"),
            (3, 1, mentor2, "Software Development Intern"),
            (4, 2, mentor1, "Electronics Engineering Intern"),
        ]

        placements = []
        for si, oi, mentor, role_title in assignments:
            student = student_profiles[si]
            if not Placement.query.filter_by(student_id=student.id).first():
                p = Placement(
                    student_id=student.id,
                    organization_id=orgs[oi].id,
                    mentor_id=mentor.id,
                    role_title=role_title,
                    start_date=start,
                    end_date=end,
                    status=PLACEMENT_ACTIVE,
                    approved_by=admin.id,
                    approved_at=datetime(2025, 5, 28),
                )
                db.session.add(p)
                db.session.flush()
                placements.append(p)
            else:
                placements.append(Placement.query.filter_by(student_id=student.id).first())
        print(f"  ✔ Placements: {len(placements)}")

        # ── Log Entries ───────────────────────────────────────────────────────
        sample_logs = [
            "Attended the morning standup and was briefed on the current sprint tasks. Assisted the backend team in reviewing API endpoints for the student portal.",
            "Worked on data cleaning for the Q2 sales dataset using Python pandas. Removed duplicates and handled null values. Generated a basic summary report.",
            "Participated in a code review session for the authentication module. Learned about JWT token refresh strategies and session management best practices.",
            "Set up my local development environment and cloned the main repository. Ran the project locally and resolved a dependency conflict in requirements.txt.",
            "Shadowed a senior developer during a client demo. Took notes on presentation techniques and how technical concepts are communicated to non-technical stakeholders.",
            "Built a bar chart visualization in Power BI using the provided dataset. Presented findings to the data team and received feedback on improving chart labels.",
            "Assisted in testing a newly deployed API endpoint using Postman. Documented three bugs found during testing and submitted them on the issue tracker.",
            "Attended a workshop on cybersecurity awareness. Learned about phishing, social engineering, and the importance of strong password policies.",
            "Reviewed existing SQL queries for performance issues. Identified a slow JOIN query and proposed an indexed alternative, reducing runtime from 8s to 1.2s.",
            "Wrote unit tests for three helper functions in the utility module. Achieved 87% coverage for the tested module using pytest.",
            "Participated in sprint planning. Was assigned to work on the CSV export feature and estimated the task at 3 story points.",
            "Completed the CSV export feature. Users can now download filtered records as CSV. Submitted a pull request and awaited review.",
        ]

        log_count = 0
        for idx, student in enumerate(student_profiles):
            # Give first 3 students more logs than last 2 (to simulate at-risk)
            num_days = 18 if idx < 3 else 5
            log_date = start
            logs_added = 0
            while logs_added < num_days and log_date < date.today():
                if log_date.weekday() < 5:  # weekdays only
                    if not LogEntry.query.filter_by(student_id=student.id, entry_date=log_date).first():
                        status = random.choice([LOG_SUBMITTED, LOG_VIEWED, LOG_APPROVED])
                        entry = LogEntry(
                            student_id=student.id,
                            entry_date=log_date,
                            content=random.choice(sample_logs),
                            status=status,
                            submitted_at=datetime.combine(log_date, datetime.min.time()).replace(hour=9, minute=random.randint(0, 59)),
                        )
                        if status in (LOG_VIEWED, LOG_APPROVED):
                            entry.viewed_at = entry.submitted_at + timedelta(hours=random.randint(1, 8))
                        db.session.add(entry)
                        log_count += 1
                        logs_added += 1
                log_date += timedelta(days=1)
        print(f"  ✔ Log entries: {log_count}")

        # ── Evaluations ───────────────────────────────────────────────────────
        eval_comments = [
            "Good progress this week. Continue to ask questions and engage with the team.",
            "Student demonstrated strong analytical skills. Needs to improve documentation habits.",
            "Excellent attendance and participation. The code review contribution was impressive.",
            "Some improvement needed in time management. The submitted work was good quality.",
            "Outstanding performance this week. Showed initiative and completed tasks ahead of schedule.",
            "Student was present but participation could be improved. Encourage more engagement.",
        ]

        eval_count = 0
        for idx, student in enumerate(student_profiles):
            mentor = placements[idx].mentor
            num_evals = 8 if idx < 3 else 2
            for week in range(23, 23 - num_evals, -1):
                if week < 1:
                    break
                if not Evaluation.query.filter_by(student_id=student.id, week_number=week, year=2025).first():
                    # At-risk students get lower grades
                    if idx >= 3:
                        grade = random.randint(2, 4)
                    else:
                        grade = random.randint(5, 10)
                    ev = Evaluation(
                        student_id=student.id,
                        mentor_id=mentor.id,
                        week_number=week,
                        year=2025,
                        grade=grade,
                        attendance=random.choice([True, True, True, False]),
                        comments=random.choice(eval_comments),
                        evaluated_at=datetime(2025, 6, 1) + timedelta(weeks=(24 - week)),
                    )
                    db.session.add(ev)
                    eval_count += 1
        print(f"  ✔ Evaluations: {eval_count}")

        # ── Audit entries ─────────────────────────────────────────────────────
        if AuditLog.query.count() == 0:
            for u in [admin, coordinator, mentor1, mentor2] + student_users:
                log = AuditLog(
                    actor_id=u.id,
                    action="register",
                    detail=f"role={u.role}",
                    ip_address="127.0.0.1",
                    timestamp=datetime(2025, 5, 20),
                )
                db.session.add(log)

        db.session.commit()
        print("\n✅ Seed complete!\n")
        print("Demo login credentials (password: password123)")
        print("─" * 45)
        print(f"  Admin        → username: admin")
        print(f"  Coordinator  → username: coordinator1")
        print(f"  Mentor 1     → username: mentor1")
        print(f"  Mentor 2     → username: mentor2")
        print(f"  Student 1    → username: sati_victor   (BHU/22/04/05/0106)")
        print(f"  Student 2    → username: amaka_obi     (BHU/22/04/05/0107)")
        print(f"  Student 3    → username: ibrahim_yusuf (BHU/22/04/05/0108)")
        print(f"  Student 4    → username: grace_dangana (at-risk — few logs)")
        print(f"  Student 5    → username: emeka_eze     (at-risk — low grades)")
        print()


if __name__ == "__main__":
    print("Seeding InternTrack demo data…")
    seed()
