#!/usr/bin/env python3
"""
Life After Radiation Therapy — Survivorship Guide PDF Generator
Generates a polished, post-treatment survivorship guide for cancer patients who have completed RT.
Customizable: doctor name, institution, contact info, version date.
Focus: Recovery, follow-up, late effects, lifestyle, emotional and financial transition to long-term survivorship.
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

def table_red_flag(header_row, data_rows, col_widths=None):
    """Build a styled table with red header for warning content."""
    all_rows = [
        [Paragraph(c, ST["red_flag_header"]) for c in header_row]
    ] + [
        [Paragraph(c, ST["table_cell_bold"] if i == 0 else ST["table_cell"])
         for i, c in enumerate(row)]
        for row in data_rows
    ]
    t = Table(all_rows, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND",  (0, 0), (-1, 0), RED_ALERT),
        ("TEXTCOLOR",   (0, 0), (-1, 0), WHITE),
        ("ALIGN",       (0, 0), (-1, 0), "CENTER"),
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("FONTNAME",    (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING",(0, 0),(-1, 0), 8),
        ("TOPPADDING",  (0, 0), (-1, 0), 8),
        ("GRID",        (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, HexColor("#FFE8E8")]),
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
                        "Life After Radiation Therapy — Survivorship Guide")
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
    story.append(Paragraph("Life After Radiation Therapy", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Your Guide to Recovery, Follow-Up & Long-Term Wellness", ST["cover_sub"]))
    story.append(spacer(40))

    if cfg["patient_name"]:
        story.append(Paragraph(f"Prepared for: <b>{cfg['patient_name']}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    story.append(Paragraph(cfg["doctor_name"], ST["cover_author"]))
    story.append(Paragraph(cfg["specialty"], ST["cover_author"]))
    story.append(Paragraph(f"{cfg['institution']}" + (f" — {cfg['locations']}" if cfg.get('locations') else ""), ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {cfg['version']}  |  {cfg['version_date']}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based guidance from NCCN, ASCO, ACS, ASTRO, and survivorship research",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── SECTION 1: CONGRATULATIONS — WHAT HAPPENS NOW ──────────
    story.append(section("Section 1: Congratulations — What Happens Now"))
    story.append(body("<b>Treatment is complete. This is a major milestone.</b> But for many patients, what comes next can feel surprisingly uncertain."))
    story.append(spacer(6))

    story.append(body("<b>About one in three cancer patients experience depression or anxiety during treatment</b> (2025 Cancer Nation "
                      "Survivorship Survey). The \"what now\" phenomenon is real: loss of daily treatment structure, reduced contact "
                      "with your care team, and surfacing of suppressed emotions. <b>This is NORMAL and incredibly common.</b>"))
    story.append(spacer(6))

    story.append(callout("<b>Core message:</b> Feeling anxious or lost after treatment ends is one of the most common experiences in cancer "
                         "survivorship. You are not alone, and this guide is your roadmap for what comes next."))

    # ── SECTION 2: YOUR SURVIVORSHIP CARE PLAN ──────────────────
    story.append(section("Section 2: Your Survivorship Care Plan"))
    story.append(body("Your survivorship care plan is a written document from your care team that serves as your roadmap for follow-up, "
                      "late effects monitoring, and lifestyle recommendations."))
    story.append(spacer(6))

    story.append(sub("What a Good Survivorship Care Plan Includes"))
    story.append(bullet("<b>Treatment summary:</b> What you received, doses, treatment dates, and areas treated"))
    story.append(bullet("<b>Follow-up surveillance schedule:</b> When to see your oncologist and what imaging/labs are recommended"))
    story.append(bullet("<b>Late effects to watch for:</b> Site-specific toxicities that may appear months to years after treatment"))
    story.append(bullet("<b>Screening for secondary cancers:</b> Cancer risk from RT and recommendations for preventive screening"))
    story.append(bullet("<b>Lifestyle recommendations:</b> Exercise, diet, smoking cessation, alcohol limits, sexual health"))
    story.append(bullet("<b>Mental health support:</b> Resources for anxiety, fear of recurrence, and emotional recovery"))
    story.append(bullet("<b>Financial hardship assessment:</b> Connection to resources if treatment caused financial strain"))
    story.append(spacer(6))

    story.append(body("<b>ACTION:</b> If you haven't received a written survivorship care plan, ask your radiation oncologist at your final "
                      "visit: \"Can I get a written survivorship care plan?\" You are entitled to one."))
    story.append(spacer(6))

    story.append(callout("<b>You are entitled to a survivorship care plan.</b> If your team doesn't offer one, ask for it. "
                         "This document is essential for your long-term health."))

    # ── SECTION 3: YOUR FOLLOW-UP SCHEDULE ──────────────────────
    story.append(section("Section 3: Your Follow-Up Schedule"))
    story.append(body("Surveillance is individualized based on your cancer site, stage, and treatment. However, general principles apply:"))
    story.append(spacer(6))

    timeline_data = [
        ["2-4 weeks post-RT", "First follow-up visit to assess acute side effect resolution"],
        ["Every 3-6 months\nYears 1-2", "Most intensive monitoring period (highest recurrence risk)"],
        ["Every 6-12 months\nYears 3-5", "Transitioning to less frequent surveillance"],
        ["Annually\nYears 5+", "Long-term follow-up (lifelong for some cancers)"],
    ]
    story.append(table_green(
        ["Timeframe", "Surveillance Plan"],
        timeline_data,
        col_widths=[1.8*inch, 4.9*inch],
    ))
    story.append(spacer(6))

    story.append(sub("What Happens at Follow-Up Visits"))
    story.append(bullet("<b>Physical examination:</b> Your doctor checks the treatment area and performs a general physical exam"))
    story.append(bullet("<b>Symptom review:</b> Discussion of any new or persistent symptoms"))
    story.append(bullet("<b>Labs and imaging:</b> Site-specific blood work, CT scans, MRI, or other imaging based on your cancer type"))
    story.append(bullet("<b>Late effects screening:</b> Assessment for delayed side effects from radiation"))
    story.append(spacer(6))

    story.append(sub("Late Effects Screening by Treatment Site"))
    story.append(body("<b>After Chest/Thoracic Radiation:</b> Cardiac screening (echocardiogram, lipids, blood pressure), thyroid function "
                      "(TSH), lung function tests (PFTs), breast cancer screening (for women)"))
    story.append(spacer(4))
    story.append(body("<b>After Pelvic/GI Radiation:</b> Assessment of bowel and bladder function, sexual health evaluation, bone density "
                      "screening, fertility assessment"))
    story.append(spacer(4))
    story.append(body("<b>After Head & Neck Radiation:</b> Dental health assessment, thyroid screening, swallowing function, hearing tests, "
                      "dry mouth management"))
    story.append(spacer(4))
    story.append(body("<b>After Brain Radiation:</b> Cognitive function assessment, hormone levels (pituitary function), seizure monitoring, "
                      "neurocognitive testing if available"))
    story.append(spacer(6))

    story.append(callout("<b>Keep ALL your follow-up appointments.</b> Late effects can appear months to years after radiation. "
                         "Early detection and intervention dramatically improve outcomes."))

    # ── SECTION 4: PHYSICAL RECOVERY ────────────────────────────
    story.append(section("Section 4: Physical Recovery"))

    story.append(sub("Understanding Cancer-Related Fatigue"))
    story.append(body("30\u201360% of patients experience moderate-to-severe fatigue during treatment, and 20\u201330% continue experiencing "
                      "significant fatigue after treatment ends. Fatigue is <b>NOT relieved by rest alone</b> \u2014 this is "
                      "counterintuitive, but research clearly shows <b>exercise is the #1 treatment.</b>"))
    story.append(spacer(6))

    story.append(body("<b>Timeline:</b> Most fatigue improves by 3-6 months post-treatment, but some patients experience persistent fatigue "
                      "for 1-2 years. According to ASCO-SIO 2024 guidelines, cognitive behavioral therapy (CBT) and mindfulness-based programs "
                      "are recommended first-line before medications."))
    story.append(spacer(6))

    story.append(sub("Exercise — Your Most Powerful Medicine"))
    story.append(body("<b>Target:</b> 150-300 minutes per week of moderate-intensity aerobic activity (walking, cycling, swimming, dancing) "
                      "plus resistance training 2 days per week."))
    story.append(spacer(4))
    story.append(body("<b>Getting started:</b> If you're deconditioned, begin with 10-minute walks and build gradually. Any activity is better "
                      "than none."))
    story.append(spacer(4))
    story.append(body("<b>Benefits:</b> Reduces fatigue, improves mood, decreases recurrence risk, protects heart health, strengthens bones, "
                      "aids weight management. In the <b>CHALLENGE trial (NEJM 2025)</b>, a 3-year structured exercise program started "
                      "after adjuvant chemotherapy for colon cancer improved 5-year disease-free survival from 73.9% to 80.3%. "
                      "Exercise is real medicine."))
    story.append(spacer(4))
    story.append(body("<b>Precautions:</b> Avoid public gyms if your white blood cell count is low (ask your doctor). If you have skin "
                      "irritation, avoid chlorinated pools temporarily."))
    story.append(spacer(6))

    story.append(sub("Return to Work/School"))
    story.append(body("Timeline varies widely (weeks to months depending on treatment intensity and side effects). Many patients return to "
                      "work gradually — part-time at first, building back to full-time over weeks."))
    story.append(spacer(4))
    story.append(body("<b>Self-assessed work ability at 6 months is a strong predictor of long-term return-to-work success.</b> Request "
                      "reasonable accommodations: flexible hours, work-from-home options, reduced workload during recovery. You have legal "
                      "protections under the Americans with Disabilities Act (ADA)."))

    # ── SECTION 5: EMOTIONAL RECOVERY ──────────────────────────
    story.append(section("Section 5: Emotional Recovery"))
    story.append(body("<b>Fear of recurrence is the most common psychological challenge in survivorship.</b> A recent systematic review "
                      "found that roughly half of survivors experience at least moderate worry, while a smaller subgroup (~7%) "
                      "experiences severe fear that may benefit from structured therapy."))
    story.append(spacer(6))

    story.append(sub("Fear of Recurrence & \"Scanxiety\""))
    story.append(body("Fear peaks around follow-up appointments, scan dates, and anniversary dates. "
                      "This is normal \u2014 you've survived something life-threatening."))
    story.append(spacer(4))
    story.append(body("<b>Evidence-based management:</b> iConquerFear (a digital fear-of-recurrence intervention; the therapist-guided "
                      "version has the strongest efficacy signal), cognitive behavioral therapy (CBT), and acceptance and commitment "
                      "therapy (ACT) have strong evidence for reducing fear. Professional help speeds recovery."))
    story.append(spacer(6))

    story.append(sub("Identity Changes"))
    story.append(body("Cancer changes how you see yourself. Some patients integrate \"cancer survivor\" into their identity; others prefer "
                      "to leave it behind. <b>Both approaches are healthy.</b>"))
    story.append(spacer(4))
    story.append(body("Body image changes are common, especially after breast, head & neck, or pelvic radiation. Relationship dynamics shift. "
                      "This takes time to readjust. Consider couples counseling if relationship strain emerges."))
    story.append(spacer(6))

    story.append(sub("When to Get Professional Help"))
    story.append(bullet("Anxiety interfering with daily functioning or sleep for >2 weeks"))
    story.append(bullet("Depression symptoms (hopelessness, loss of interest, appetite/sleep changes) lasting >2 weeks"))
    story.append(bullet("Avoiding medical appointments due to anxiety"))
    story.append(bullet("Social withdrawal or inability to enjoy things you used to love"))
    story.append(spacer(6))

    story.append(body("<b>Resources (all low-cost or free):</b> Oncology social worker at your cancer center (usually free), CancerCare "
                      "counseling (1-800-813-4673, free), Cancer Support Community, local therapy (ask your doctor for referral or use your "
                      "insurance provider directory)."))

    # ── SECTION 6: NUTRITION & LIFESTYLE ────────────────────────
    story.append(section("Section 6: Nutrition & Lifestyle"))
    story.append(body("<b>The evidence is clear:</b> According to the American Cancer Society 2022 guidelines, lifestyle matters for "
                      "recurrence risk, quality of life, and long-term health."))
    story.append(spacer(6))

    story.append(sub("Diet"))
    story.append(body("<b>Plant-forward approach:</b> Fill half your plate with vegetables, fruits, and whole grains."))
    story.append(bullet("Limit red and processed meat to <18 oz/week"))
    story.append(bullet("Choose whole grains over refined starches"))
    story.append(bullet("Anti-inflammatory foods: fatty fish (omega-3s), olive oil, nuts, berries, leafy greens, legumes"))
    story.append(bullet("Minimize alcohol (≤1 drink/day for women, ≤2 for men — or avoid entirely)"))
    story.append(bullet("Minimize ultra-processed foods and added sugar"))
    story.append(spacer(6))

    story.append(sub("Weight Management"))
    story.append(body("Aim for BMI 18.5-24.9 if possible. If overweight, even 5-10% weight loss improves outcomes. Obesity is linked to "
                      "higher recurrence risk, especially in breast cancer survivors."))
    story.append(spacer(6))

    story.append(sub("Smoking Cessation"))
    story.append(body("<b>If you smoke: QUIT.</b> This is the single most impactful lifestyle change you can make. Smoking increases recurrence "
                      "risk and secondary cancer risk. Free resources: 1-800-QUIT-NOW, SmokefreeTXT, nicotine replacement therapy (NRT)."))
    story.append(spacer(6))

    story.append(sub("Alcohol"))
    story.append(body("Limit strictly — alcohol is a Group 1 carcinogen. Higher intake increases risk of secondary cancers. No amount is "
                      "\"safe,\" but low-to-no intake is low-risk."))
    story.append(spacer(6))

    story.append(sub("Sleep"))
    story.append(body("Emerging research (2025) identifies sleep as a <b>modifiable survivorship factor</b>. Circadian disruption impairs "
                      "DNA repair, immune function, and hormonal regulation — all relevant to recurrence risk. Aim for <b>7–9 hours nightly</b>, "
                      "consistent sleep/wake times, limited screens before bed, and a cool, dark room. If you have persistent insomnia, ask "
                      "your doctor about cognitive behavioral therapy for insomnia (CBT-I) — it's more effective than sleeping pills long-term."))

    # ── SECTION 7: SEXUAL HEALTH & FERTILITY ────────────────────
    story.append(section("Section 7: Sexual Health & Fertility"))
    story.append(body("<b>Sexual health is an important part of recovery that is often overlooked in clinic.</b> These effects are real, "
                      "common, and treatable. Bring this up with your care team."))
    story.append(spacer(6))

    story.append(sub("For Women After Pelvic/Gynecologic Radiation"))
    story.append(body("<b>Vaginal changes:</b> Dryness, stenosis (narrowing), reduced elasticity. These can make intercourse painful and "
                      "limit sexual function."))
    story.append(spacer(4))
    story.append(body("<b>Management:</b> Vaginal dilators (start 2-4 weeks after RT, continue for years), vaginal moisturizers 2-3x/week, "
                      "and lubricants during intercourse. Pelvic floor physical therapy is highly effective — ask for a referral."))
    story.append(spacer(4))
    story.append(body("<b>Premature menopause:</b> 20-42% experience menopause after pelvic RT (depending on age). Symptoms include hot "
                      "flashes, mood swings, bone density loss. Discuss hormone replacement therapy (HRT) options with your oncologist and "
                      "gynecologist."))
    story.append(spacer(6))

    story.append(sub("For Men After Pelvic Radiation"))
    story.append(body("<b>Erectile dysfunction:</b> Occurs in ~50% of pelvic radiation survivors. Onset is usually gradual (6-24 months "
                      "post-RT). May worsen before improving."))
    story.append(spacer(4))
    story.append(body("<b>Management:</b> PDE5 inhibitors (sildenafil/Viagra, tadalafil/Cialis) are effective. Vacuum devices are a "
                      "non-medication option. Pelvic floor physical therapy helps. Be patient — recovery can take time."))
    story.append(spacer(6))

    story.append(sub("Fertility"))
    story.append(body("If you didn't bank sperm or eggs before treatment and fertility is important to you, discuss options with reproductive "
                      "endocrinology. <b>Women:</b> Ovarian function may recover, especially if <30 years old at treatment. Monitor with AMH "
                      "and FSH testing. <b>Men:</b> Semen analysis 12+ months post-treatment."))
    story.append(spacer(4))
    story.append(body("<b>Pregnancy after RT:</b> Generally safe (typically wait 2 years). No increased birth defect risk. Discuss with your "
                      "oncologist and OB/GYN."))
    story.append(spacer(6))

    story.append(callout("<b>If your care team hasn't asked about sexual health, bring it up yourself.</b> These issues are treatable, "
                         "and your quality of life matters."))

    # ── SECTION 8: FINANCIAL RECOVERY ──────────────────────────
    story.append(section("Section 8: Financial Recovery"))
    story.append(body("<b>60% of working-age cancer survivors report financial hardship.</b> You are not alone. Common challenges: ongoing "
                      "follow-up costs, insurance gaps, lost wages during treatment, prescription costs."))
    story.append(spacer(6))

    story.append(sub("Financial Resources"))
    story.append(bullet("<b>CancerCare:</b> Grants $200-$5,000 for treatment-related costs. Call 1-800-813-4673"))
    story.append(bullet("<b>Family Reach:</b> Emergency financial assistance, sliding scale based on income"))
    story.append(bullet("<b>Triage Cancer:</b> Free legal and financial education for cancer patients"))
    story.append(bullet("<b>Hospital financial counselor:</b> Ask at your cancer center. They know about grants and programs you qualify for."))
    story.append(bullet("<b>Pharmaceutical patient assistance programs:</b> Free or discounted medications from drug manufacturers"))
    story.append(spacer(6))

    story.append(sub("Insurance & Employment"))
    story.append(bullet("<b>ADA (Americans with Disabilities Act):</b> Protects reasonable workplace accommodations. Request flexible hours, "
                        "work-from-home, reduced workload."))
    story.append(bullet("<b>FMLA (Family Medical Leave Act):</b> Up to 12 weeks unpaid leave for medical needs (job protected, health "
                        "insurance continues)"))
    story.append(bullet("<b>State-specific programs:</b> Some states offer paid family/medical leave. Check your state labor board."))
    story.append(bullet("<b>If uninsured:</b> Healthcare marketplace, Medicaid, hospital charity care programs"))

    # ── SECTION 9: LATE EFFECTS — RED FLAGS ─────────────────────
    story.append(section("Section 9: Late Effects — What to Watch For"))
    story.append(body("<b>Some side effects appear months or even years after radiation is completed.</b> Knowing what to watch for helps "
                      "you catch problems early, when they're most treatable."))
    story.append(spacer(6))

    red_flag_data = [
        ["New persistent pain in\ntreatment area",
         "Could indicate late tissue changes, fibrosis, or secondary cancer. Contact your doctor."],
        ["Cardiac symptoms\n(chest pain, shortness of breath,\npalpitations)",
         "Especially concerning after chest/breast RT. Cardiac screening may be needed."],
        ["Persistent cough or\nbreathing changes",
         "Possible lung fibrosis or radiation pneumonitis after chest RT. Get evaluated."],
        ["New lump or mass in\ntreatment field",
         "Needs urgent imaging. Could be secondary malignancy."],
        ["Worsening fatigue +\nweight gain + cold intolerance",
         "Check thyroid function. Hypothyroidism is common and easily treatable."],
        ["Bowel/bladder changes\nworsening over time",
         "Late GI/GU effects after pelvic RT. Early evaluation helps."],
        ["Bone pain or fracture\nwith minimal trauma",
         "Possible insufficiency fracture. Imaging and bone health assessment recommended."],
        ["Progressive difficulty\nswallowing",
         "After H&N RT. May indicate stricture formation. Speech pathology evaluation available."],
        ["Cognitive changes or\nmemory problems",
         "After brain RT. Neuropsychological assessment available."],
        ["Swelling (arm, leg, face)\n(Lymphedema)",
         "Early intervention with physical therapy dramatically improves outcomes."],
    ]
    story.append(table_red_flag(
        ["Red Flag", "What It May Mean"],
        red_flag_data,
        col_widths=[2.1*inch, 4.6*inch],
    ))
    story.append(spacer(6))

    story.append(callout("<b>Late effects are MANAGEABLE when caught early.</b> This is why lifelong follow-up matters. Don't ignore "
                         "new symptoms — contact your doctor."))

    # ── SECTION 10: RECOMMENDED RESOURCES & PRODUCTS ────────────
    story.append(section("Section 10: Recommended Resources & Products"))
    story.append(spacer(6))

    resources_data = [
        ["Exercise", "Walking shoes (supportive)", "~$80-120"],
        ["Exercise", "Resistance bands set", "~$20"],
        ["Exercise", "Yoga mat", "~$20"],
        ["Nutrition", "Mediterranean diet cookbook", "~$20"],
        ["Nutrition", "High-protein shakes (Boost VHC)", "~$30-55"],
        ["Skin Care", "SPF 50+ sunscreen", "~$12-15"],
        ["Mental Health", "CancerCare counseling", "Free"],
        ["Mental Health", "Cancer Support Community", "Free"],
        ["Mental Health", "iConquerFear online program", "Free"],
        ["Sexual Health", "Vaginal dilator set", "~$30-50"],
        ["Sexual Health", "Vaginal moisturizer (Replens)", "~$15"],
        ["Organization", "Follow-up appointment tracker", "~$10"],
        ["Financial", "Hospital financial counselor", "Free"],
        ["Financial", "Triage Cancer resources", "Free"],
    ]
    story.append(table_simple(
        ["Category", "Resource/Product", "Cost"],
        resources_data,
        col_widths=[1.5*inch, 3.0*inch, 1.2*inch],
    ))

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
    story.append(spacer(6))

    story.append(sub("Survivorship & Support Resources (All Free or Low-Cost)"))
    story.append(body("<b>CancerCare:</b> 1-800-813-4673 | Free counseling, financial assistance"))
    story.append(body("<b>Cancer Support Community:</b> 1-888-793-9355 | Free support groups (virtual & in-person)"))
    story.append(body("<b>American Cancer Society:</b> 1-800-227-2345 | Transportation, lodging, support programs"))
    story.append(body("<b>National Association of Social Workers:</b> Find an oncology therapist near you"))
    story.append(body("<b>iConquerFear:</b> Free online cognitive behavioral therapy for fear of recurrence"))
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

    story.append(spacer(12))
    story.append(Paragraph("<b>You have completed one of the most challenging experiences a person can face. Your treatment is behind you, "
                           "but your care team is still here. Stay engaged with your follow-up, take care of your body and mind, and live fully.</b>",
                            ParagraphStyle("final", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=11, leading=15,
                                           textColor=TEAL, fontName="Helvetica-Bold")))

    # ── BUILD ────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Life After Radiation Therapy — Survivorship Guide",
        author=cfg["doctor_name"],
        subject="Post-Treatment Survivorship Guide for Radiation Therapy Patients",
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
    parser = argparse.ArgumentParser(description="Generate Survivorship Guide PDF")
    parser.add_argument("-o", "--output", default="Survivorship_Guide.pdf")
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
