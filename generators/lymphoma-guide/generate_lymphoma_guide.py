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
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, CondPageBreak, KeepTogether, HRFlowable, Frame, PageTemplate
)
from reportlab.pdfgen import canvas as canvasmod
from xml.sax.saxutils import escape as xml_escape
from journal_pages import build_journal_story, journal_config_for_guide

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
    phone         = "Lankenau 484.476.2436 · Riddle 484.227.2150 (day and after hours)",
    address_1     = "100 East Lancaster Ave · Rosengarten Bldg, Basement · Wynnewood, PA 19096",
    address_2     = "1078 West Baltimore Pike · Health Center 1, Ground Floor · Media, PA 19063",
    version       = "1.4",
    version_date  = "December 2026",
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
    esc = lambda k: xml_escape(str(cfg.get(k) or ""))
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 1.0 * inch))
    story.append(Paragraph("YOUR TREATMENT TOOLKIT", ST["cover_title"]))
    story.append(Paragraph("Lymphoma Radiotherapy", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Supportive Care Guide", ST["cover_sub"]))
    story.append(spacer(30))

    if cfg.get("patient_name"):
        story.append(Paragraph(f"Prepared for: <b>{esc('patient_name')}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    if cfg.get("doctor_name"):
        story.append(Paragraph(esc("doctor_name"), ST["cover_author"]))
    if cfg.get("specialty"):
        story.append(Paragraph(esc("specialty"), ST["cover_author"]))
    _cover_loc = " \u2014 ".join(p for p in [esc("institution"), esc("locations")] if p)
    if _cover_loc:
        story.append(Paragraph(_cover_loc, ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {esc('version')}  |  {esc('version_date')}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based guidance from NCCN, ILROG, ASCO, and clinical practice guidelines",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Your Treatment"))
    story.append(body("You have been diagnosed with lymphoma (Hodgkin's or non-Hodgkin's). Your treatment is "
                      "<b>involved-site radiation therapy (ISRT)</b> \u2014 modern, highly targeted RT that treats only "
                      "the areas affected by disease, <b>not the old broad 'mantle field' approaches.</b>"))
    story.append(spacer(6))

    story.append(body("Lymphoma includes many different diseases, so your radiation plan is made for you. "
                      "The treatment area, number of visits, and goal depend on your lymphoma type, stage, scan response, "
                      "past treatment, and the part of the body being treated. Radiation may be used alone or with other "
                      "treatment to cure lymphoma, lower the chance it returns, control a resistant area, or relieve symptoms. "
                      "Ask your care team to write down your treatment area, number of visits, and goal."))
    story.append(spacer(6))

    story.append(body("Many lymphomas respond very well to treatment, and some are often cured. Other types can be "
                      "controlled for a long time. Your outlook depends on the exact lymphoma, stage, response, health, "
                      "and reason for radiation. Ask your care team what cure, remission, or long-term control means for you. "
                      "Recovery also varies; tell your team about symptoms that are severe, worsening, or not improving as expected."))
    story.append(spacer(6))

    # ── TIMELINE ─────────────────────────────────────────────
    story.append(section("Your Treatment Timeline"))
    story.append(body("Most patients follow this symptom pattern. Your experience depends on your radiation field "
                      "(chest/mediastinal, neck, abdominal). This gives you a roadmap:"))
    story.append(spacer(4))

    timeline_data = [
        ["Pre-Treatment\n(Week before)",
         "Planning CT, simulation, marks on skin. Minimal impact on daily life. This is when we establish your baseline."],
        ["During RT\n(Weeks 1\u20134)",
         "Side effects depend on your treatment area and chemotherapy: chest RT can cause swallowing soreness or cough; "
         "neck RT can cause sore throat or dry mouth; abdominal RT can cause nausea. Tell your team if symptoms are severe or not improving."],
        ["Early Recovery\n(Weeks 2\u20136 post-RT)",
         "Side effects and recovery depend on your treatment area and chemotherapy. Many people gradually regain energy "
         "over weeks, though recovery varies; tell your team if symptoms are severe or not improving."],
        ["Long-Term\n(Years 1\u201340+)",
         "<b>THE focus of this guide.</b> Risk-based late effects screening based on your treatment summary (thyroid, heart, "
         "breast, or lung follow-up as applicable). Lifelong healthy habits protect your heart. Annual exams."],
    ]
    story.append(table_green(
        ["Phase", "What Happens"],
        timeline_data,
        col_widths=[1.3*inch, 5.4*inch],
    ))

    # ── GOLDEN RULES ───────────────────────────────────────────
    story.append(section("The Golden Rules"))
    story.append(body("These three principles will guide you through treatment and the decades to come:"))
    story.append(spacer(6))

    rules = [
        ("1. Keep a Survivorship Plan \u2014 The Work Isn't Over",
         "Keep a survivorship plan that lists the follow-up that applies to your treatment. Tobacco support, movement, "
         "sleep, food, and heart-risk care can all help, but goals should fit your health and treatment phase. During "
         "treatment, the usual goal is to protect strength, muscle, nutrition, and hydration. Do not try to lose weight "
         "unless your care team recommends it. Start with activity that feels safe today and build gradually; missing a "
         "target is not failure."),
        ("2. Protect Your Heart \u2014 Starting Now",
         "Heart follow-up depends on the treatment you received. Risk may be higher if radiation included part of the heart "
         "or if you received a heart-affecting cancer medicine. It also depends on your age, treatment era, heart dose, "
         "other health conditions, and symptoms. Review your blood pressure, cholesterol, blood sugar, smoking, activity, "
         "and heart symptoms with your clinician. Heart tests and cholesterol goals are not the same for everyone. Ask your "
         "care team which tests, prevention plan, and referrals are right for you."),
        ("3. Stay Active \u2014 Exercise Is Medicine",
         "150 minutes/week of moderate exercise reduces cardiac risk, fatigue, depression, and may even reduce secondary cancer risk. "
         "Walking, cycling, swimming, anything. During RT, even 10 minutes counts. This is one of the most important things you can do."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))

    # ── SECTION 1: SIDE EFFECTS DURING TREATMENT (BRIEF) ──────
    story.append(section("1. Side Effects During Treatment"))
    story.append(body("Side effects depend on the body area treated, your radiation plan, other cancer treatment, and your "
                      "health. Dry mouth can occur if saliva glands are near the treatment area and may not fully resolve. "
                      "Report a new or worsening cough, shortness of breath, fever, or chest pain promptly. Ask your care team "
                      "before taking a diarrhea medicine, especially if you have fever, blood in the stool, strong belly pain, "
                      "swelling, or possible infection. Tell your team if fatigue is sudden, severe, worsening, or not improving "
                      "so they can look for treatable causes."))
    story.append(spacer(4))

    story.append(sub("Mediastinal/Chest RT (Most Common Field)"))
    story.append(body("Swallowing discomfort (esophagitis) or cough can occur; side effects and recovery depend on your treatment area and chemotherapy:"))
    story.append(bullet("<b>Sore throat or swallowing discomfort:</b> Soft foods (nutritional shakes, yogurt, soup), avoid very hot beverages, salt-water gargles, "
                        "and soothing throat lozenges (such as Ricola). Tell your team if swallowing becomes painful or difficult."))
    story.append(bullet("<b>Skin redness at treatment site:</b> Gentle soap, moisturizer approved by your team, and SPF 50+ sunscreen when skin is exposed."))
    story.append(spacer(4))

    story.append(sub("Neck RT"))
    story.append(body("Throat discomfort or dry mouth may occur depending on the treatment area and dose; tell your team if symptoms are severe or not improving."))
    story.append(spacer(4))

    # ── SECTION 2: YOUR HEART — THE CRITICAL SECTION ─────────
    story.append(section("2. Your Heart: The Most Important Late Effect"))
    story.append(body("<b>This is a key reason for lifelong follow-up in lymphoma survivors.</b> Mediastinal RT combined with "
                      "anthracycline-containing chemotherapy (such as ABVD, often used in response-adapted early-stage classical "
                      "Hodgkin lymphoma, or modern preferred advanced-stage regimens such as nivolumab-AVD and BrECADD) can "
                      "increase cardiac risk. The good news: these risks can be reduced with individualized follow-up and "
                      "heart-healthy habits."))
    story.append(spacer(6))

    story.append(sub("Why Your Heart Is at Risk"))
    story.append(body("Mediastinal RT can expose the heart, coronary arteries, and valves to radiation. Combined with "
                      "anthracycline chemotherapy (such as doxorubicin), the risk is higher."))
    story.append(bullet("<b>Coronary artery disease (CAD):</b> In older studies using larger radiation fields, risk was 3.6x higher than the general population. Modern ISRT substantially reduces heart dose, lowering but not eliminating this risk. CAD can occur silently (no symptoms) "
                        "and may present suddenly as MI."))
    story.append(bullet("<b>Heart failure:</b> Historical cohort data showed risk 4.9x higher with older techniques. Modern treatment lowers this risk, but long-term monitoring still matters."))
    story.append(bullet("<b>Valvular disease:</b> 8\u201317% of survivors; aortic stenosis most common. Typically presents <b>10\u201320 years post-RT</b> "
                        "with a clear dose-response relationship."))
    story.append(bullet("<b>Pericarditis:</b> Inflammation of heart lining (rare with modern ISRT doses)."))
    story.append(spacer(4))

    story.append(sub("Critical: CAD Can Occur WITHOUT Traditional Risk Factors"))
    story.append(body("You might never smoke, have normal cholesterol, normal blood pressure, normal weight \u2014 and still develop "
                      "coronary disease from radiation. This is why individualized follow-up matters."))
    story.append(spacer(4))

    story.append(sub("Higher Risk If You:"))
    story.append(bullet("Were <25 years old at treatment (younger heart has more years to develop damage)"))
    story.append(bullet("Received mediastinal RT >30 Gy (higher dose = higher risk)"))
    story.append(bullet("Received anthracycline chemotherapy (such as doxorubicin in ABVD, nivolumab-AVD, BrECADD, or R-CHOP)"))
    story.append(bullet("Currently smoke (amplifies risk 2\u20133x)"))
    story.append(spacer(4))

    story.append(sub("Cardiac Screening Protocol"))
    story.append(body("Heart testing (such as an echocardiogram), lipid and blood sugar screening, and lung testing are "
                      "individualized from your treatment summary (anthracycline dose, chest radiation field and dose, "
                      "bleomycin exposure, and personal risk factors). Routine blood pressure, lipid, and blood sugar "
                      "control matters for everyone:"))
    story.append(spacer(4))

    cardiac_data = [
        ["Blood pressure, lipids &amp; blood sugar",
         "Regularly (per PCP / survivorship plan)",
         "Routine cardiovascular risk control matters for every survivor"],
        ["Echocardiogram (heart ultrasound)",
         "Individualized by risk",
         "May be considered at 1 year in higher-risk anthracycline patients and at 5\u201310 year intervals depending on heart RT dose, chemo dose, and personal risk factors"],
        ["Other heart tests (ECG, stress test, CT)",
         "Only when clinically indicated",
         "Ordered based on symptoms, cardiac history, or survivorship risk assessment \u2014 not routine for everyone"],
    ]
    story.append(table_simple(
        ["Test / Check", "When", "Why"],
        cardiac_data,
        col_widths=[1.8*inch, 1.5*inch, 3.4*inch],
    ))
    story.append(spacer(6))

    story.append(sub("What YOU Can Do to Protect Your Heart"))
    story.append(numbered(1, "<b>Exercise:</b> Regular moderate aerobic activity (such as working toward 150 minutes/week of walking, cycling, swimming, or dancing as safe for you) strongly supports heart health."))
    story.append(numbered(2, "<b>Mediterranean or DASH diet:</b> Linked to fewer cardiac events. Fruits, vegetables, whole grains, "
                              "lean proteins, healthy fats (olive oil)."))
    story.append(numbered(3, "<b>Manage stress:</b> Meditation, yoga, therapy. Chronic stress increases cardiac risk."))
    story.append(numbered(4, "<b>Limit alcohol:</b> Less is better for heart and cancer health; ask your care team."))
    story.append(numbered(5, "<b>Prioritize sleep:</b> Aim for consistent, restorative sleep. Poor sleep increases cardiac and metabolic risk."))

    # ── SECTION 3: SECONDARY CANCER SCREENING ───────────────
    story.append(section("3. Secondary Cancer Screening"))
    story.append(body("Another critical late effect. Radiation can cause new cancers in the treated field, but screening and prevention "
                      "catch these early when most treatable."))
    story.append(spacer(4))

    story.append(sub("Breast Cancer (Breast Tissue Exposed to Radiation at Ages 10\u201330)"))
    story.append(body("<b>This is an important secondary cancer risk.</b> Women whose breast tissue was exposed to chest "
                      "radiation between ages 10 and 30 have a substantially elevated breast cancer risk. In historical "
                      "cohorts treated with older radiation fields, cumulative incidence reached roughly <b>30% by age 50</b> "
                      "compared with about <b>4% by age 50</b> in the general population (modern ISRT lowers breast dose, "
                      "though elevated risk still warrants screening). Excess risk typically begins about 8 years after "
                      "treatment and persists long-term."))
    story.append(spacer(4))

    story.append(bold("Screening Protocol:"))
    story.append(bullet("<b>Start:</b> If breast tissue was in the radiation area between ages 10 and 30, ask about annual "
                        "mammography and breast MRI starting at age 25 or 8 years after radiation, whichever is later."))
    story.append(bullet("For people whose survivorship plan calls for both tests, mammography and breast MRI together find "
                        "more cancers than either test alone. Using both tests can also lead to extra imaging or a biopsy when "
                        "no cancer is present. Ask your care team which tests apply to you."))
    story.append(bullet("<b>Clinical exam:</b> Every 6 months by your oncologist"))
    story.append(bullet("<b>Technology:</b> 3D mammography (tomosynthesis) preferred"))
    story.append(bullet("<b>Duration:</b> Ask your care team how long to continue; this is individualized."))
    story.append(spacer(4))

    story.append(sub("Thyroid Cancer"))
    story.append(body("Radiation near the thyroid can cause low thyroid hormone and can raise the chance of thyroid nodules or "
                      "thyroid cancer, but thyroid cancer remains uncommon. If your thyroid was near the treatment area, ask "
                      "which thyroid blood tests and neck exams you need. A blood test checks how the thyroid works; it does "
                      "not screen for thyroid cancer. A lump, an enlarged thyroid, or another concerning finding may need "
                      "imaging. If treatment is needed, ask your care team what thyroid target is right for you."))
    story.append(spacer(4))

    story.append(sub("Lung Cancer"))
    story.append(body("Mediastinal RT itself increases lung cancer risk, and smoking <b>dramatically</b> amplifies it \u2014 "
                      "historical studies suggest the combined risk can exceed 20-fold compared with nonsmoking survivors."))
    story.append(bullet("<b>Prevention: QUIT SMOKING.</b> This lowers the added risk."))
    story.append(bullet("<b>Screening:</b> If significant smoking history, consider low-dose CT chest screening per USPSTF guidelines."))
    story.append(spacer(4))

    story.append(sub("Soft Tissue Sarcoma"))
    story.append(body("Rare (1\u20132% lifetime) but serious. Develops within the radiation field, usually years later."))
    story.append(bullet("<b>Red flag:</b> Any <b>new or enlarging lump in your radiation field</b> (chest wall, mediastinum, neck, etc.) "
                        "needs prompt exam and imaging. Call your care team promptly to schedule evaluation."))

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
    story.append(bullet("<b>Duration:</b> LIFELONG (hypothyroidism can develop years later)"))
    story.append(bullet("<b>Recheck:</b> TSH 6 weeks after starting/changing dose, then annually"))
    story.append(spacer(4))

    story.append(callout("<b>Important:</b> If you have fatigue, weight gain, or mood changes post-treatment, get your thyroid checked. "
                         "Hypothyroidism is easily treated and dramatically improves quality of life."))

    # ── SECTION 5: LUNG HEALTH ──────────────────────────────
    story.append(section("5. Lung Health"))
    story.append(body("People without breathing symptoms do not all need repeated lung tests on the same schedule. Your care "
                      "team will decide whether you need testing based on your symptoms, lung radiation exposure, cancer "
                      "medicines, transplant history, prior test results, smoking, and other lung or heart disease. Report a "
                      "new or worsening cough, shortness of breath, fever, or chest pain promptly; do not wait for a scheduled "
                      "test or for symptoms to last two weeks. If you got bleomycin, chest RT, or a transplant, ask about a "
                      "one-time lung test."))
    story.append(spacer(4))

    story.append(sub("Prevention"))
    story.append(bullet("<b>Never smoke</b> (this is non-negotiable; smoking amplifies lung AND cardiac risk)"))
    story.append(bullet("Avoid air pollution when possible"))
    story.append(bullet("Maintain good cardiopulmonary fitness with exercise"))

    # ── SECTION 6: FERTILITY & FAMILY PLANNING ──────────────
    story.append(section("6. Fertility &amp; Family Planning"))
    story.append(body("If you are of reproductive age, discuss fertility preservation BEFORE treatment. Chemotherapy "
                      "(such as ABVD, nivolumab-AVD, BrECADD, or other lymphoma regimens) and radiation depending on the "
                      "treated field can affect fertility."))
    story.append(spacer(4))

    story.append(body("Cancer treatment can affect eggs, sperm, hormones, pregnancy, and sexual health. Risk depends on the "
                      "exact medicines, radiation area, age, and fertility before treatment. If future biological children "
                      "may matter to you, ask for a fertility referral before treatment when possible, even if you are unsure. "
                      "Fertility preservation is a personal choice, and options vary. In-vitro maturation is an emerging option "
                      "at selected centers. You can revisit fertility during follow-up and do not need to wait for years of "
                      "symptoms. Studies about children conceived after treatment are generally reassuring, but pelvic or "
                      "uterine radiation and other health factors may change pregnancy risks. Ask your care team about your "
                      "situation and timing."))
    story.append(spacer(4))

    story.append(sub("For Men"))
    story.append(bullet("<b>Post-treatment assessment:</b> Ask your care team when to check sperm recovery (such as a semen analysis)."))
    story.append(spacer(4))

    story.append(sub("For Women"))
    story.append(bullet("<b>Ovarian function:</b> Fertility impact depends on age and the exact chemotherapy regimen. "
                        "Early-stage classical Hodgkin lymphoma often uses ABVD (response-adapted), while preferred modern "
                        "frontline regimens for advanced classical Hodgkin lymphoma include nivolumab-AVD and BrECADD. "
                        "Regimens differ in ovarian risk, and salvage chemotherapy with stem cell transplant carries the highest risk."))

    # ── SECTION 7: MENTAL HEALTH & SURVIVORSHIP ─────────────
    story.append(section("7. Mental Health & Young Adult Survivorship"))
    story.append(spacer(4))

    story.append(sub("Fear of Recurrence"))
    story.append(body("Some survivors have lasting fatigue, anxiety, low mood, or fear that lymphoma will return. Tell your care "
                      "team if these symptoms affect sleep, work, relationships, or daily life. Counseling, support groups, "
                      "rehabilitation, movement, and treatment of medical causes may help. Clear scans do not always end worry, "
                      "and you do not need to handle it alone."))
    story.append(spacer(4))

    story.append(sub("Fertility Grief"))
    story.append(body("For those who couldn't preserve fertility or lost ovarian/testicular function, grief is profound. Psychological counseling, "
                      "support groups, and medical options (donor gametes, surrogacy, adoption) exist."))
    story.append(spacer(4))

    story.append(sub("Return to Work/School"))
    story.append(body("Side effects and recovery depend on your treatment area and chemotherapy; tell your team if symptoms "
                      "are severe or not improving. Fatigue may persist for weeks or months. Ask for accommodations "
                      "(flexible hours, work-from-home) as needed."))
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
    story.append(body("Regular movement can help energy, strength, mood, and heart health. An ongoing lymphoma study is testing "
                      "coached nutrition and home exercise during treatment, but final results are not available. Start at a "
                      "level that is safe for you, and ask your care team for help if symptoms or treatment effects limit activity."))
    story.append(bullet("<b>Examples:</b> Brisk walking, cycling, swimming, dancing, elliptical, rowing"))
    story.append(bullet("<b>During RT:</b> Even 10\u201320 min daily helps. <b>Don\u2019t wait until treatment is over to start.</b> Progress as energy allows."))
    story.append(spacer(4))

    story.append(sub("Resistance Training"))
    story.append(body("<b>2 days/week</b> of strength training (weights, resistance bands, bodyweight). Builds muscle, strengthens bones, improves "
                      "metabolism."))
    story.append(spacer(4))

    story.append(sub("Diet"))
    story.append(body("Mediterranean or DASH diet is linked to fewer cardiac events:"))
    story.append(bullet("Abundant vegetables, fruits, whole grains"))
    story.append(bullet("Healthy fats (olive oil, nuts, avocado)"))
    story.append(bullet("Lean proteins (fish, chicken, beans)"))
    story.append(bullet("Limited red meat, processed foods, added sugar"))
    story.append(spacer(4))

    story.append(sub("Other Healthy Habits"))
    story.append(bullet("<b>Never smoke</b> (or quit if you do)"))
    story.append(bullet("<b>Alcohol:</b> Less is better for heart and cancer health; ask your care team"))
    story.append(bullet("<b>Sleep:</b> Consistent, restorative sleep"))
    story.append(bullet("<b>Stress management:</b> Yoga, meditation, therapy"))

    # ── RED FLAGS ────────────────────────────────────────────
    story.append(CondPageBreak(2.5*inch))
    story.append(section("When to Call Your Care Team"))
    _phone_inline = esc("phone") if cfg.get("phone") else "___________________________"
    story.append(body("<b>Call 911 now</b> for severe chest pain, severe trouble breathing, fainting, new confusion, sudden weakness, "
                      "blue lips, a severe allergic reaction, or coughing up more than a few streaks of blood. "
                      "<b>Go to the emergency department now</b> for a fever of 100.4\u00b0F (38.0\u00b0C) or higher if you are on "
                      "chemotherapy with known or possible low white blood cell counts (neutropenia), shaking chills, or feeling "
                      "very ill (tell the ED you are on chemotherapy). <b>Call your oncology team the same day</b> for a fever of "
                      "100.4\u00b0F (38.0\u00b0C) or higher without those emergency signs, a new or worsening cough or shortness of "
                      "breath, inability to swallow liquids, repeated vomiting, very little urine, bloody or severe diarrhea, or any "
                      "blood when coughing. <b>Call promptly to schedule an evaluation</b> for a new or growing lump in the breast, "
                      f"neck, or treated area. Radiation oncology phone: {_phone_inline}."))
    story.append(spacer(4))

    red_flags = [
        ["Severe chest pain, severe trouble breathing, fainting, new confusion, sudden weakness, blue lips, or coughing up blood (more than a few streaks)",
         "Medical emergency \u2014 needs immediate stabilization",
         "Call 911"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "Possible serious infection (especially if blood counts are low from chemotherapy)",
         "Go to ER now if on chemo with low counts, chills, or very ill (tell ED you are on chemo); otherwise call clinic same day"],
        ["New or worsening cough, shortness of breath, or any blood when coughing",
         "Possible lung inflammation, infection, or blood clot",
         "Call clinic same day / Call 911 if severe trouble breathing"],
        ["Inability to swallow liquids, repeated vomiting, very little urine, or bloody/severe diarrhea",
         "Dehydration or serious esophageal/GI reaction",
         "Call clinic same day / Go to ER if unable to keep fluids down"],
        ["New or growing lump (breast, neck, chest wall, or treated area)",
         "Needs prompt exam and imaging evaluation",
         "Call clinic promptly to schedule evaluation"],
        ["Persistent severe fatigue with weight gain, cold intolerance, or mood changes",
         "Possible low thyroid hormone (TSH check needed; treatable)",
         "Call clinic / discuss at next visit"],
    ]
    rf_table = Table(
        [[Paragraph("Warning Sign", ST["red_flag_header"]),
          Paragraph("What It Means", ST["red_flag_header"]),
          Paragraph("Action", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]),
          Paragraph(w, ST["table_cell"]),
          Paragraph(a, ST["table_cell_bold"])]
         for s, w, a in red_flags],
        colWidths=[2.1*inch, 2.4*inch, 2.2*inch],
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
    story.append(CondPageBreak(3.0*inch))
    story.append(spacer(12))
    story.append(section("Your Lifelong Screening Schedule"))
    story.append(body("Your survivorship team will tailor this schedule from your treatment summary (anthracycline dose, "
                      "chest radiation field and dose, bleomycin exposure, age at treatment, and personal risk factors):"))
    story.append(spacer(4))

    screening_data = [
        ["Blood pressure, lipids &amp; blood sugar",
         "Regularly (per team)",
         "Ongoing",
         "Routine heart-risk control matters for every survivor"],
        ["Echocardiogram",
         "Individualized by risk",
         "May be considered at 1 yr if high-risk anthracycline; 5\u201310 yr intervals depending on risk",
         "Monitor heart function in higher-risk survivors"],
        ["TSH + free T4",
         "Ask your team (often annual)",
         "If thyroid was in or near RT field",
         "Catch hypothyroidism early"],
        ["Mammogram + breast MRI\n(women, chest RT ages 10\u201330)",
         "Annual",
         "Age 25 or 8 yrs post-RT (whichever is later); duration individualized",
         "Secondary breast cancer screening (NCCN)"],
        ["Clinical breast exam\n(women, chest RT ages 10\u201330)",
         "Every 6\u201312 months",
         "Per oncology / survivorship plan",
         "Detect breast changes"],
        ["Lung function tests (PFTs)",
         "Ask your team",
         "If you got bleomycin, chest RT, or a transplant",
         "One-time lung test; repeat only if needed"],
        ["Skin exam (in RT field)",
         "Annual",
         "Ongoing",
         "Monitor for secondary skin cancer"],
    ]
    story.append(table_simple(
        ["What", "Frequency", "Timing / Who Needs It", "Why"],
        screening_data,
        col_widths=[1.6*inch, 1.3*inch, 1.8*inch, 2.0*inch],
    ))

    # ── RECOMMENDED PRODUCTS ─────────────────────────────────
    story.append(spacer(8))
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
        ("TOPPADDING",  (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING",(0, 0),(-1, -1), 3.5),
    ]))
    story.append(prod_table)
    story.append(spacer(6))
    story.append(callout("Most recommended follow-up care (such as blood tests and risk-based heart or breast imaging) is covered by insurance. Reach out to financial counseling "
                         "if cost is a barrier."))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    _org_sub = " \u2014 ".join(p for p in [esc("institution"), esc("specialty")] if p)
    if _org_sub:
        story.append(sub(_org_sub))
    if cfg.get("address_1"):
        story.append(body(esc("address_1")))
        story.append(spacer(4))
    if cfg.get("address_2"):
        story.append(body(esc("address_2")))
        story.append(spacer(4))

    story.append(sub("Phone"))
    if cfg.get("phone"):
        story.append(bold(f"Phone: {esc('phone')}"))
    else:
        story.append(bold("Your care team phone: ___________________________"))
    story.append(spacer(6))
    story.append(bold("If you are experiencing a life-threatening emergency, call 911."))
    story.append(spacer(8))
    story.append(hr())
    _loc = " \u2014 ".join(p for p in [esc("institution"), esc("locations")] if p)
    _closing_lines = [p for p in [
        f"<b>{esc('doctor_name')}</b>" if cfg.get("doctor_name") else "",
        esc("specialty"),
        _loc,
        f"Document Version {esc('version')}  |  {esc('version_date')}",
    ] if p]
    story.append(Paragraph("<br/>".join(_closing_lines),
                            ParagraphStyle("closing", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=9, leading=13,
                                           textColor=GRAY_MED)))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("lymphoma")))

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
