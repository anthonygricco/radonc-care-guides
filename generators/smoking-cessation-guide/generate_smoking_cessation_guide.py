#!/usr/bin/env python3
"""
Smoking Cessation for Radiation Therapy Patients — PDF Generator
Generates a polished, patient-facing PDF guide.
Customizable: doctor name, institution, contact info, version date.
"""
from __future__ import annotations

import sys
import os
from xml.sax.saxutils import escape as xml_escape
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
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
    version       = "1.5",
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


def table_red_flag(header_row, data_rows, col_widths=None):
    """Build a styled table with red header for warning content."""
    all_rows = [
        [Paragraph(c, ST["red_flag_header"]) for c in header_row]
    ] + [
        [Paragraph(c, ST["table_cell_bold"] if i in (0, len(row) - 1) else ST["table_cell"])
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


def esc(val) -> str:
    return xml_escape(str(val))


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
    story.append(Paragraph("Treatment &amp; Recovery", ST["cover_sub"]))
    story.append(spacer(30))

    if cfg.get("patient_name"):
        story.append(Paragraph(f"Prepared for: <b>{esc(cfg['patient_name'])}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    if cfg.get("doctor_name"):
        story.append(Paragraph(esc(cfg["doctor_name"]), ST["cover_author"]))
    if cfg.get("specialty"):
        story.append(Paragraph(esc(cfg["specialty"]), ST["cover_author"]))
    loc_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("locations"):
        loc_parts.append(esc(cfg["locations"]))
    if loc_parts:
        story.append(Paragraph(" \u2014 ".join(loc_parts), ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based guidance from NCCN Smoking Cessation Guidelines, CDC, and published oncology studies",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WHY THIS MATTERS ─────────────────────────────────────
    story.append(section("Quitting Smoking During Treatment"))
    story.append(body("Stopping smoking is one of the most helpful steps you can take during cancer "
                      "treatment. People who stop often live longer and may have better cancer control "
                      "and fewer treatment problems. The amount of benefit differs by cancer, stage, "
                      "treatment, and smoking history. These studies show group averages and do not "
                      "predict one person's outcome. In the lung SBRT study, 2-year overall survival "
                      "was 78% among people who quit and 69% among people who continued smoking. "
                      "Smoking after treatment also raises the chance of another smoking-related cancer, "
                      "but the risk differs for each person and falls over time after quitting."))
    story.append(body("Nicotine dependence is treatable. Many people need more than one try. Cravings "
                      "rise and fade, may last longer than a few minutes, and can return. Medicine, "
                      "counseling, and support can help. If you smoke after your quit date, start again "
                      "and tell your care team so the plan can be adjusted."))
    story.append(spacer(6))

    story.append(body("Radiation generally works better when cancer tissue has enough oxygen. Cigarette "
                      "smoke raises carbon monoxide in the blood and can reduce oxygen available to tissues. "
                      "After you stop smoking, nicotine and carbon monoxide levels fall over the next few "
                      "days. Over weeks to months, circulation, breathing, taste, smell, and cough may "
                      "improve. These changes support treatment and recovery, but we cannot predict the "
                      "exact hour, day, or percent change in how one person's tumor responds."))

    story.append(sub("The Numbers That Matter"))
    story.append(spacer(4))

    outcome_data = [
        ["Complete tumor response (head &amp; neck)",       "74%",    "45%",    "Browman et al., NEJM 1993"],
        ["2-year overall survival (head &amp; neck)",       "66%",    "39%",    "Browman et al., NEJM 1993"],
        ["Locoregional recurrence risk (head &amp; neck)",  "Baseline", "2.2\u00d7 higher", "Meta-analysis, 2019"],
        ["Mortality risk (head &amp; neck)",                "Baseline", "1.85\u00d7 higher", "Meta-analysis, 2019"],
        ["Severe mucositis (H&amp;N RT)",                   "Lower",   "More common in several studies", "Published review"],
    ]
    story.append(table_simple(
        ["Outcome", "Quitters / Non-Smokers", "Continued Smokers", "Source"],
        outcome_data,
        col_widths=[1.8*inch, 1.5*inch, 1.6*inch, 1.8*inch],
    ))
    story.append(spacer(8))

    # ── HEALTH BENEFITS TIMELINE ─────────────────────────────
    story.append(section("Your Body Starts Healing Immediately"))
    story.append(body("The moment you stop smoking, your body begins to repair itself. "
                      "According to CDC and American Cancer Society guidance, health benefits of quitting often follow a timeline like this:"))
    story.append(spacer(4))

    timeline_data = [
        ["Minutes to hours",  "Heart rate and blood pressure begin to drop; carbon monoxide in your blood drops toward normal."],
        ["Weeks to 3 months", "Circulation improves and lung function begins to increase."],
        ["1 to 12 months",    "Coughing and shortness of breath decrease; lung cilia (tiny hair-like structures) recover normal cleaning function."],
        ["1 to 2 years",      "Risk of heart attack drops sharply."],
        ["3 to 6 years",      "Added risk of coronary heart disease drops by half."],
        ["5 to 10 years",     "Risk of mouth, throat, and voice box cancers drops by half; stroke risk decreases."],
        ["10 years",          "Risk of lung cancer drops by about half (compared with someone who still smokes); risk of bladder, esophagus, and kidney cancers decreases."],
        ["15 years",          "Risk of coronary heart disease is close to that of a person who never smoked."],
    ]
    story.append(table_green(
        ["After Quitting", "What Happens in Your Body (CDC / ACS)"],
        timeline_data,
        col_widths=[1.4*inch, 5.3*inch],
    ))
    story.append(spacer(8))

    # ── THE GOLDEN RULES ───────────────────────────────────────
    story.append(section("The Golden Rules"))

    rules = [
        ("1. Set a Quit Date",
         "Pick a date and tell your care team. If treatment has already started, it is still "
         "helpful to stop now. Your care team can help you make a plan."),
        ("2. Tell Everyone on Your Care Team",
         "Your radiation oncologist, nurse, and social worker all have resources to help. "
         "We check in at every visit. There is zero judgment \u2014 only support."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))

    # ── MEDICATION OPTIONS ───────────────────────────────────
    story.append(section("Medications That Help You Quit"))
    story.append(body("Quit medicines can lower cravings. The best choice and schedule depend on your "
                      "health, cancer treatment, other medicines, and past quit attempts. Ask your care "
                      "team which medicine is safe for you and how to use it. Ask your care team before "
                      "starting, stopping, or changing any quit medicine. Tell them if you have kidney "
                      "disease, seizures, a brain tumor, an eating disorder, mood changes, take tamoxifen, "
                      "or are stopping alcohol or sedatives. Your care team can also tell you who will "
                      "prescribe the medicine."))
    story.append(spacer(4))

    story.append(body("New quit-smoking medicines are being studied. Ask your care team "
                      "about FDA-approved quit treatments."))

    # ── MEDICATION COMPARISON ────────────────────────────────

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
    story.append(body("Cravings rise and fade, may last longer than a few minutes, and can return. "
                      "Try the 4 D\u2019s while the craving passes:"))
    story.append(numbered(1, "<b>Delay:</b> Wait it out. Set a timer for 5 minutes. If the craving is still strong, start another 5 minutes."))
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
    story.append(numbered(1, "<b>Don\u2019t panic.</b> One cigarette does not erase your progress. "
                             "Get right back to not smoking."))
    story.append(numbered(2, "<b>Learn from it.</b> What triggered the slip? Stress? Social pressure? "
                             "Alcohol? Identify it and plan for next time."))
    story.append(numbered(3, "<b>Tell your care team.</b> We can adjust your medication, add support, "
                             "or change strategy. No judgment."))
    story.append(numbered(4, "<b>Reset your quit date</b> if needed. Pick a new date, recommit, and try again."))
    story.append(spacer(6))

    # ── E-CIGARETTES SECTION ─────────────────────────────────
    story.append(section("A Note on E-Cigarettes and Vaping"))
    story.append(body("You may be wondering whether switching to e-cigarettes or vaping is a good alternative. "
                      "Here is what the evidence says for cancer patients:"))
    story.append(spacer(4))
    story.append(bullet("<b>E-cigarettes are NOT FDA-approved for smoking cessation.</b>"))
    story.append(body("FDA-approved quit medicines and counseling are the first choice. Nicotine "
                      "e-cigarettes may help some adults stop smoking, but no e-cigarette is FDA approved "
                      "as a quit medicine, and long-term risks during cancer treatment are unclear. Do not "
                      "plan to smoke and vape together. If you have switched completely to vaping, do not "
                      "return to cigarettes. Ask your care team for help making a plan to stop smoking and, "
                      "later, vaping."))
    story.append(bullet("E-cigarette aerosol still contains nicotine, ultrafine particles, volatile organic compounds, "
                        "and potentially cancer-causing chemicals."))
    story.append(bullet("FDA-approved NRT (patches, gum, lozenges) delivers nicotine <b>without</b> the harmful "
                        "chemicals found in e-cigarette vapor."))
    story.append(spacer(4))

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
    story.append(body("Smoking does not improve immunotherapy. How well treatment works depends on your "
                      "cancer and treatment. Quitting improves your outcomes on immunotherapy."))
    story.append(spacer(4))

    # ── FREE RESOURCES ───────────────────────────────────────
    story.append(section("Free Resources to Help You Quit"))
    story.append(body("You do not have to do this alone. These resources are <b>free</b> and available right now."))
    story.append(spacer(4))
    story.append(callout("Support works best when it continues over time. In a 2026 cancer study, about "
                          "28 out of 100 patients stopped using tobacco with ongoing virtual counseling and "
                          "nicotine-replacement treatment, compared with about 15 out of 100 patients who "
                          "received a quitline referral alone. Ask your care team to connect you with a quit "
                          "coach, help you choose medicine, and check on your progress during treatment."))
    story.append(spacer(4))

    resources_data = [
        ["1-800-QUIT-NOW\n(1-800-784-8669)",
         "National quitline. Free coaching, personalized quit plans, and sometimes free NRT. "
         "Available in all 50 states. Multilingual support."],
        ["Smokefree.gov",
         "NIH program with web tools, quit plans, and progress tracking."],
        ["SmokefreeTXT",
         "Free 6\u20138 week text program from NIH. Personalized messages timed around "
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
    story.append(section("Urgent Help and Same-Day Calls"))
    phone_text = esc(cfg["phone"]) if cfg.get("phone") else "___________________________"
    story.append(body(f"<b>Radiation oncology phone:</b> {phone_text}. "
                      "<b>Call 911</b> now for a seizure, severe trouble breathing, chest pain, fainting, "
                      "or swelling of the face, mouth, or throat. <b>Call or text 988</b> if you may hurt "
                      "yourself or cannot stay safe (call 911 for immediate danger). <b>Go to the ER now</b> "
                      "for a fever of 100.4\u00b0F (38.0\u00b0C) or higher if you are on chemotherapy with possible "
                      "low white blood cells or shaking chills. <b>Call your care team the same day</b> for "
                      "severe mood changes, repeated vomiting, a severe rash, troubling quit-medicine side effects, "
                      "a fever of 100.4\u00b0F (38.0\u00b0C) or higher (if not on chemotherapy and stable), or a return to regular smoking."))
    story.append(spacer(6))
    rf_rows = [
        ["Seizure, severe trouble breathing, chest pain, fainting, or swelling of the face, mouth, or throat",
         "Life-threatening allergic, heart, lung, or neurologic emergency",
         "Call 911"],
        ["Thoughts of self-harm or feeling unable to stay safe",
         "Needs immediate crisis support",
         "Call 911 for immediate danger; call or text 988"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher while on chemotherapy (possible low white blood cells) or with shaking chills",
         "Possible serious infection (febrile neutropenia); tell ER team you are on chemotherapy",
         "Go to ER now"],
        ["Severe mood changes, agitation, or unusual behavior on quit medicine",
         "Quit medicine may need to be stopped or changed safely",
         "Call clinic same day"],
        ["Repeated vomiting, severe rash, troubling medicine side effects, fever of 100.4\u00b0F (38.0\u00b0C) or higher (stable, not on chemo), or return to regular smoking",
         "Your team can adjust medications and support your quit plan",
         "Call clinic same day"],
    ]
    story.append(table_red_flag(
        ["Symptom / Situation", "Why It Matters", "Action"],
        rf_rows,
        col_widths=[2.35*inch, 2.65*inch, 1.70*inch],
    ))

    # ── PAYING FOR QUIT SUPPORT ──────────────────────────────
    story.append(spacer(12))
    story.append(section("Paying for Quit Support"))
    story.append(body("Costs and coverage change. Ask your care team, pharmacist, insurer, or quitline "
                      "about lower-cost options and any free medicine programs. Choose the product your "
                      "care team recommends; a brand name is usually not required."))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    header_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("specialty"):
        header_parts.append(esc(cfg["specialty"]))
    if header_parts:
        story.append(sub(" \u2014 ".join(header_parts)))
    if cfg.get("address_1"):
        story.append(body(esc(cfg["address_1"])))
        story.append(spacer(4))
    if cfg.get("address_2"):
        story.append(body(esc(cfg["address_2"])))
        story.append(spacer(4))

    story.append(sub("Phone"))
    if cfg.get("phone"):
        story.append(bold(f"Phone: {esc(cfg['phone'])}"))
    else:
        story.append(bold("Your care team phone: ___________________________"))
    story.append(spacer(4))
    story.append(bold("Life-threatening emergency: Call 911.  |  Mental health crisis: Call or text 988."))
    story.append(spacer(16))

    story.append(hr())
    sig_lines = []
    if cfg.get("doctor_name"):
        sig_lines.append(f"<b>{esc(cfg['doctor_name'])}</b>")
    if cfg.get("specialty"):
        sig_lines.append(esc(cfg["specialty"]))
    _loc_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("locations"):
        _loc_parts.append(esc(cfg["locations"]))
    if _loc_parts:
        sig_lines.append(" \u2014 ".join(_loc_parts))
    sig_lines.append(f"Document Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}")
    story.append(Paragraph("<br/>".join(sig_lines),
                            ParagraphStyle("closing", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=9, leading=13,
                                           textColor=GRAY_MED)))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("smoking-cessation")))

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
