from flask import current_app, render_template_string
from flask_mail import Message
from ..extensions import mail


def send_email(subject, recipients, body_text, body_html=None):
    """Send an email. Suppressed silently in dev if credentials are missing."""
    if current_app.config.get("MAIL_SUPPRESS_SEND"):
        current_app.logger.info(f"[MAIL SUPPRESSED] To: {recipients} | Subject: {subject}")
        return
    msg = Message(subject, recipients=recipients)
    msg.body = body_text
    if body_html:
        msg.html = body_html
    try:
        mail.send(msg)
    except Exception as exc:
        current_app.logger.error(f"Failed to send email: {exc}")


def notify_log_submitted(student, log_entry):
    placement = student.active_placement
    if not placement:
        return
    mentor = placement.mentor
    send_email(
        subject=f"[InternTrack] New log entry from {student.user.full_name}",
        recipients=[mentor.email],
        body_text=(
            f"Hello {mentor.full_name},\n\n"
            f"{student.user.full_name} ({student.matric_no}) submitted a log entry "
            f"for {log_entry.entry_date.strftime('%d %b %Y')}.\n\n"
            "Please log in to InternTrack to review it.\n\n"
            "— InternTrack, Bingham University"
        ),
    )


def notify_evaluation_submitted(evaluation):
    student = evaluation.student
    send_email(
        subject=f"[InternTrack] Week {evaluation.week_number} evaluation submitted",
        recipients=[student.user.email],
        body_text=(
            f"Hello {student.user.full_name},\n\n"
            f"Your mentor has submitted your Week {evaluation.week_number} evaluation.\n"
            f"Grade: {evaluation.grade}/10\n"
            f"Attendance: {'Present' if evaluation.attendance else 'Absent'}\n\n"
            f"Comments: {evaluation.comments or 'None'}\n\n"
            "Log in to InternTrack to view your full evaluation history.\n\n"
            "— InternTrack, Bingham University"
        ),
    )


def notify_log_approved(student, log_entry):
    send_email(
        subject=f"[InternTrack] Log entry for {log_entry.entry_date.strftime('%d %b %Y')} approved",
        recipients=[student.user.email],
        body_text=(
            f"Hello {student.user.full_name},\n\n"
            f"Your log entry for {log_entry.entry_date.strftime('%d %b %Y')} has been approved by your mentor.\n\n"
            "Log in to InternTrack to view your log entries.\n\n"
            "— InternTrack, Bingham University"
        ),
    )


def notify_at_risk_blast(at_risk_students):
    for student in at_risk_students:
        send_email(
            subject="[InternTrack] Action Required: Your training progress needs attention",
            recipients=[student.user.email],
            body_text=(
                f"Hello {student.user.full_name},\n\n"
                "Your SIWES coordinator has flagged your account as at-risk.\n"
                "This may be because your average grade is below 5 or you haven't submitted a log in 3 or more days.\n\n"
                "Please log in to InternTrack and update your activity log as soon as possible.\n\n"
                "— InternTrack, Bingham University"
            ),
        )
        placement = student.active_placement
        if placement:
            mentor = placement.mentor
            send_email(
                subject=f"[InternTrack] At-Risk Student Alert: {student.user.full_name}",
                recipients=[mentor.email],
                body_text=(
                    f"Hello {mentor.full_name},\n\n"
                    f"{student.user.full_name} ({student.matric_no}) has been flagged as at-risk by the coordinator.\n"
                    "Please review their progress and follow up with them.\n\n"
                    "Log in to InternTrack to view their profile.\n\n"
                    "— InternTrack, Bingham University"
                ),
            )


def notify_placement_assigned(placement):
    student = placement.student
    mentor = placement.mentor
    org = placement.organization

    send_email(
        subject="[InternTrack] Your SIWES placement has been assigned",
        recipients=[student.user.email],
        body_text=(
            f"Hello {student.user.full_name},\n\n"
            f"Your SIWES placement has been confirmed.\n\n"
            f"Organization: {org.name}\n"
            f"Role: {placement.role_title or 'Intern'}\n"
            f"Supervisor: {mentor.full_name}\n\n"
            "Log in to InternTrack to view your placement details.\n\n"
            "— InternTrack, Bingham University"
        ),
    )
    send_email(
        subject=f"[InternTrack] New student assigned: {student.user.full_name}",
        recipients=[mentor.email],
        body_text=(
            f"Hello {mentor.full_name},\n\n"
            f"{student.user.full_name} ({student.matric_no}) has been assigned to you "
            f"at {org.name}.\n\n"
            "Log in to InternTrack to view their profile.\n\n"
            "— InternTrack, Bingham University"
        ),
    )
