#!/usr/bin/env python3
"""
Lung Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF from the v1.0 guide content.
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
                        "Lung Radiotherapy \u2014 Supportive Care Guide")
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
    story.append(Spacer(1, 1.4 * inch))
    story.append(Paragraph("YOUR TREATMENT", ST["cover_title"]))
    story.append(Paragraph("TOOLKIT", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Lung Radiotherapy", ST["cover_sub"]))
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
    story.append(Paragraph("Evidence-based protocols from ESTRO, NCCN, MSK, "
                            "PACIFIC trial (durvalumab), and clinical practice guidelines",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Week 1"))
    opening = ("You are about to start a challenging but survivable journey. "
               "Lung radiotherapy is typically <b>6\u20137 weeks (30\u201333 fractions)</b> for definitive treatment, "
               "or 5 weeks for adjuvant therapy. Many patients also receive <b>concurrent chemotherapy</b> "
               "(cisplatin/etoposide or carboplatin/paclitaxel) and/or consolidation immunotherapy (durvalumab). "
               "The side effects are <b>cumulative</b> \u2014 they start slowly and build over weeks, "
               "often peaking <i>after</i> treatment ends before improving.")
    story.append(body(opening))
    story.append(body("This guide contains evidence-based protocols to protect your lungs, manage side effects, "
                      "and keep you as healthy as possible during and after treatment. "
                      "<b>Read it. Follow it. Ask questions.</b>"))
    story.append(spacer(6))

    # Timeline table
    story.append(sub("The Treatment Timeline"))
    timeline_data = [
        ["The Setup",    "1\u20132",       "Minimal symptoms. Start preventive routines NOW. Breathing may feel slightly restricted."],
        ["The Ramp Up",  "3\u20134",       "Cough begins. Swallowing may feel tender. Fatigue increases."],
        ["The Peak",     "5\u20137",       "Esophagitis is strongest. Cough worsens. Fatigue is profound."],
        ["The Recovery", "2\u20134 post-RT", "Side effects often WORST here, then slowly improve over weeks\u2013months."],
    ]
    story.append(table_simple(
        ["Phase", "Weeks", "What to Expect"],
        timeline_data,
        col_widths=[1.4*inch, 1.0*inch, 4.3*inch],
    ))
    story.append(spacer(10))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(section("The Golden Rules"))

    rules = [
        ("1. Stop Smoking NOW \u2014 Immediately",
         "Smoking during lung RT dramatically reduces your cure rate by 30\u201350% and worsens every side effect. "
         "If you are still smoking: <b>tell us today.</b> We have cessation resources (nicotine replacement, "
         "Chantix, Wellbutrin, counseling). It is never too late to quit. Every cigarette NOT smoked helps."),
        ("2. Watch for Pneumonitis \u2014 The Big One",
         "Pneumonitis (lung inflammation) occurs in 15\u201320% with chemoRT alone, and 22\u201346% with added immunotherapy. "
         "Report <b>immediately</b> if you develop new/worsening shortness of breath, new cough, low-grade fever, "
         "or fatigue out of proportion. Early detection is critical."),
        ("3. Stay Ahead of Esophagitis",
         "Radiation passes through your esophagus on the way to your lungs. Swallowing pain is expected. "
         "Start a soft diet early, take pain meds before meals, and use topical anesthetics. "
         "Unlike head & neck RT, permanent swallowing damage is uncommon."),
        ("4. Keep Moving \u2014 Even 10 Minutes Helps",
         "Walking daily (even 10 minutes) preserves lung function, reduces fatigue, and improves outcomes. "
         "Pacing is key: alternate activity with rest. Do not push through exhaustion."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))

    # ── SECTION 1: SKIN CARE ────────────────────────────────
    story.append(section("Section 1 \u2014 Skin Care"))
    story.append(body("Chest and back skin will turn pink to red during treatment. "
                      "This is temporary but requires careful daily care."))

    story.append(sub("Daily Skin Maintenance"))
    story.append(bullet("<b>Wash:</b> Lukewarm water with mild, fragrance-free soap (Dove Sensitive, Cetaphil). "
                        "Use hands only \u2014 no washcloths. Pat dry."))
    story.append(bullet("<b>Moisturize:</b> Apply liberally 2\u20133 times daily. Recommended: Aquaphor, Eucerin, "
                        "CeraVe, or Calendula cream."))
    story.append(bullet("<b>Clothing:</b> Soft, loose cotton shirts. Avoid tight bras or clothing that rubs."))
    story.append(bullet("<b>Shaving:</b> Use an electric razor only. Avoid manual razors."))
    story.append(bullet("<b>Avoid:</b> Hot water, perfume, tape, and vigorous scrubbing."))

    story.append(sub("When Skin Breaks Down"))
    story.append(body("If skin becomes raw, blistered, or weepy (usually weeks 4\u20136): "
                      "<b>Tell your nurse immediately.</b> We may prescribe silver sulfadiazine cream, "
                      "hydrogel dressings, or silicone patches."))

    story.append(sub("Long-Term Sun Protection"))
    story.append(body("Your treated chest/back skin will remain <b>permanently sun-sensitive</b>. "
                      "Use SPF 45+ sunscreen on the treated area for life, or cover with clothing."))

    # ── SECTION 2: ESOPHAGITIS ──────────────────────────────
    story.append(section("Section 2 \u2014 Esophagitis (Swallowing Pain)"))
    story.append(callout("<b>Key fact:</b> Esophagitis is the most common ACUTE side effect of chest RT. "
                          "It typically starts weeks 2\u20133, peaks weeks 4\u20136, and resolves 2\u20134 weeks post-RT. "
                          "It is TEMPORARY."))

    story.append(sub("Timeline & Symptoms"))
    story.append(bullet("<b>Weeks 2\u20133:</b> Mild throat/chest discomfort with swallowing."))
    story.append(bullet("<b>Weeks 4\u20136:</b> Sharp pain, burning sensation, difficulty swallowing solids."))
    story.append(bullet("<b>Post-RT:</b> Gradual improvement over 2\u20134 weeks."))
    story.append(spacer(4))

    story.append(sub("Dietary Modifications"))
    story.append(numbered(1, "<b>Soft, moist, bland foods:</b> Mashed potatoes, scrambled eggs, yogurt, smoothies, "
                             "scrambled beans, mac & cheese, oatmeal, cream soups, soft pasta."))
    story.append(numbered(2, "<b>Avoid irritants:</b> Dry/crunchy (chips, toast), spicy, acidic (tomato, citrus, vinegar), "
                             "very hot, and alcohol."))
    story.append(numbered(3, "<b>Cold foods feel better:</b> Smoothies, ice cream, yogurt, milkshakes often soothe better than hot food."))
    story.append(numbered(4, "<b>Small, frequent meals:</b> 6 small meals are easier than 3 large ones."))
    story.append(spacer(4))

    story.append(sub("Pain Management"))
    story.append(bold("The Pain Ladder:"))
    story.append(bullet("<b>Step 1 (Mild):</b> Tylenol 500\u20131000 mg before meals."))
    story.append(bullet("<b>Step 2 (Moderate):</b> Viscous lidocaine 2% swish (5\u201310 mL) 15 min before meals, "
                        "plus Mylanta (50:50 mix: \u201cPoor Man\u2019s Magic Mouthwash\u201d). Gabapentin 300\u2013900 mg at bedtime for burning pain."))
    story.append(bullet("<b>Step 3 (Severe):</b> Prescription opioid pain meds (liquid available). Call us if uncontrolled."))
    story.append(spacer(4))
    story.append(callout("<b>KEY PRINCIPLE:</b> Take pain meds on a SCHEDULE 15\u201330 minutes before meals, "
                          "not just when pain spikes. Chasing pain is always harder than preventing it."))

    story.append(sub("Acid Reflux Management"))
    story.append(bullet("Sit upright for 30 minutes after eating."))
    story.append(bullet("No eating within 3 hours of bedtime."))
    story.append(bullet("Avoid trigger foods (spicy, fatty, acidic)."))
    story.append(bullet("Proton pump inhibitor (omeprazole) if prescribed."))

    story.append(sub('The \u201cPoor Man\u2019s Magic Mouthwash\u201d'))
    story.append(body("If you cannot get a compounded Magic Mouthwash prescription, this simple two-ingredient version works well:"))
    story.append(bold("Recipe (equal parts):"))
    story.append(bullet("<b>Viscous Lidocaine 2%</b> (prescription) \u2014 numbs the throat"))
    story.append(bullet("<b>Mylanta or Maalox</b> (over-the-counter) \u2014 coats and soothes"))
    story.append(spacer(2))
    story.append(body("<b>How to use:</b> Mix equal amounts (e.g., 5 mL each). Swish gently for 1\u20132 minutes, "
                      "coating all sore areas. Spit (do not swallow unless directed). Use 15\u201330 minutes before meals, "
                      "up to 4\u20136 times daily."))

    # ── SECTION 3: COUGH MANAGEMENT ─────────────────────────
    story.append(section("Section 3 \u2014 Cough Management"))
    story.append(body("Radiation irritates lung tissue and airways. A dry cough is common and expected, usually starting weeks 2\u20133."))

    story.append(sub("Cough Relief Strategies"))
    story.append(numbered(1, "<b>Humidifier:</b> Cool-mist humidifier at night helps tremendously. Invest in a good one."))
    story.append(numbered(2, "<b>Honey:</b> 1 teaspoon of raw honey in warm water or herbal tea (avoid if diabetic without provider OK)."))
    story.append(numbered(3, "<b>OTC medications:</b> Dextromethorphan (Robitussin DM, Delsym) for cough suppression."))
    story.append(numbered(4, "<b>Prescription options:</b> Benzonatate (Tessalon Perles) numbs the cough reflex. "
                             "For severe cases, codeine-based cough syrup."))
    story.append(numbered(5, "<b>Sleep position:</b> Elevate head of bed with 1\u20132 pillows to reduce coughing at night."))
    story.append(numbered(6, "<b>Avoid triggers:</b> Smoke, dust, strong fumes, dry air."))
    story.append(spacer(4))

    story.append(callout("<b>ALERT:</b> NEW or WORSENING cough weeks to months AFTER treatment ends = possible PNEUMONITIS. "
                          "Call us immediately. Do NOT wait."))

    # ── SECTION 4: PNEUMONITIS ──────────────────────────────
    story.append(section("Section 4 \u2014 Pneumonitis: The Big One to Watch For"))
    story.append(body("Pneumonitis (lung inflammation) is the most important side effect to monitor. "
                      "Rates vary by treatment: <b>chemoRT alone: 15\u201320%</b>; <b>chemoRT + durvalumab: 22\u201346% in real-world data</b> (higher than clinical trial rates of ~34%). About 24% of patients on durvalumab discontinue due to pneumonitis."))

    story.append(sub("What It Is & When It Happens"))
    story.append(body("Pneumonitis develops <b>1\u20136 months AFTER treatment ends</b> (not during treatment). "
                      "It is inflammation and scarring of lung tissue triggered by radiation damage and immune response."))

    story.append(sub("Symptoms (Report Immediately If You Experience These)"))
    story.append(bullet("<b>New or worsening shortness of breath</b> \u2014 most common sign"))
    story.append(bullet("<b>New dry cough</b> (different from radiation-induced cough)"))
    story.append(bullet("<b>Low-grade fever</b> (100\u2013101\u00b0F)"))
    story.append(bullet("<b>Fatigue out of proportion</b> to activity"))
    story.append(bullet("<b>Chest discomfort or pain</b>"))
    story.append(spacer(4))

    story.append(sub("Risk Factors (Higher Risk If You Have Any)"))
    story.append(bullet("Receiving concurrent or consolidation immunotherapy (durvalumab)"))
    story.append(bullet("Larger radiation fields (e.g., both lungs or extensive mediastinal coverage)"))
    story.append(bullet("Prior lung disease (emphysema, interstitial lung disease)"))
    story.append(bullet("Currently smoking or recent smoker"))
    story.append(bullet("Older age (>70 years)"))
    story.append(spacer(4))

    story.append(callout("<b>IF YOU DEVELOP SYMPTOMS: CALL US IMMEDIATELY.</b> "
                          "We will order a CT scan and likely start you on steroids (prednisone taper). "
                          "Early treatment dramatically improves outcomes."))

    story.append(sub("Radiation vs. Immune Pneumonitis"))
    story.append(body("If you are receiving durvalumab, your team distinguishes two types of pneumonitis:"))
    story.append(bullet("<b>Radiation pneumonitis:</b> Inflammation confined to the area that received radiation. "
                        "Visible on CT scan within the radiation field."))
    story.append(bullet("<b>Immune-checkpoint pneumonitis:</b> Inflammation in BOTH lungs, often outside "
                        "the radiation field. A distinct pattern on CT scan."))
    story.append(body("The distinction matters because management differs. A multidisciplinary CT review "
                      "(radiation oncologist + pulmonologist) helps determine the subtype and best treatment approach."))
    story.append(spacer(4))

    story.append(sub("Why Follow-Up Appointments Matter"))
    story.append(body("We are watching for pneumonitis <b>even when you feel fine.</b> "
                      "This is why we see you at weeks 2, 4, 6, 8 during treatment and then regularly post-RT. "
                      "<b>Do not skip these appointments.</b>"))

    # ── SECTION 5: SHORTNESS OF BREATH ──────────────────────
    story.append(section("Section 5 \u2014 Shortness of Breath & Breathing"))
    story.append(body("Shortness of breath during lung RT is expected (from radiation effect on lungs, fatigue, "
                      "chemotherapy toxicity, and overall deconditioning)."))

    story.append(sub("Breathing Exercises"))
    story.append(numbered(1, "<b>Pursed-Lip Breathing:</b> Inhale slowly through your nose for 2 seconds. "
                             "Exhale slowly through pursed lips (like blowing a gentle whistle) for 4 seconds. "
                             "Repeat 5\u201310 times. Slows breathing, improves oxygen uptake."))
    story.append(numbered(2, "<b>Diaphragmatic Breathing:</b> Place hand on belly. Breathe deeply so your belly expands "
                             "(not chest). Hold 2\u20133 seconds. Exhale slowly. Repeat 10 times, 2\u20133 times daily."))
    story.append(spacer(4))

    story.append(sub("Energy Conservation"))
    story.append(bullet("<b>Pace yourself:</b> Alternate 10 minutes of activity with 5\u201310 minutes of rest."))
    story.append(bullet("<b>Sit for tasks:</b> Use a chair for cooking, getting dressed, showering."))
    story.append(bullet("<b>Ask for help:</b> No shame in help with stairs, heavy lifting, errands."))
    story.append(bullet("<b>Plan ahead:</b> Grocery shop on good days. Keep grab-and-go snacks ready."))

    story.append(sub("When to Call"))
    story.append(bullet("Sudden, severe shortness of breath"))
    story.append(bullet("Chest pain with breathing"))
    story.append(bullet("Coughing up blood"))
    story.append(bullet("Cannot speak in full sentences"))
    story.append(bullet("Confusion or dizziness"))

    # ── SECTION 6: FATIGUE ──────────────────────────────────
    story.append(section("Section 6 \u2014 Fatigue & Exercise"))
    story.append(body("Fatigue from lung RT can be profound. Radiation, chemotherapy, and breathing difficulty all "
                      "contribute. Fatigue is <b>NOT laziness</b> \u2014 it is a real physiologic effect."))

    story.append(sub("What Helps (Evidence-Based)"))
    story.append(numbered(1, "<b>Walking is the best medicine.</b> Even 10 minutes daily helps preserve lung function "
                             "and reduces fatigue. Start slowly, build as tolerated."))
    story.append(numbered(2, "<b>Pacing:</b> Alternate activity/rest. Plan your day. Do light tasks on bad days."))
    story.append(numbered(3, "<b>Sleep:</b> Aim for 8+ hours nightly. Elevate head if you are coughing at night."))
    story.append(numbered(4, "<b>Nutrition:</b> High protein, regular meals. Dehydration worsens fatigue."))
    story.append(numbered(5, "<b>Accept help.</b> Let family/friends bring meals, run errands, drive you to appointments."))
    story.append(spacer(4))

    story.append(sub("Pulmonary Rehabilitation"))
    story.append(body("If fatigue or shortness of breath is severe, ask your team for a referral to pulmonary rehabilitation. "
                      "Specialized PT/OT can teach breathing techniques, chest wall stretches, and safe exercise progressions."))

    # ── SECTION 7: NUTRITION ────────────────────────────────
    story.append(section("Section 7 \u2014 Nutrition & Weight"))
    story.append(body("Good nutrition fuels healing and helps you tolerate treatment. "
                      "Weight loss is common; preventing it is critical."))

    story.append(sub("The Rules"))
    story.append(numbered(1, "<b>Track weight weekly:</b> Same day, same time, same clothing. "
                             "Report any loss of 5+ pounds in a week to your care team."))
    story.append(numbered(2, "<b>Protein targets:</b> 1.0\u20131.2 g/kg body weight daily. "
                             "(For a 150-lb person: ~68\u201382 g daily.)"))
    story.append(numbered(3, "<b>If esophagitis makes eating hard:</b> <b>Boost VHC</b> (530 cal, 22g protein/8 oz) "
                             "or <b>Ensure Max Protein</b> (30g protein, 150 cal/8 oz)."))
    story.append(numbered(4, "<b>Hydration:</b> 8\u201312 cups daily minimum. "
                             "If on cisplatin chemotherapy: 3 liters (100 oz) daily on chemo days."))
    story.append(spacer(4))

    story.append(callout("<b>Pro tip:</b> Before treatment starts, spend a weekend batch-cooking and freezing "
                          "soft, high-protein meals (soups, stews, chili, smoothie packs). "
                          "You will not feel like cooking during weeks 4\u20137."))

    # ── SECTION 8: SMOKING CESSATION ────────────────────────
    story.append(section("Section 8 \u2014 Smoking Cessation (CRITICAL)"))
    story.append(body("Smoking during lung RT is <b>the single worst thing</b> you can do."))

    story.append(sub("Why Smoking During RT Is Catastrophic"))
    story.append(bullet("<b>Reduces cure rates by 30\u201350%</b> \u2014 dramatic impact"))
    story.append(bullet("<b>Worsens esophagitis, cough, pneumonitis</b> \u2014 more complications"))
    story.append(bullet("<b>Increases risk of second cancers</b>"))
    story.append(bullet("<b>Impairs wound/tissue healing</b>"))
    story.append(bullet("<b>Worsens fatigue and shortness of breath</b>"))
    story.append(spacer(4))

    story.append(sub("Cessation Resources (We Can Help!)"))
    story.append(bullet("<b>Nicotine replacement:</b> Patches, gum, lozenges, nasal spray"))
    story.append(bullet("<b>Chantix (varenicline):</b> Prescription medication that reduces cravings"))
    story.append(bullet("<b>Wellbutrin (bupropion):</b> Antidepressant that reduces cravings"))
    story.append(bullet("<b>Counseling:</b> Behavioral support from our social worker"))
    story.append(bullet("<b>Text programs:</b> Free text-based quit smoking support"))
    story.append(spacer(4))

    story.append(callout("<b>KEY MESSAGE: It is NEVER too late to quit.</b> "
                          "Even if you cannot quit completely, every cigarette NOT smoked helps. "
                          "Quitting even during treatment improves outcomes. "
                          "Tell us today if you need help. We have resources."))

    # ── SECTION 9: IMMUNOTHERAPY ────────────────────────────
    story.append(section("Section 9 \u2014 If You Are Receiving Durvalumab (Immunotherapy)"))
    story.append(body("Durvalumab consolidation immunotherapy after concurrent chemoradiotherapy is now standard "
                      "for stage III lung cancer. It improves survival but carries distinct risks."))

    story.append(sub("Increased Pneumonitis Risk"))
    story.append(body("Durvalumab can cause pneumonitis <b>independently</b> of radiation. "
                      "Combined risk is <b>higher than radiation alone.</b> "
                      "Be extra vigilant: report any breathing changes immediately."))

    story.append(sub("Other Immune-Related Side Effects"))
    story.append(bullet("<b>Skin rash:</b> New rash on body (not just treated area)"))
    story.append(bullet("<b>Diarrhea:</b> Loose stools, increased frequency"))
    story.append(bullet("<b>Thyroid changes:</b> Fatigue, weight gain/loss, temperature intolerance"))
    story.append(bullet("<b>Joint/muscle pain:</b> New onset arthralgia or myalgia"))
    story.append(bullet("<b>Hepatitis:</b> Jaundice, dark urine, light stools (rare)"))
    story.append(spacer(4))

    story.append(callout("<b>IMPORTANT:</b> Report ANY new symptom to your oncology team. "
                          "Immune-related adverse events can affect any organ and may develop weeks to months after starting durvalumab."))

    # ── SECTION 10: EMOTIONAL SUPPORT ───────────────────────
    story.append(sub("If You Have an EGFR Mutation (Targeted Therapy Instead)"))
    story.append(body("Some patients with EGFR-mutant non-small cell lung cancer may receive "
                      "<b>osimertinib (Tagrisso)</b> after chemoRT instead of durvalumab, based on "
                      "the LAURA trial. This targeted therapy has different side effects from immunotherapy. "
                      "Your oncologist will discuss which option is right for your specific cancer."))
    story.append(spacer(4))

    story.append(section("Section 10 \u2014 Emotional Support & Caregivers"))
    story.append(body("Lung cancer carries a unique burden. Many patients feel guilt (smoking history or perceived risk factors). "
                      "<b>Cancer is NOT your fault.</b> You are not radioactive. You deserve compassion \u2014 from your team and from yourself."))

    story.append(sub("Mental Health Support"))
    story.append(bullet("Talk to our social worker or chaplain. They are here for this."))
    story.append(bullet("Ask about support groups (LUNGevity Foundation, American Lung Association)."))
    story.append(bullet("If anxiety or depression interferes with daily life, we can prescribe medication."))
    story.append(bullet("Your family/partner can be in the room during treatment. You are not radioactive."))

    story.append(sub("For Caregivers"))
    story.append(bullet("<b>Batch-cook and freeze meals</b> before treatment starts."))
    story.append(bullet("<b>Drive them to appointments</b> if possible (fatigue + pain meds = unsafe driving)."))
    story.append(bullet("<b>Remind them to do breathing exercises and mouth rinses</b> \u2014 compliance drops when they feel terrible."))
    story.append(bullet("<b>Take care of yourself too.</b> Caregiver burnout is real. Ask about respite care."))

    # ── RED FLAGS ───────────────────────────────────────────
    story.append(PageBreak())
    story.append(section("Section 11 \u2014 Red Flags: When to Call Us"))
    story.append(bold("Call us immediately if you experience any of the following:"))
    story.append(spacer(4))

    red_flags = [
        ["Fever over 100.4\u00b0F",                     "May indicate infection"],
        ["New/worsening shortness of breath",            "Possible pneumonitis \u2014 URGENT"],
        ["Coughing up blood (>1 tsp)",                   "Needs immediate evaluation"],
        ["New or worsening cough (post-treatment)",      "Possible pneumonitis"],
        ["Unable to keep liquids down 24+ hours",        "Severe dehydration"],
        ["Chest pain",                                   "Multiple causes \u2014 needs evaluation"],
        ["Cannot speak in full sentences",               "Respiratory emergency"],
        ["Sudden leg swelling + shortness of breath",    "Possible blood clot (PE)"],
        ["Uncontrolled pain despite meds",               "Stronger options available"],
        ["New rash or severe diarrhea (if on durvalumab)", "Immune-related side effect"],
    ]
    rf_table = Table(
        [[Paragraph("Symptom", ST["red_flag_header"]),
          Paragraph("Why It Matters", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]), Paragraph(w, ST["table_cell"])]
         for s, w in red_flags],
        colWidths=[2.8*inch, 3.9*inch],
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

    # ── LONG-TERM FOLLOW-UP ─────────────────────────────────
    story.append(spacer(12))
    story.append(section("Section 12 \u2014 Long-Term Follow-Up"))
    story.append(callout("Treatment ending is not the end of your care. These are lifelong considerations."))

    story.append(sub("Pneumonitis Monitoring (Months 1\u20136 Post-RT)"))
    story.append(body("We monitor closely during the high-risk period. "
                      "Chest X-rays or CT scans may be ordered. Pulmonary function tests help detect early changes."))

    story.append(sub("Cardiac Monitoring"))
    story.append(body("Radiation to the chest can affect your heart (pericarditis, coronary artery disease). "
                      "We will monitor your heart periodically per guidelines."))

    story.append(sub("Smoking Cessation (Lifelong)"))
    story.append(body("Permanent smoking cessation is non-negotiable for survival. "
                      "We continue to offer support and counseling forever."))

    story.append(sub("CT Surveillance"))
    story.append(body("You will have follow-up CT scans per your oncology schedule to monitor for recurrence or new lung nodules. "
                      "Attend all scheduled scans."))

    story.append(sub("Esophageal Stricture (Rare)"))
    story.append(body("If esophagitis was severe, rarely the esophagus can scar and narrow (stricture). "
                      "If you develop progressive difficulty swallowing months/years later, let us know. "
                      "Dilation is available if needed."))

    story.append(sub("Second Cancer Screening"))
    story.append(body("You are at higher risk for second cancers. Avoid tobacco and alcohol permanently. "
                      "Report any new lumps, non-healing sores, or unexplained symptoms."))

    # ── RECOMMENDED PRODUCTS ───────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Below are commonly recommended products. These are suggestions, not endorsements \u2014 "
                      "equivalent brands work fine."))
    story.append(spacer(4))

    products = [
        ["Skin Care",   "Aquaphor Healing Ointment",       "~$12"],
        ["Skin Care",   "Eucerin Original",                "~$10"],
        ["Esophagitis", "Mylanta (for mouthwash mix)",     "~$10"],
        ["Esophagitis", "Ensure Max Protein (30g/8oz)",    "~$28/12pk"],
        ["Esophagitis", "Boost VHC (530 cal/8oz)",         "~$55/27pk"],
        ["Cough",       "Delsym (Dextromethorphan)",       "~$12"],
        ["Cough",       "Honey (raw)",                     "~$8"],
        ["Cough",       "Cool-mist humidifier",            "~$30"],
        ["Breathing",   "Wedge pillow (head elevation)",   "~$30"],
        ["Breathing",   "Pulse oximeter",                  "~$20"],
        ["Smoking",     "Nicotine patches (14-pack)",      "~$30"],
        ["Smoking",     "Nicotine gum or lozenges",       "~$25"],
    ]
    prod_table = Table(
        [[Paragraph("Category", ST["table_header"]),
          Paragraph("Product", ST["table_header"]),
          Paragraph("Est. Cost", ST["table_header"])]] +
        [[Paragraph(cat, ST["table_cell_bold"]),
          Paragraph(prod, ST["table_cell"]),
          Paragraph(cost, ST["table_cell"])]
         for cat, prod, cost in products],
        colWidths=[1.1*inch, 2.7*inch, 1.0*inch],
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
    story.append(callout("Prescriptions (Lidocaine, pain meds, Gabapentin, Chantix, anti-nausea meds) "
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

    # ── BUILD ───────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Lung Radiotherapy \u2014 Supportive Care Guide",
        author=cfg["doctor_name"],
        subject="Patient Supportive Care Guide",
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
    parser = argparse.ArgumentParser(description="Generate Lung Supportive Care Guide PDF")
    parser.add_argument("-o", "--output", default="Lung_Supportive_Care_Guide.pdf")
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
