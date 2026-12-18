#!/usr/bin/env python3
"""
Lung Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF from the v1.0 guide content.
Customizable: doctor name, institution, contact info, version date.
"""
from __future__ import annotations

import sys
import os
from xml.sax.saxutils import escape as xml_escape
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable
)
from reportlab.pdfgen import canvas as canvasmod
from journal_pages import build_journal_story, journal_config_for_guide


def esc(val) -> str:
    return xml_escape(str(val or ""))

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

    if cfg.get("patient_name"):
        story.append(Paragraph(f"Prepared for: <b>{esc(cfg['patient_name'])}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    if cfg.get("doctor_name"):
        story.append(Paragraph(esc(cfg["doctor_name"]), ST["cover_author"]))
    if cfg.get("specialty"):
        story.append(Paragraph(esc(cfg["specialty"]), ST["cover_author"]))
    _cover_inst = esc(cfg.get("institution", ""))
    _cover_locs = esc(cfg.get("locations", ""))
    if _cover_inst or _cover_locs:
        _inst_line = f"{_cover_inst} \u2014 {_cover_locs}" if (_cover_inst and _cover_locs) else (_cover_inst or _cover_locs)
        story.append(Paragraph(_inst_line, ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}", ST["cover_author"]))
    story.append(Paragraph("Patient guidance informed by NCCN and published radiation oncology guidelines",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome"))
    opening = ("Lung radiation plans are not all the same. Some people have a few focused treatments. "
               "Others have several weeks of radiation, sometimes with chemotherapy. Some receive cancer "
               "medicine after radiation. Side effects depend on the area treated, the radiation plan, other "
               "treatments, and your health. Your care team will tell you which parts of this guide apply to you.")
    story.append(body(opening))
    story.append(body("This guide contains guidance informed by oncology guidelines to protect your lungs, manage side effects, "
                      "and keep you as healthy as possible during and after treatment. "
                      "<b>Read it. Follow it. Ask questions.</b>"))
    story.append(spacer(6))

    # Timeline table
    story.append(sub("The Treatment Timeline (Typical Multi-Week Course)"))
    timeline_data = [
        ["The Setup",    "1\u20132",       "Many people have few symptoms at first. Start skin and nutrition routines early. "
                                          "Do not assume new shortness of breath is normal \u2014 see Sections 5 and 11."],
        ["The Ramp Up",  "3\u20134",       "Cough begins. Swallowing may feel tender. Fatigue increases."],
        ["The Peak",     "4\u20136",       "Esophagitis (if in the field) is strongest. Cough worsens. Fatigue is profound."],
        ["The Recovery", "1\u20134 weeks\npost-RT", "Acute symptoms (swallowing soreness, fatigue) may peak for 1\u20132 weeks after finishing, then improve over 2\u20134 weeks; cough and energy recover more gradually over weeks\u2013months."],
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
         "Smoking can make treatment harder and is linked with worse cancer outcomes. Quitting helps even after "
         "a cancer diagnosis. Tobacco dependence is a medical condition, not a failure of willpower. Tell us what "
         "you use, including cigarettes, vaping, cigars, or smokeless tobacco. We can offer counseling and medicines "
         "without judgment. Ask your care team which options are safe for you."),
        ("2. Watch for Pneumonitis \u2014 The Big One",
         "About 1 in 3 people develop some lung inflammation; most cases are treatable. Call 911 for chest pain or "
         "severe trouble breathing; go to the ER now for fever of 100.4\u00b0F (38.0\u00b0C) or higher if you are on "
         "chemotherapy with known or possible low white blood cell counts (neutropenia), shaking chills, or feeling "
         "very ill; otherwise call your oncology team the same day for a new or worsening cough, shortness of breath, "
         "or fever."),
        ("3. Stay Ahead of Esophagitis",
         "Radiation is aimed at the cancer. If the food pipe, called the esophagus, is close to the treatment area, "
         "it may become irritated. Not everyone develops pain with swallowing. Tell your care team early if swallowing "
         "hurts, food feels stuck, you cough while eating, or you are drinking less. Ask your care team what foods and "
         "medicines are safe for you."),
        ("4. Keep Moving \u2014 Even 10 Minutes Helps",
         "Regular light activity can improve fitness, strength, fatigue, and daily function. Start with a small amount "
         "of walking or another activity that feels safe, and build up with guidance from your care team. Stop and call "
         "for chest pain, dizziness, or unusual shortness of breath. Pursed-lip breathing may slow breathing and ease "
         "the feeling of breathlessness, but it does not replace medical care."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))

    # ── SECTION 1: SKIN CARE ────────────────────────────────
    story.append(section("Section 1 \u2014 Skin Care"))
    story.append(body("Skin in the treatment area may become dry, itchy, pink or red, darker, or tender. Some people "
                      "have little or no visible change. Wash gently with lukewarm water and mild, fragrance-free soap. "
                      "Avoid rubbing the area. Ask your radiation team about shaving, moisturizer, dressings, creams, "
                      "and sun protection for your skin."))

    story.append(sub("Daily Skin Maintenance"))
    story.append(bullet("<b>Moisturize:</b> Apply liberally 2\u20133 times daily. Recommended: Aquaphor, Eucerin, "
                        "CeraVe, or Calendula cream."))
    story.append(bullet("<b>Clothing:</b> Soft, loose cotton shirts. Avoid tight bras or clothing that rubs."))
    story.append(bullet("<b>Avoid:</b> Hot water, perfume, tape, and vigorous scrubbing."))

    story.append(sub("When Skin Breaks Down"))
    story.append(body("If skin becomes raw, blistered, or weepy (usually weeks 4\u20136): "
                      "<b>Tell your nurse immediately.</b> We may prescribe silver sulfadiazine cream, "
                      "hydrogel dressings, or silicone patches."))

    # ── SECTION 2: ESOPHAGITIS ──────────────────────────────
    story.append(section("Section 2 \u2014 Esophagitis (Swallowing Pain)"))
    story.append(callout("<b>Key fact:</b> If your esophagus is in the treatment area, esophagitis is a common ACUTE side effect of chest RT. "
                          "It typically starts weeks 2\u20133, peaks weeks 4\u20136, and improves over 2\u20134 weeks post-RT. "
                          "It is TEMPORARY."))

    story.append(sub("Timeline &amp; Symptoms"))
    story.append(bullet("<b>Weeks 2\u20133:</b> Mild throat/chest discomfort with swallowing."))
    story.append(bullet("<b>Weeks 4\u20136:</b> Sharp pain, burning sensation, difficulty swallowing solids."))
    story.append(bullet("<b>Post-RT:</b> Gradual improvement over 2\u20134 weeks."))
    story.append(spacer(4))

    story.append(sub("Dietary Modifications"))
    story.append(numbered(1, "<b>Soft, moist, bland foods:</b> Mashed potatoes, scrambled eggs, yogurt, smoothies, "
                             "refried beans, mac &amp; cheese, oatmeal, cream soups, soft pasta."))
    story.append(numbered(2, "<b>Avoid irritants:</b> Dry/crunchy (chips, toast), spicy, acidic (tomato, citrus, vinegar), "
                             "very hot, and alcohol."))
    story.append(numbered(3, "<b>Cold foods feel better:</b> Smoothies, ice cream, yogurt, milkshakes often soothe better than hot food."))
    story.append(numbered(4, "<b>Small, frequent meals:</b> 6 small meals are easier than 3 large ones."))
    story.append(spacer(4))

    story.append(sub("Pain Management"))
    story.append(body("Ask your care team which pain medicine is safe for you and follow the written plan they give you. "
                      "Numbing medicine can make swallowing less safe. Use it only if your care team prescribes it, and "
                      "ask your care team when it is safe to eat. Do not make or change a lidocaine mixture on your own. "
                      "Call the same day if pain keeps you from drinking or taking medicines."))

    story.append(sub("Acid Reflux Management"))
    story.append(bullet("Sit upright for 30 minutes after eating."))
    story.append(bullet("No eating within 3 hours of bedtime."))
    story.append(bullet("Avoid trigger foods (spicy, fatty, acidic)."))
    story.append(bullet("Proton pump inhibitor (omeprazole) if prescribed."))

    # ── SECTION 3: COUGH MANAGEMENT ─────────────────────────
    story.append(section("Section 3 \u2014 Cough Management"))
    story.append(body("Tell the oncology team about a new or changing cough before treating it on your own. Infection, "
                      "reflux, choking, a blood clot, cancer, or lung inflammation can cause a cough. Ask your care team "
                      "or pharmacist which cough medicine is safe with your other medicines. Cough medicine should never "
                      "delay a call for fever, blood in mucus, chest pain, or shortness of breath."))

    story.append(callout("<b>ALERT:</b> A new or worsening cough \u2014 especially weeks to months after treatment ends, "
                          "though timing varies \u2014 can be a sign of pneumonitis or other lung problems. "
                          "Call your oncology team the same day (or call 911 for severe trouble breathing, "
                          "chest pain, or heavy coughing up blood)."))

    # ── SECTION 4: PNEUMONITIS ──────────────────────────────
    story.append(section("Section 4 \u2014 Pneumonitis: The Big One to Watch For"))
    story.append(body("Pneumonitis is lung inflammation that can happen after chest radiation or with some cancer medicines. "
                      "Your risk depends on the radiation plan, your lung health, and other treatments. Ask your doctor about "
                      "your own risk. Call 911 for chest pain or severe trouble breathing; go to the ER now for a fever of "
                      "100.4\u00b0F (38.0\u00b0C) or higher if you are on chemotherapy with known or possible low white blood cell "
                      "counts (neutropenia), shaking chills, or feeling very ill; otherwise report a new or worsening cough, "
                      "shortness of breath, or fever to your oncology team the same day."))
    story.append(body("About 1 in 3 people develop some lung inflammation; most cases are treatable."))

    story.append(sub("What It Is &amp; When It Happens"))
    story.append(body("Lung inflammation most often starts weeks to months after chest radiation, but new breathing symptoms "
                      "at any time need prompt review. Infection, a blood clot, COPD, a heart problem, cancer, and treatment "
                      "effects can look alike. CT findings may give clues, but radiation and immune-related patterns can "
                      "overlap. "
                      "Your team may check your oxygen level, order scans, and test for other causes before choosing treatment. "
                      "Do not start leftover steroids on your own; ask your care team."))

    story.append(sub("Symptoms (Call Your Oncology Team the Same Day \u2014 Call 911 if Severe)"))
    story.append(bullet("<b>New or worsening shortness of breath</b> \u2014 most common sign"))
    story.append(bullet("<b>New or worsening dry cough</b>"))
    story.append(bullet("<b>Fever</b> (see Section 11 right away if you are on chemotherapy)"))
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

    story.append(sub("Why Follow-Up Appointments Matter"))
    story.append(body("Keep your follow-up visits even if you feel well. Your schedule depends on the type of radiation, "
                      "other cancer treatment, symptoms, and health history. CT scans are the main follow-up imaging test "
                      "after treatment meant to cure lung cancer. Lung function or heart tests may be useful for some people, "
                      "but they are not needed on the same schedule for everyone. Call between visits for new symptoms."))

    # ── SECTION 5: SHORTNESS OF BREATH ──────────────────────
    story.append(section("Section 5 \u2014 Shortness of Breath &amp; Breathing"))
    story.append(body("Many people have few symptoms at first. Do not assume that new or worsening shortness of breath "
                      "is a normal side effect. Call the oncology team the same day. Call 911 for severe trouble breathing, "
                      "blue or gray lips, fainting, new confusion, or trouble speaking in full sentences."))

    story.append(sub("Breathing Exercises"))
    story.append(body("Regular light activity can improve fitness, strength, fatigue, and daily function. Start with a "
                      "small amount of walking or another activity that feels safe, and build up with guidance from your "
                      "care team. Stop and call for chest pain, dizziness, or unusual shortness of breath. Pursed-lip breathing "
                      "may slow breathing and ease the feeling of breathlessness, but it does not replace medical care."))
    story.append(spacer(4))

    story.append(sub("Energy Conservation"))
    story.append(bullet("<b>Pace yourself:</b> Alternate 10 minutes of activity with 5\u201310 minutes of rest."))
    story.append(bullet("<b>Sit for tasks:</b> Use a chair for cooking, getting dressed, showering."))
    story.append(bullet("<b>Ask for help:</b> No shame in help with stairs, heavy lifting, errands."))
    story.append(bullet("<b>Plan ahead:</b> Grocery shop on good days. Keep grab-and-go snacks ready."))

    # ── SECTION 6: FATIGUE ──────────────────────────────────
    story.append(section("Section 6 \u2014 Fatigue &amp; Exercise"))
    story.append(body("Fatigue from lung RT can be profound. Radiation, chemotherapy, and breathing difficulty all "
                      "contribute. Fatigue is <b>NOT laziness</b> \u2014 it is a real physiologic effect."))

    story.append(sub("What Helps (Evidence-Based)"))
    story.append(numbered(1, "Regular light activity can improve fitness, strength, fatigue, and daily function. Start with "
                             "a small amount of walking or another activity that feels safe, and build up with guidance from "
                             "your care team. Stop and call for chest pain, dizziness, or unusual shortness of breath. "
                             "Pursed-lip breathing may slow breathing and ease the feeling of breathlessness, but it does "
                             "not replace medical care."))
    story.append(numbered(2, "<b>Pacing:</b> Alternate activity/rest. Plan your day. Do light tasks on bad days."))
    story.append(numbered(3, "<b>Sleep:</b> Aim for 8+ hours nightly. Elevate head if you are coughing at night."))
    story.append(numbered(4, "<b>Nutrition:</b> High protein, regular meals. Dehydration worsens fatigue."))
    story.append(numbered(5, "<b>Accept help.</b> Let family/friends bring meals, run errands, drive you to appointments."))
    story.append(spacer(4))

    story.append(sub("Pulmonary Rehabilitation"))
    story.append(body("If fatigue or shortness of breath is severe, ask your team for a referral to pulmonary rehabilitation. "
                      "Specialized PT/OT can teach breathing techniques, chest wall stretches, and safe exercise progressions."))

    # ── SECTION 7: NUTRITION ────────────────────────────────
    story.append(section("Section 7 \u2014 Nutrition &amp; Weight"))
    story.append(body("Good nutrition fuels healing and helps you tolerate treatment. "
                      "Weight loss is common; preventing it is critical."))

    story.append(sub("The Rules"))
    story.append(body("Your fluid and protein goals depend on your body size, kidneys, heart, medicines, and cancer treatment. "
                      "Follow the goals from your care team; ask your care team before changing them. Tell the team early if "
                      "swallowing hurts, you are eating or drinking less, you feel dizzy, you urinate much less, or your weight "
                      "is falling. Ask for a dietitian if eating becomes difficult."))
    story.append(spacer(4))

    story.append(callout("<b>Pro tip:</b> Before treatment starts, spend a weekend batch-cooking and freezing "
                          "soft, high-protein meals (soups, stews, chili, smoothie packs). "
                          "You will not feel like cooking during weeks 4\u20137."))

    # ── SECTION 8: SMOKING CESSATION ────────────────────────
    story.append(section("Section 8 \u2014 Smoking Cessation (CRITICAL)"))
    story.append(body("Smoking can make treatment harder and is linked with worse cancer outcomes. Quitting helps even "
                      "after a cancer diagnosis. Tobacco dependence is a medical condition, not a failure of willpower. "
                      "Tell us what you use, including cigarettes, vaping, cigars, or smokeless tobacco. We can offer "
                      "counseling and medicines without judgment. Ask your care team which options are safe for you."))

    # ── SECTION 9: IMMUNOTHERAPY ────────────────────────────
    story.append(section("Section 9 \u2014 Medicine After Chemoradiation (Durvalumab, Osimertinib)"))
    story.append(body("Medicine after chemoradiation depends on the type of lung cancer, tumor test results, response to "
                      "treatment, and your health. Durvalumab may be offered to some people with unresectable stage III "
                      "non-small cell lung cancer or limited-stage small cell lung cancer when the cancer has not grown. "
                      "For unresectable stage III non-small cell lung cancer with certain EGFR changes, osimertinib (Tagrisso) "
                      "may be an option after chemoradiation. Ask your medical oncologist which option fits your cancer and "
                      "which symptoms to report."))

    story.append(sub("Increased Pneumonitis &amp; Muscle-Reaction Risks"))
    story.append(body("Durvalumab can cause pneumonitis <b>independently</b> of radiation. "
                      "Combined risk is <b>higher than radiation alone.</b> "
                      "Be extra vigilant: call your oncology team the same day for any new or worsening breathing changes "
                      "(call 911 for severe trouble breathing, chest pain, fainting, or sudden severe muscle weakness, "
                      "drooping eyelids, or double vision)."))
    story.append(body("Osimertinib (Tagrisso) can also cause lung inflammation; report breathing changes the same day. "
                      "Rarely, osimertinib can also cause severe muscle pain or weakness (myositis with elevated muscle "
                      "enzymes/CPK) \u2014 report any unexplained muscle pain, tenderness, or weakness to your oncology team."))

    story.append(sub("Other Immune-Related Side Effects (Durvalumab)"))
    story.append(bullet("<b>Skin rash:</b> New rash on body (not just treated area)"))
    story.append(bullet("<b>Diarrhea:</b> Loose stools, increased frequency"))
    story.append(bullet("<b>Thyroid changes:</b> Fatigue, weight gain/loss, temperature intolerance"))
    story.append(bullet("<b>Joint/muscle pain:</b> New onset arthralgia or myalgia"))
    story.append(bullet("<b>Hepatitis:</b> Jaundice, dark urine, light stools (rare)"))
    story.append(spacer(4))

    story.append(callout("<b>IMPORTANT:</b> Call your oncology team the same day for new or worsening symptoms "
                          "(and call 911 for severe emergencies). Immune-related side effects can affect any organ "
                          "and may develop weeks to months after starting durvalumab."))

    # ── SECTION 10: EMOTIONAL SUPPORT ───────────────────────
    story.append(section("Section 10 \u2014 Emotional Support &amp; Caregivers"))
    story.append(body("Lung cancer carries a unique burden. Many patients feel guilt (smoking history or perceived risk factors). "
                      "<b>Cancer is NOT your fault.</b> You are not radioactive. You deserve compassion \u2014 from your team and from yourself."))

    story.append(sub("Mental Health Support"))
    story.append(bullet("Talk to our social worker or chaplain. They are here for this."))
    story.append(bullet("Ask about support groups (LUNGevity Foundation, American Lung Association)."))
    story.append(bullet("If anxiety or depression interferes with daily life, we can prescribe medication."))
    story.append(bullet("External-beam radiation does not make you radioactive. Family and friends may be with you before "
                        "and after treatment, but they must leave the treatment room while the machine is on. The radiation "
                        "therapists can see, hear, and speak with you during treatment."))

    story.append(sub("For Caregivers"))
    story.append(bullet("<b>Batch-cook and freeze meals</b> before treatment starts."))
    story.append(bullet("<b>Drive them to appointments</b> if possible (fatigue + pain meds = unsafe driving)."))
    story.append(bullet("<b>Remind them to do breathing exercises</b> \u2014 compliance drops when they feel terrible."))
    story.append(bullet("<b>Take care of yourself too.</b> Caregiver burnout is real. Ask about respite care."))

    # ── RED FLAGS ───────────────────────────────────────────
    story.append(PageBreak())
    story.append(section("Section 11 \u2014 Red Flags: When to Call Us"))
    _rf_phone = esc(cfg["phone"]) if cfg.get("phone") else "___________________________"
    story.append(bold("Call 911 now for severe or sudden trouble breathing, blue or gray lips, fainting, new "
                      "confusion, trouble speaking in full sentences, new chest pressure or severe chest pain, "
                      "heavy or ongoing coughing up blood, or sudden leg swelling with shortness of breath. "
                      "Do not drive yourself. Go to the ER now if you are on chemotherapy with known or possible "
                      "neutropenia (low white blood cells) and have a fever of 100.4\u00b0F (38.0\u00b0C) or higher, "
                      "shaking chills, or feel very ill \u2014 tell them you are on chemotherapy. Call our clinic "
                      "the same day for the remaining symptoms below. The Action column tells you which. "
                      f"Radiation oncology phone: {_rf_phone}."))
    story.append(spacer(4))

    red_flags = [
        ["Severe or sudden trouble breathing, blue/gray lips, or trouble speaking in full sentences",
         "Possible severe pneumonitis, blood clot, or airway/heart emergency",
         "Call 911"],
        ["New chest pressure, severe chest pain, fainting, or new confusion",
         "Possible heart emergency, blood clot, or low oxygen",
         "Call 911"],
        ["Heavy or ongoing coughing up blood",
         "Risk of serious airway bleeding",
         "Call 911"],
        ["Sudden leg swelling with shortness of breath",
         "Possible blood clot (DVT / pulmonary embolism)",
         "Call 911"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "May indicate serious infection requiring urgent antibiotics",
         "Go to ER now if on chemo with known/possible neutropenia or chills; otherwise call clinic same day"],
        ["New or worsening cough, or mild shortness of breath",
         "Possible pneumonitis, infection, or other lung change",
         "Call clinic same day"],
        ["Any new streaks of blood in mucus",
         "Needs prompt oncology evaluation",
         "Call clinic same day"],
        ["Trouble swallowing fluids or medicines, much less urine, or dizziness",
         "Risk of dehydration or severe esophagitis",
         "Call clinic same day"],
        ["Unexplained muscle pain, tenderness, or weakness (on osimertinib or immunotherapy)",
         "Possible myositis or immune-related reaction",
         "Call clinic same day (Call 911 if drooping eyelids, double vision, or trouble breathing)"],
        ["Pain or nausea that is not controlled",
         "Stronger symptom options are available",
         "Call clinic same day"],
    ]
    rf_table = Table(
        [[Paragraph("Symptom", ST["red_flag_header"]),
          Paragraph("Why It Matters", ST["red_flag_header"]),
          Paragraph("Action", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]),
          Paragraph(w, ST["table_cell"]),
          Paragraph(a, ST["table_cell_bold"])]
         for s, w, a in red_flags],
        colWidths=[1.85*inch, 2.85*inch, 2.0*inch],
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

    story.append(sub("CT Surveillance"))
    story.append(body("You will have follow-up CT scans per your oncology schedule to monitor for recurrence or new lung nodules. "
                      "Attend all scheduled scans."))

    story.append(sub("Esophageal Stricture (Rare)"))
    story.append(body("If esophagitis was severe, rarely the esophagus can scar and narrow (stricture). "
                      "If you develop progressive difficulty swallowing months/years later, let us know. "
                      "Dilation is available if needed."))

    story.append(sub("Second Cancers"))
    story.append(body("People treated for lung cancer have a higher risk of developing another lung or tobacco-related cancer. "
                      "Stay tobacco-free, limit alcohol, keep your scheduled CT surveillance, and report any new cough, "
                      "shortness of breath, unexplained weight loss, or other persistent symptoms."))

    # ── RECOMMENDED PRODUCTS ───────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Below are commonly recommended products. These are suggestions, not endorsements \u2014 "
                      "equivalent brands work fine."))
    story.append(spacer(4))

    products = [
        ["Skin Care",   "Aquaphor Healing Ointment",       "~$12"],
        ["Skin Care",   "Eucerin Original",                "~$10"],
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
    story.append(callout("If your care team prescribes lidocaine, pain medicines, quit-smoking medicines, or "
                          "anti-nausea medicines, they will be sent to your pharmacy."))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    _hdr_inst = esc(cfg.get("institution", ""))
    _hdr_spec = esc(cfg.get("specialty", ""))
    if _hdr_inst or _hdr_spec:
        _hdr = f"{_hdr_inst} — {_hdr_spec}" if (_hdr_inst and _hdr_spec) else (_hdr_inst or _hdr_spec)
        story.append(sub(_hdr))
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
    story.append(spacer(10))
    story.append(bold("If you are experiencing a life-threatening emergency, call 911."))

    story.append(spacer(30))
    story.append(hr())
    _c_inst = esc(cfg.get("institution", ""))
    _c_locs = esc(cfg.get("locations", ""))
    _loc = f"{_c_inst} \u2014 {_c_locs}" if (_c_inst and _c_locs) else (_c_inst or _c_locs)
    _closing_lines = []
    if cfg.get("doctor_name"):
        _closing_lines.append(f"<b>{esc(cfg['doctor_name'])}</b>")
    if cfg.get("specialty"):
        _closing_lines.append(esc(cfg["specialty"]))
    if _loc:
        _closing_lines.append(_loc)
    _closing_lines.append(f"Document Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}")
    story.append(Paragraph("<br/>".join(_closing_lines),
                            ParagraphStyle("closing", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=9, leading=13,
                                           textColor=GRAY_MED)))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("lung")))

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
