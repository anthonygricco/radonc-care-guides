#!/usr/bin/env python3
"""
Smoking Cessation for Radiation Therapy Patients — PDF Generator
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
                        "Smoking Cessation \u2014 Guide for Radiation Therapy Patients")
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
    story.append(Paragraph("QUITTING SMOKING", ST["cover_title"]))
    story.append(Paragraph("DURING RADIATION", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Your Guide to a Smoke-Free", ST["cover_sub"]))
    story.append(Paragraph("Treatment & Recovery", ST["cover_sub"]))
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
    story.append(Paragraph("Evidence-based protocols from NCCN, American Cancer Society, "
                            "NEJM, JAMA Oncology, and CDC clinical practice guidelines",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WHY THIS MATTERS ─────────────────────────────────────
    story.append(section("Why Quitting Now Changes Everything"))
    story.append(body("You have made the decision to fight your cancer with radiation therapy. "
                      "Quitting smoking is <b>the single most important thing you can do right now</b> "
                      "to help your treatment succeed. This is not a lecture \u2014 it is a medical fact "
                      "that will directly affect your outcome."))
    story.append(spacer(6))

    story.append(sub("The Science: How Smoking Sabotages Radiation"))
    story.append(body("Radiation therapy works by damaging cancer cell DNA. But here\u2019s the critical part: "
                      "radiation needs <b>oxygen</b> to be most effective. Well-oxygenated tumor cells are "
                      "<b>3 times more sensitive</b> to radiation than oxygen-starved cells."))
    story.append(spacer(4))
    story.append(body("When you smoke, carbon monoxide from cigarettes binds to your red blood cells "
                      "(forming carboxyhemoglobin), <b>reducing oxygen delivery to your tumor by up to 15%</b>. "
                      "This creates \u201ctumor hypoxia\u201d \u2014 exactly the conditions that let cancer cells "
                      "survive radiation."))
    story.append(spacer(4))
    story.append(callout("<b>Translation:</b> Every cigarette you smoke during radiation gives your cancer "
                          "cells a better chance of surviving treatment."))

    story.append(sub("The Numbers That Matter"))
    story.append(body("These are not estimates. These are published results from clinical trials:"))
    story.append(spacer(4))

    outcome_data = [
        ["Complete tumor response",       "74%",    "45%",    "Browman et al., NEJM 1993"],
        ["2-year overall survival",       "66%",    "39%",    "Browman et al., NEJM 1993"],
        ["2-year survival (SBRT, lung)",  "78%",    "55%",    "PubMed 26598909"],
        ["Locoregional recurrence risk",  "Baseline", "2.2\u00d7 higher", "Meta-analysis, 2019"],
        ["Mortality risk",                "Baseline", "1.85\u00d7 higher", "Meta-analysis, 2019"],
        ["Severe mucositis (H&N RT)",     "Lower",   "Significantly higher", "PMC 9031077"],
    ]
    story.append(table_simple(
        ["Outcome", "Quitters / Non-Smokers", "Continued Smokers", "Source"],
        outcome_data,
        col_widths=[1.6*inch, 1.5*inch, 1.3*inch, 1.5*inch],
    ))
    story.append(spacer(8))

    story.append(callout("<b>Bottom line:</b> Quitting smoking during radiation therapy can improve "
                          "your cure rate by 30\u201350% and cut your risk of recurrence nearly in half. "
                          "No other intervention you can do on your own has this much impact."))

    story.append(sub("It Is Never Too Late \u2014 Even With Advanced Cancer"))
    story.append(body("A 2025 study from JNCCN tracked over <b>13,000 cancer patients</b> and found that "
                      "those who quit smoking within 6 months of diagnosis had <b>half the risk of dying</b> "
                      "compared to those who kept smoking. This benefit held across <b>all cancer types and stages "
                      "\u2014 including stages III and IV</b> \u2014 where patients who quit gained nearly "
                      "<b>a full additional year of life</b> over those who continued smoking."))
    story.append(spacer(4))
    story.append(callout("<b>If anyone has ever told you \u201cwhat\u2019s the point, I already have cancer\u201d "
                          "\u2014 this study proves them wrong. Every day you don\u2019t smoke matters.</b>"))

    # ── HEALTH BENEFITS TIMELINE ─────────────────────────────
    story.append(section("Your Body Starts Healing Immediately"))
    story.append(body("The moment you stop smoking, your body begins to repair itself. "
                      "These improvements happen on a predictable timeline:"))
    story.append(spacer(4))

    timeline_data = [
        ["20 minutes",     "Heart rate and blood pressure drop toward normal."],
        ["2 hours",        "Circulation improves. Hands and feet feel warmer."],
        ["24 hours",       "Carbon monoxide eliminated from blood. Heart attack risk drops. "
                           "Oxygen delivery to your tumor begins improving."],
        ["48 hours",       "Nerve endings start regenerating. Taste and smell sharpen."],
        ["72 hours",       "No nicotine remaining in your body. Bronchial tubes relax. "
                           "Breathing becomes easier."],
        ["2 weeks",        "Circulation significantly improved. Lung function starts increasing. "
                           "Your radiation treatments become more effective."],
        ["1 month",        "Coughing and shortness of breath decrease. Cilia (tiny hair-like "
                           "structures in your lungs) regain function \u2014 clearing mucus and "
                           "reducing infection risk."],
        ["3\u20139 months",  "Lung function increases by up to 10%. Coughing, wheezing, and "
                           "breathing problems continue to improve."],
        ["1 year",         "Heart attack risk drops to 50% of a smoker\u2019s."],
        ["10 years",       "Lung cancer risk drops to 50% of a continuing smoker\u2019s."],
    ]
    story.append(table_green(
        ["After Quitting", "What Happens in Your Body"],
        timeline_data,
        col_widths=[1.2*inch, 5.5*inch],
    ))
    story.append(spacer(8))
    story.append(callout("<b>For radiation patients specifically:</b> Within 24\u201348 hours of quitting, "
                          "your blood\u2019s oxygen-carrying capacity begins improving \u2014 meaning your radiation "
                          "treatments start working better almost immediately."))

    # ── THE GOLDEN RULES ───────────────────────────────────────
    story.append(section("The Golden Rules"))

    rules = [
        ("1. Set a Quit Date \u2014 Ideally Before Treatment Starts",
         "Pick a date, tell your care team, and start medication 1\u20132 weeks before. "
         "If treatment has already started: <b>quit today.</b> Even quitting mid-treatment "
         "improves outcomes. There is no point at which it\u2019s \u201ctoo late.\u201d"),
        ("2. Use Medication \u2014 Don\u2019t White-Knuckle It",
         "Willpower alone has a ~5% success rate at 1 year. Adding medication (NRT, "
         "varenicline, or bupropion) nearly <b>triples</b> your chance of quitting successfully. "
         "Combining medication + counseling raises 1-year success to ~25%. Ask your team today."),
        ("3. Tell Everyone on Your Care Team",
         "Your radiation oncologist, nurse, and social worker all have resources to help. "
         "We check in at every visit. There is zero judgment \u2014 only support."),
        ("4. Plan for Cravings \u2014 They Pass in 3\u20135 Minutes",
         "Cravings feel overwhelming but are physiologically brief. Have a plan: "
         "the 4 D\u2019s \u2014 <b>Delay, Deep-breathe, Drink water, Do something else.</b> "
         "Keep fast-acting NRT (gum or lozenge) within reach for breakthrough urges."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))

    # ── MEDICATION OPTIONS ───────────────────────────────────
    story.append(section("Medications That Help You Quit"))
    story.append(body("Multiple FDA-approved medications are safe and effective for cancer patients. "
                      "Your care team will help you choose the right option. "
                      "<b>Using medication is not weakness \u2014 it is smart medicine.</b>"))
    story.append(spacer(4))

    story.append(sub("Option 1: Nicotine Replacement Therapy (NRT)"))
    story.append(body("NRT provides controlled nicotine without the 7,000+ chemicals in cigarettes. "
                      "Available over-the-counter (patches, gum, lozenges) or by prescription (inhaler, nasal spray)."))
    story.append(spacer(4))

    nrt_data = [
        ["Nicotine Patch",   "21 mg, 14 mg, or 7 mg daily",
         ">10 cig/day \u2192 start 21 mg\n\u226410 cig/day \u2192 start 14 mg\nStep down every 2\u20134 weeks",
         "Steady nicotine all day. Apply to clean, dry, hairless skin. Rotate sites daily.", "OTC"],
        ["Nicotine Gum",     "2 mg or 4 mg pieces",
         "First cig >30 min after waking \u2192 2 mg\nFirst cig <30 min after waking \u2192 4 mg\n8\u201312 pieces/day",
         "Chew slowly until peppery taste, then \u201cpark\u201d between cheek and gum. Repeat. Do NOT chew like regular gum.", "OTC"],
        ["Nicotine Lozenge",  "2 mg or 4 mg",
         "Same selection rule as gum\nUse every 1\u20132 hours",
         "Let dissolve slowly (20\u201330 min). Do not chew or swallow whole. Discreet and easy to use.", "OTC"],
        ["Nicotine Inhaler",  "10 mg cartridge",
         "6\u201316 cartridges/day",
         "Mimics hand-to-mouth habit. Absorbed through mouth lining, not lungs.", "Rx"],
        ["Nicotine Nasal Spray", "0.5 mg/spray",
         "1\u20132 sprays per nostril, up to 5x/hour",
         "Fastest-acting NRT. Best for heavy smokers with strong cravings.", "Rx"],
    ]
    story.append(table_simple(
        ["Form", "Dose", "How to Use", "Notes", "Rx?"],
        nrt_data,
        col_widths=[1.0*inch, 1.0*inch, 1.6*inch, 2.0*inch, 0.5*inch],
    ))
    story.append(spacer(6))

    story.append(callout("<b>Pro tip \u2014 Combination NRT:</b> Using a patch (steady baseline) PLUS "
                          "a fast-acting form (gum or lozenge for breakthrough cravings) is ~25% more "
                          "effective than either alone. Ask your team about starting both."))
    story.append(spacer(6))

    story.append(sub("Option 2: Varenicline (Chantix)"))
    story.append(body("Varenicline is a <b>prescription medication</b> that works differently from NRT. "
                      "It partially activates the same brain receptors that nicotine does, "
                      "reducing cravings AND making smoking less satisfying if you do slip."))
    story.append(spacer(4))
    story.append(bold("Dosing schedule:"))
    story.append(bullet("<b>Days 1\u20133:</b> 0.5 mg once daily"))
    story.append(bullet("<b>Days 4\u20137:</b> 0.5 mg twice daily"))
    story.append(bullet("<b>Day 8 onward:</b> 1 mg twice daily"))
    story.append(bullet("<b>Duration:</b> 12 weeks standard; can extend to 24 weeks for relapse prevention"))
    story.append(bullet("<b>Start 1\u20132 weeks BEFORE your quit date</b>"))
    story.append(spacer(4))
    story.append(body("<b>Efficacy:</b> ~35% quit rate at 12 weeks in cancer patients \u2014 "
                      "the highest of any single medication."))
    story.append(body("<b>Common side effects:</b> Nausea (take with food and full glass of water), "
                      "vivid dreams, insomnia, headache."))
    story.append(spacer(6))

    story.append(sub("Option 3: Bupropion (Wellbutrin SR / Zyban)"))
    story.append(body("Bupropion is an <b>antidepressant that also reduces nicotine cravings.</b> "
                      "Good option if you also have depression or anxiety, or if you want a non-nicotine medication."))
    story.append(spacer(4))
    story.append(bold("Dosing schedule:"))
    story.append(bullet("<b>Days 1\u20133:</b> 150 mg once daily"))
    story.append(bullet("<b>Day 4 onward:</b> 150 mg twice daily (at least 8 hours apart)"))
    story.append(bullet("<b>Duration:</b> 7\u201312 weeks"))
    story.append(bullet("<b>Start 1\u20132 weeks BEFORE your quit date</b>"))
    story.append(spacer(4))
    story.append(body("<b>Efficacy:</b> ~25% quit rate. Doubles success compared to willpower alone."))
    story.append(body("<b>Important:</b> Do NOT use if you have a history of seizures, eating disorders, "
                      "or are abruptly stopping alcohol or benzodiazepines."))

    story.append(sub("On the Horizon: Cytisinicline"))
    story.append(body("Cytisinicline is a <b>plant-derived medication</b> currently under FDA review "
                      "(decision expected mid-2026). If approved, it would be the <b>first new smoking cessation "
                      "drug in over 20 years.</b> It works similarly to varenicline \u2014 a partial nicotinic "
                      "receptor agonist that reduces cravings and makes smoking less rewarding."))
    story.append(spacer(4))
    story.append(body("In the ORCA-3 Phase 3 trial (JAMA Internal Medicine, 2025): a 12-week course achieved "
                      "a <b>30.3% quit rate</b> vs 9.4% placebo, with 20.5% continuous abstinence at 24 weeks. "
                      "Well tolerated with no treatment-related serious adverse events."))
    story.append(spacer(4))
    story.append(callout("<b>Ask your care team</b> whether cytisinicline is available yet. "
                          "It may provide a new option, especially if other medications haven\u2019t worked for you."))

    # ── MEDICATION COMPARISON ────────────────────────────────
    story.append(spacer(10))
    story.append(sub("Quick Comparison"))
    med_compare = [
        ["Willpower alone",          "~5%",  "Free",          "\u2014"],
        ["NRT (single form)",        "~20%", "$25\u201340/mo OTC", "Patch OR gum OR lozenge"],
        ["Combination NRT",          "~25%", "$40\u201365/mo",    "Patch + gum/lozenge (most effective NRT)"],
        ["Varenicline (Chantix)",    "~35%", "Rx \u2014 insurance", "Highest single-agent quit rate"],
        ["Bupropion (Wellbutrin)",   "~25%", "Rx \u2014 insurance", "Also helps mood/depression"],
        ["Cytisinicline (pending)",  "~30%", "TBD (FDA mid-2026)", "Plant-derived; well tolerated"],
        ["Medication + Counseling",  "~25\u201335%", "Varies",  "THE recommended approach (NCCN)"],
    ]
    story.append(table_simple(
        ["Approach", "1-Year Quit Rate", "Cost", "Notes"],
        med_compare,
        col_widths=[1.6*inch, 1.1*inch, 1.2*inch, 2.3*inch],
    ))

    # ── BEHAVIORAL STRATEGIES ────────────────────────────────
    story.append(section("Behavioral Strategies That Work"))
    story.append(body("Medication handles the physical addiction. Behavioral strategies handle "
                      "the <b>habits, triggers, and emotional patterns</b> that keep you reaching "
                      "for cigarettes. Both together are more effective than either alone."))

    story.append(sub("Know Your Triggers"))
    story.append(body("Most smokers have predictable triggers. Identifying yours is the first step "
                      "to breaking the pattern:"))
    story.append(bullet("<b>Morning routine:</b> Coffee + cigarette. Switch to tea, or take a short walk instead."))
    story.append(bullet("<b>Stress / anxiety:</b> Deep breathing, call a friend, chew gum, squeeze a stress ball."))
    story.append(bullet("<b>After meals:</b> Brush teeth immediately, take a walk, chew sugar-free gum."))
    story.append(bullet("<b>Driving:</b> Remove ashtrays/lighters from car. Keep gum or lozenges in the console."))
    story.append(bullet("<b>Social situations:</b> Tell friends you\u2019re quitting. Avoid smoking areas initially."))
    story.append(bullet("<b>Boredom:</b> Keep hands busy (puzzles, phone games, knitting). Plan activities."))
    story.append(spacer(4))

    story.append(sub("The 4 D\u2019s \u2014 When a Craving Hits"))
    story.append(body("Cravings are intense but <b>short-lived (3\u20135 minutes).</b> "
                      "Ride them out with:"))
    story.append(numbered(1, "<b>Delay:</b> Wait it out. Set a timer for 5 minutes. Most cravings will pass."))
    story.append(numbered(2, "<b>Deep-breathe:</b> Slow, deep breaths. Inhale for 4 counts, "
                             "hold for 4, exhale for 6. Repeat 5 times."))
    story.append(numbered(3, "<b>Drink water:</b> Sip cold water slowly. Occupies your mouth and hands."))
    story.append(numbered(4, "<b>Do something else:</b> Walk, call someone, chew gum, do a puzzle. "
                             "Anything that shifts your attention for 5 minutes."))
    story.append(spacer(6))

    story.append(sub("Preparing Your Environment"))
    story.append(bullet("Throw away ALL cigarettes, lighters, ashtrays, and matches \u2014 every single one."))
    story.append(bullet("Clean your car, clothes, and home to remove the smell of smoke."))
    story.append(bullet("Tell family and friends you are quitting and ask for their support."))
    story.append(bullet("If your partner smokes: ask them to smoke outside and keep cigarettes out of sight."))
    story.append(bullet("Stock up on sugar-free gum, hard candies, carrot sticks, and sunflower seeds."))
    story.append(bullet("Download a quit-smoking app (see Resources section)."))

    # ── IF YOU SLIP ──────────────────────────────────────────
    story.append(section("If You Slip \u2014 It Is Not Over"))
    story.append(body("Most successful quitters needed <b>multiple attempts</b> before quitting for good. "
                      "A slip (one or a few cigarettes) is NOT the same as a relapse (going back to regular smoking). "
                      "Here\u2019s what to do:"))
    story.append(spacer(4))
    story.append(numbered(1, "<b>Don\u2019t catastrophize.</b> One cigarette does not erase your progress. "
                             "Get right back to not smoking."))
    story.append(numbered(2, "<b>Learn from it.</b> What triggered the slip? Stress? Social pressure? "
                             "Alcohol? Identify it and plan for next time."))
    story.append(numbered(3, "<b>Tell your care team.</b> We can adjust your medication, add support, "
                             "or change strategy. No judgment."))
    story.append(numbered(4, "<b>Reset your quit date</b> if needed. Pick a new date, recommit, and try again."))
    story.append(spacer(6))
    story.append(callout("<b>KEY MESSAGE:</b> The average smoker tries 8\u201311 times before quitting permanently. "
                          "Each attempt teaches you something. Persistence wins."))

    # ── E-CIGARETTES SECTION ─────────────────────────────────
    story.append(section("A Note on E-Cigarettes and Vaping"))
    story.append(body("You may be wondering whether switching to e-cigarettes or vaping is a good alternative. "
                      "Here is what the evidence says for cancer patients:"))
    story.append(spacer(4))
    story.append(bullet("<b>E-cigarettes are NOT FDA-approved for smoking cessation.</b>"))
    story.append(bullet("The American Cancer Society and International Association for the Study of Lung Cancer "
                        "<b>advise against</b> recommending e-cigarettes for cancer patients."))
    story.append(bullet("E-cigarette aerosol still contains nicotine, ultrafine particles, volatile organic compounds, "
                        "and potentially cancer-causing chemicals."))
    story.append(bullet("The long-term health effects of vaping are <b>still unknown.</b>"))
    story.append(bullet("FDA-approved NRT (patches, gum, lozenges) delivers nicotine <b>without</b> the harmful "
                        "chemicals found in e-cigarette vapor."))
    story.append(spacer(4))
    story.append(callout("<b>Our recommendation:</b> Use FDA-approved medications (NRT, varenicline, "
                          "or bupropion) rather than e-cigarettes. They are proven, regulated, and safer."))

    # ── SPECIFIC RT CONSIDERATIONS ───────────────────────────
    story.append(section("Smoking and Your Specific Treatment"))

    story.append(sub("During Radiation Therapy"))
    story.append(bullet("<b>Increased toxicity:</b> Smokers experience more severe skin reactions, "
                        "mucositis, esophagitis, and cough during RT."))
    story.append(bullet("<b>Impaired healing:</b> Smoking constricts blood vessels and reduces oxygen, "
                        "slowing tissue repair from radiation damage."))
    story.append(bullet("<b>More treatment breaks:</b> Higher toxicity may force treatment interruptions, "
                        "which reduce cure rates."))
    story.append(spacer(4))

    story.append(sub("If You Are Also Receiving Immunotherapy"))
    story.append(body("If you are receiving immunotherapy (durvalumab, pembrolizumab, nivolumab), "
                      "here is an important nuance: patients who <i>used to smoke</i> but quit often respond "
                      "<b>better</b> to immunotherapy than never-smokers (because past smoking creates changes "
                      "in the tumor that immunotherapy can target). However, <b>continuing to smoke actively "
                      "suppresses your immune system</b> and undermines this advantage:"))
    story.append(bullet("Smoking dysregulates your immune system"))
    story.append(bullet("Increases immunosuppressive regulatory T cells"))
    story.append(bullet("Decreases natural killer (NK) cell function"))
    story.append(bullet("May increase PD-L1 expression on tumor cells"))
    story.append(spacer(4))
    story.append(body("<b>The takeaway:</b> Your smoking history may actually help immunotherapy work \u2014 "
                      "but <b>only if you stop now.</b> Current smokers have worse immunotherapy outcomes "
                      "than former smokers. Quitting converts a risk factor into a potential advantage."))

    story.append(sub("Second Primary Cancer Risk"))
    story.append(body("Patients who have received radiation AND continue smoking have a "
                      "<b>79% higher risk of developing a second cancer</b> compared to non-irradiated "
                      "non-smokers. The combination of radiation-induced DNA changes and ongoing tobacco "
                      "carcinogen exposure is particularly dangerous. Quitting eliminates the additive "
                      "tobacco component of this risk."))

    # ── FREE RESOURCES ───────────────────────────────────────
    story.append(section("Free Resources to Help You Quit"))
    story.append(body("You do not have to do this alone. These resources are <b>free</b> and available right now."))
    story.append(spacer(4))
    story.append(callout("<b>Why digital tools matter:</b> A 2025 analysis of 152 clinical trials (Nature Human Behaviour) "
                          "found that personalized text and app-based quit programs improve cessation rates by "
                          "<b>63\u201393%</b> compared to standard care. They work \u2014 especially for middle-aged adults."))
    story.append(spacer(4))

    resources_data = [
        ["1-800-QUIT-NOW\n(1-800-784-8669)",
         "National quitline. Free coaching, personalized quit plans, and sometimes free NRT. "
         "Available in all 50 states. Multilingual support."],
        ["Smokefree.gov",
         "NIH program with web tools, quit plans, and progress tracking."],
        ["SmokefreeTXT",
         "Free 8-week text program from NIH. Personalized messages timed around "
         "your quit date: prep tips, craving strategies, milestone celebrations. "
         "Text QUIT to 47848 to enroll."],
        ["quitSTART app",
         "Free smartphone app from NIH. Quit planning, craving tips, progress tracking."],
        ["Your Social Worker",
         "Ask at your next appointment. Can connect you with local counseling, "
         "support groups, and insurance-covered cessation programs."],
    ]
    story.append(table_simple(
        ["Resource", "What It Offers"],
        resources_data,
        col_widths=[1.8*inch, 4.9*inch],
    ))
    story.append(spacer(6))

    story.append(sub("Multilingual Quitlines"))
    story.append(bullet("<b>Spanish:</b> 1-855-D\u00c9JELO-YA (1-855-335-3569)"))
    story.append(bullet("<b>Korean:</b> 1-800-556-5564"))
    story.append(bullet("<b>Vietnamese:</b> 1-800-778-8440"))
    story.append(bullet("<b>Mandarin/Cantonese:</b> 1-800-838-8917"))

    # ── RED FLAGS ────────────────────────────────────────────
    story.append(PageBreak())
    story.append(section("When to Call Your Care Team"))
    story.append(bold("Contact us if you experience any of the following:"))
    story.append(spacer(4))

    red_flags = [
        ["Severe withdrawal symptoms",      "Anxiety, irritability, insomnia, depression interfering with daily life"],
        ["Side effects from quit meds",      "Severe nausea, mood changes, skin reactions from patches, seizure-like symptoms"],
        ["Relapse to regular smoking",       "We can adjust your plan \u2014 no judgment, just support"],
        ["Depression or hopelessness",        "Quitting can unmask or worsen depression \u2014 we have treatments"],
        ["Weight gain concerns",             "Some weight gain is normal; we can help manage it"],
    ]
    rf_table = Table(
        [[Paragraph("Concern", ST["red_flag_header"]),
          Paragraph("Details", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]), Paragraph(w, ST["table_cell"])]
         for s, w in red_flags],
        colWidths=[2.3*inch, 4.4*inch],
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
    story.append(body("Below are commonly recommended products. These are suggestions, not endorsements \u2014 "
                      "equivalent brands work fine."))
    story.append(spacer(4))

    products = [
        ["NRT",           "Nicotine patches (NicoDerm CQ, 14-ct)",   "~$30"],
        ["NRT",           "Nicotine gum (Nicorette, 100-ct)",        "~$35"],
        ["NRT",           "Nicotine lozenges (Nicorette Mini, 81-ct)", "~$35"],
        ["Oral Subs",     "Sugar-free gum (Trident, bulk)",          "~$8"],
        ["Oral Subs",     "Sugar-free hard candies",                 "~$6"],
        ["Oral Subs",     "Sunflower seeds (in-shell)",              "~$5"],
        ["Stress Relief", "Stress ball / fidget toy",                "~$5"],
        ["Stress Relief", "Deep-breathing app (free)",               "$0"],
        ["Tracking",      "quitSTART app (NIH, free)",              "$0"],
        ["Tracking",      "SmokefreeTXT (text QUIT to 47848)",      "$0"],
    ]
    prod_table = Table(
        [[Paragraph("Category", ST["table_header"]),
          Paragraph("Product", ST["table_header"]),
          Paragraph("Est. Cost", ST["table_header"])]] +
        [[Paragraph(cat, ST["table_cell_bold"]),
          Paragraph(prod, ST["table_cell"]),
          Paragraph(cost, ST["table_cell"])]
         for cat, prod, cost in products],
        colWidths=[1.1*inch, 3.2*inch, 1.0*inch],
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
    story.append(callout("Prescriptions (varenicline, bupropion, nicotine inhaler/spray) "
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
        title="Smoking Cessation \u2014 Guide for Radiation Therapy Patients",
        author=cfg["doctor_name"],
        subject="Patient Smoking Cessation Guide",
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
    parser = argparse.ArgumentParser(description="Generate Smoking Cessation Guide PDF")
    parser.add_argument("-o", "--output", default="Smoking_Cessation_Guide.pdf")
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
