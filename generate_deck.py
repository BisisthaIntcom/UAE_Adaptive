"""Generate EduReady marketing deck — PPT + PDF (3 slides)."""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import pptx.util as putil

from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import KeepTogether
import os

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
PPT_PATH = os.path.join(OUT_DIR, "EduReady_Marketing_Deck.pptx")
PDF_PATH = os.path.join(OUT_DIR, "EduReady_Marketing_Deck.pdf")

# ── Brand colours ─────────────────────────────────────────────
C_INDIGO  = RGBColor(0x4F, 0x46, 0xE5)   # #4F46E5
C_VIOLET  = RGBColor(0x7C, 0x3A, 0xED)   # #7C3AED
C_GREEN   = RGBColor(0x05, 0x96, 0x69)   # #059669
C_DARK    = RGBColor(0x1E, 0x29, 0x3B)   # #1E293B
C_SLATE   = RGBColor(0x47, 0x55, 0x69)   # #475569
C_LIGHT   = RGBColor(0xF8, 0xFA, 0xFC)   # #F8FAFC
C_WHITE   = RGBColor(0xFF, 0xFF, 0xFF)
C_AMBER   = RGBColor(0xD9, 0x77, 0x06)   # #D97706
C_BLUE    = RGBColor(0x25, 0x63, 0xEB)   # #2563EB

W = Inches(13.33)   # widescreen width
H = Inches(7.5)     # widescreen height


def _rgb(r, g, b):
    return RGBColor(r, g, b)


def add_rect(slide, x, y, w, h, fill_rgb, alpha=None):
    shape = slide.shapes.add_shape(1, x, y, w, h)   # MSO_SHAPE_TYPE.RECTANGLE = 1
    shape.line.fill.background()
    shape.line.width = 0
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_rgb
    return shape


def add_text(slide, text, x, y, w, h, size=18, bold=False, color=None,
             align=PP_ALIGN.LEFT, wrap=True):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color or C_DARK
    return tb


def add_bullet_box(slide, bullets, x, y, w, h, size=14, color=None,
                   bullet_char="▸ ", line_spacing=1.3):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, (icon, text) in enumerate(bullets):
        p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
        p.space_before = Pt(4)
        run = p.add_run()
        run.text = f"{icon}  {text}"
        run.font.size = Pt(size)
        run.font.color.rgb = color or C_SLATE
    return tb


# ══════════════════════════════════════════════════════════════
# BUILD POWERPOINT
# ══════════════════════════════════════════════════════════════

def build_pptx():
    prs = Presentation()
    prs.slide_width  = W
    prs.slide_height = H
    blank = prs.slide_layouts[6]   # completely blank

    # ── SLIDE 1: What Makes EduReady Unique ──────────────────
    s1 = prs.slides.add_slide(blank)

    # Left gradient panel
    add_rect(s1, 0, 0, Inches(5.2), H, C_INDIGO)
    add_rect(s1, 0, Inches(5.5), Inches(5.2), Inches(2), C_VIOLET)

    # Slide number chip
    chip = add_rect(s1, Inches(0.35), Inches(0.3), Inches(0.6), Inches(0.35), C_WHITE)
    add_text(s1, "01", Inches(0.35), Inches(0.3), Inches(0.6), Inches(0.35),
             size=10, bold=True, color=C_INDIGO, align=PP_ALIGN.CENTER)

    # Left — headline
    add_text(s1, "EduReady", Inches(0.4), Inches(0.75), Inches(4.5), Inches(0.7),
             size=36, bold=True, color=C_WHITE)
    add_text(s1, "What Makes Us Unique", Inches(0.4), Inches(1.4), Inches(4.5), Inches(0.6),
             size=22, bold=False, color=C_WHITE)

    # Divider line
    add_rect(s1, Inches(0.4), Inches(2.05), Inches(1.5), Inches(0.04), C_WHITE)

    # Left — subtitle copy
    add_text(s1,
             "The only adaptive assessment platform built specifically for CBSE, ICSE, IB and MOE UAE — "
             "in dedicated UAE and India editions, powered by Google Gemini.",
             Inches(0.4), Inches(2.2), Inches(4.4), Inches(1.2),
             size=13, color=C_WHITE, wrap=True)

    # Left — market tag
    add_text(s1, "🌍  UAE & India  |  Grades 5–12  |  5 Subjects",
             Inches(0.4), Inches(6.7), Inches(4.5), Inches(0.5),
             size=11, color=_rgb(0xC7, 0xD2, 0xFE))

    # Right panel — white bg
    add_rect(s1, Inches(5.2), 0, Inches(8.13), H, C_LIGHT)

    # Right — section label
    add_text(s1, "UNIQUE DIFFERENTIATORS", Inches(5.5), Inches(0.35), Inches(7.5), Inches(0.35),
             size=9, bold=True, color=_rgb(0x94, 0xA3, 0xB8))

    UNIQUES = [
        ("🔄", "Closed-Loop Assessment → Lesson Sync",
         "Paste class scores → auto-generates tomorrow's lesson plan + 3-tier differentiated worksheets. Zero manual rework."),
        ("🌐", "Cross-Board Bridge Engine",
         "Student switching from CBSE to IB? EduReady maps gap topics and builds a week-by-week transition plan. Unique in the market."),
        ("📋", "Inspection-Ready Compliance Reports",
         "One click generates KHDA / ADEK / NEP 2020-formatted attainment reports for school inspections."),
        ("📡", "Low-Bandwidth Classroom Mode",
         "No student devices? Run quizzes on a single projector with hand-raise responses — real-time class analytics without Wi-Fi."),
        ("🌍", "Two Editions: UAE and India",
         "Separate editions with their own boards, reporting standards and demo school — UAE (CBSE/ICSE/IB/MOE, KHDA/ADEK) and India (CBSE/ICSE/IB, NEP 2020)."),
        ("🤖", "AI Handwritten Grading",
         "Upload a photo of a student's answer sheet → step-by-step marking against your scheme, with uncertain items flagged for teacher review."),
    ]

    y_start = Inches(0.85)
    row_h   = Inches(0.9)
    for i, (icon, title, desc) in enumerate(UNIQUES):
        y = y_start + i * row_h
        # icon chip
        add_rect(s1, Inches(5.5), y, Inches(0.5), Inches(0.5), C_INDIGO)
        add_text(s1, icon, Inches(5.5), y, Inches(0.5), Inches(0.5),
                 size=16, align=PP_ALIGN.CENTER, color=C_WHITE)
        # title
        add_text(s1, title, Inches(6.15), y, Inches(6.7), Inches(0.3),
                 size=12, bold=True, color=C_DARK)
        # desc
        add_text(s1, desc, Inches(6.15), y + Inches(0.28), Inches(6.7), Inches(0.5),
                 size=10, color=C_SLATE, wrap=True)

    # ── SLIDE 2: Competitive Advantage ───────────────────────
    s2 = prs.slides.add_slide(blank)
    add_rect(s2, 0, 0, W, H, C_LIGHT)

    # Top bar
    add_rect(s2, 0, 0, W, Inches(1.1), C_DARK)
    add_text(s2, "02", Inches(0.4), Inches(0.3), Inches(0.5), Inches(0.4),
             size=10, bold=True, color=_rgb(0x94, 0xA3, 0xB8))
    add_text(s2, "Competitive Advantage", Inches(0.9), Inches(0.28), Inches(6), Inches(0.55),
             size=26, bold=True, color=C_WHITE)
    add_text(s2, "EduReady vs the market", Inches(7.5), Inches(0.4), Inches(5.3), Inches(0.4),
             size=12, color=_rgb(0x94, 0xA3, 0xB8), align=PP_ALIGN.RIGHT)

    # Comparison table header
    HDR_Y = Inches(1.25)
    cols = [Inches(0.3), Inches(3.4), Inches(5.5), Inches(7.6), Inches(9.7), Inches(11.5)]
    col_w = Inches(2.0)

    headers = ["Feature", "EduReady", "Google Classroom", "Khan Academy", "Generic LMS\n(Moodle/Canvas)"]
    hdr_colors = [C_DARK, C_GREEN, _rgb(0x1A,0x73,0xE8), _rgb(0x14,0xA0,0x85), _rgb(0x64,0x74,0x87)]

    for j, (hdr, hcol, cx) in enumerate(zip(headers, hdr_colors, cols)):
        add_rect(s2, cx, HDR_Y, col_w - Inches(0.08), Inches(0.42), hcol)
        add_text(s2, hdr, cx + Inches(0.07), HDR_Y + Inches(0.04), col_w - Inches(0.15), Inches(0.42),
                 size=10, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

    ROWS = [
        ("Multi-curriculum\n(CBSE/ICSE/IB/MOE)",   "✅ All 4",    "❌ None",        "⚠️ Partial",    "❌ None"),
        ("Adaptive Diagnostic\nAssessment",          "✅ Built-in", "❌ No",          "✅ Yes",         "❌ No"),
        ("Closed-Loop Lesson\nSync",                 "✅ Unique",   "❌ No",          "❌ No",          "❌ No"),
        ("Cross-Board Bridge\nEngine",               "✅ Unique",   "❌ No",          "❌ No",          "❌ No"),
        ("Inspection Reports\n(KHDA/ADEK/NEP)",      "✅ Built-in", "❌ No",          "❌ No",          "❌ No"),
        ("UAE and India\neditions",                  "✅ Both",     "⚠️ One region", "⚠️ One region", "⚠️ One region"),
        ("Low-Bandwidth\nClassroom Mode",             "✅ Built-in", "❌ No",          "❌ No",          "❌ No"),
        ("AI Handwritten\nGrading",                  "✅ Unique",   "❌ No",          "❌ No",          "❌ No"),
        ("Parent Dashboard\n+ Weak Topic Alerts",    "✅ Built-in", "⚠️ Limited",     "❌ No",          "⚠️ Plugins"),
    ]

    tick_color = {
        "✅": C_GREEN,
        "❌": _rgb(0xDC, 0x26, 0x26),
        "⚠️": C_AMBER,
    }

    for r_idx, row in enumerate(ROWS):
        y_row = HDR_Y + Inches(0.47) + r_idx * Inches(0.52)
        bg = C_WHITE if r_idx % 2 == 0 else _rgb(0xF1, 0xF5, 0xF9)
        add_rect(s2, Inches(0.3), y_row, Inches(13.03), Inches(0.5), bg)
        for j, (cell, cx) in enumerate(zip(row, cols)):
            fg = C_SLATE
            if j == 1:   # EduReady col — highlight
                fg = C_GREEN if "✅" in cell else C_SLATE
            sz = 10 if j == 0 else 11
            bold = j == 0
            add_text(s2, cell, cx + Inches(0.07), y_row + Inches(0.07),
                     col_w - Inches(0.1), Inches(0.44),
                     size=sz, bold=bold, color=fg, align=PP_ALIGN.CENTER, wrap=True)

    # Bottom callout
    add_rect(s2, Inches(0.3), Inches(6.95), Inches(13.03), Inches(0.42), C_INDIGO)
    add_text(s2,
             "EduReady is the only platform that combines multi-curriculum alignment, AI assessment, "
             "compliance reporting and cross-board mobility in a single tool purpose-built for UAE & India.",
             Inches(0.5), Inches(6.97), Inches(12.8), Inches(0.42),
             size=10, bold=False, color=C_WHITE, align=PP_ALIGN.CENTER)

    # ── SLIDE 3: Pricing ─────────────────────────────────────
    s3 = prs.slides.add_slide(blank)
    add_rect(s3, 0, 0, W, H, C_LIGHT)

    # Top bar
    add_rect(s3, 0, 0, W, Inches(1.1), C_DARK)
    add_text(s3, "03", Inches(0.4), Inches(0.3), Inches(0.5), Inches(0.4),
             size=10, bold=True, color=_rgb(0x94, 0xA3, 0xB8))
    add_text(s3, "Pricing", Inches(0.9), Inches(0.28), Inches(5), Inches(0.55),
             size=26, bold=True, color=C_WHITE)
    add_text(s3, "Per school · Per year · All inclusive",
             Inches(7.0), Inches(0.4), Inches(5.9), Inches(0.4),
             size=12, color=_rgb(0x94, 0xA3, 0xB8), align=PP_ALIGN.RIGHT)

    TIERS = [
        {
            "name": "Starter",
            "sub":  "Tuition Centres & Small Schools",
            "price_aed": "AED 9,999 / year",
            "price_inr": "₹ 1,25,000 / year",
            "color": C_AMBER,
            "features": [
                "Up to 5 teachers",
                "Up to 150 students",
                "Syllabus Planner + Assessment Builder",
                "Student Diagnostic & Practice Tests",
                "Parent Dashboard",
                "Email support",
            ],
            "highlight": False,
        },
        {
            "name": "Growth",
            "sub":  "Mid-Size Schools",
            "price_aed": "AED 24,999 / year",
            "price_inr": "₹ 3,50,000 / year",
            "color": C_INDIGO,
            "features": [
                "Up to 25 teachers",
                "Up to 750 students",
                "All Starter features +",
                "AI Closed-Loop Lesson Sync",
                "Handwritten Grading",
                "Cross-Board Bridge Engine",
                "KHDA / ADEK / NEP Compliance Reports",
                "Dedicated onboarding + priority support",
            ],
            "highlight": True,
        },
        {
            "name": "Enterprise",
            "sub":  "Large Schools & Universities",
            "price_aed": "Custom pricing",
            "price_inr": "Custom pricing",
            "color": C_DARK,
            "features": [
                "Unlimited teachers & students",
                "All Growth features +",
                "Multi-campus admin console",
                "SSO / LMS integration",
                "Custom curriculum upload",
                "Dedicated success manager",
                "SLA-backed uptime guarantee",
            ],
            "highlight": False,
        },
    ]

    card_w  = Inches(3.9)
    card_gap = Inches(0.3)
    x_start = Inches(0.4)

    for i, tier in enumerate(TIERS):
        cx = x_start + i * (card_w + card_gap)
        cy = Inches(1.25)
        ch = Inches(5.95)

        # Card bg
        bg_col = C_WHITE
        add_rect(s3, cx, cy, card_w, ch, bg_col)

        # Top colour strip
        add_rect(s3, cx, cy, card_w, Inches(0.08), tier["color"])

        # Popular badge
        if tier["highlight"]:
            add_rect(s3, cx + Inches(1.1), cy - Inches(0.22), Inches(1.7), Inches(0.3), C_INDIGO)
            add_text(s3, "MOST POPULAR", cx + Inches(1.1), cy - Inches(0.22), Inches(1.7), Inches(0.3),
                     size=8, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

        # Tier name
        add_text(s3, tier["name"], cx + Inches(0.2), cy + Inches(0.18), card_w - Inches(0.3), Inches(0.45),
                 size=20, bold=True, color=tier["color"])

        # Sub
        add_text(s3, tier["sub"], cx + Inches(0.2), cy + Inches(0.6), card_w - Inches(0.3), Inches(0.3),
                 size=10, color=C_SLATE)

        # Divider
        add_rect(s3, cx + Inches(0.2), cy + Inches(0.98), card_w - Inches(0.4), Inches(0.02),
                 _rgb(0xE2, 0xE8, 0xF0))

        # Price AED
        add_text(s3, tier["price_aed"], cx + Inches(0.2), cy + Inches(1.06), card_w - Inches(0.3), Inches(0.42),
                 size=16, bold=True, color=tier["color"])

        # Price INR
        add_text(s3, tier["price_inr"], cx + Inches(0.2), cy + Inches(1.46), card_w - Inches(0.3), Inches(0.3),
                 size=11, color=C_SLATE)

        # Divider 2
        add_rect(s3, cx + Inches(0.2), cy + Inches(1.82), card_w - Inches(0.4), Inches(0.02),
                 _rgb(0xE2, 0xE8, 0xF0))

        # Feature list
        y_feat = cy + Inches(1.9)
        for feat in tier["features"]:
            add_text(s3, f"✓  {feat}", cx + Inches(0.2), y_feat, card_w - Inches(0.3), Inches(0.33),
                     size=10, color=C_SLATE)
            y_feat += Inches(0.33)

    # Footer notes
    add_rect(s3, 0, Inches(7.1), W, Inches(0.4), _rgb(0xE2, 0xE8, 0xF0))
    add_text(s3,
             "All plans include: free onboarding · 14-day trial · annual billing · prices exclude VAT  |  "
             "contact: sales@eduready.ai",
             Inches(0.4), Inches(7.12), Inches(12.6), Inches(0.35),
             size=9, color=C_SLATE, align=PP_ALIGN.CENTER)

    prs.save(PPT_PATH)
    print(f"PPT saved: {PPT_PATH}")


# ══════════════════════════════════════════════════════════════
# BUILD PDF
# ══════════════════════════════════════════════════════════════

def hex_to_rl(hex_str):
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
    return colors.Color(r/255, g/255, b/255)

INDIGO = hex_to_rl("4F46E5")
VIOLET = hex_to_rl("7C3AED")
GREEN  = hex_to_rl("059669")
DARK   = hex_to_rl("1E293B")
SLATE  = hex_to_rl("475569")
AMBER  = hex_to_rl("D97706")
BLUE   = hex_to_rl("2563EB")
LIGHT  = hex_to_rl("F1F5F9")
WHITE  = colors.white
RED    = hex_to_rl("DC2626")


def build_pdf():
    doc = SimpleDocTemplate(
        PDF_PATH,
        pagesize=landscape(A4),
        rightMargin=0.5*inch, leftMargin=0.5*inch,
        topMargin=0.4*inch, bottomMargin=0.4*inch,
    )
    styles = getSampleStyleSheet()
    W_pt, H_pt = landscape(A4)

    def sty(name, parent="Normal", **kw):
        return ParagraphStyle(name, parent=styles[parent], **kw)

    h1   = sty("H1",   fontSize=22, textColor=WHITE, spaceAfter=4, fontName="Helvetica-Bold")
    h2   = sty("H2",   fontSize=16, textColor=DARK,  spaceAfter=6, fontName="Helvetica-Bold")
    h3   = sty("H3",   fontSize=12, textColor=DARK,  spaceAfter=4, fontName="Helvetica-Bold")
    body = sty("Body", fontSize=10, textColor=SLATE, spaceAfter=3, leading=14)
    sml  = sty("Sml",  fontSize=8,  textColor=SLATE, spaceAfter=2, leading=11)
    chip = sty("Chip", fontSize=8,  textColor=WHITE, fontName="Helvetica-Bold", alignment=TA_CENTER)
    hdr  = sty("Hdr",  fontSize=9,  textColor=WHITE, fontName="Helvetica-Bold", alignment=TA_CENTER)
    cen  = sty("Cen",  fontSize=10, textColor=DARK,  alignment=TA_CENTER)
    cen_sm = sty("CenSm", fontSize=9, textColor=SLATE, alignment=TA_CENTER)
    footer_sty = sty("Ftr", fontSize=8, textColor=SLATE, alignment=TA_CENTER)

    story = []

    def slide_banner(num, title, subtitle=""):
        data = [[Paragraph(f"<font color='#94A3B8'>0{num}</font>  "
                           f"<font color='white'><b>{title}</b></font>"
                           f"{'  —  ' + subtitle if subtitle else ''}", h1)]]
        t = Table(data, colWidths=[W_pt - inch])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,-1), DARK),
            ("TOPPADDING",    (0,0), (-1,-1), 10),
            ("BOTTOMPADDING", (0,0), (-1,-1), 10),
            ("LEFTPADDING",   (0,0), (-1,-1), 14),
        ]))
        return t

    # ── PAGE 1 ───────────────────────────────────────────────
    story.append(slide_banner(1, "What Makes EduReady Unique"))
    story.append(Spacer(1, 0.15*inch))

    story.append(Paragraph(
        "The only adaptive assessment platform built for <b>CBSE · ICSE · IB · MOE UAE</b> — "
        "serving teachers, students, parents and admins in one hub, with dedicated UAE and India editions, powered by Google Gemini.",
        body))
    story.append(Spacer(1, 0.1*inch))

    UNIQUES = [
        ("🔄", "Closed-Loop Assessment → Lesson Sync",
         "Paste class test scores → EduReady finds who is struggling → auto-generates tomorrow's lesson plan + 3-tier differentiated worksheets (Support / Core / Extension). Zero manual rework after every test."),
        ("🌐", "Cross-Board Bridge Engine",
         "Student transferring from CBSE to IB? EduReady maps every gap topic between the two syllabuses and builds a week-by-week bridge plan. No competitor offers this."),
        ("📋", "Inspection-Ready Compliance Reports",
         "One click generates KHDA (Dubai) / ADEK (Abu Dhabi) / NEP 2020 (India) formatted attainment reports — ready to hand to your head of school before an inspection."),
        ("📡", "Low-Bandwidth Classroom Mode",
         "No student devices? Run quizzes on a single projector. Students respond by hand-raise or on paper; teacher enters totals. Real-time class analytics — no Wi-Fi required."),
        ("🤖", "AI Handwritten Grading",
         "Upload a photo of a student's answer sheet. EduReady marks step-by-step against your marking scheme, flags uncertain answers for teacher review, and calculates the final score."),
        ("🌍", "Purpose-Built for UAE & India",
         "Two editions: UAE (CBSE/ICSE/IB/MOE, KHDA/ADEK/SPEA) and India (CBSE/ICSE/IB, NEP 2020), each with its own boards, standards and demo school."),
    ]

    rows = []
    for icon, title, desc in UNIQUES:
        rows.append([
            Paragraph(icon, cen),
            Paragraph(f"<b>{title}</b><br/><font color='#475569' size=9>{desc}</font>", body),
        ])

    t = Table(rows, colWidths=[0.45*inch, (W_pt - inch - 0.45*inch)])
    t.setStyle(TableStyle([
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("ROWBACKGROUNDS",(0,0), (-1,-1), [WHITE, LIGHT]),
        ("BOX",           (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ("LINEBELOW",     (0,0), (-1,-2), 0.5, colors.HexColor("#E2E8F0")),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.2*inch))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E2E8F0")))

    # ── PAGE 2 ───────────────────────────────────────────────
    from reportlab.platypus import PageBreak
    story.append(PageBreak())
    story.append(slide_banner(2, "Competitive Advantage", "EduReady vs the market"))
    story.append(Spacer(1, 0.15*inch))

    HDR_ROW = ["Feature", "EduReady", "Google Classroom", "Khan Academy", "Generic LMS"]
    COMP_ROWS = [
        ("Multi-curriculum (CBSE/ICSE/IB/MOE)",     "✅ All 4",    "❌ None",        "⚠️ Partial",    "❌ None"),
        ("Adaptive Diagnostic Assessment",           "✅ Built-in", "❌ No",          "✅ Yes",         "❌ No"),
        ("Closed-Loop Lesson Sync",                  "✅ Unique",   "❌ No",          "❌ No",          "❌ No"),
        ("Cross-Board Bridge Engine",                "✅ Unique",   "❌ No",          "❌ No",          "❌ No"),
        ("Inspection Reports (KHDA/ADEK/NEP)",       "✅ Built-in", "❌ No",          "❌ No",          "❌ No"),
        ("UAE and India editions",                   "✅ Both",     "⚠️ One region", "⚠️ One region", "⚠️ One region"),
        ("Low-Bandwidth Classroom Mode",             "✅ Built-in", "❌ No",          "❌ No",          "❌ No"),
        ("AI Handwritten Grading",                   "✅ Unique",   "❌ No",          "❌ No",          "❌ No"),
        ("Parent Dashboard + Weak Topic Alerts",     "✅ Built-in", "⚠️ Limited",     "❌ No",          "⚠️ Plugins"),
    ]

    cw = [(W_pt - inch) * f for f in [0.30, 0.165, 0.165, 0.165, 0.165, 0.0]]
    cw = [
        (W_pt - inch) * 0.30,
        (W_pt - inch) * 0.175,
        (W_pt - inch) * 0.175,
        (W_pt - inch) * 0.175,
        (W_pt - inch) * 0.175,
    ]

    all_rows = [[Paragraph(h, hdr) for h in HDR_ROW]]
    hdr_bg = [DARK, GREEN, hex_to_rl("1A73E8"), hex_to_rl("14A085"), hex_to_rl("647487")]

    for feat, edu, gc, kh, lms in COMP_ROWS:
        def cell_color(val):
            if "✅" in val: return GREEN
            if "❌" in val: return RED
            return AMBER

        all_rows.append([
            Paragraph(feat, body),
            Paragraph(f"<b>{edu}</b>", sty("cc", fontSize=10, textColor=GREEN, alignment=TA_CENTER, fontName="Helvetica-Bold")),
            Paragraph(gc,  sty("cg", fontSize=10, textColor=cell_color(gc),  alignment=TA_CENTER)),
            Paragraph(kh,  sty("ck", fontSize=10, textColor=cell_color(kh),  alignment=TA_CENTER)),
            Paragraph(lms, sty("cl", fontSize=10, textColor=cell_color(lms), alignment=TA_CENTER)),
        ])

    ct = Table(all_rows, colWidths=cw)
    style_cmds = [
        ("FONTNAME",  (0,0), (-1,0), "Helvetica-Bold"),
        ("BACKGROUND",(0,0), (0,0), DARK),
        ("BACKGROUND",(1,0), (1,0), GREEN),
        ("BACKGROUND",(2,0), (2,0), hex_to_rl("1A73E8")),
        ("BACKGROUND",(3,0), (3,0), hex_to_rl("14A085")),
        ("BACKGROUND",(4,0), (4,0), hex_to_rl("647487")),
        ("ALIGN",     (1,0), (-1,-1), "CENTER"),
        ("VALIGN",    (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("ROWBACKGROUNDS",(0,1),(-1,-1), [WHITE, LIGHT]),
        ("BOX",       (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ("LINEBELOW", (0,0), (-1,-2), 0.5, colors.HexColor("#E2E8F0")),
        ("BACKGROUND",(1,1),(1,-1), hex_to_rl("DCFCE7")),
    ]
    ct.setStyle(TableStyle(style_cmds))
    story.append(ct)
    story.append(Spacer(1, 0.15*inch))

    callout_data = [[Paragraph(
        "<font color='white'>EduReady is the <b>only platform</b> combining multi-curriculum alignment, AI assessment, "
        "compliance reporting and cross-board mobility in one tool — purpose-built for UAE &amp; India.</font>", hdr)]]
    callout = Table(callout_data, colWidths=[W_pt - inch])
    callout.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), INDIGO),
        ("TOPPADDING", (0,0), (-1,-1), 10),
        ("BOTTOMPADDING", (0,0), (-1,-1), 10),
        ("LEFTPADDING", (0,0), (-1,-1), 14),
    ]))
    story.append(callout)

    # ── PAGE 3 ───────────────────────────────────────────────
    story.append(PageBreak())
    story.append(slide_banner(3, "Pricing", "Per school · Per year · All inclusive"))
    story.append(Spacer(1, 0.15*inch))

    TIERS = [
        {
            "name": "Starter",
            "sub":  "Tuition Centres & Small Schools",
            "price_aed": "AED 9,999 / year",
            "price_inr": "₹ 1,25,000 / year",
            "color": AMBER,
            "features": [
                "Up to 5 teachers · Up to 150 students",
                "Syllabus Planner + Assessment Builder",
                "Student Diagnostic & Practice Tests",
                "Parent Dashboard",
                "Email support",
            ],
        },
        {
            "name": "Growth  ★ Most Popular",
            "sub":  "Mid-Size Schools",
            "price_aed": "AED 24,999 / year",
            "price_inr": "₹ 3,50,000 / year",
            "color": INDIGO,
            "features": [
                "Up to 25 teachers · Up to 750 students",
                "All Starter features +",
                "AI Closed-Loop Lesson Sync",
                "Handwritten Grading · Cross-Board Bridge",
                "KHDA / ADEK / NEP Compliance Reports",
                "Dedicated onboarding + priority support",
            ],
        },
        {
            "name": "Enterprise",
            "sub":  "Large Schools & Universities",
            "price_aed": "Custom pricing",
            "price_inr": "Contact sales",
            "color": DARK,
            "features": [
                "Unlimited teachers & students",
                "All Growth features +",
                "Multi-campus admin console",
                "SSO / LMS integration",
                "Custom curriculum upload",
                "Dedicated success manager · SLA uptime",
            ],
        },
    ]

    tier_cols = [(W_pt - inch) / 3] * 3

    def rl_to_hex(c):
        return "#{:02x}{:02x}{:02x}".format(int(c.red*255), int(c.green*255), int(c.blue*255))

    def tier_cell(tier):
        inner = []
        inner.append(Paragraph(f"<b><font color='{rl_to_hex(tier['color'])}'>{tier['name']}</font></b>",
                                sty("TN", fontSize=14, fontName="Helvetica-Bold", spaceAfter=2)))
        inner.append(Paragraph(tier["sub"], sty("TS", fontSize=9, textColor=SLATE, spaceAfter=4)))
        inner.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E2E8F0"), spaceAfter=6))
        inner.append(Paragraph(f"<b>{tier['price_aed']}</b>",
                                sty("TP", fontSize=13, textColor=tier["color"], fontName="Helvetica-Bold", spaceAfter=2)))
        inner.append(Paragraph(tier["price_inr"],
                                sty("TPI", fontSize=10, textColor=SLATE, spaceAfter=6)))
        inner.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E2E8F0"), spaceAfter=6))
        for feat in tier["features"]:
            inner.append(Paragraph(f"✓  {feat}", sty("TF", fontSize=9, textColor=SLATE, spaceAfter=3)))
        return inner

    # Build 3-col table
    tier_row = [[tier_cell(t) for t in TIERS]]
    tt = Table(tier_row, colWidths=tier_cols)
    tt.setStyle(TableStyle([
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
        ("TOPPADDING",    (0,0), (-1,-1), 12),
        ("BOTTOMPADDING", (0,0), (-1,-1), 12),
        ("LEFTPADDING",   (0,0), (-1,-1), 14),
        ("RIGHTPADDING",  (0,0), (-1,-1), 14),
        ("BACKGROUND",    (0,0), (-1,-1), WHITE),
        ("BOX",           (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ("LINEBEFORE",    (1,0), (1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ("LINEBEFORE",    (2,0), (2,-1), 0.5, colors.HexColor("#E2E8F0")),
        ("BACKGROUND",    (1,0), (1,-1), hex_to_rl("EEF2FF")),   # highlight growth
    ]))
    story.append(tt)
    story.append(Spacer(1, 0.15*inch))

    footer_data = [[Paragraph(
        "All plans include: free onboarding · 14-day free trial · annual billing · prices exclude VAT  |  "
        "contact: sales@eduready.ai  |  www.eduready.ai", footer_sty)]]
    ft = Table(footer_data, colWidths=[W_pt - inch])
    ft.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), LIGHT),
        ("TOPPADDING", (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(ft)

    doc.build(story)
    print(f"PDF saved: {PDF_PATH}")


if __name__ == "__main__":
    build_pptx()
    build_pdf()
    print("Done.")
