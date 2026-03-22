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
                        "Eating Well During Radiation Therapy — Nutrition Guide")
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
    story.append(Paragraph("Eating Well During Radiation Therapy", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Your Nutrition Guide for Treatment & Recovery", ST["cover_sub"]))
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
    story.append(Paragraph("Evidence-based guidance from ESPEN 2021, ASPEN 2026 (H&N), MASCC/ISOO, ASTRO, MSK, and MD Anderson",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── SECTION 1: WHY NUTRITION MATTERS ──────────────────
    story.append(section("Section 1: Why Nutrition Matters During Radiation"))
    story.append(body("<b>Good nutrition during radiation therapy directly affects your treatment outcomes.</b> "
                      "Patients who maintain their weight and nutritional status have fewer treatment breaks, fewer hospitalizations, and better cure rates."))
    story.append(spacer(6))

    story.append(sub("The Numbers"))
    story.append(bullet("Head & Neck RT: 35-60% arrive malnourished; up to 88% become malnourished during treatment"))
    story.append(bullet("Esophageal cancer RT: 85% malnutrition, 79% weight loss during treatment"))
    story.append(bullet("Critical weight loss (≥5%) occurs in 60% of patients by end of RT"))
    story.append(bullet("Weight loss during RT is associated with worse overall survival and progression-free survival"))
    story.append(spacer(6))

    story.append(sub("Your Goals During Treatment"))
    story.append(bullet("Maintain your weight (or lose as little as possible)"))
    story.append(bullet("Meet your protein and calorie targets"))
    story.append(bullet("Stay hydrated"))
    story.append(bullet("Manage side effects through food choices"))
    story.append(spacer(6))

    story.append(callout("<b>Every calorie counts during radiation.</b> This is not the time to diet or \"eat clean.\" "
                         "Your body needs fuel to heal from radiation and fight cancer."))

    # ── SECTION 2: NUTRITIONAL TARGETS ──────────────────────
    story.append(section("Section 2: Your Nutritional Targets"))

    story.append(sub("Calories"))
    story.append(body("Target: <b>25–30 calories per kilogram of body weight daily</b> (per ESPEN 2021 cancer nutrition guidelines; "
                      "higher if experiencing complications or significant weight loss). For <b>head and neck cancer</b>, "
                      "newer ASPEN 2026 guidance recommends at least <b>30 kcal/kg/day</b>."))
    story.append(body("<b>Simple calculation example:</b> A 150-lb (68 kg) person needs approximately <b>1,700–2,040 calories per day</b> during RT (or ≥2,040 for H&N cancer)."))
    story.append(spacer(6))

    story.append(sub("Protein"))
    story.append(body("Target: <b>1.0–1.5 grams per kilogram daily</b> (ESPEN 2021). For <b>head and neck cancer</b>, "
                      "ASPEN 2026 recommends <b>1.2–1.5 g/kg/day</b>. Include protein at every meal and snack."))
    story.append(body("<b>Example:</b> A 150-lb person needs <b>68-102 grams of protein per day</b>."))
    story.append(spacer(6))

    story.append(sub("Hydration"))
    story.append(body("Target: <b>at least 64 oz (8 cups) of fluid daily</b>; more if diarrhea, vomiting, or fever."))
    story.append(spacer(6))

    targets_data = [
        ["Calories", "25–30 cal/kg (H&N: ≥30)", "1,700–2,040 for 150 lb"],
        ["Protein", "1.0-1.5 g/kg", "68-102 g for 150 lb"],
        ["Fluids", "64+ oz/day", "More if diarrhea or vomiting"],
        ["Meals", "6-8 small meals", "Every 2-3 hours"],
        ["Weigh yourself", "2x per week", "Track trends, not daily fluctuations"],
    ]
    story.append(table_green(
        ["Target", "Goal", "Example"],
        targets_data,
        col_widths=[1.5*inch, 1.8*inch, 2.5*inch],
    ))

    # ── SECTION 3: MANAGING SIDE EFFECTS ────────────────────
    story.append(PageBreak())
    story.append(section("Section 3: Managing Side Effects Through Food"))
    story.append(body("Radiation affects different parts of your body differently. The strategies below are organized by side effect."))
    story.append(spacer(6))

    story.append(sub("Mouth & Throat Pain (Mucositis) — Head & Neck Radiation Therapy"))
    story.append(body("<b>Timeline:</b> Affects up to 91% of H&N RT patients; begins weeks 1-3."))
    story.append(spacer(4))
    story.append(body("<b>What to eat:</b> Soft, moist, room-temperature or cold foods. Examples: smoothies, yogurt, pudding, mashed potatoes, oatmeal, scrambled eggs, ice cream."))
    story.append(spacer(4))
    story.append(body("<b>What to avoid:</b> Citrus, tomatoes, spicy foods, rough/crunchy textures, very hot foods."))
    story.append(spacer(4))
    story.append(body("<b>Pain management tips:</b> Take pain medication 30 minutes before eating. Try a salt-and-soda rinse before meals. Ask your team about lidocaine rinse."))
    story.append(spacer(4))
    story.append(body("<b>Emerging evidence:</b> A 2024 meta-analysis suggests curcumin mouthwash may reduce mucositis severity/pain "
                      "in H&N RT, but this is not yet strong enough for a routine recommendation. Ask your oncology team if "
                      "this is available at your center as a complementary option."))
    story.append(spacer(6))

    story.append(sub("Difficulty Swallowing (Dysphagia)"))
    story.append(body("<b>Food texture levels:</b> Adjust texture based on your swallowing function."))
    story.append(bullet("<b>Level 1 (Pureed):</b> Pudding consistency — smoothies, pureed soups, yogurt, baby food, applesauce"))
    story.append(bullet("<b>Level 2 (Mechanically soft):</b> Ground meats, well-cooked pasta, mashed vegetables, soft bread"))
    story.append(bullet("<b>Level 3 (Advanced):</b> Soft regular foods, avoid crunchy/hard/sticky items"))
    story.append(spacer(4))
    story.append(body("<b>Thickened liquids:</b> If thin liquids are difficult to swallow, thicken them with baby rice cereal or commercial thickeners."))
    story.append(spacer(4))
    story.append(body("<b>Swallowing exercises:</b> Do them even if you can still swallow — this prevents muscle atrophy during and after treatment."))
    story.append(spacer(6))

    story.append(sub("Nausea & Vomiting — Abdominal, Pelvic, or Chest Radiation"))
    story.append(body("<b>Key strategy:</b> Eat BEFORE you feel nauseous. Small meals every 2-3 hours."))
    story.append(spacer(4))
    story.append(body("<b>Anti-nausea foods:</b> Ginger (tea, candy, fresh), lemon water, peppermint tea, saltines, bland starchy foods (white rice, toast, plain potatoes)."))
    story.append(spacer(4))
    story.append(body("<b>What to avoid:</b> Greasy/fried/spicy foods, strong odors, eating 2-3 hours before treatment."))
    story.append(spacer(4))
    story.append(body("<b>Temperature trick:</b> Serve food room temperature or cold (reduces nausea-inducing smells)."))
    story.append(spacer(4))
    story.append(body("<b>Medication:</b> Take ondansetron (Zofran) on schedule, not just when you feel nauseous."))
    story.append(spacer(6))

    story.append(sub("Diarrhea — Pelvic or Abdominal Radiation"))
    story.append(body("<b>Prevalence:</b> Affects 50-80% of pelvic/abdominal RT patients."))
    story.append(spacer(4))
    story.append(body("<b>Low-residue diet:</b> White rice, white bread, lean meats, bananas, applesauce (BRAT diet)."))
    story.append(spacer(4))
    story.append(body("<b>What to avoid:</b> High-fiber foods, raw vegetables, dairy (temporarily), caffeine, artificial sweeteners (sorbitol)."))
    story.append(spacer(4))
    story.append(body("<b>Probiotics — Emerging evidence:</b> Some probiotic formulations (e.g., multi-strain Lactobacillus-based products) "
                      "have shown benefit in reducing RT-induced diarrhea in clinical studies. Evidence quality is limited "
                      "and heterogeneous, and brand/formulation continuity has been an issue in probiotic research. "
                      "Start BEFORE treatment if possible. Ask your team for a specific recommendation rather than "
                      "self-selecting a brand."))
    story.append(spacer(4))
    story.append(body("<b>Hydration is critical:</b> Drink 3-4 quarts daily; include electrolytes (sports drinks, broths, coconut water)."))
    story.append(spacer(4))
    story.append(body("<b>When to call your team:</b> Diarrhea >6 episodes/day, blood in stool, or signs of dehydration."))
    story.append(spacer(6))

    story.append(spacer(4))
    story.append(body("<b>Emerging nutrients:</b> Oral glutamine and arginine have shown possible benefit for RT-related oral mucositis "
                      "in early trials (including a 2025 triple-blind RCT), but these should be considered emerging/conditional, "
                      "not routine standard care. Discuss with your dietitian before starting any supplements."))
    story.append(spacer(6))
    story.append(sub("Taste Changes (Dysgeusia)"))
    story.append(body("<b>Timing:</b> Common during H&N RT; may persist months after treatment ends."))
    story.append(spacer(4))
    story.append(body("<b>Strategies:</b> Experiment with tart/sour flavors (lemon, vinegar), umami flavors (soy sauce, parmesan, mushrooms), stronger seasonings."))
    story.append(spacer(4))
    story.append(body("<b>Metallic taste tip:</b> Use plastic utensils instead of metal."))
    story.append(spacer(4))
    story.append(body("<b>Zinc supplementation:</b> 50-100 mg/day has mixed evidence but may help — discuss with your oncology team."))
    story.append(spacer(4))
    story.append(body("<b>Recovery:</b> Taste usually returns gradually 1-6 months after RT ends."))
    story.append(spacer(6))

    story.append(sub("Dry Mouth (Xerostomia) — Head & Neck Radiation"))
    story.append(body("<b>Strategy:</b> Add sauces, gravies, and broths to all foods."))
    story.append(bullet("Dip dry foods in liquid before eating"))
    story.append(bullet("Sip water constantly throughout meals"))
    story.append(bullet("Sugar-free gum or lozenges stimulate saliva production"))
    story.append(bullet("Medications: pilocarpine, cevimeline (ask your doctor)"))
    story.append(bullet("Artificial saliva products: Biotene, XyliMelts"))
    story.append(spacer(6))

    story.append(sub("Loss of Appetite & Early Satiety"))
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
        ["Nuts & trail mix", "5-7g protein, 170 cal per 1/4 cup", "Easy to keep nearby"],
        ["Olive oil", "0 protein, 120 cal per tbsp", "Add to soups, pasta, vegetables"],
        ["Boost VHC shake", "22g protein, 530 cal per 8oz", "Complete liquid meal"],
        ["Ensure Max Protein", "30g protein, 150 cal per bottle", "Higher protein option"],
        ["Ice cream (full-fat)", "3-5g protein, 270 cal per cup", "Yes, ice cream counts!"],
    ]
    story.append(table_simple(
        ["Food", "Nutrition per serving", "Notes"],
        power_foods_data,
        col_widths=[2.0*inch, 2.3*inch, 2.5*inch],
    ))
    story.append(spacer(6))

    story.append(callout("<b>This is NOT the time to count calories DOWN.</b> Every calorie is helping your body heal from radiation. "
                         "High-fat, high-calorie foods are your allies during treatment."))

    # ── SECTION 5: HYDRATION ────────────────────────────────
    story.append(section("Section 5: Hydration"))
    story.append(body("<b>Minimum:</b> 64 oz (8 cups) daily — more if diarrhea, vomiting, or fever."))
    story.append(spacer(6))

    story.append(sub("What Counts as Fluid"))
    story.append(body("Water, broth, sports drinks, popsicles, ice chips, juice, decaf tea, milkshakes, soups."))
    story.append(spacer(6))

    story.append(sub("Signs of Dehydration"))
    story.append(bullet("Dark urine"))
    story.append(bullet("Dry lips and mouth"))
    story.append(bullet("Dizziness, especially when standing"))
    story.append(bullet("Headache"))
    story.append(bullet("Skin tenting (skin doesn't snap back when pinched)"))
    story.append(spacer(6))

    story.append(sub("When to Call Your Team"))
    story.append(bullet("Unable to keep fluids down for >12 hours"))
    story.append(bullet("Severe diarrhea (>6 episodes/day)"))
    story.append(bullet("Dizziness standing up"))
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
    story.append(body("<b>If your medical team recommends a feeding tube, this is a proactive tool to ensure you complete treatment without interruptions — not a sign of failure.</b>"))
    story.append(spacer(6))

    story.append(sub("When It's Recommended"))
    story.append(bullet("Head & Neck RT when swallowing becomes too painful (feeding tube rates in H&N cancer are often "
                        "higher than many expect — a 2025 systematic review reported overall gastrostomy prevalence around 44%, "
                        "with most placements reactive rather than prophylactic)"))
    story.append(bullet("Esophageal cancer RT with severe esophagitis"))
    story.append(bullet("Significant weight loss (>10% in 6 months)"))
    story.append(spacer(6))

    story.append(sub("How It Works"))
    story.append(body("A <b>PEG tube</b> (percutaneous endoscopic gastrostomy) is the most common type — a small tube placed directly into your stomach. "
                      "Most tubes are temporary and removed after treatment recovery."))
    story.append(spacer(6))

    story.append(sub("Benefits"))
    story.append(bullet("Ensures adequate nutrition even if swallowing is too painful"))
    story.append(bullet("Prevents treatment breaks due to malnutrition"))
    story.append(bullet("Reduces hospitalizations"))
    story.append(bullet("Patients with feeding tubes have BETTER treatment outcomes than those who struggle to eat inadequately by mouth"))
    story.append(spacer(6))

    story.append(callout("<b>Patients who maintain nutrition through a feeding tube have better treatment outcomes than those who struggle to eat poorly.</b> "
                         "Accepting a tube feeding is a proactive, evidence-based choice."))
    story.append(spacer(6))
    story.append(sub("ASPEN 2026 H&N Cancer Nutrition Pathway"))
    story.append(body("The new ASPEN 26 guideline for adults with head and neck cancer recommends:"))
    story.append(bullet("<b>Malnutrition screening at first presentation</b> and regularly throughout treatment/recovery"))
    story.append(bullet("<b>Comprehensive assessment</b> with validated oncology nutrition tools (PG-SGA)"))
    story.append(bullet("<b>Weekly dietitian contact</b> during RT/CRT"))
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

    story.append(callout("<b>Focus on eating well with safe food handling — not restricting your already limited diet.</b> "
                         "You're not immunocompromised from radiation alone; safe food handling is sufficient."))

    # ── SECTION 8: RED FLAGS ────────────────────────────────
    story.append(PageBreak())
    story.append(section("Section 8: When to Worry — Weight & Nutrition Red Flags"))
    story.append(body("Contact your care team immediately if you experience any of these:"))
    story.append(spacer(6))

    red_flags_data = [
        ["Weight loss >5% in 1 month", "Call your care team; dietitian referral urgently needed"],
        ["Unable to eat for >2-3 days", "May need nutritional supplements or tube feeding evaluation"],
        ["Severe diarrhea (>6 episodes/day)", "Dehydration risk; may need IV fluids and medication adjustment"],
        ["Unable to keep fluids down >12 hours", "Dehydration emergency; call immediately"],
        ["Blood in stool or vomit", "Urgent evaluation needed"],
        ["Severe mouth pain preventing eating", "Pain management optimization needed; consider stronger medications"],
        ["Unintentional weight loss >10% in 6 months", "Significant malnutrition; comprehensive assessment needed"],
    ]
    story.append(table_red_flag(
        ["Red Flag", "What to Do"],
        red_flags_data,
        col_widths=[2.5*inch, 3.3*inch],
    ))
    story.append(spacer(6))

    story.append(callout("<b>Ask your care team to refer you to a registered dietitian.</b> Individualized nutrition counseling is proven to improve outcomes during RT — and it's covered by most insurance."))

    # ── SECTION 9: QUICK REFERENCE BY SITE ──────────────────
    story.append(section("Section 9: Quick Reference by Radiation Site"))
    story.append(spacer(6))

    site_data = [
        ["Head & Neck", "Mucositis, dry mouth, dysphagia, taste changes", "Soft/moist/cold foods, high-calorie supplements, swallowing exercises"],
        ["Chest/Lung", "Esophagitis, nausea, appetite loss", "Soft bland foods, small meals, avoid hot/spicy, room-temp foods"],
        ["Pelvic", "Diarrhea, nausea, bladder irritation", "Low-residue diet, probiotics (Visbiome/Culturelle), BRAT foods, extra hydration"],
        ["Abdominal", "Nausea, diarrhea, appetite loss", "Small frequent meals, ginger, low-fiber, probiotics"],
        ["Brain", "Nausea, fatigue, steroid-related appetite increase", "Anti-nausea foods, balanced meals, manage steroid hunger"],
    ]
    story.append(table_simple(
        ["Treatment Site", "Common Side Effects", "Nutritional Strategies"],
        site_data,
        col_widths=[1.5*inch, 2.2*inch, 2.8*inch],
    ))

    # ── SECTION 10: PRODUCTS & RESOURCES ────────────────────
    story.append(PageBreak())
    story.append(section("Section 10: Recommended Products & Resources"))
    story.append(spacer(6))

    products_data = [
        ["Supplements", "Boost VHC shakes (27-pack)", "~$55"],
        ["Supplements", "Ensure Max Protein (24-pack)", "~$35-40"],
        ["Anti-nausea", "Ginger tea / ginger chews", "~$8-10"],
        ["Probiotics", "Multi-strain probiotic (ask your team)", "~$30-60"],
        ["Oral Care", "Biotene mouthwash", "~$10"],
        ["Oral Care", "XyliMelts (dry mouth lozenges)", "~$12"],
        ["Kitchen", "High-protein cookbook", "~$20"],
        ["Kitchen", "Blender (for smoothies/purees)", "~$30-50"],
        ["Hydration", "Insulated water bottle", "~$15-25"],
        ["Comfort", "Lip balm (for dry lips)", "~$5"],
        ["Support", "Registered dietitian consult", "Usually covered by insurance"],
    ]
    story.append(table_simple(
        ["Category", "Product", "Est. Cost"],
        products_data,
        col_widths=[1.8*inch, 2.3*inch, 1.4*inch],
    ))
    story.append(spacer(12))

    # ── CONTACT INFORMATION ─────────────────────────────────
    story.append(hr())
    story.append(spacer(8))
    story.append(Paragraph("<b>Contact Information</b>", ST["section_title"]))
    story.append(body(cfg["doctor_name"]))
    story.append(body(cfg["specialty"]))
    story.append(body(cfg["institution"]))
    story.append(body(cfg["locations"]))
    story.append(spacer(4))
    story.append(body(cfg["address_1"]))
    story.append(body(cfg["address_2"]))
    story.append(spacer(4))
    story.append(body(f"<b>Phone:</b> {cfg['phone']}"))
    story.append(spacer(12))

    story.append(callout("<b>Eating during radiation therapy can be challenging, but every calorie helps your body heal.</b> "
                         "Don't be afraid to ask for help — your care team includes a registered dietitian who specializes in exactly this."))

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
