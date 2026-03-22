#!/usr/bin/env python3
"""
Lymphoma Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF guide.
Customizable: doctor name, institution, contact info, version date.
Focus: Young adult survivors (20s-40s) with high cure rates (up to ~90%).
Primary content: Late effects screening and lifelong healthy habits.
"""
from __future__ import annotations

import sys
import os
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable, Frame, PageTemplate
)
from reportlab.pdfgen import canvas as canvasmod

# ── Design tokens ──────────────────────────────────────────────
NAVY      = HexColor("#1B2A4A")
TEAL      = HexColor("#1A7A6D")
TEAL_LIGHT= HexColor("#E6F5F2")
GOLD      = HexColor("#D4A843")
GRAY_DARK = HexColor("#333333")
GRAY_MED  = HexColor("#666666")
GRAY_LIGHT= HexColor("#F5F5F5")
RED_ALERT = HexColor("#C0392B")
GREEN     = HexColor("#27AE60")
WHITE     = white

PAGE_W, PAGE_H = letter
MARGIN_L = 0.85 * inch
MARGIN_R = 0.85 * inch
MARGIN_T = 0.75 * inch
MARGIN_B = 0.85 * inch


# ── Defaults (overridable) ─────────────────────────────────────
DEFAULTS = dict(
    doctor_name   = "Anthony Ricco, MD",
    specialty     = "Radiation Oncology",
    institution   = "Main Line Health",
    locations     = "Lankenau Medical Center & Riddle Hospital",
    phone         = "1.866.CALL.MLH (1.866.225.5654)",
    address_1     = "100 East Lancaster Ave · Rosengarten Bldg, Basement · Wynnewood, PA 19096",
    address_2     = "1078 West Baltimore Pike · Health Center 1, Ground Floor · Media, PA 19063",
    version       = "1.1",
    version_date  = "March 2026",
    patient_name  = "",          # blank = generic guide
)


# ── Styles ─────────────────────────────────────────────────────
def make_styles():
    s = {}
    s["cover_title"] = ParagraphStyle(
        "cover_title", fontName="Helvetica-Bold", fontSize=28,
        leading=34, textColor=WHITE, alignment=TA_CENTER,
        spaceAfter=6,
    )
    s["cover_sub"] = ParagraphStyle(
        "cover_sub", fontName="Helvetica", fontSize=15,
        leading=20, textColor=HexColor("#D0E8E4"), alignment=TA_CENTER,
        spaceAfter=4,
    )
    s["cover_author"] = ParagraphStyle(
        "cover_author", fontName="Helvetica", fontSize=12,
        leading=16, textColor=HexColor("#B0C8C4"), alignment=TA_CENTER,
    )
    s["section_title"] = ParagraphStyle(
        "section_title", fontName="Helvetica-Bold", fontSize=18,
        leading=24, textColor=NAVY, spaceBefore=18, spaceAfter=8,
    )
    s["subsection"] = ParagraphStyle(
        "subsection", fontName="Helvetica-Bold", fontSize=13,
        leading=17, textColor=TEAL, spaceBefore=14, spaceAfter=4,
    )
    s["body"] = ParagraphStyle(
        "body", fontName="Helvetica", fontSize=10.5,
        leading=15, textColor=GRAY_DARK, alignment=TA_JUSTIFY,
        spaceAfter=6,
    )
    s["body_bold"] = ParagraphStyle(
        "body_bold", parent=s["body"], fontName="Helvetica-Bold",
    )
    s["bullet"] = ParagraphStyle(
        "bullet", parent=s["body"], leftIndent=18, bulletIndent=6,
        spaceBefore=2, spaceAfter=2,
    )
    s["numbered"] = ParagraphStyle(
        "numbered", parent=s["body"], leftIndent=22, bulletIndent=6,
        spaceBefore=2, spaceAfter=2,
    )
    s["callout"] = ParagraphStyle(
        "callout", fontName="Helvetica-Oblique", fontSize=10,
        leading=14, textColor=GRAY_MED, leftIndent=14,
        spaceBefore=4, spaceAfter=8,
    )
    s["golden_rule"] = ParagraphStyle(
        "golden_rule", fontName="Helvetica-Bold", fontSize=11,
        leading=15, textColor=NAVY, spaceBefore=6, spaceAfter=2,
    )
    s["golden_body"] = ParagraphStyle(
        "golden_body", fontName="Helvetica", fontSize=10.5,
        leading=15, textColor=GRAY_DARK, leftIndent=6,
        spaceAfter=8,
    )
    s["table_header"] = ParagraphStyle(
        "th", fontName="Helvetica-Bold", fontSize=10, leading=13,
        textColor=WHITE, alignment=TA_CENTER,
    )
    s["table_cell"] = ParagraphStyle(
        "tc", fontName="Helvetica", fontSize=9.5, leading=13,
        textColor=GRAY_DARK,
    )
    s["table_cell_bold"] = ParagraphStyle(
        "tcb", fontName="Helvetica-Bold", fontSize=9.5, leading=13,
        textColor=GRAY_DARK,
    )
    s["footer"] = ParagraphStyle(
        "footer", fontName="Helvetica", fontSize=8, textColor=GRAY_MED,
        alignment=TA_CENTER,
    )
    s["red_flag_header"] = ParagraphStyle(
        "rfh", fontName="Helvetica-Bold", fontSize=10, leading=13,
        textColor=WHITE,
    )
    s["green_header"] = ParagraphStyle(
        "gh", fontName="Helvetica-Bold", fontSize=10, leading=13,
        textColor=WHITE,
    )
    return s

ST = make_styles()

# ── Helper builders ────────────────────────────────────────────
def hr():
    return HRFlowable(width="100%", thickness=0.5, color=HexColor("#CCCCCC"),
                       spaceBefore=6, spaceAfter=10)

def section(title):
    return Paragraph(title, ST["section_title"])

def sub(title):
    return Paragraph(title, ST["subsection"])

def body(text):
    return Paragraph(text, ST["body"])

def bold(text):
    return Paragraph(text, ST["body_bold"])

def bullet(text):
    return Paragraph(f"<bullet>&bull;</bullet> {text}", ST["bullet"])

def numbered(n, text):
    return Paragraph(f"<bullet>{n}.</bullet> {text}", ST["numbered"])

def callout(text):
    return Paragraph(text, ST["callout"])

def spacer(h=6):
    return Spacer(1, h)

def table_simple(header_row, data_rows, col_widths=None):
    """Build a styled table with navy header."""
    all_rows = [
        [Paragraph(c, ST["table_header"]) for c in header_row]
    ] + [
        [Paragraph(c, ST["table_cell_bold"] if i == 0 else ST["table_cell"])
         for i, c in enumerate(row)]
        for row in data_rows
    ]
    t = Table(all_rows, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND",  (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR",   (0, 0), (-1, 0), WHITE),
        ("ALIGN",       (0, 0), (-1, 0), "CENTER"),
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("FONTNAME",    (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING",(0, 0),(-1, 0), 8),
        ("TOPPADDING",  (0, 0), (-1, 0), 8),
        ("GRID",        (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, GRAY_LIGHT]),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",(0, 0), (-1, -1), 8),
        ("TOPPADDING",  (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 1),(-1, -1), 6),
    ]
    t.setStyle(TableStyle(style_cmds))
    return t

def table_green(header_row, data_rows, col_widths=None):
    """Build a styled table with green header for positive content."""
    all_rows = [
        [Paragraph(c, ST["green_header"]) for c in header_row]
    ] + [
        [Paragraph(c, ST["table_cell_bold"] if i == 0 else ST["table_cell"])
         for i, c in enumerate(row)]
        for row in data_rows
    ]
    t = Table(all_rows, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND",  (0, 0), (-1, 0), GREEN),
        ("TEXTCOLOR",   (0, 0), (-1, 0), WHITE),
        ("ALIGN",       (0, 0), (-1, 0), "CENTER"),
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("FONTNAME",    (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING",(0, 0),(-1, 0), 8),
        ("TOPPADDING",  (0, 0), (-1, 0), 8),
        ("GRID",        (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, HexColor("#E8F8E8")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",(0, 0), (-1, -1), 8),
        ("TOPPADDING",  (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 1),(-1, -1), 6),
    ]
    t.setStyle(TableStyle(style_cmds))
    return t


# ── Page callbacks ─────────────────────────────────────────────
class PageNumCanvas(canvasmod.Canvas):
    """Adds page numbers and a subtle header line on every page."""
    def __init__(self, *args, cfg=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.cfg = cfg or DEFAULTS
        self._saved_pages = []

    def showPage(self):
        self._saved_pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_pages)
        for i, page_state in enumerate(self._saved_pages):
            self.__dict__.update(page_state)
            if i > 0:  # skip cover page
                self._draw_header_footer(i + 1, num_pages)
            canvasmod.Canvas.showPage(self)
        canvasmod.Canvas.save(self)

    def _draw_header_footer(self, page_num, total_pages=None):
        self.saveState()
        # thin teal line at top
        self.setStrokeColor(TEAL)
        self.setLineWidth(1.5)
        self.line(MARGIN_L, PAGE_H - MARGIN_T + 14,
                  PAGE_W - MARGIN_R, PAGE_H - MARGIN_T + 14)
        # header text
        self.setFont("Helvetica", 8)
        self.setFillColor(GRAY_MED)
        self.drawString(MARGIN_L, PAGE_H - MARGIN_T + 18,
                        "Lymphoma Radiotherapy \u2014 Supportive Care Guide")
        self.drawRightString(PAGE_W - MARGIN_R, PAGE_H - MARGIN_T + 18,
                             self.cfg["doctor_name"])
        # footer
        self.setFont("Helvetica", 8)
        self.setFillColor(GRAY_MED)
        self.drawCentredString(PAGE_W / 2, MARGIN_B - 20, f"Page {page_num - 1}")
        self.restoreState()


# ── Document builder ───────────────────────────────────────────
def build_guide(output_path: str, cfg: dict | None = None):
    cfg = {**DEFAULTS, **(cfg or {})}
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 1.0 * inch))
    story.append(Paragraph("YOUR TREATMENT TOOLKIT", ST["cover_title"]))
    story.append(Paragraph("Lymphoma Radiotherapy", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Supportive Care Guide", ST["cover_sub"]))
    story.append(spacer(30))

    if cfg["patient_name"]:
        story.append(Paragraph(f"Prepared for: <b>{cfg['patient_name']}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    story.append(Paragraph(cfg["doctor_name"], ST["cover_author"]))
    story.append(Paragraph(cfg["specialty"], ST["cover_author"]))
    story.append(Paragraph(f"{cfg['institution']}" + (f" \u2014 {cfg['locations']}" if cfg.get('locations') else ""), ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {cfg['version']}  |  {cfg['version_date']}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based protocols from NCCN, ILROG, BC Cancer, ASH, and clinical practice guidelines",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Your Treatment"))
    story.append(body("You have been diagnosed with lymphoma (Hodgkin's or non-Hodgkin's). Your treatment is "
                      "<b>involved-site radiation therapy (ISRT)</b> \u2014 modern, highly targeted RT that treats only "
                      "the areas affected by disease, <b>not the old broad 'mantle field' approaches.</b>"))
    story.append(spacer(6))

    story.append(body("Your treatment regimen: <b>Typically 20\u201330 Gy in 10\u201315 fractions over 2\u20134 weeks</b> "
                      "(much lower doses than most other cancer RT). This is usually given <b>after chemotherapy</b> "
                      "(chemotherapy regimens continue to evolve — for advanced Hodgkin's, recent data showed nivolumab + AVD outperformed older combinations; for NHL, R-CHOP and other regimens are used) to eliminate any residual disease."))
    story.append(spacer(6))

    story.append(body("<b>What to expect:</b> Hodgkin lymphoma is one of the most curable cancers. Overall, "
                      "<b>up to about 90% of newly diagnosed patients can be cured</b>, although outcomes vary by stage "
                      "and other risk factors. Many NHL subtypes also have excellent outcomes. "
                      "This is transformative news: <b>you are very likely to be cured.</b> "
                      "Side effects during RT are generally <b>much milder than what you experienced with chemotherapy</b>, and "
                      "most acute effects resolve within 4\u20138 weeks post-RT."))
    story.append(spacer(6))

    story.append(callout("<b>Core message:</b> This guide is as much about your <b>NEXT 40 YEARS</b> as it is about "
                         "the next 4 weeks. You will almost certainly be cured. This guide tells you how to stay healthy "
                         "for the rest of your life."))

    # ── TIMELINE ─────────────────────────────────────────────
    story.append(section("Your Treatment Timeline"))
    story.append(body("Most patients follow this symptom pattern. Your experience depends on your radiation field "
                      "(chest/mediastinal, neck, abdominal). This gives you a roadmap:"))
    story.append(spacer(4))

    timeline_data = [
        ["Pre-Treatment\n(Week before)",
         "Planning CT, simulation, marks on skin. Minimal impact on daily life. This is when we establish your baseline."],
        ["During RT\n(Weeks 1\u20134)",
         "Gradual fatigue (peaks mid-late treatment). Site-specific effects begin: chest RT → mild esophagitis/cough; "
         "neck RT → sore throat/dry mouth; abdominal RT → mild nausea. Most people continue working or school."],
        ["Early Recovery\n(Weeks 2\u20136 post-RT)",
         "Acute effects resolve. Energy returns. Blood counts recover quickly (unlike chemo). Most fatigue lifts by week 4\u20136. "
         "Back to normal activities."],
        ["Long-Term\n(Years 1\u201340+)",
         "<b>THE focus of this guide.</b> Late effects screening begins (thyroid checks, cardiac imaging, breast screening). "
         "Lifelong healthy habits protect your heart. Annual exams. Most patients have no complications whatsoever."],
    ]
    story.append(table_green(
        ["Phase", "What Happens"],
        timeline_data,
        col_widths=[1.3*inch, 5.4*inch],
    ))

    # ── GOLDEN RULES ───────────────────────────────────────────
    story.append(section("The Golden Rules"))
    story.append(body("These four principles will guide you through treatment and the decades to come:"))
    story.append(spacer(6))

    rules = [
        ("1. You Are Very Likely Cured \u2014 But the Work Isn't Over",
         "Up to about 90% of newly diagnosed Hodgkin lymphoma patients can be cured, with excellent outcomes for most NHL subtypes too. But <b>late effects from treatment "
         "require lifelong monitoring.</b> Follow your screening schedule religiously. Think of it as maintenance on a car "
         "that will last 40+ years."),
        ("2. Protect Your Heart \u2014 Starting Now",
         "Mediastinal RT combined with chemotherapy increases your cardiac risk 3\u20135x over the general population. "
         "<b>Your heart is your most important organ to protect.</b> Exercise 150 min/week, maintain healthy cholesterol and "
         "blood pressure, never smoke, manage stress. These habits start during treatment and continue forever."),
        ("3. Follow Your Screening Schedule Religiously",
         "<b>Annual:</b> TSH (thyroid), lipid panel, blood pressure, cardiac exams. <b>Every 5 years:</b> Echocardiogram with strain "
         "imaging. <b>Women treated before age 30:</b> Annual breast MRI + mammogram starting age 25 (or 8 years post-RT). "
         "These catch problems early when they are most treatable."),
        ("4. Stay Active \u2014 Exercise Is Medicine",
         "150 minutes/week of moderate exercise reduces cardiac risk, fatigue, depression, and may even reduce secondary cancer risk. "
         "Walking, cycling, swimming, anything. During RT, even 10 minutes counts. This is one of the most important things you can do."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))

    # ── SECTION 1: SIDE EFFECTS DURING TREATMENT (BRIEF) ──────
    story.append(section("1. Side Effects During Treatment"))
    story.append(body("Most side effects are mild compared to chemo and resolve completely within 4\u20138 weeks. Here's what to expect by treatment field:"))
    story.append(spacer(4))

    story.append(sub("Mediastinal/Chest RT (Most Common Field)"))
    story.append(body("30\u201342% develop mild esophagitis (sore throat/chest when swallowing):"))
    story.append(bullet("<b>Sore throat:</b> Soft foods (Boost VHC, yogurt, soup), avoid hot beverages, salt-water gargles, "
                        "throat lozenges (Ricola). Usually mild."))
    story.append(bullet("<b>Dry mouth:</b> Xylitol lozenges, Biotene mouthwash, humidifier. Resolves 3\u20136 months post-RT."))
    story.append(bullet("<b>Mild cough:</b> Expected, usually non-productive. Resolves weeks after RT."))
    story.append(bullet("<b>Skin redness at treatment site:</b> Gentle soap, moisturizer, SPF 50+ when skin is visible (rare at these doses)."))
    story.append(spacer(4))

    story.append(sub("Neck RT"))
    story.append(body("Throat discomfort, dry mouth (same management as above). Usually very mild at ISRT doses."))
    story.append(spacer(4))

    story.append(sub("Abdominal RT"))
    story.append(body("Mild nausea, occasional diarrhea. Low-residue diet (white rice, chicken, banana), ondansetron if needed, "
                      "loperamide for diarrhea. Resolves within 2 weeks post-RT."))
    story.append(spacer(4))

    story.append(sub("Fatigue"))
    story.append(body("50\u201380% experience cumulative fatigue, peaking mid-to-late treatment. This is real and unavoidable; "
                      "it is your body repairing radiation damage. Rest as needed. Light walking or yoga can help. Resolves within 4\u20136 weeks."))

    # ── SECTION 2: YOUR HEART — THE CRITICAL SECTION ─────────
    story.append(section("2. Your Heart: The Most Important Late Effect"))
    story.append(body("<b>This is the #1 reason for lifelong follow-up in lymphoma survivors.</b> Mediastinal RT combined with "
                      "chemotherapy (especially anthracyclines like doxorubicin in ABVD) substantially increases cardiac risk. "
                      "The good news: these risks are preventable with screening and lifestyle changes."))
    story.append(spacer(6))

    story.append(sub("Why Your Heart Is at Risk"))
    story.append(body("Mediastinal RT exposes the heart, coronary arteries, and valves to radiation. Combined with cardiotoxic chemotherapy "
                      "(doxorubicin), the risk is amplified."))
    story.append(bullet("<b>Coronary artery disease (CAD):</b> In older studies using larger radiation fields, risk was 3.6x higher than the general population. Modern ISRT substantially reduces heart dose, lowering but not eliminating this risk. CAD can occur silently (no symptoms) "
                        "and may present suddenly as MI."))
    story.append(bullet("<b>Heart failure:</b> Historical cohort data showed risk 4.9x higher with older techniques. Modern treatment lowers this risk, but long-term monitoring still matters."))
    story.append(bullet("<b>Valvular disease:</b> 8\u201317% of survivors; aortic stenosis most common. Typically presents <b>10\u201320 years post-RT</b> "
                        "with a clear dose-response relationship."))
    story.append(bullet("<b>Pericarditis:</b> Inflammation of heart lining (rare with modern ISRT doses)."))
    story.append(spacer(4))

    story.append(sub("Critical: CAD Can Occur WITHOUT Traditional Risk Factors"))
    story.append(body("You might never smoke, have normal cholesterol, normal blood pressure, normal weight \u2014 and still develop "
                      "coronary disease from radiation. This is why screening is non-negotiable."))
    story.append(spacer(4))

    story.append(sub("Higher Risk If You:"))
    story.append(bullet("Were <25 years old at treatment (younger heart has more years to develop damage)"))
    story.append(bullet("Received mediastinal RT >30 Gy (higher dose = higher risk)"))
    story.append(bullet("Received anthracycline chemotherapy (doxorubicin in ABVD)"))
    story.append(bullet("Currently smoke (amplifies risk 2\u20133x)"))
    story.append(spacer(4))

    story.append(sub("Cardiac Screening Protocol"))
    story.append(body("This is a general framework — your specific screening schedule will be tailored by your survivorship team based on your radiation dose, chemotherapy, and other risk factors:"))
    story.append(spacer(4))

    cardiac_data = [
        ["Baseline\n(pre-RT)", "Echocardiogram + ECG", "Establish your baseline heart function and ejection fraction"],
        ["Years 1\u20135", "Annual clinical visit + ECG", "Watch for early changes; detect symptoms early"],
        ["Year 5", "Echocardiogram with strain imaging", "First comprehensive cardiac assessment post-RT"],
        ["Every 5 years after", "Echocardiogram + stress test or coronary CTA", "Ongoing surveillance for silent disease"],
        ["Year 10+", "Consider coronary CTA", "Detect subclinical atherosclerosis before symptoms"],
        ["Every 1\u20132 years", "Lipid panel, blood pressure, diabetes screening", "Manage modifiable risk factors (2025 ESMO: lipid screening q3yr minimum)"],
    ]
    story.append(table_simple(
        ["When", "Test", "Why"],
        cardiac_data,
        col_widths=[1.1*inch, 1.8*inch, 3.6*inch],
    ))
    story.append(spacer(6))

    story.append(sub("What YOU Can Do to Protect Your Heart"))
    story.append(numbered(1, "<b>Exercise:</b> 150 minutes/week moderate aerobic activity (walking, cycling, swimming, dancing). "
                              "This is the single most powerful intervention."))
    story.append(numbered(2, "<b>Never smoke.</b> Period. This is the #1 modifiable risk factor."))
    story.append(numbered(3, "<b>Know your numbers:</b> Cholesterol, blood pressure, fasting glucose. Get baseline tested now. "
                              "Keep LDL <70 mg/dL (use statins if needed)."))
    story.append(numbered(4, "<b>Maintain healthy BMI:</b> Overweight amplifies cardiac risk. Even 5\u201310% weight loss helps."))
    story.append(numbered(5, "<b>Mediterranean or DASH diet:</b> Proven to reduce cardiac events. Fruits, vegetables, whole grains, "
                              "lean proteins, healthy fats (olive oil)."))
    story.append(numbered(6, "<b>Manage stress:</b> Meditation, yoga, therapy. Chronic stress increases cardiac risk."))
    story.append(numbered(7, "<b>Limit alcohol:</b> Moderation only (1 drink/day women, 2 men). Excess damages the heart."))
    story.append(numbered(8, "<b>Sleep 7\u20139 hours nightly.</b> Poor sleep increases cardiac risk and metabolic syndrome."))

    # ── SECTION 3: SECONDARY CANCER SCREENING ───────────────
    story.append(section("3. Secondary Cancer Screening"))
    story.append(body("Another critical late effect. Radiation can cause new cancers in the treated field, but screening and prevention "
                      "catch these early when most treatable."))
    story.append(spacer(4))

    story.append(sub("Breast Cancer (Women Treated with Chest RT Before Age 30)"))
    story.append(body("<b>This is the most important secondary malignancy risk.</b> Women who received mediastinal RT before age 30 have "
                      "a substantially elevated lifetime breast cancer risk. Historical cohorts suggest cumulative incidence "
                      "around <b>30% by age 50</b> \u2014 far higher than the general population (13%). Excess risk begins about "
                      "8 years after treatment and persists lifelong."))
    story.append(spacer(4))

    story.append(bold("Screening Protocol:"))
    story.append(bullet("<b>Start:</b> Age 25 OR 8 years post-RT, whichever is LATER (specifically for those who received chest/axillary RT between ages 10 and 30)"))
    story.append(bullet("<b>Imaging:</b> Annual BOTH mammogram + breast MRI. A 2025 Dutch study found dual-modality screening has "
                        "<b>95% sensitivity</b> (vs 79% MRI alone, 63% mammogram alone). You need BOTH."))
    story.append(bullet("<b>Cumulative risk:</b> 30% by age 50 in HL survivors (vs 13% general population)"))
    story.append(bullet("<b>Clinical exam:</b> Every 6 months by your oncologist"))
    story.append(bullet("<b>Technology:</b> 3D mammography (tomosynthesis) preferred"))
    story.append(bullet("<b>Duration:</b> Ages 25\u201360+, lifelong (per International Late Effects Guideline Harmonization Group)"))
    story.append(spacer(4))

    story.append(sub("Thyroid Cancer"))
    story.append(body("Neck RT increases risk 10\u201325%. Fortunately, thyroid cancer in RT survivors is usually very treatable."))
    story.append(bullet("<b>Screening:</b> Annual TSH + neck palpation. Ultrasound if nodule felt or TSH abnormal."))
    story.append(bullet("<b>Duration:</b> Lifelong"))
    story.append(spacer(4))

    story.append(sub("Lung Cancer"))
    story.append(body("Mediastinal RT itself increases lung cancer risk, and smoking <b>dramatically</b> amplifies it \u2014 "
                      "historical studies suggest the combined risk can exceed 20-fold compared with nonsmoking survivors."))
    story.append(bullet("<b>Prevention: QUIT SMOKING.</b> This eliminates the additive risk."))
    story.append(bullet("<b>Screening:</b> If significant smoking history, consider low-dose CT chest screening per USPSTF guidelines."))
    story.append(spacer(4))

    story.append(sub("Soft Tissue Sarcoma"))
    story.append(body("Rare (1\u20132% lifetime) but serious. Develops within the radiation field, usually years later."))
    story.append(bullet("<b>Red flag:</b> Any <b>enlarging mass in your radiation field</b> (chest wall, mediastinum, neck, etc.) "
                        "needs urgent imaging. Do NOT wait."))

    # ── SECTION 4: THYROID HEALTH ───────────────────────────
    story.append(section("4. Thyroid Health"))
    story.append(body("Radiation to the neck or lower neck can affect the thyroid years later. Hypothyroidism is common "
                      "in lymphoma survivors who received neck radiation, with long-term studies reporting rates around 30\u201340% "
                      "depending on field and dose. It develops gradually, often over years 1\u201315."))
    story.append(spacer(4))

    story.append(sub("What Happens"))
    story.append(body("Radiation damages the thyroid gland, reducing its ability to produce thyroid hormone. <b>Hypothyroidism worsens "
                      "cardiac risk</b>, so treatment is doubly important."))
    story.append(spacer(4))

    story.append(sub("Symptoms"))
    story.append(body("Often subtle and easily missed or misattributed to 'cancer fatigue':"))
    story.append(bullet("Persistent fatigue (not improving with rest)"))
    story.append(bullet("Weight gain (despite eating normally)"))
    story.append(bullet("Cold intolerance"))
    story.append(bullet("Constipation"))
    story.append(bullet("Brain fog, concentration problems"))
    story.append(bullet("Depression or mood changes"))
    story.append(bullet("Dry skin, hair loss"))
    story.append(spacer(4))

    story.append(sub("Screening & Treatment"))
    story.append(bullet("<b>Test:</b> Annual TSH + free T4 (free T4 more specific than total T4)"))
    story.append(bullet("<b>Duration:</b> LIFELONG (hypothyroidism can develop years later)"))
    story.append(bullet("<b>Treatment:</b> Levothyroxine (generic, $10\u201320/month) is very effective. Goal: TSH 0.5\u20132.0 mIU/L"))
    story.append(bullet("<b>Recheck:</b> TSH 6 weeks after starting/changing dose, then annually"))
    story.append(spacer(4))

    story.append(callout("<b>Important:</b> If you have fatigue, weight gain, or mood changes post-treatment, get your thyroid checked. "
                         "Hypothyroidism is easily treated and dramatically improves quality of life."))

    # ── SECTION 5: LUNG HEALTH ──────────────────────────────
    story.append(section("5. Lung Health"))
    story.append(body("Pneumonitis (lung inflammation) is rare at lymphoma RT doses (20\u201330 Gy), but certain chemotherapy agents "
                      "increases risk significantly. Baseline PFTs are important."))
    story.append(spacer(4))

    story.append(sub("Screening"))
    story.append(bullet("<b>Baseline:</b> Pulmonary function tests (PFTs) before treatment"))
    story.append(bullet("<b>Follow-up:</b> Annual PFTs for 5 years, then every 2\u20133 years"))
    story.append(bullet("<b>Symptoms:</b> Report persistent dry cough (>2 weeks) or shortness of breath"))
    story.append(spacer(4))

    story.append(sub("Prevention"))
    story.append(bullet("<b>Never smoke</b> (this is non-negotiable; smoking amplifies lung AND cardiac risk)"))
    story.append(bullet("Avoid air pollution when possible"))
    story.append(bullet("Maintain good cardiopulmonary fitness with exercise"))

    # ── SECTION 6: FERTILITY & FAMILY PLANNING ──────────────
    story.append(section("6. Fertility & Family Planning"))
    story.append(body("If you are of reproductive age, discuss fertility preservation BEFORE treatment. ABVD (or other chemo) can affect "
                      "fertility; RT can too depending on field."))
    story.append(spacer(4))

    story.append(sub("For Men"))
    story.append(bullet("<b>Sperm banking:</b> STRONGLY recommended before treatment if fertility is important. Cost: ~$500\u20131000 upfront "
                        "+ $200\u2013400/year storage. ABVD causes temporary azoospermia (80\u201390%), with recovery in months to years."))
    story.append(bullet("<b>Post-treatment assessment:</b> Semen analysis 12 months post-treatment to check recovery of sperm production."))
    story.append(bullet("<b>Genetic safety:</b> Fertility after treatment is safe; radiation does not increase genetic abnormalities in offspring."))
    story.append(spacer(4))

    story.append(sub("For Women"))
    story.append(bullet("<b>Egg (oocyte) cryopreservation:</b> STRONGLY recommended if ovarian preservation is desired. Cost: $10,000\u201315,000 "
                        "upfront + annual storage. Pelvic RT: discuss ovarian transposition."))
    story.append(bullet("<b>Oocyte in vitro maturation (IVM):</b> Emerging option now recommended by <b>2025 ASCO guideline update</b> \u2014 "
                        "allows egg collection without full hormonal stimulation cycle, useful when treatment cannot be delayed."))
    story.append(bullet("<b>Ovarian function:</b> ABVD causes temporary/permanent amenorrhea depending on age. Younger women have higher recovery "
                        "rates. ABVD is the lowest gonadotoxicity regimen; salvage chemo + stem cell transplant carries the highest risk."))
    story.append(bullet("<b>If fertility desired:</b> Refer to reproductive endocrinology if amenorrhea persists >2 years. "
                        "ASCO now emphasizes fertility counseling during <b>survivorship care</b> too \u2014 even if you didn\u2019t pursue options before treatment."))
    story.append(bullet("<b>Pregnancy safety:</b> When pregnancy is safe depends on your treatment, recovery, and your cancer team's advice. Many people are advised to wait several months to a couple of years, but there is no single rule for everyone. "
                        "No increased risk of miscarriage or birth defects in offspring."))

    # ── SECTION 7: MENTAL HEALTH & SURVIVORSHIP ─────────────
    story.append(section("7. Mental Health & Young Adult Survivorship"))
    story.append(body("You are cured. But psychological side effects are real and deserve attention. Studies show <b>38% of AYA lymphoma "
                      "survivors experience anxiety</b> and <b>27% experience depression</b> \u2014 rates significantly higher than the "
                      "general population. A 2025 study found AYA survivors diagnosed in their 20s\u201330s carry the <b>highest prevalence of "
                      "mental health concerns</b> of any cancer age group, even decades later. Formal mental health screening is now "
                      "recommended in survivorship guidelines (International Late Effects Guideline Harmonization Group)."))
    story.append(spacer(4))

    story.append(sub("Fear of Recurrence"))
    story.append(body("40\u201350% of lymphoma survivors experience persistent anxiety about recurrence ('scanxiety'). This is <b>normal and "
                      "manageable.</b> Cognitive-behavioral therapy, support groups, and reassurance from clear imaging all help."))
    story.append(spacer(4))

    story.append(sub("Chronic Fatigue"))
    story.append(body("30\u201340% report persistent fatigue at 1 year; ~15% develop chronic fatigue syndrome. This is real and treatable: "
                      "exercise, sleep optimization, treating depression, thyroid replacement."))
    story.append(spacer(4))

    story.append(sub("Fertility Grief"))
    story.append(body("For those who couldn't preserve fertility or lost ovarian/testicular function, grief is profound. Psychologic counseling, "
                      "support groups, and medical options (donor gametes, surrogacy, adoption) exist."))
    story.append(spacer(4))

    story.append(sub("Return to Work/School"))
    story.append(body("Expect gradual return over 2\u20133 months. Fatigue improves but may persist. Ask for accommodations (flexible hours, "
                      "work-from-home) as needed."))
    story.append(spacer(4))

    story.append(sub("Identity & Relationship Changes"))
    story.append(body("Cancer changes people. Body image shifts, relationships are tested, priorities shift. This is normal. Support resources:"))
    story.append(bullet("<b>Leukemia & Lymphoma Society (LLS):</b> Free support groups, peer mentoring, financial assistance, educational resources. "
                        "Website: lls.org"))
    story.append(bullet("<b>CancerCare:</b> Free counseling (individual and couples therapy)"))
    story.append(bullet("<b>Stupid Cancer:</b> Young adult-specific support network (stupidcancer.org)"))
    story.append(bullet("<b>Local cancer support groups:</b> Ask your oncology team"))

    # ── SECTION 8: EXERCISE & LIFESTYLE ─────────────────────
    story.append(section("8. Exercise & Lifestyle"))
    story.append(body("This is one of the most powerful tools you have to reduce late effects risk."))
    story.append(spacer(4))

    story.append(sub("Target: 150 Minutes/Week Moderate Aerobic Activity"))
    story.append(body("Proven benefits: reduced cardiac risk, reduced fatigue, improved mood, reduced depression, may reduce secondary cancer risk. "
                      "The 2025 LIFE trial (Lifestyle Intervention of Food and Exercise) showed that structured exercise <b>during active "
                      "treatment</b> \u2014 not just afterward \u2014 showed promising signals for improving anxiety, depression, fatigue, and pain, though definitive results are still emerging."))
    story.append(bullet("<b>Examples:</b> Brisk walking, cycling, swimming, dancing, elliptical, rowing"))
    story.append(bullet("<b>During RT:</b> Even 10\u201320 min daily helps. <b>Don\u2019t wait until treatment is over to start.</b> Progress as energy allows."))
    story.append(bullet("<b>Post-RT:</b> Ramp up to 150 min/week over months. Add resistance training \u22652 days/week. This is your medicine."))
    story.append(spacer(4))

    story.append(sub("Resistance Training"))
    story.append(body("<b>2 days/week</b> of strength training (weights, resistance bands, bodyweight). Builds muscle, strengthens bones, improves "
                      "metabolism."))
    story.append(spacer(4))

    story.append(sub("Diet"))
    story.append(body("Mediterranean or DASH diet proven to reduce cardiac events:"))
    story.append(bullet("Abundant vegetables, fruits, whole grains"))
    story.append(bullet("Healthy fats (olive oil, nuts, avocado)"))
    story.append(bullet("Lean proteins (fish, chicken, beans)"))
    story.append(bullet("Limited red meat, processed foods, added sugar"))
    story.append(spacer(4))

    story.append(sub("Other Healthy Habits"))
    story.append(bullet("<b>Never smoke</b> (or quit if you do)"))
    story.append(bullet("<b>Maintain healthy weight:</b> BMI 18.5\u201324.9"))
    story.append(bullet("<b>Alcohol:</b> Moderation (1 drink/day women, 2 men)"))
    story.append(bullet("<b>Sleep:</b> 7\u20139 hours nightly"))
    story.append(bullet("<b>Stress management:</b> Yoga, meditation, therapy"))

    # ── RED FLAGS ────────────────────────────────────────────
    story.append(PageBreak())
    story.append(section("When to Call Your Care Team"))
    story.append(bold("Contact us immediately if you experience:"))
    story.append(spacer(4))

    red_flags = [
        ["Fever >100.4°F during RT",               "Possible infection (low blood counts from chemo)"],
        ["New chest pain or shortness of breath",  "Cardiac evaluation needed urgently"],
        ["Persistent cough >2 weeks post-RT",      "Possible pneumonitis or other lung issue"],
        ["Enlarging mass in radiation field",      "Possible secondary malignancy; urgent imaging needed"],
        ["New lump in breast (women)",             "Needs imaging; could be benign or early cancer"],
        ["Neck swelling or difficulty swallowing", "Thyroid or lymph node evaluation"],
        ["Severe fatigue + weight gain + cold",    "Check thyroid (TSH); hypothyroidism is treatable"],
        ["New lymph node enlargement",             "May indicate recurrence; call immediately"],
        ["Syncope or severe palpitations",         "Cardiac emergency; go to ER"],
        ["Heavy hemoptysis (coughing blood)",      "Urgent evaluation"],
    ]
    rf_table = Table(
        [[Paragraph("Warning Sign", ST["red_flag_header"]),
          Paragraph("What It Means", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]), Paragraph(w, ST["table_cell"])]
         for s, w in red_flags],
        colWidths=[2.0*inch, 4.7*inch],
        repeatRows=1,
    )
    rf_table.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0), RED_ALERT),
        ("TEXTCOLOR",   (0, 0), (-1, 0), WHITE),
        ("GRID",        (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#FDF2F2"), WHITE]),
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",(0, 0), (-1, -1), 8),
        ("TOPPADDING",  (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0),(-1, -1), 6),
    ]))
    story.append(rf_table)

    # ── LIFELONG SCREENING SCHEDULE ─────────────────────────
    story.append(spacer(12))
    story.append(section("Your Lifelong Screening Schedule"))
    story.append(body("This is your roadmap for staying healthy for the next 40+ years:"))
    story.append(spacer(4))

    screening_data = [
        ["TSH + free T4", "Annual", "Year 1 onward", "Catch hypothyroidism early"],
        ["Echocardiogram", "Every 5 years", "Year 5 onward", "Detect cardiac dysfunction before symptoms"],
        ["Mammogram + breast MRI\n(women, pre-30 RT)", "Annual", "Age 25 or 8 yrs post-RT", "Secondary breast cancer screening"],
        ["Lipid panel", "Every 1\u20132 years", "Year 1 onward", "Manage cardiac risk factors"],
        ["Blood pressure", "Every visit", "Year 1 onward", "Monitor for hypertension"],
        ["PFTs", "Annual → every 2\u20133 yrs", "Year 1 onward", "Monitor lung function"],
        ["Clinical breast exam\n(women)", "Every 6 months", "Year 1 onward (or per oncology)", "Detect breast changes"],
        ["Skin exam (in RT field)", "Annual", "Year 1 onward", "Monitor for secondary skin cancer"],
    ]
    story.append(table_simple(
        ["What", "Frequency", "Timing", "Why"],
        screening_data,
        col_widths=[1.2*inch, 1.1*inch, 1.3*inch, 2.1*inch],
    ))

    # ── RECOMMENDED PRODUCTS ─────────────────────────────────
    story.append(spacer(12))
    story.append(section("Recommended Products & Resources"))
    story.append(body("Below are commonly recommended products with estimated costs. These are suggestions, not endorsements."))
    story.append(spacer(4))

    products = [
        ["Symptom Support", "Throat lozenges (Ricola, xylitol)",              "~$6"],
        ["Symptom Support", "Biotene mouthwash",                             "~$10"],
        ["Symptom Support", "Boost VHC nutritional shake (27pk)",            "~$55"],
        ["Symptom Support", "Humidifier (bedroom)",                          "~$30"],
        ["Cardiac", "Blood pressure monitor (home)",                         "~$30\u201350"],
        ["Cardiac", "Gym/fitness membership or home equipment",             "~$50\u2013150/mo"],
        ["Cardiac", "Cardiac rehab (insurance usually covers)",             "Usually covered"],
        ["Thyroid", "Levothyroxine (generic, 90-ct)",                       "~$10\u201320/mo"],
        ["Mental Health", "LLS support groups/peer mentoring",               "Free"],
        ["Mental Health", "CancerCare counseling",                          "Free"],
        ["Mental Health", "Therapy/counseling (check insurance)",            "Variable"],
        ["Fertility", "Sperm banking (men)",                                "~$500\u20131000 + storage"],
        ["Fertility", "Egg freezing (women)",                               "~$10,000\u201315,000 + storage"],
        ["General", "Follow-up appointments (oncology, cardiology, etc.)",   "Insurance covered"],
    ]
    prod_table = Table(
        [[Paragraph("Category", ST["table_header"]),
          Paragraph("Product/Service", ST["table_header"]),
          Paragraph("Est. Cost", ST["table_header"])]] +
        [[Paragraph(cat, ST["table_cell_bold"]),
          Paragraph(prod, ST["table_cell"]),
          Paragraph(cost, ST["table_cell"])]
         for cat, prod, cost in products],
        colWidths=[0.9*inch, 3.4*inch, 1.2*inch],
        repeatRows=1,
    )
    prod_table.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR",   (0, 0), (-1, 0), WHITE),
        ("GRID",        (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TEAL_LIGHT]),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",(0, 0), (-1, -1), 8),
        ("TOPPADDING",  (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",(0, 0),(-1, -1), 5),
    ]))
    story.append(prod_table)
    story.append(spacer(6))
    story.append(callout("Most follow-up care (echocardiograms, PFTs, labs) is covered by insurance. Reach out to financial counseling "
                         "if cost is a barrier."))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    story.append(sub(f"{cfg['institution']} — {cfg['specialty']}"))
    story.append(body(cfg["address_1"]))
    story.append(spacer(4))
    if cfg.get("address_2"):
        story.append(body(cfg["address_2"]))
        story.append(spacer(4))

    story.append(sub("Phone"))
    story.append(bold(f"Appointment Line: {cfg['phone']}"))
    story.append(spacer(10))
    story.append(bold("If you are experiencing a life-threatening emergency, call 911."))

    story.append(spacer(30))
    story.append(hr())
    _loc = f"{cfg['institution']} \u2014 {cfg['locations']}" if cfg.get('locations') else cfg['institution']
    story.append(Paragraph(f"<b>{cfg['doctor_name']}</b><br/>"
                            f"{cfg['specialty']}<br/>"
                            f"{_loc}<br/>"
                            f"Document Version {cfg['version']}  |  {cfg['version_date']}",
                            ParagraphStyle("closing", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=9, leading=13,
                                           textColor=GRAY_MED)))

    # ── BUILD ────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Lymphoma Radiotherapy \u2014 Supportive Care Guide",
        author=cfg["doctor_name"],
        subject="Patient Lymphoma Radiotherapy Guide",
    )

    def on_first_page(c, doc):
        """Draw the cover page background."""
        c.saveState()
        # Full-bleed navy/teal background with gold divider
        c.setFillColor(NAVY)
        c.rect(0, PAGE_H * 0.35, PAGE_W, PAGE_H * 0.65, fill=True, stroke=False)
        c.setFillColor(TEAL)
        c.rect(0, 0, PAGE_W, PAGE_H * 0.35, fill=True, stroke=False)
        # Decorative line
        c.setStrokeColor(GOLD)
        c.setLineWidth(2)
        c.line(PAGE_W * 0.2, PAGE_H * 0.35, PAGE_W * 0.8, PAGE_H * 0.35)
        c.restoreState()

    def on_later_pages(c, doc):
        pass  # handled by PageNumCanvas

    doc.build(
        story,
        onFirstPage=on_first_page,
        onLaterPages=on_later_pages,
        canvasmaker=lambda *a, **kw: PageNumCanvas(*a, cfg=cfg, **kw),
    )
    return output_path


# ── CLI entry point ────────────────────────────────────────────
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate Lymphoma Radiotherapy Guide PDF")
    parser.add_argument("-o", "--output", default="Lymphoma_Radiotherapy_Guide.pdf")
    parser.add_argument("--patient", default="", help="Patient name (blank = generic)")
    parser.add_argument("--doctor", default=DEFAULTS["doctor_name"])
    parser.add_argument("--institution", default=DEFAULTS["institution"])
    parser.add_argument("--locations", default=DEFAULTS["locations"])
    parser.add_argument("--phone", default=DEFAULTS["phone"])
    args = parser.parse_args()

    cfg = {**DEFAULTS,
           "patient_name": args.patient,
           "doctor_name": args.doctor,
           "institution": args.institution,
           "locations": args.locations,
           "phone": args.phone}

    path = build_guide(args.output, cfg)
    print(f"Generated: {path}")
