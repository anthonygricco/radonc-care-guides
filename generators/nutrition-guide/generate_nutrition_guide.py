#!/usr/bin/env python3
"""
Eating Well During Radiation Therapy — Nutrition Guide PDF Generator
Generates a polished nutrition guide for cancer patients during active radiation treatment.
Covers calorie/protein targets, managing side effects, tube feeding, food safety, and products.
Customizable: doctor name, institution, contact info.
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
                        "Eating Well During Radiation Therapy — Nutrition Guide")
        self.drawRightString(PAGE_W - MARGIN_R, PAGE_H - MARGIN_T + 18,
                             self.cfg["doctor_name"])
        # footer
        self.setFont("Helvetica", 8)
        self.setFillColor(GRAY_MED)
        self.drawCentredString(PAGE_W / 2, MARGIN_B - 20, f"Page {page_num - 1}")
        self.restoreState()


def esc(val) -> str:
    return xml_escape(str(val))


# ── Document builder ───────────────────────────────────────────
def build_guide(output_path: str, cfg: dict | None = None):
    cfg = {**DEFAULTS, **(cfg or {})}
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 1.0 * inch))
    story.append(Paragraph("Eating Well During Radiation Therapy", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Your Nutrition Guide for Treatment &amp; Recovery", ST["cover_sub"]))
    story.append(spacer(40))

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
    story.append(Paragraph("Evidence-based guidance from ESPEN 2021, ASPEN 2026 (H&amp;N), MASCC/ISOO, ASTRO, MSK, and MD Anderson",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── SECTION 1: WHY NUTRITION MATTERS ──────────────────
    story.append(section("Section 1: Why Nutrition Matters During Radiation"))
    story.append(body("Nutrition support can help you keep your strength and stay on treatment. If food changes and nutrition drinks "
                      "are not enough, tube feeding may help with nutrition, fluids, and medicines. A feeding tube does not guarantee "
                      "fewer hospital visits, uninterrupted treatment, better cancer control, or longer life. Your care team will "
                      "review the possible benefits and risks with you."))
    story.append(spacer(6))

    story.append(sub("The Numbers"))
    story.append(bullet("Head &amp; Neck RT: 35-60% arrive malnourished; up to 88% become malnourished during treatment"))
    story.append(bullet("Esophageal cancer RT: 85% malnutrition, 79% weight loss during treatment"))
    story.append(bullet("Critical weight loss (5% or more) occurs in 60% of patients by end of RT"))
    story.append(bullet("Weight loss during RT is associated with worse overall survival and progression-free survival"))
    story.append(spacer(6))

    story.append(sub("Your Goals During Treatment"))
    story.append(bullet("Maintain your weight (or lose as little as possible)"))
    story.append(bullet("Meet your protein and calorie targets"))
    story.append(bullet("Stay hydrated"))
    story.append(bullet("Manage side effects through food choices"))
    story.append(spacer(6))

    # ── SECTION 2: NUTRITIONAL TARGETS ──────────────────────
    story.append(section("Section 2: Your Nutritional Targets"))

    story.append(sub("Calories"))
    story.append(body("These calorie and protein numbers are starting estimates, not a plan for everyone. Your needs depend on your "
                      "treatment, weight trend, strength, symptoms, and health conditions. Ask for an individual plan if you have "
                      "diabetes, obesity, kidney or liver disease, swelling, or another prescribed diet. The goal is to protect your "
                      "strength and muscle while avoiding unwanted weight loss."))
    story.append(body("<b>Simple calculation example:</b> A 150-lb (68 kg) person needs approximately <b>1,700\u20132,040 calories per day</b> during RT (or 2,040 or more for H&amp;N cancer)."))
    story.append(spacer(6))

    story.append(sub("Protein"))
    story.append(body("A common starting range is <b>1.0\u20131.5 g/kg/day</b> (for a 150-lb person, about <b>68\u2013102 grams of protein per day</b>). <b>Your dietitian sets your exact target</b> based on your cancer type, weight trend, and kidney health."))
    story.append(spacer(6))

    story.append(sub("Hydration"))
    story.append(body("Ask your care team how much fluid is right for you, especially if you have kidney or heart disease, "
                      "a fluid limit, vomiting, or diarrhea (see Section 5 for hydration tips and dehydration signs)."))
    story.append(spacer(6))

    targets_data = [
        ["Calories", "25\u201330 cal/kg (H&amp;N: 30 or more)", "1,700\u20132,040 for 150 lb"],
        ["Protein", "1.0\u20131.5 g/kg (your dietitian sets your exact target)", "68\u2013102 g for 150 lb"],
        ["Fluids", "Ask your care team", "Your goal may be higher if you have diarrhea or vomiting"],
        ["Meals", "6\u20138 small meals", "Every 2\u20133 hours"],
        ["Weigh yourself", "2x per week", "Track trends, not daily fluctuations"],
    ]
    story.append(table_green(
        ["Target", "Goal", "Example"],
        targets_data,
        col_widths=[1.4*inch, 2.7*inch, 2.6*inch],
    ))

    # ── SECTION 3: MANAGING SIDE EFFECTS ────────────────────
    story.append(PageBreak())
    story.append(section("Section 3: Managing Side Effects Through Food"))
    story.append(body("Radiation affects different parts of your body differently. The strategies below are organized by side effect."))
    story.append(spacer(6))

    story.append(sub("Mouth &amp; Throat Pain (Mucositis) \u2014 Head &amp; Neck Radiation Therapy"))
    story.append(body("<b>Timeline:</b> Affects up to 91% of H&amp;N RT patients; begins weeks 1-3."))
    story.append(spacer(4))
    story.append(body("<b>What to eat:</b> Soft, moist, room-temperature or cold foods. Examples: smoothies, yogurt, pudding, mashed potatoes, oatmeal, scrambled eggs, ice cream."))
    story.append(spacer(4))
    story.append(body("<b>What to avoid:</b> Citrus, tomatoes, spicy foods, rough/crunchy textures, very hot foods."))
    story.append(spacer(4))
    story.append(body("<b>Pain management tips:</b> Ask your team about timing prescribed pain medicine before eating and trying a salt-and-soda rinse before meals. If viscous lidocaine rinse is prescribed, do not eat or drink for 60 minutes afterward because mouth numbness increases choking risk."))
    story.append(spacer(4))
    story.append(body("<b>Supplements under study:</b> Curcumin, glutamine, and arginine may help selected patients, but they are not "
                      "standard care for everyone. Products can differ and may interact with cancer treatment. Ask your oncology team "
                      "to check the exact product before you use it."))
    story.append(spacer(6))

    story.append(sub("Difficulty Swallowing (Dysphagia)"))
    story.append(body("Radiation can make swallowing hard. A speech-language pathologist can tell you which foods, drinks, and exercises "
                      "are safest for you. Many centers use the IDDSI system to name food textures and drink thicknesses. Do not thicken "
                      "drinks or change textures on your own. Ask your swallowing team for your safe level. Call your care team if you "
                      "cough or choke, have a wet or gurgly voice, or feel food stick."))
    story.append(spacer(6))

    story.append(sub("Nausea &amp; Vomiting \u2014 Abdominal, Pelvic, or Chest Radiation"))
    story.append(body("Your nausea plan depends on the area being treated and any cancer medicines you receive. Ask your care team "
                      "whether your anti-nausea medicine is meant to prevent symptoms or be used only when symptoms occur. Do not fast "
                      "before radiation unless your treatment team tells you to. Ask whether a small, bland meal before treatment may help."))
    story.append(spacer(4))
    story.append(body("<b>Anti-nausea foods:</b> Ginger (tea, candy, fresh \u2014 check with your care team if you take blood thinners), lemon water, peppermint tea, saltines, bland starchy foods (white rice, toast, plain potatoes)."))
    story.append(spacer(4))
    story.append(body("<b>Temperature trick:</b> Serve food room temperature or cold (reduces nausea-inducing smells)."))
    story.append(spacer(6))

    story.append(sub("Diarrhea — Pelvic or Abdominal Radiation"))
    story.append(body("<b>Prevalence:</b> Affects 50-80% of pelvic/abdominal RT patients."))
    story.append(spacer(4))
    story.append(body("During active diarrhea, lower-fiber foods may help for a short time. Choose foods that still provide protein and "
                      "calories, such as eggs, chicken, fish, tofu, smooth nut butter, white rice or pasta, potatoes without skin, and "
                      "yogurt if tolerated. Do not live on the BRAT diet alone. Ask your care team when to add other foods back."))
    story.append(spacer(4))
    story.append(body("<b>What to avoid:</b> High-fiber foods, raw vegetables, milk and soft cheese (temporarily), caffeine, artificial sweeteners (sorbitol)."))
    story.append(spacer(4))
    story.append(body("<b>Probiotics:</b> A specific probiotic may help prevent diarrhea for some people receiving radiation. The product "
                      "and timing matter. Do not start one on your own. Ask your cancer team first, especially if you have low "
                      "infection-fighting blood cells (neutropenia), a central line, severe mouth or bowel sores, or are very ill."))
    story.append(spacer(4))
    story.append(body("Tell your cancer team when diarrhea starts or is getting worse. Count how many more stools you have than on a "
                      "normal day. Call the same day for fever of 100.4\u00b0F (38.0\u00b0C) or higher (go to the ER now if you are on "
                      "chemotherapy and may have low white blood cells or shaking chills), blood or black stool, strong belly pain, "
                      "dizziness, very little urine, or trouble drinking. If you receive immunotherapy, report diarrhea right away. "
                      "Ask your care team before starting a diarrhea medicine, probiotic, or fiber product."))
    story.append(spacer(6))

    story.append(sub("Taste Changes (Dysgeusia)"))
    story.append(body("<b>Timing:</b> Common during H&amp;N RT; may persist months after treatment ends."))
    story.append(spacer(4))
    story.append(body("<b>Strategies:</b> Experiment with tart/sour flavors (lemon, vinegar), umami flavors (soy sauce, parmesan, mushrooms), stronger seasonings."))
    story.append(spacer(4))
    story.append(body("<b>Metallic taste tip:</b> Use plastic utensils instead of metal."))
    story.append(spacer(4))
    story.append(body("<b>Zinc:</b> Zinc has not been shown to help every patient with taste changes or mouth sores. Too much can cause "
                      "copper deficiency, low blood counts, nerve problems, and medicine interactions. Ask your care team before taking zinc."))
    story.append(spacer(4))
    story.append(body("<b>Recovery:</b> Taste usually returns gradually 1-6 months after RT ends."))
    story.append(spacer(6))

    story.append(sub("Dry Mouth (Xerostomia) \u2014 Head &amp; Neck Radiation"))
    story.append(body("<b>Strategy:</b> Add sauces, gravies, and broths to all foods."))
    story.append(bullet("Dip dry foods in liquid before eating"))
    story.append(bullet("Sip water constantly throughout meals"))
    story.append(bullet("Sugar-free gum or lozenges stimulate saliva production"))
    story.append(bullet("Medications: pilocarpine, cevimeline (ask your doctor)"))
    story.append(bullet("Artificial saliva products: Biotene, XyliMelts"))
    story.append(spacer(6))

    story.append(sub("Loss of Appetite &amp; Early Satiety"))
    story.append(body("<b>Strategy:</b> Eat calorie-dense foods, not volume-dense. Prioritize protein and calories FIRST (before filling up on vegetables)."))
    story.append(spacer(4))
    story.append(body("<b>Liquid calories count:</b> Smoothies, milkshakes, nutritional supplements all contribute to your daily targets."))
    story.append(spacer(4))
    story.append(body("<b>Accessibility:</b> Keep snacks visible and accessible (nightstand, car, desk)."))
    story.append(spacer(4))
    story.append(body("<b>Structured eating:</b> Set timers to eat every 2-3 hours even if you're not hungry."))

    # ── SECTION 4: HIGH-CALORIE POWER FOODS ──────────────────
    story.append(PageBreak())
    story.append(section("Section 4: High-Calorie, High-Protein Power Foods"))
    story.append(body("These are the foods that pack the most nutrition into small portions."))
    story.append(spacer(6))

    power_foods_data = [
        ["Eggs (scrambled/boiled)", "6g protein, 70 cal each", "Cheap, versatile, quick"],
        ["Greek yogurt (full-fat)", "15-20g protein, 150-200 cal/cup", "Add granola or fruit"],
        ["Peanut/almond butter", "7g protein, 190 cal per 2 tbsp", "Add to smoothies, toast, oatmeal"],
        ["Avocado", "3g protein, 240 cal per fruit", "Add to smoothies, toast, salads"],
        ["Cheese (any kind)", "7g protein, 110 cal per oz", "Snack or add to meals"],
        ["Nuts &amp; trail mix", "5-7g protein, 170 cal per 1/4 cup", "Easy to keep nearby"],
        ["Olive oil", "0 protein, 120 cal per tbsp", "Add to soups, pasta, vegetables"],
        ["Boost VHC shake", "22g protein, 530 cal per 8oz", "Complete liquid meal"],
        ["Ice cream (full-fat)", "3-5g protein, 270 cal per cup", "Yes, ice cream counts!"],
    ]
    story.append(table_simple(
        ["Food", "Nutrition per serving", "Notes"],
        power_foods_data,
        col_widths=[2.0*inch, 2.3*inch, 2.5*inch],
    ))
    story.append(body("<b>High-protein, lower-calorie drinks:</b> These may help when you need more protein but not more calories. Ask your "
                      "dietitian which type of nutrition drink fits your goal."))
    story.append(spacer(6))

    # ── SECTION 5: HYDRATION ────────────────────────────────
    story.append(section("Section 5: Hydration"))
    story.append(body("Ask your care team how much fluid is right for you. Vomiting, diarrhea, fever, kidney or heart disease, diabetes, "
                      "and a fluid limit can change what is safe. If you are losing fluid, ask whether you need an oral rehydration drink. "
                      "Call your care team for dizziness, confusion, very dark or low urine, or trouble keeping fluids down."))
    story.append(spacer(6))

    story.append(sub("What Counts as Fluid"))
    story.append(body("Water, broth, sports drinks, popsicles, ice chips, juice, decaf tea, milkshakes, soups."))
    story.append(spacer(6))

    story.append(sub("Signs of Dehydration"))
    story.append(bullet("Urinating much less often or very dark urine"))
    story.append(bullet("Dry lips and mouth"))
    story.append(bullet("Dizziness, especially when standing up"))
    story.append(bullet("Headache, unusual sleepiness, or new confusion"))
    story.append(spacer(6))

    story.append(sub("When to Call Your Team"))
    story.append(bullet("Trouble keeping fluids down (do not wait \u2014 call the same day)"))
    story.append(bullet("Dizziness when standing up, very little dark urine, or unusual sleepiness"))
    story.append(bullet("IV hydration may be available at your cancer center if you're struggling"))
    story.append(spacer(6))

    story.append(sub("Practical Tips"))
    story.append(bullet("Keep an insulated water bottle nearby at all times"))
    story.append(bullet("Sip throughout the day (not large amounts at once)"))
    story.append(bullet("Flavor water with fruit slices or mint to make it more appealing"))
    story.append(bullet("Track intake: mark off 8 oz cups as you drink them"))

    # ── SECTION 6: TUBE FEEDING ─────────────────────────────
    story.append(PageBreak())
    story.append(section("Section 6: Tube Feeding — A Tool, Not a Failure"))
    story.append(body("<b>If your medical team recommends a feeding tube, this is a tool to help you get nutrition, fluids, and medicines when eating and drinking are not enough — not a sign of failure.</b>"))
    story.append(spacer(6))

    story.append(sub("When It's Recommended"))
    story.append(bullet("Some patients benefit from a feeding tube placed before problems become severe; others may need one only if "
                        "eating or drinking falls behind. Your team will decide with you based on weight trend, swallowing, expected "
                        "treatment effects, other health problems, and your preferences."))
    story.append(bullet("Esophageal cancer radiation when severe esophagitis makes eating or drinking too difficult"))
    story.append(spacer(6))

    story.append(sub("How It Works"))
    story.append(body("A <b>PEG tube</b> (percutaneous endoscopic gastrostomy) is the most common type — a small tube placed directly into your stomach. "
                      "Most tubes are temporary and removed after treatment recovery."))
    story.append(spacer(6))

    story.append(sub("Benefits"))
    story.append(bullet("Can provide nutrition, fluids, and medicines even if swallowing is too painful"))
    story.append(spacer(6))
    story.append(sub("ASPEN 2026 H&amp;N Cancer Nutrition Pathway"))
    story.append(body("The 2026 ASPEN guideline for adults with head and neck cancer recommends:"))
    story.append(bullet("<b>Malnutrition screening at first presentation</b> and regularly throughout treatment/recovery"))
    story.append(bullet("<b>Comprehensive assessment</b> with validated oncology nutrition tools (PG-SGA)"))
    story.append(bullet("<b>Nutrition follow-up during recovery:</b> Head-and-neck treatment side effects may worsen for a short time "
                        "after radiation ends. Keep regular dietitian and swallowing-team visits during treatment and early recovery. "
                        "Ask for help before weight loss becomes severe."))
    story.append(bullet("<b>Interdisciplinary management</b> including speech pathology for swallowing"))

    # ── SECTION 7: FOOD SAFETY ─────────────────────────────
    story.append(section("Section 7: Food Safety — What You Actually Need to Know"))
    story.append(body("<b>You may have heard of a 'neutropenic diet.'</b> For most people getting radiation for solid tumors, "
                      "routine neutropenic diets are not recommended. Meta-analyses have not shown a proven reduction in infection "
                      "or mortality from neutropenic diets. Careful food safety matters more than avoiding fresh foods. "
                      "Focus on these 4 basic food safety rules."))
    story.append(spacer(6))

    story.append(sub("The 4 Rules of Food Safety"))
    story.append(numbered("1", "<b>CLEAN:</b> Wash hands, surfaces, utensils before preparing food."))
    story.append(numbered("2", "<b>SEPARATE:</b> Keep raw meat away from other foods; use separate cutting boards."))
    story.append(numbered("3", "<b>COOK:</b> Cook meats to safe internal temperatures: 165°F poultry, 145°F pork/fish, 160°F ground beef."))
    story.append(numbered("4", "<b>CHILL:</b> Refrigerate food within 2 hours; don't eat leftovers >3 days old."))
    story.append(spacer(6))

    story.append(sub("Foods to Avoid During Radiation"))
    story.append(bullet("Raw or undercooked meat, eggs, fish"))
    story.append(bullet("Unpasteurized dairy products"))
    story.append(bullet("Unwashed produce"))
    story.append(spacer(6))

    story.append(callout("Most people receiving radiation for a solid tumor do not need a special ‘neutropenic diet.’ Some cancers and "
                         "treatment plans can lower infection-fighting blood cells. Follow safe food-handling rules, and ask your care "
                         "team whether you need extra precautions."))

    # ── SECTION 8: RED FLAGS ────────────────────────────────
    story.append(PageBreak())
    story.append(section("Section 8: When to Worry \u2014 Weight &amp; Nutrition Red Flags"))
    phone_text = esc(cfg["phone"]) if cfg.get("phone") else "___________________________"
    story.append(body(f"<b>Radiation oncology phone:</b> {phone_text}. "
                      "<b>Call 911</b> for severe trouble breathing, chest pain, fainting, sudden confusion, or choking that does not clear. "
                      "<b>Go to the ER now</b> for a fever of 100.4\u00b0F (38.0\u00b0C) or higher if you are on chemotherapy and may have low white blood cells or shaking chills (tell the ER team you are on chemotherapy), or if you have severe dehydration with fainting or confusion. "
                      "<b>Call our clinic the same day</b> if eating or drinking drops sharply, you have trouble keeping fluids down, diarrhea or vomiting is worsening, swallowing liquids becomes hard, you cough or choke with meals, pain keeps you from eating, you are losing weight quickly, or you have a fever of 100.4\u00b0F (38.0\u00b0C) or higher when not on chemotherapy. Do not use a portal message for an emergency."))
    story.append(spacer(6))

    red_flags_data = [
        ["Severe trouble breathing, chest pain, fainting, sudden confusion, or choking that does not clear",
         "Life-threatening airway, heart, or neurologic emergency",
         "Call 911"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher while on chemotherapy (possible low white blood cells) or with shaking chills / feeling very ill",
         "Possible serious infection (febrile neutropenia); tell ER team you are on chemotherapy",
         "Go to ER now"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher (not on chemotherapy and feeling stable)",
         "Possible infection needing prompt evaluation",
         "Call clinic same day"],
        ["Trouble keeping fluids down, repeated vomiting, very dark/little urine, or dizziness on standing",
         "Risk of dehydration; IV fluids or stronger anti-nausea medicine may be needed",
         "Call clinic same day (ER if fainting or confusion)"],
        ["Coughing or choking with meals, wet/gurgly voice, or trouble swallowing liquids",
         "Risk of food or liquid entering the lungs (aspiration); swallowing team evaluation needed",
         "Call clinic same day"],
        ["Losing weight quickly, unable to eat, or severe mouth/throat pain preventing eating",
         "Risk of malnutrition and treatment interruption; pain plan and dietitian review needed",
         "Call clinic same day"],
    ]
    story.append(table_red_flag(
        ["Symptom / Red Flag", "Why It Matters", "Action"],
        red_flags_data,
        col_widths=[2.35*inch, 2.65*inch, 1.70*inch],
    ))
    story.append(spacer(6))

    story.append(callout("<b>Ask your care team to refer you to a registered dietitian.</b> Individualized nutrition counseling is proven to improve outcomes during RT. Coverage varies, so ask the clinic and your insurer."))

    # ── SECTION 9: QUICK REFERENCE BY SITE ──────────────────
    story.append(section("Section 9: Quick Reference by Radiation Site"))
    story.append(spacer(6))

    site_data = [
        ["Head &amp; Neck", "Mucositis, dry mouth, dysphagia, taste changes", "Soft/moist/cold foods, high-calorie supplements, swallowing exercises"],
        ["Chest/Lung", "Esophagitis, nausea, appetite loss", "Soft bland foods, small meals, avoid hot/spicy, room-temp foods"],
        ["Pelvic", "Diarrhea, nausea, bladder irritation", "Lower-fiber foods for a short time; ask your team before using probiotics"],
        ["Abdominal", "Nausea, diarrhea, appetite loss", "Small frequent meals, ginger, low-fiber foods for a short time; ask your team before using probiotics"],
        ["Brain", "Nausea, fatigue, steroid-related appetite increase", "Anti-nausea foods, balanced meals, manage steroid hunger"],
    ]
    story.append(table_simple(
        ["Treatment Site", "Common Side Effects", "Nutritional Strategies"],
        site_data,
        col_widths=[1.5*inch, 2.2*inch, 2.8*inch],
    ))

    # ── SECTION 10: PRODUCTS & RESOURCES ────────────────────
    story.append(PageBreak())
    story.append(section("Section 10: Recommended Products &amp; Resources"))
    story.append(spacer(6))

    products_data = [
        ["Supplements", "Boost VHC shakes (27-pack)", "~$55"],
        ["Supplements", "High-protein, lower-calorie drink (ask your dietitian)", "~$35-40"],
        ["Anti-nausea", "Ginger tea / ginger chews (check if on blood thinners)", "~$8-10"],
        ["Probiotics", "Probiotic (only if your care team approves a specific product)", "Varies"],
        ["Oral Care", "Biotene mouthwash", "~$10"],
        ["Oral Care", "XyliMelts (dry mouth lozenges)", "~$12"],
        ["Kitchen", "High-protein cookbook", "~$20"],
        ["Kitchen", "Blender (for smoothies/purees)", "~$30-50"],
        ["Hydration", "Insulated water bottle", "~$15-25"],
        ["Comfort", "Lip balm (for dry lips)", "~$5"],
        ["Support", "Dietitian visits may be covered through your cancer center or health plan, but coverage varies. Ask the clinic and "
                    "your insurer. A social worker or financial counselor may help with the cost of visits, food, nutrition drinks, or "
                    "tube-feeding supplies.", ""],
    ]
    story.append(table_simple(
        ["Category", "Product", "Est. Cost"],
        products_data,
        col_widths=[1.6*inch, 3.7*inch, 1.4*inch],
    ))
    story.append(spacer(12))

    # ── CONTACT INFORMATION ─────────────────────────────────
    story.append(hr())
    story.append(spacer(8))
    story.append(Paragraph("<b>Contact Information</b>", ST["section_title"]))
    if cfg.get("doctor_name"):
        story.append(body(esc(cfg["doctor_name"])))
    if cfg.get("specialty"):
        story.append(body(esc(cfg["specialty"])))
    if cfg.get("institution"):
        story.append(body(esc(cfg["institution"])))
    if cfg.get("locations"):
        story.append(body(esc(cfg["locations"])))
    story.append(spacer(4))
    if cfg.get("address_1"):
        story.append(body(esc(cfg["address_1"])))
    if cfg.get("address_2"):
        story.append(body(esc(cfg["address_2"])))
    story.append(spacer(4))
    if cfg.get("phone"):
        story.append(body(f"<b>Phone:</b> {esc(cfg['phone'])}"))
    else:
        story.append(body("<b>Your care team phone:</b> ___________________________"))
    story.append(spacer(4))
    story.append(bold("If you are experiencing a life-threatening emergency, call 911."))
    story.append(spacer(10))

    story.append(callout("<b>Eating during radiation therapy can be challenging, and you do not have to figure it out alone.</b> "
                         "Ask your care team for a referral to an oncology registered dietitian whenever eating, drinking, or weight becomes hard to manage."))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("nutrition")))

    # ── Build PDF ───────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T,
        bottomMargin=MARGIN_B,
    )

    def on_first_page(c, doc):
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
    parser = argparse.ArgumentParser(description="Generate Nutrition Guide PDF")
    parser.add_argument("-o", "--output", default="Nutrition_During_RT_Guide.pdf")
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
