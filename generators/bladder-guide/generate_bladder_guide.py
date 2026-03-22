#!/usr/bin/env python3
"""
Bladder Cancer Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF guide.
Customizable: doctor name, institution, contact info, version date.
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
                        "Bladder Radiotherapy \u2014 Supportive Care Guide")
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
    story.append(Paragraph("Bladder Radiotherapy", ST["cover_title"]))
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
    story.append(Paragraph("Evidence-based protocols from BC2001, BCON, EAU 2025, NCCN, and clinical practice guidelines",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Your Treatment"))
    story.append(body("You have been diagnosed with bladder cancer. Your treatment is <b>trimodality therapy: "
                      "transurethral resection (TURBT) plus concurrent chemoradiation</b>. This is a bladder-sparing "
                      "approach designated as <b>NCCN category 1</b> (highest level of evidence and consensus). "
                      "It allows you to <b>keep your bladder</b> while achieving cure rates comparable to "
                      "radical surgery in properly selected patients."))
    story.append(spacer(6))

    story.append(body("Your treatment regimen: <b>55 Gy in 20 fractions over 4 weeks</b> (hypofractionated RT, now "
                      "standard per BC2001/BCON meta-analysis) <b>plus concurrent chemotherapy</b> (usually cisplatin-based). "
                      "This combination attacks cancer from two angles simultaneously."))
    story.append(spacer(6))

    story.append(body("<b>What to expect:</b> 5-year bladder preservation rates are <b>60\u201390%</b> with this approach, "
                      "and long-term survival outcomes are <b>comparable to radical cystectomy</b> in properly selected patients. "
                      "Side effects are cumulative, peak in weeks 3\u20134 of treatment, and <b>most resolve completely within "
                      "6\u201312 weeks post-RT</b>."))
    story.append(spacer(6))

    story.append(callout("<b>Core message:</b> This is not surgery. You will recover your bladder function. "
                         "This guide tells you exactly what to expect and how to manage each side effect."))

    # ── TIMELINE ─────────────────────────────────────────────
    story.append(section("Your Treatment Timeline"))
    story.append(body("Most patients follow this symptom pattern. Your experience may vary, but this gives "
                      "you a roadmap:"))
    story.append(spacer(4))

    timeline_data = [
        ["The Setup\n(Week 1)",
         "Minimal urinary symptoms. Mild or no bowel changes. Start bladder diary now. Begin pelvic floor "
         "exercises today\u2014this is the best time to prevent incontinence later."],
        ["The Ramp Up\n(Weeks 2\u20133)",
         "Urinary frequency increases (8\u201312x/day). Mild urgency. Dysuria (burning with void) mild. "
         "Diarrhea may begin. Early fatigue. Skin erythema (redness) in pelvic area."],
        ["The Peak\n(Weeks 3\u20134)",
         "Urgency, frequency, and dysuria are strongest. Nocturia common (waking 3\u20135x/night). "
         "Hematuria possible (pink to red urine). Bowel symptoms peak\u2014diarrhea 2\u20136x/day, tenesmus. "
         "Fatigue significant. This is the hardest week\u2014we have medications to help."],
        ["The Recovery\n(2\u20138 weeks post-RT)",
         "Urinary symptoms gradually improve. Frequency decreases, urgency subsides, dysuria resolves. "
         "Bowel symptoms improve rapidly (within 2 weeks). Fatigue persists but steadily improves. "
         "Most acute effects resolved by 6\u201312 weeks."],
    ]
    story.append(table_green(
        ["Phase", "What Happens"],
        timeline_data,
        col_widths=[1.3*inch, 5.4*inch],
    ))

    # ── GOLDEN RULES ───────────────────────────────────────────
    story.append(section("The Golden Rules"))
    story.append(body("These four principles protect your bladder function and manage side effects:"))
    story.append(spacer(6))

    rules = [
        ("1. Track Your Bladder with a Diary",
         "<b>Void regularly every 2\u20133 hours.</b> Do not hold urine for prolonged periods\u2014this "
         "increases pressure and irritation. Keep a bladder diary (voiding times, volumes, episodes of "
         "incontinence). This data guides our treatment adjustments and reveals patterns. <b>Bladder training "
         "during RT preserves long-term function.</b>"),
        ("2. Stay Ahead of Urinary Symptoms",
         "Take medications on schedule; do not wait until urgency is unbearable. Phenazopyridine (200 mg "
         "three times daily, max 2 days; causes orange urine), oxybutynin (5\u201310 mg TID), and tamsulosin "
         "(0.4\u20130.8 mg daily) are all available. <b>Tell us immediately if symptoms are uncontrolled.</b>"),
        ("3. Hydrate Smart",
         "<b>Drink 1.5\u20132 liters of water daily</b> to dilute urine and reduce irritation. Taper water "
         "intake after 6 PM to minimize nocturia. <b>Absolutely avoid:</b> coffee, citrus juice, alcohol, "
         "carbonated drinks, and spicy foods\u2014all irritate the bladder. Switch to water, milk, herbal tea."),
        ("4. Protect Your Pelvic Floor",
         "<b>Kegel exercises 3 times daily starting now.</b> These are the #1 thing preserving long-term "
         "continence. We strongly recommend a pelvic floor PT referral. Exercises are free, proven, "
         "and essential."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))

    # ── SECTION 1: URINARY SYMPTOMS ──────────────────────────
    story.append(section("1. Managing Urinary Symptoms"))
    story.append(body("Urinary toxicity is the primary side effect of bladder RT. Here is how to manage each symptom:"))
    story.append(spacer(4))

    story.append(sub("Frequency & Urgency"))
    story.append(body("You will urinate far more often than usual, sometimes 15\u201320x/day during peak weeks. "
                      "Urgency (sudden, hard-to-control need to go) is the most bothersome symptom for most patients."))
    story.append(bullet("<b>Bladder training:</b> Void on a timed schedule (every 2\u20133 hours), not on demand. "
                        "This retrains your bladder. Gradually extend the interval by 15\u201330 min."))
    story.append(bullet("<b>Medications:</b> Oxybutynin (5\u201310 mg 3x/day) reduces bladder spasms and urgency. "
                        "Tamsulosin (0.4\u20130.8 mg daily) improves urine flow."))
    story.append(bullet("<b>Fluid management:</b> Sip water throughout the day rather than drinking large amounts "
                        "at once. Avoid caffeine and alcohol."))
    story.append(spacer(4))

    story.append(sub("Dysuria (Burning with Urination)"))
    story.append(body("This is radiation cystitis\u2014the bladder lining is inflamed. Peaks weeks 3\u20134."))
    story.append(bullet("<b>Phenazopyridine (Azo):</b> 200 mg three times daily for up to 2 days. "
                        "Turns urine orange/red (normal). Do NOT use beyond 2 consecutive days."))
    story.append(bullet("<b>Sitz baths:</b> Warm (not hot) 15\u201320 min, 2\u20134x/day. Adds ~$5/month for Epsom salts."))
    story.append(bullet("<b>Hydration:</b> Counterintuitive, but dilute urine irritates less than concentrated."))
    story.append(spacer(4))

    story.append(sub("Hematuria (Blood in Urine)"))
    story.append(body("Some pink/reddish tinge is <b>normal and expected</b> during weeks 2\u20134. "
                      "The bladder lining is breaking down."))
    story.append(bullet("<b>Expect:</b> Blood clots in 5\u201310% of patients. Alarm bells: heavy bleeding, "
                        "large clots blocking urine flow, dizziness, or shortness of breath."))
    story.append(bullet("<b>Call immediately if:</b> You cannot urinate due to clots, bleeding is heavy/continuous, "
                        "or you feel faint."))
    story.append(spacer(4))

    story.append(sub("Incontinence"))
    story.append(body("Stress (leakage with cough/sneeze) or urge (sudden leakage) incontinence affects 20\u201330% "
                      "during peak treatment. Good news: <b>pelvic floor exercises prevent most of this.</b>"))
    story.append(bullet("<b>Pads:</b> Use absorbent pads (Depend/Tena, ~$15 for 30-count). Not weakness\u2014protection."))
    story.append(bullet("<b>Pelvic floor exercises:</b> 10\u201320 Kegels, three times daily. Hold each contraction 3\u20135 sec."))
    story.append(bullet("<b>Pelvic floor PT:</b> Highly recommended. Ask for referral. Shows dramatic improvement."))

    # ── SECTION 2: BLADDER HEALTH & PELVIC FLOOR ──────────────
    story.append(section("2. Bladder Health & Pelvic Floor Exercises"))

    story.append(sub("Keeping a Bladder Diary"))
    story.append(body("Track this information for 3\u20135 days. Bring to your appointments:"))
    story.append(bullet("<b>Void times:</b> Exact time of each urination"))
    story.append(bullet("<b>Volumes:</b> Estimate (e.g., \u201cfilled bladder, full stream\u201d vs. \u201csmall void\u201d)"))
    story.append(bullet("<b>Incontinence episodes:</b> Time, amount, trigger (cough, urgency, etc.)"))
    story.append(bullet("<b>Symptoms:</b> Dysuria, urgency level (1\u201310 scale), nocturia (number of nighttime voids)"))
    story.append(spacer(4))

    story.append(sub("Bladder Training Technique"))
    story.append(body("The goal: retrain your bladder to hold more volume and reduce frequency."))
    story.append(numbered(1, "<b>Start now:</b> Void on a strict schedule (e.g., 8 AM, 10 AM, 12 PM, etc.) "
                              "every 2 hours."))
    story.append(numbered(2, "<b>Suppress urgency:</b> If you feel urgency between voids, sit down and use "
                              "pelvic floor contractions (Kegels) to delay. Wait 15 min if possible."))
    story.append(numbered(3, "<b>Gradually extend:</b> Every 3\u20135 days, add 15\u201330 minutes to the interval. "
                              "Goal: 3\u20134 hours between voids (normal is 4\u20136 hours)."))
    story.append(numbered(4, "<b>Post-RT:</b> Continue for 3\u20136 months. Conditioning helps maintain gains."))
    story.append(spacer(4))

    story.append(sub("Kegel Exercise Technique"))
    story.append(body("The correct technique:"))
    story.append(numbered(1, "<b>Identify the muscles:</b> Next time you urinate, try to stop the stream midway. "
                              "Those are your pelvic floor muscles. (Do this once to identify; do not make a habit of "
                              "stopping mid-stream.)"))
    story.append(numbered(2, "<b>Contraction:</b> Tighten those muscles as if you\u2019re stopping urine flow. "
                              "Hold for 3\u20135 seconds."))
    story.append(numbered(3, "<b>Relax:</b> Release completely for 3\u20135 seconds."))
    story.append(numbered(4, "<b>Repetition:</b> Do 10\u201320 contractions, three times daily (morning, afternoon, "
                              "evening). Every day, for life."))
    story.append(spacer(4))

    story.append(callout("<b>Pro tip:</b> Do Kegels during routine activities\u2014brushing teeth, driving, "
                         "watching TV. Free, invisible, effective."))
    story.append(spacer(4))

    story.append(sub("Pelvic Floor Physical Therapy"))
    story.append(body("A specialized PT can teach advanced techniques, biofeedback, and personalized exercise progressions. "
                      "<b>Ask for a referral.</b> Insurance usually covers it. Outcomes are excellent: 60\u201380% report "
                      "significant improvement in incontinence."))
    story.append(spacer(4))

    story.append(sub("Cranberry for UTI Prevention"))
    story.append(body("Radiation-exposed bladders are at higher risk for UTI. Cranberry is <b>not a myth</b>: "
                      "a 2023 Cochrane review found a <b>53% reduction in UTI risk</b> among RT patients taking cranberry."))
    story.append(bullet("<b>Dosing:</b> 12 oz fresh juice daily OR cranberry supplement (400\u2013500 mg PAC/proanthocyanidins). "
                        "Equivalent brands: Ocean Spray juice, Nature\u2019s Bounty/Natrol supplements."))
    story.append(bullet("<b>Cost:</b> ~$10\u201330/month. Worthwhile investment."))
    story.append(bullet("<b>Note:</b> Does NOT treat active UTI; it is preventive. Also avoid in patients on warfarin."))

    # ── SECTION 3: BOWEL CARE ────────────────────────────────
    story.append(section("3. Bowel & Rectal Care"))
    story.append(body("40\u201370% of bladder RT patients experience diarrhea, usually in weeks 3\u20134. "
                      "Excellent management strategies exist."))
    story.append(spacer(4))

    story.append(sub("Diet During Treatment"))
    story.append(body("<b>Low-residue diet minimizes diarrhea.</b> Avoid high-fiber, dairy, fatty/fried, and spicy foods."))
    story.append(bold("Recommended foods:"))
    story.append(bullet("White rice, white bread, pasta (carbs are safe)"))
    story.append(bullet("Lean proteins: chicken breast (no skin), fish, turkey, egg whites"))
    story.append(bullet("Cooked vegetables WITHOUT skin: carrots, zucchini, green beans"))
    story.append(bullet("Fruits: bananas, applesauce, canned peaches (no fiber), melon"))
    story.append(bullet("Dairy: low-fat yogurt (if tolerated), milk alternatives like almond milk"))
    story.append(spacer(4))
    story.append(bold("Absolutely avoid:"))
    story.append(bullet("High-fiber: whole wheat, bran, beans, legumes, nuts, seeds, popcorn"))
    story.append(bullet("Dairy: whole milk, cheese, cream, ice cream (increases diarrhea)"))
    story.append(bullet("Fatty/fried: burgers, fries, fried chicken, bacon, sausage"))
    story.append(bullet("Spicy: anything with hot sauce, curry, chili peppers"))
    story.append(bullet("Alcohol, coffee, carbonated drinks (irritate bowel and bladder)"))
    story.append(spacer(4))

    story.append(sub("Loperamide (Imodium)"))
    story.append(body("Very effective for diarrhea from RT."))
    story.append(bullet("<b>Dosing:</b> 2 mg tablet after each loose stool. Maximum 16 mg/day. Available OTC (~$8/box)."))
    story.append(bullet("<b>When to use:</b> After loose stools occur, not preventive. Works within 30 min."))
    story.append(bullet("<b>When to STOP:</b> If fever, abdominal pain, or mucus/blood in stool develops\u2014may indicate "
                        "colitis or infection."))
    story.append(spacer(4))

    story.append(sub("Probiotics"))
    story.append(body("Emerging evidence supports Lactobacillus-based probiotics in pelvic RT. A meta-analysis found "
                      "reduced diarrhea incidence and severity. Commonly recommended: Culturelle, Align, Florastor. "
                      "Cost: ~$25/month."))
    story.append(spacer(4))

    story.append(sub("Hydration"))
    story.append(body("Diarrhea causes fluid loss. Drink <b>2\u20133 liters/day</b> of water, herbal tea, or electrolyte "
                      "solutions (Gatorade, Pedialyte). Avoid sports drinks (high sugar)."))
    story.append(spacer(4))

    story.append(sub("Tenesmus & Rectal Bleeding"))
    story.append(body("Tenesmus (painful feeling of wanting to defecate even though bowel is empty) and mild "
                      "rectal bleeding (bright red) are expected and usually resolve by 1\u20132 weeks post-RT."))
    story.append(bullet("<b>Red flag:</b> Heavy continuous bleeding, blood clots, or fever. Call immediately."))

    # ── SECTION 4: SKIN CARE ─────────────────────────────────
    story.append(section("4. Pelvic Skin Care"))
    story.append(body("Radiation therapy can cause skin erythema (redness) and breakdown in the pelvic/groin area, "
                      "especially with concurrent moisture from incontinence."))
    story.append(spacer(4))

    story.append(sub("Daily Skin Care Routine"))
    story.append(numbered(1, "<b>Gentle wash:</b> Once daily with fragrance-free soap (Cetaphil, CeraVe). "
                              "Pat dry gently, do NOT rub."))
    story.append(numbered(2, "<b>Moisturize 2\u20133x daily:</b> Apply moisturizer to pelvic/groin area while skin is "
                              "still slightly damp. Use Aquaphor, CeraVe, or Eucerin (~$12 each)."))
    story.append(numbered(3, "<b>Clothing:</b> Loose cotton underwear. Avoid thongs, tight pants, nylon. Change damp "
                              "pads immediately to prevent moisture-related breakdown."))
    story.append(numbered(4, "<b>Calmoseptine barrier cream:</b> If skin is weeping or breaking down from incontinence, "
                              "apply Calmoseptine (~$12) as a moisture barrier before moisturizer. Forms a protective seal."))
    story.append(spacer(4))

    story.append(sub("If Skin Breaks Down"))
    story.append(body("<b>Tell your nurse immediately.</b> Do not assume it will resolve on its own. We have topical "
                      "treatments (barrier creams, hydrocolloid pads, etc.) to prevent infection and speed healing."))

    # ── SECTION 5: CONCURRENT CHEMOTHERAPY ───────────────────
    story.append(section("5. Managing Concurrent Chemotherapy"))
    story.append(body("Your RT is combined with chemotherapy to maximize cancer kill. Cisplatin is most common. "
                      "Chemo adds its own side effects:"))
    story.append(spacer(4))

    story.append(sub("Cisplatin-Based Chemotherapy"))
    story.append(body("Standard regimen: 40 mg/m\u00b2 weekly for 5 weeks (total ~200 mg/m\u00b2) concurrent with RT."))
    story.append(bold("Key management points:"))
    story.append(bullet("<b>Hydration:</b> CRITICAL. Drink 2\u20133 liters of water on chemo days and the day after. "
                        "Cisplatin is toxic to kidneys; dilute urine protects them."))
    story.append(bullet("<b>Kidney function monitoring:</b> Weekly creatinine, BUN, and electrolytes. If kidney function "
                        "declines, cisplatin may need to be skipped or dose-reduced."))
    story.append(bullet("<b>Hearing loss:</b> Cisplatin is ototoxic. Ask about audiometry baseline. Report any new tinnitus "
                        "or hearing loss."))
    story.append(bullet("<b>Peripheral neuropathy:</b> Cisplatin causes numbness/tingling in hands/feet. Usually reversible "
                        "post-RT. Report to team."))
    story.append(bullet("<b>Nausea prevention:</b> Ondansetron (Zofran) + dexamethasone prescribed before chemo. Take as "
                        "directed. Eat light meals, avoid smells that trigger nausea."))
    story.append(spacer(4))

    story.append(sub("Alternative Regimens"))
    story.append(body("Some patients receive gemcitabine, 5-FU, or mitomycin-C instead of cisplatin. Each has different "
                      "side effects (blood count drops, GI toxicity). Ask your team which regimen you are receiving and "
                      "for specific management."))

    # ── SECTION 6: SEXUAL HEALTH ─────────────────────────────
    story.append(section("6. Sexual Health"))
    story.append(body("Pelvic RT affects sexual function in both men and women. These effects are manageable and often "
                      "reversible."))
    story.append(spacer(4))

    story.append(sub("For Men: Erectile Dysfunction"))
    story.append(body("ED affects 30\u201360% of men at 2+ years post-RT, depending on dose and age. The good news: "
                      "multiple effective treatments exist."))
    story.append(bullet("<b>PDE5 inhibitors:</b> Sildenafil (Viagra, 50\u2013100 mg) or tadalafil (Cialis, 10\u201320 mg). "
                        "Work by enhancing blood flow. Take before activity. Cost: ~$1\u20135/pill via generic."))
    story.append(bullet("<b>Vacuum erection devices (penis pump):</b> Mechanical alternative. 70\u201380% success rate. "
                        "Cost: $50\u2013150 (one-time). No ongoing meds needed."))
    story.append(bullet("<b>Pelvic floor PT:</b> Helps ED by strengthening the muscles that trap blood in the penis. "
                        "Often used alongside PDE5 inhibitors."))
    story.append(bullet("<b>Penile injections:</b> Alprostadil (Caverject). Second-line option if oral meds fail."))
    story.append(spacer(4))

    story.append(sub("For Men: Fertility & Sperm Banking"))
    story.append(body("Cisplatin is toxic to sperm production. If fertility is important, <b>ask about sperm banking "
                      "BEFORE treatment starts.</b> Cost: ~$500 upfront + $200\u2013300/year storage."))
    story.append(spacer(4))

    story.append(sub("For Women: Vaginal Dryness & Stenosis"))
    story.append(body("Pelvic RT causes vaginal dryness (40\u201350%) and, over time, vaginal stenosis (narrowing/shortening). "
                      "<b>These are preventable with early intervention.</b>"))
    story.append(bullet("<b>Vaginal dilators:</b> Start 2\u20133x/week during RT and continue lifelong. Prevents stenosis. "
                        "Dilator sets: $50\u2013150. Proven by ASTRO 2023 guideline."))
    story.append(bullet("<b>Vaginal moisturizers:</b> For dryness. Hyalo Gyn, Replens (~$20, lasts ~12 weeks). "
                        "Apply 2\u20133x/week."))
    story.append(bullet("<b>Lubricants for sexual activity:</b> Water-based (Astroglide, KY Jelly) or silicone-based "
                        "(more durable). Cost: ~$10/bottle. Use with every sexual encounter."))
    story.append(bullet("<b>Topical estrogen:</b> If vaginal atrophy is severe and systemic HRT is not appropriate, "
                        "vaginal estrogen (estradiol cream, Vagifem) can help. Prescription."))
    story.append(bullet("<b>Pelvic floor PT:</b> Addresses pelvic pain, dyspareunia (painful sex), and improves "
                        "overall pelvic function."))
    story.append(spacer(4))

    story.append(sub("Emotional & Relationship Impact"))
    story.append(body("Sexual side effects can be psychologically distressing. <b>Talk to your oncology social worker.</b> "
                      "Counseling, couples therapy, and support groups all help. Your partner should know what to expect "
                      "and that these changes do NOT mean you are \u201cless\u201d\u2014only different temporarily."))

    # ── SECTION 7: FATIGUE & EXERCISE ───────────────────────
    story.append(section("7. Managing Fatigue & Staying Active"))
    story.append(body("50\u201380% of RT patients experience fatigue, which is cumulative and peaks mid-to-late treatment. "
                      "This is <b>not laziness</b>\u2014it is a real side effect from radiation and chemo."))
    story.append(spacer(4))

    story.append(sub("Understanding Fatigue"))
    story.append(body("Your body is using enormous energy to repair radiation-damaged tissues. Sleep more, rest when "
                      "needed, and do not feel guilty."))
    story.append(spacer(4))

    story.append(sub("Exercise During Treatment"))
    story.append(body("Walking 30 minutes, 3 times per week is proven to <b>reduce fatigue, preserve muscle, improve "
                      "mood, and maintain bowel/bladder function.</b> Any movement is better than none."))
    story.append(bullet("<b>Start now:</b> Even 10 min of walking counts."))
    story.append(bullet("<b>Pacing:</b> Alternate activity with rest. Some days you will have more energy than others; "
                        "that is normal."))
    story.append(bullet("<b>What to avoid:</b> New strenuous sports during RT. Gentle movement (walking, yoga, tai chi) is "
                        "ideal."))
    story.append(spacer(4))

    story.append(sub("Sleep, Nutrition & Hydration"))
    story.append(body("All three are critical:"))
    story.append(bullet("<b>Sleep:</b> Aim for 8\u20139 hours nightly. Take short naps if needed."))
    story.append(bullet("<b>Nutrition:</b> Eat protein at every meal (chicken, fish, eggs, beans). Adequate protein helps "
                        "tissue repair. Consider nutritionist referral."))
    story.append(bullet("<b>Hydration:</b> 2\u20133 liters water daily (scaled back after 6 PM for nocturia)."))

    # ── SECTION 8: FOLLOW-UP & SURVEILLANCE ──────────────────
    story.append(section("8. Follow-Up & Long-Term Surveillance"))
    story.append(body("Regular follow-up is critical to detect any recurrence early and monitor for late effects."))
    story.append(spacer(4))

    story.append(sub("Cystoscopy Schedule"))
    story.append(body("<b>Surveillance cystoscopy is mandatory and non-negotiable.</b> Standard schedule: 3 months, "
                      "6 months, 12 months post-treatment, then annually for at least 5 years (many centers continue "
                      "indefinitely). This camera examination checks for recurrence and assesses bladder healing. "
                      "Missing scheduled cystoscopies risks late detection of recurrence."))
    story.append(bullet("<b>Expected finding at 3 months:</b> Complete response (no visible tumor) in 80\u2013100% of "
                        "patients. If present, biopsy guides next steps."))
    story.append(bullet("<b>What to expect:</b> Outpatient procedure, mild dysuria for 24\u201348 hours afterward. Some blood "
                        "in urine (clears within 24\u201348h) is normal."))
    story.append(bullet("<b>Salvage cystectomy:</b> Reported rates range from 3\u201315% at 5 years depending on "
                        "initial tumor characteristics and response. The majority of patients keep their bladders "
                        "long-term. If needed, salvage surgery remains curative in most cases."))
    story.append(spacer(4))

    story.append(sub("Why Follow-Up Matters"))
    story.append(body("Early detection of recurrence (if it happens) improves outcomes dramatically. In 95%+ of patients, "
                      "the bladder remains cancer-free. You earned this with your treatment."))

    # ── SECTION 9: IMMUNOTHERAPY (if applicable) ──────────────
    story.append(section("9. Emerging: Pembrolizumab + Chemoradiation"))
    story.append(body("Checkpoint immunotherapy (pembrolizumab) combined with chemoradiation is showing promise in "
                      "<b>phase II clinical trials</b> (not yet standard of care). The ANZUP IMMUNOPRESERVE pilot "
                      "reported 88% complete response at cystoscopy and 87% locoregional control at 2 years. "
                      "Larger randomized trials are needed before this becomes routine practice."))
    story.append(spacer(4))
    story.append(body("<b>Ask your team:</b> Are you eligible for an immunotherapy trial? This may become standard of care "
                      "soon."))

    # ── SECTION 10: LATE EFFECTS ────────────────────────────
    story.append(section("10. Late Effects: 6+ Months Post-RT"))
    story.append(body("Most acute side effects resolve by 6\u201312 weeks. A small percentage of patients develop chronic "
                      "complications (5\u201320% depending on dose and individual factors):"))
    story.append(spacer(4))

    story.append(sub("Contracted Bladder"))
    story.append(body("The bladder capacity shrinks (5\u201320% of patients). This can be managed with hydration, "
                      "anticholinergics, and pelvic floor PT. Rarely requires intervention."))
    story.append(spacer(4))

    story.append(sub("Chronic Hematuria (5\u201310%)"))
    story.append(body("Persistent low-level blood in urine post-RT. Harmless in most cases. Severe bleeding is rare "
                      "and can be treated with hyperbaric oxygen therapy (60\u201380% response rate)."))
    story.append(spacer(4))

    story.append(sub("Radiation Cystitis"))
    story.append(body("Chronic irritative symptoms in a minority. Management: bladder instillations (hyaluronic acid, "
                      "chondroitin), hyperbaric oxygen, or rarely, surgical interventions."))
    story.append(spacer(4))

    story.append(sub("Ureteral Stricture (1\u20133%)"))
    story.append(body("Radiation can scar the ureters (tubes carrying urine from kidneys). Usually asymptomatic and found "
                      "on imaging. Treat only if causing obstruction."))
    story.append(spacer(4))

    story.append(sub("Lifelong Pelvic Floor & Bladder Training"))
    story.append(body("Continue Kegel exercises and bladder training indefinitely. This is THE key to long-term continence. "
                      "One study: patients who maintained pelvic floor exercises had 95% continence at 5 years vs. 70% in "
                      "those who stopped."))

    # ── RED FLAGS ────────────────────────────────────────────
    story.append(PageBreak())
    story.append(section("When to Call Your Care Team"))
    story.append(bold("Contact us immediately if you experience:"))
    story.append(spacer(4))

    red_flags = [
        ["Fever over 100.4°F",                 "May indicate urinary tract or systemic infection"],
        ["Heavy blood in urine with clots",    "Needs immediate evaluation; may require imaging/cystoscopy"],
        ["Unable to urinate",                  "Urinary retention emergency; may need catheter"],
        ["Severe abdominal/pelvic pain",       "Multiple possible causes; needs urgent assessment"],
        ["Uncontrolled diarrhea (>6x/day)",    "Risk of dehydration; needs medication adjustment"],
        ["Signs of kidney problems",           "Decreased urine output, leg swelling, shortness of breath\u2014chemo toxicity risk"],
        ["New/worsening incontinence",         "Treatment option available (medication, PT, scheduling)"],
        ["Persistent hematuria post-RT",       "Needs follow-up imaging and possibly hyperbaric oxygen"],
    ]
    rf_table = Table(
        [[Paragraph("Warning Sign", ST["red_flag_header"]),
          Paragraph("What It Means", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]), Paragraph(w, ST["table_cell"])]
         for s, w in red_flags],
        colWidths=[2.2*inch, 4.5*inch],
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

    # ── RECOMMENDED PRODUCTS ─────────────────────────────────
    story.append(spacer(12))
    story.append(section("Recommended Products"))
    story.append(body("Below are commonly recommended products with estimated costs. These are suggestions, not "
                      "endorsements\u2014equivalent brands work equally well."))
    story.append(spacer(4))

    products = [
        ["Urinary",      "Phenazopyridine (Azo, standard)",     "~$8"],
        ["Urinary",      "Incontinence pads (Depend/Tena, 30-ct)", "~$15"],
        ["Urinary",      "Cranberry supplement (Natrol/Nature\u2019s Bounty, 500mg)", "~$15"],
        ["Urinary",      "Oxybutynin (generic, 30-ct)",         "Rx"],
        ["Urinary",      "Tamsulosin (generic, 30-ct)",         "Rx"],
        ["Bowel",        "Loperamide (Imodium, generic)",       "~$8"],
        ["Bowel",        "Probiotic (Culturelle/Align)",        "~$25"],
        ["Skin",         "Aquaphor healing ointment",           "~$12"],
        ["Skin",         "Calmoseptine moisture barrier",       "~$12"],
        ["Skin",         "CeraVe moisturizing cream",           "~$15"],
        ["Sexual (M)",   "Sildenafil/Viagra generic (30-ct)",   "~$1\u20135 each Rx"],
        ["Sexual (M)",   "Vacuum erection device",              "~$50\u2013150"],
        ["Sexual (F)",   "Vaginal dilator set",                 "~$50\u2013150"],
        ["Sexual (F)",   "Vaginal moisturizer (Replens)",       "~$20"],
        ["Sexual (F)",   "Lubricant (Astroglide, 2.3oz)",       "~$10"],
        ["General",      "Bladder diary notebook",              "~$5"],
        ["General",      "Pelvic floor PT (check insurance)",   "Usually covered"],
    ]
    prod_table = Table(
        [[Paragraph("Category", ST["table_header"]),
          Paragraph("Product", ST["table_header"]),
          Paragraph("Est. Cost", ST["table_header"])]] +
        [[Paragraph(cat, ST["table_cell_bold"]),
          Paragraph(prod, ST["table_cell"]),
          Paragraph(cost, ST["table_cell"])]
         for cat, prod, cost in products],
        colWidths=[0.9*inch, 3.6*inch, 1.2*inch],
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
    story.append(callout("Prescription medications (oxybutynin, tamsulosin, sildenafil, topical estrogen) "
                         "will be sent to your pharmacy by your care team."))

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
        title="Bladder Radiotherapy \u2014 Supportive Care Guide",
        author=cfg["doctor_name"],
        subject="Patient Bladder Radiotherapy Guide",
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
    parser = argparse.ArgumentParser(description="Generate Bladder Cancer Radiotherapy Guide PDF")
    parser.add_argument("-o", "--output", default="Bladder_Radiotherapy_Guide.pdf")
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
