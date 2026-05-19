from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)

# ── Brand colors (always light — PDFs never honour UI theme) ──────────────────
NAVY = colors.HexColor("#0F2845")
AMBER = colors.HexColor("#F0A500")
LIGHT_BG = colors.HexColor("#F4F6F8")
BORDER = colors.HexColor("#E1E5EA")
TEXT = colors.HexColor("#1A1F2E")
MUTED = colors.HexColor("#5A6B82")
WHITE = colors.white


def generate_logbook_pdf(student, log_entries, evaluations):
    """Return a BytesIO containing a fully-rendered PDF logbook."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2.5 * cm,
        bottomMargin=2 * cm,
        title=f"SIWES Logbook – {student.user.full_name}",
        author="InternTrack – Bingham University",
    )

    styles = getSampleStyleSheet()
    story = []

    # ── Header ────────────────────────────────────────────────────────────────
    title_style = ParagraphStyle(
        "Title",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=18,
        textColor=NAVY,
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "Sub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        textColor=MUTED,
        spaceAfter=2,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        textColor=TEXT,
        leading=14,
    )
    label_style = ParagraphStyle(
        "Label",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=NAVY,
    )

    story.append(Paragraph("SIWES INDUSTRIAL TRAINING LOGBOOK", title_style))
    story.append(Paragraph("Bingham University, Karu – Nasarawa State, Nigeria", sub_style))
    story.append(HRFlowable(width="100%", thickness=2, color=AMBER, spaceAfter=12))

    # ── Student Info ──────────────────────────────────────────────────────────
    placement = student.active_placement
    info_data = [
        ["Student Name", student.user.full_name, "Matric No.", student.matric_no],
        ["Department", student.department, "Level", student.level],
        ["Organization", placement.organization.name if placement else "—",
         "Role", placement.role_title or "—" if placement else "—"],
        ["Supervisor", placement.mentor.full_name if placement else "—",
         "Generated", datetime.utcnow().strftime("%d %b %Y")],
    ]
    info_table = Table(info_data, colWidths=[3.5 * cm, 7 * cm, 3.5 * cm, 4.5 * cm])
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BACKGROUND", (0, 0), (0, -1), NAVY),
        ("BACKGROUND", (2, 0), (2, -1), NAVY),
        ("TEXTCOLOR", (0, 0), (0, -1), WHITE),
        ("TEXTCOLOR", (2, 0), (2, -1), WHITE),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
        ("FONTNAME", (3, 0), (3, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [LIGHT_BG, WHITE]),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 18))

    # ── Summary Stats ─────────────────────────────────────────────────────────
    avg = student.average_grade
    progress = student.progress_pct
    stats_data = [
        ["Total Log Entries", str(len(log_entries)),
         "Average Grade", f"{avg}/10" if avg else "—",
         "Progress", f"{progress}%"],
    ]
    stats_table = Table(stats_data, colWidths=[4 * cm, 2 * cm, 3 * cm, 2 * cm, 2.5 * cm, 2.5 * cm])
    stats_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, -1), WHITE),
        ("FONTNAME", (0, 0), (0, 0), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, 0), "Helvetica-Bold"),
        ("FONTNAME", (4, 0), (4, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("ALIGN", (1, 0), (1, 0), "CENTER"),
        ("ALIGN", (3, 0), (3, 0), "CENTER"),
        ("ALIGN", (5, 0), (5, 0), "CENTER"),
    ]))
    story.append(stats_table)
    story.append(Spacer(1, 20))

    # ── Log Entries ───────────────────────────────────────────────────────────
    story.append(Paragraph("DAILY ACTIVITY LOGS", title_style))
    story.append(HRFlowable(width="100%", thickness=1, color=AMBER, spaceAfter=10))

    if log_entries:
        for entry in log_entries:
            date_str = entry.entry_date.strftime("%A, %d %B %Y")
            status_color = NAVY if entry.status == "approved" else MUTED
            header_data = [[
                Paragraph(date_str, label_style),
                Paragraph(f"Week {entry.week_number}", body_style),
                Paragraph(entry.status.upper(), ParagraphStyle(
                    "status", parent=body_style, textColor=status_color,
                    fontName="Helvetica-Bold"
                )),
            ]]
            h_table = Table(header_data, colWidths=[8 * cm, 4 * cm, 6.5 * cm])
            h_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("PADDING", (0, 0), (-1, -1), 6),
                ("LINEBELOW", (0, 0), (-1, -1), 1, AMBER),
            ]))
            story.append(h_table)
            story.append(Paragraph(entry.content, body_style))
            story.append(Spacer(1, 10))
    else:
        story.append(Paragraph("No log entries recorded yet.", body_style))

    story.append(Spacer(1, 20))

    # ── Evaluations ───────────────────────────────────────────────────────────
    story.append(Paragraph("WEEKLY EVALUATIONS", title_style))
    story.append(HRFlowable(width="100%", thickness=1, color=AMBER, spaceAfter=10))

    if evaluations:
        eval_header = [["Week", "Grade", "Attendance", "Mentor", "Comments"]]
        eval_rows = []
        for ev in evaluations:
            eval_rows.append([
                f"Week {ev.week_number}",
                f"{ev.grade}/10" if ev.grade else "—",
                "Present" if ev.attendance else ("Absent" if ev.attendance is not None else "—"),
                ev.mentor.full_name if ev.mentor else "—",
                ev.comments or "—",
            ])
        eval_table = Table(
            eval_header + eval_rows,
            colWidths=[2 * cm, 2 * cm, 2.5 * cm, 4 * cm, 8 * cm],
        )
        eval_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
            ("ALIGN", (1, 0), (2, -1), "CENTER"),
        ]))
        story.append(eval_table)
    else:
        story.append(Paragraph("No evaluations recorded yet.", body_style))

    # ── Footer spacer ─────────────────────────────────────────────────────────
    story.append(Spacer(1, 30))
    story.append(HRFlowable(width="100%", thickness=1, color=BORDER))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"Generated by InternTrack · Bingham University · {datetime.utcnow().strftime('%d %b %Y %H:%M')} UTC",
        ParagraphStyle("footer", parent=body_style, textColor=MUTED, fontSize=7, alignment=1),
    ))

    doc.build(story)
    buf.seek(0)
    return buf
