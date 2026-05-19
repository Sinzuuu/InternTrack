import matplotlib.pyplot as plt
import matplotlib.patches as patches

fig, ax = plt.subplots(figsize=(10, 13))
ax.set_xlim(0, 10)
ax.set_ylim(0, 13)
ax.axis('off')
fig.patch.set_facecolor('white')
ax.set_facecolor('white')


def rounded_box(ax, x, y, w, h, text, bold=False, fontsize=10,
                lw=1.5, ls='-', multi=False):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.05,rounding_size=0.12",
        linewidth=lw, edgecolor='black', facecolor='white', linestyle=ls,
        zorder=2
    )
    ax.add_patch(box)
    weight = 'bold' if bold else 'normal'
    va = 'center'
    ax.text(x + w / 2, y + h / 2, text, ha='center', va=va,
            fontsize=fontsize, fontweight=weight,
            multialignment='center', zorder=3)


def plain_box(ax, x, y, w, h, text, fontsize=9.5):
    box = patches.Rectangle(
        (x, y), w, h,
        linewidth=1.0, edgecolor='black', facecolor='white', zorder=2
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center',
            fontsize=fontsize, multialignment='center', zorder=3)


def dashed_panel(ax, x, y, w, h, title, fontsize=13):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.1,rounding_size=0.2",
        linewidth=1.8, edgecolor='black', facecolor='white',
        linestyle=(0, (5, 3)), zorder=1
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h - 0.32, title, ha='center', va='center',
            fontsize=fontsize, fontweight='bold', zorder=3)


def sub_section(ax, x, y, w, h, title, fontsize=10.5):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.05,rounding_size=0.12",
        linewidth=1.3, edgecolor='black', facecolor='white', zorder=2
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h - 0.27, title, ha='center', va='center',
            fontsize=fontsize, fontweight='bold', zorder=3)


# ─── Arrow helper ───────────────────────────────────────────────
def arrow(ax, x1, y1, x2, y2):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color='black', lw=1.5),
                zorder=4)


# ═══════════════════════════════════════════════════════════════
# TOP BOX
# ═══════════════════════════════════════════════════════════════
rounded_box(ax, 3.1, 11.6, 3.8, 1.0,
            "InternTrack\nWeb Application",
            bold=True, fontsize=13, lw=2.8)

# Arrows
arrow(ax, 4.2, 11.6, 2.5, 10.65)
arrow(ax, 6.0, 11.6, 7.5, 10.65)

# ═══════════════════════════════════════════════════════════════
# LEFT DASHED PANEL — User Input
# ═══════════════════════════════════════════════════════════════
LP_X, LP_Y, LP_W, LP_H = 0.25, 3.4, 4.3, 7.1
dashed_panel(ax, LP_X, LP_Y, LP_W, LP_H, "User Input")

# ── Sub-section: Students ──────────────────────────
SS1_X, SS1_Y = 0.55, 7.3
SS1_W, SS1_H = 3.7, 2.85
sub_section(ax, SS1_X, SS1_Y, SS1_W, SS1_H, "Students")
item_w = SS1_W - 0.30
for i, label in enumerate([
    "Daily Log Submission",
    "Placement Requests",
    "Profile Management",
]):
    plain_box(ax, SS1_X + 0.15, SS1_Y + 1.95 - i * 0.60, item_w, 0.48, label)

# ── Sub-section: Mentors ───────────────────────────
SS2_X, SS2_Y = 0.55, 4.55
SS2_W, SS2_H = 3.7, 2.50
sub_section(ax, SS2_X, SS2_Y, SS2_W, SS2_H, "Mentors")
for i, label in enumerate([
    "Log Review / Approval",
    "Weekly Evaluations",
    "Attendance Tracking",
]):
    plain_box(ax, SS2_X + 0.15, SS2_Y + 1.65 - i * 0.60, item_w, 0.48, label)

# ── Sub-section: Coordinator ──────────────────────
SS3_X, SS3_Y = 0.55, 3.75
SS3_W, SS3_H = 3.7, 1.05
sub_section(ax, SS3_X, SS3_Y, SS3_W, SS3_H, "Coordinator")
plain_box(ax, SS3_X + 0.15, SS3_Y + 0.10, item_w, 0.48, "At-Risk Monitoring & Alerts")

# ═══════════════════════════════════════════════════════════════
# RIGHT DASHED PANEL — System Output
# ═══════════════════════════════════════════════════════════════
RP_X, RP_Y, RP_W, RP_H = 5.45, 0.4, 4.3, 10.1
dashed_panel(ax, RP_X, RP_Y, RP_W, RP_H, "System Output")

# ── Sub-section: Supervision ───────────────────────
SS4_X, SS4_Y = 5.75, 6.2
SS4_W, SS4_H = 3.7, 4.0
sub_section(ax, SS4_X, SS4_Y, SS4_W, SS4_H, "Supervision")
r_item_w = SS4_W - 0.30
for i, label in enumerate([
    "Log Status Tracking",
    "Evaluation Scores (1-10)",
    "PDF Logbook Export",
    "At-Risk Detection",
    "Email Notifications",
]):
    plain_box(ax, SS4_X + 0.15, SS4_Y + 3.1 - i * 0.60, r_item_w, 0.48, label)

# ── Sub-section: Administration ────────────────────
SS5_X, SS5_Y = 5.75, 0.75
SS5_W, SS5_H = 3.7, 5.15
sub_section(ax, SS5_X, SS5_Y, SS5_W, SS5_H, "Administration")
for i, label in enumerate([
    "User Management",
    "Organization Management",
    "Placement Management",
    "Bulk Placement Upload",
    "Announcements",
    "Audit Logs",
]):
    plain_box(ax, SS5_X + 0.15, SS5_Y + 4.25 - i * 0.60, r_item_w, 0.48, label)

plt.tight_layout(pad=0)
out = r'C:\Users\SINZUUU\Downloads\InternTrack (2)\interntrack_final\interntrack_diagram.png'
plt.savefig(out, dpi=160, bbox_inches='tight', facecolor='white')
plt.close()
print("Saved:", out)
