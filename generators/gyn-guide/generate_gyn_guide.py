#!/usr/bin/env python3
"""
GYN (Cervical, Uterine & Vulvar) Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF with GYN-specific content.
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
                        "GYN Radiotherapy — Supportive Care Guide")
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
    story.append(Paragraph("GYN (Cervical, Uterine &amp; Vulvar) Radiotherapy", ST["cover_sub"]))
    story.append(Paragraph("Supportive Care Guide", ST["cover_sub"]))
    story.append(spacer(30))

    if cfg["patient_name"]:
        story.append(Paragraph(f"Prepared for: <b>{cfg['patient_name']}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    story.append(Paragraph(cfg["doctor_name"], ST["cover_author"]))
    story.append(Paragraph(cfg["specialty"], ST["cover_author"]))
    story.append(Paragraph(f"{cfg['institution']}" + (f" — {cfg['locations']}" if cfg.get('locations') else ""), ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {cfg['version']}  |  {cfg['version_date']}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based protocols from NCCN guidelines, ABS/ASTRO consensus statements,<br/>"
                            "MSK sexual health rehabilitation, and Cancer Research UK pelvic radiation guides",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Week 1"))
    opening = ("You are about to start a challenging but survivable journey. "
               "GYN radiotherapy typically lasts 5\u20137 weeks (external beam plus brachytherapy boost), "
               "and side effects are <b>cumulative</b> — they start slowly and build over time, "
               "often peaking in weeks 4\u20135 and continuing into the recovery period.")
    story.append(body(opening))
    story.append(body("This guide contains the evidence-based protocols we use to protect your vaginal health, "
                      "manage side effects, and support your long-term quality of life. "
                      "<b>Read it. Follow it. Ask questions.</b>"))
    story.append(spacer(6))

    # Timeline table
    story.append(sub("The Treatment Timeline"))
    timeline_data = [
        ["The Setup",    "1\u20132",         "Minimal symptoms. Begin vaginal dilation planning."],
        ["The Ramp Up",  "3\u20134",         "Diarrhea begins. Vaginal irritation starts. Fatigue increases."],
        ["The Peak",     "5\u20137",         "Side effects strongest. Brachytherapy procedures. Lean on your team."],
        ["The Recovery", "2\u20136 post-RT", "Side effects often persist briefly, then slowly improve."],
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
        ("1. Vaginal Dilator Use is Strongly Recommended",
         "Radiation causes scar tissue that can narrow the vagina. ABS/ASTRO consensus and international guidelines "
         "recommend regular dilator use to prevent stenosis. Without dilation, vaginal exams may become difficult "
         "and intimacy painful. Aim for 3\u20135 times weekly, long-term."),
        ("2. Stay Ahead of Diarrhea",
         "Start a low-residue diet in week 1, not after diarrhea begins. Take loperamide proactively. Track frequency."),
        ("3. Hydrate Aggressively",
         "Cisplatin + diarrhea = severe dehydration risk. Drink 8\u201312 cups daily. Use Pedialyte for electrolyte replacement."),
        ("4. Talk About What\u2019s Uncomfortable",
         "Sexual health, menopause, body image, and intimacy concerns are normal. We\u2019ve heard it all. Ask for support."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))

    # ── SECTION 1: SKIN CARE ────────────────────────────────
    story.append(section("Section 1 — Vulvar &amp; Groin Skin Care"))
    story.append(callout("The vulva and groin are warm, moist, and prone to breakdown. Aggressive prevention now "
                          "means faster healing and better comfort during treatment."))

    story.append(sub("The No Dry Toilet Paper Rule"))
    story.append(body("Dry toilet paper causes microabrasions and irritation."))
    story.append(bullet("<b>Baby wipes:</b> Unscented, alcohol-free (Pampers Swaddlers, Water Wipes)"))
    story.append(bullet("<b>Peri-bottle:</b> Plastic squeeze bottle filled with lukewarm water"))
    story.append(bullet("<b>Bidet attachment:</b> Affordable bidet seats ($30\u2013100) attach to your toilet"))
    story.append(bullet("<b>Tucks medicated pads:</b> Witch hazel-soaked pads for comfort"))

    story.append(sub("Sitz Baths"))
    story.append(body("Warm water soaking reduces pain, promotes healing, and prevents infection."))
    story.append(bullet("<b>How often:</b> 2\u20134 times daily, especially after bowel movements"))
    story.append(bullet("<b>Temperature:</b> Warm (not hot), comfortable to touch"))
    story.append(bullet("<b>Duration:</b> 15 minutes per soak"))
    story.append(bullet("<b>Timing:</b> Start from day 1 of treatment"))

    story.append(sub("Barrier Cream Protocol"))
    story.append(body("Apply barrier cream after every bowel movement and before bed:"))
    story.append(bullet("<b>Calmoseptine barrier cream:</b> Formulated for sensitive skin (~$12)"))
    story.append(bullet("<b>Zinc oxide cream:</b> Classic, effective, inexpensive (~$12)"))
    story.append(bullet("<b>Aquaphor:</b> Gentle moisturizer, apply liberally 2\u20133x daily"))

    story.append(sub("Clothing &amp; Moisture Management"))
    story.append(bullet("<b>Underwear:</b> Loose, cotton only. No thongs. Consider going commando at home."))
    story.append(bullet("<b>Cornstarch powder:</b> In skin folds (groin, gluteal folds) to prevent moisture breakdown. "
                        "Use sparingly."))
    story.append(bullet("<b>Avoid:</b> Tight pants, synthetic fabrics, prolonged sitting"))

    story.append(sub("Gentle Washing"))
    story.append(body("Keep the area clean but not over-washed."))
    story.append(bullet("<b>Soap:</b> Dove Sensitive or Cetaphil only. Fragrance-free."))
    story.append(bullet("<b>Technique:</b> Hands only, lukewarm water, gentle pat dry"))
    story.append(bullet("<b>Frequency:</b> Once daily, plus after bowel movements with peri-bottle"))

    story.append(sub("When Skin Breaks Down"))
    story.append(body("If skin becomes raw, blistered, weepy, or has open sores: <b>Tell your nurse immediately.</b>"))
    story.append(bullet("Silver sulfadiazine cream (for bacterial prevention)"))
    story.append(bullet("Hydrogel dressings"))
    story.append(bullet("Mepilex foam pads (advanced wound care)"))

    story.append(sub("Long-Term Sun Protection"))
    story.append(body("Your treated skin remains <b>permanently sun-sensitive</b>. Use SPF 45+ sunscreen on treated "
                      "areas for life, or cover with clothing."))

    # ── SECTION 2: VAGINAL HEALTH ────────────────────────
    story.append(section("Section 2 — Vaginal Health"))
    story.append(callout("<b>This is one of the most important sections of this guide.</b> Vaginal dilation helps prevent "
                          "stenosis. Reported rates of vaginal stenosis after pelvic RT range from 30\u201388% without "
                          "intervention. Consistent dilation significantly reduces this risk. This requires long-term commitment."))

    story.append(sub("The Vaginal Dilator Protocol"))
    story.append(bold("Why Dilators Matter"))
    story.append(body("Radiation causes scar tissue that can narrow and shorten the vagina. Without regular dilation, "
                      "vaginal stenosis may develop within weeks to months, making exams difficult and intimacy painful. "
                      "Dilators help prevent this process, though some degree of change may still occur."))

    story.append(bold("When to Start"))
    story.append(body("Begin 2\u20134 weeks after all radiation (including brachytherapy) ends. Your care team will tell "
                      "you the exact timing."))

    story.append(bold("Choosing Your Size"))
    story.append(body("Dilator sets come in 3\u20134 progressive sizes. Start with the smallest size that feels snug but "
                      "not painful. Gradually progress to larger sizes over weeks."))

    story.append(bold("Technique"))
    story.append(numbered(1, "Lie on your back with knees bent and feet flat."))
    story.append(numbered(2, "Apply water-based lubricant generously to the dilator and your vaginal opening."))
    story.append(numbered(3, "Insert slowly, angling slightly toward your spine."))
    story.append(numbered(4, "Hold in place for 10\u201315 minutes while taking deep breaths to relax your pelvic floor."))
    story.append(numbered(5, "Remove slowly. Breathe. Relax."))

    story.append(bold("Frequency &amp; Duration"))
    story.append(bullet("<b>Frequency:</b> 3\u20135 times weekly, minimum. More is better."))
    story.append(bullet("<b>Duration:</b> Long-term (ideally lifelong). If you skip more than 2\u20133 weeks, stenosis risk increases. Consistency is key."))
    story.append(bullet("<b>Intercourse counts:</b> Regular vaginal intercourse (3+ times/week) can substitute for dilator use."))

    story.append(bold("Cleaning"))
    story.append(body("Wash with mild soap and warm water after each use. Dry with a clean towel. Store in a cool, dry place."))

    story.append(sub("Vaginal Moisturizers (Different from Lubricants)"))
    story.append(bold("Moisturizers: For Daily Dryness"))
    story.append(body("Apply nightly for ongoing vaginal dryness:"))
    story.append(bullet("<b>Replens:</b> Hyaluronic acid-based, long-lasting"))
    story.append(bullet("<b>Hyalo GYN:</b> Hyaluronic acid formulation"))
    story.append(bullet("<b>Good Clean Love Restore:</b> Plant-based option"))

    story.append(bold("Lubricants: For Sexual Activity"))
    story.append(body("Use during intercourse only. Water-based options:"))
    story.append(bullet("<b>Astroglide, K-Y Jelly, Sliquid, Good Clean Love</b>"))
    story.append(bullet("Avoid silicone-based; they can degrade dilators over time"))

    story.append(bold("Vaginal Estrogen"))
    story.append(body("Your oncologist may prescribe vaginal estrogen (cream, ring, or tablet) if appropriate for your cancer type. "
                      "Discuss safety with your team — it depends on your diagnosis."))

    story.append(sub("Vaginal Discharge"))
    story.append(body("Watery, pink, or blood-tinged discharge is common during and after treatment. Use panty liners (NOT tampons). "
                      "<b>Report:</b> Heavy bleeding, foul odor, or fever (may indicate infection)."))

    story.append(sub("When to Avoid and Resume Intercourse"))
    story.append(bullet("<b>Avoid intercourse:</b> During external radiation and brachytherapy"))
    story.append(bullet("<b>Resume:</b> 2\u20134 weeks post-treatment (ask your team for exact timing)"))
    story.append(bullet("<b>Resume slowly:</b> Use plenty of lubricant, choose comfortable positions, communicate with partner"))
    story.append(bullet("<b>Counts as dilation:</b> Regular vaginal intercourse (3+ times/week) prevents stenosis"))

    # ── SECTION 3: BRACHYTHERAPY ─────────────────────────
    story.append(section("Section 3 — Brachytherapy: What to Expect"))
    story.append(body("Brachytherapy is internal radiation therapy delivered directly to your cervix or uterus via a specialized "
                      "applicator. It is a key part of your treatment and is highly effective."))

    story.append(sub("What Happens During the Procedure"))
    story.append(body("You will lie on a treatment table with your legs in stirrups (similar to a gynecology exam). "
                      "A speculum allows the doctor to place the applicator. You may feel pressure, cramping, or mild discomfort. "
                      "The procedure typically lasts 30\u201360 minutes."))

    story.append(sub("Cramping &amp; Pain Management"))
    story.append(body("Cramping is normal and expected. Pain does not mean something is wrong."))
    story.append(bullet("<b>Before the procedure:</b> Take Tylenol (acetaminophen) 500\u20131000 mg and eat a light meal"))
    story.append(bullet("<b>If prescribed:</b> Take anti-anxiety medication (Ativan) 30 minutes before if you\u2019re nervous"))
    story.append(bullet("<b>After the procedure:</b> Cramping usually subsides within a few hours. Heating pad helps."))

    story.append(sub("Vaginal Discharge After Brachytherapy"))
    story.append(body("You may have increased discharge, blood-tinged fluid, or spotting for 1\u20132 days after. This is normal. "
                      "Use panty liners. If heavy bleeding occurs, call your team."))

    # ── SECTION 4: DIARRHEA MANAGEMENT ──────────────────
    story.append(section("Section 4 — Diarrhea Management"))
    story.append(callout("Diarrhea is the #1 side effect of pelvic radiation. It is almost always treatable. "
                          "The key is staying ahead of it with diet, hydration, and medications."))

    story.append(sub("Dietary Strategy: Low-Residue Diet"))
    story.append(body("Start a low-residue diet in <b>week 1</b>, not after diarrhea begins."))
    story.append(bold("Safe Foods (eat these):"))
    story.append(bullet("White rice, pasta, white bread"))
    story.append(bullet("Bananas, applesauce, canned peaches (no skin)"))
    story.append(bullet("Boiled potatoes without skin"))
    story.append(bullet("Chicken, fish, turkey, eggs"))
    story.append(bullet("Plain oatmeal, Cream of Rice"))
    story.append(bullet("Broth-based soups"))
    story.append(spacer(3))
    story.append(bold("Avoid (increases diarrhea):"))
    story.append(bullet("Raw vegetables, salads, whole grains, bran, seeds, nuts"))
    story.append(bullet("Beans, legumes, lentils"))
    story.append(bullet("Dairy if lactose intolerant"))
    story.append(bullet("Spicy, fried, or high-fat foods"))
    story.append(bullet("Caffeine, alcohol, artificial sweeteners"))

    story.append(sub("The BRAT Diet When Diarrhea Strikes"))
    story.append(body("If diarrhea starts or worsens, switch immediately to <b>B</b>ananas, <b>R</b>ice (white, plain), "
                      "<b>A</b>pplesauce, <b>T</b>oast (white bread only)."))

    story.append(sub("Loperamide (Imodium) Protocol"))
    story.append(body("Use loperamide proactively:"))
    story.append(bullet("<b>Dose:</b> 4 mg after the first loose stool of the day"))
    story.append(bullet("<b>Then:</b> 2 mg after each additional loose stool"))
    story.append(bullet("<b>Maximum:</b> 16 mg per day"))
    story.append(callout("Important: Do NOT use loperamide if you have fever or blood in stool (may indicate infection). "
                          "Call us first."))

    story.append(sub("Hydration Strategy"))
    story.append(body("Diarrhea + chemotherapy = severe dehydration risk."))
    story.append(bullet("<b>Daily fluid intake:</b> 8\u201312 cups minimum"))
    story.append(bullet("<b>Electrolyte replacement:</b> Pedialyte, Gatorade, or coconut water"))
    story.append(bullet("<b>Broth:</b> Warm chicken or vegetable broth for fluid + sodium"))
    story.append(bullet("<b>Avoid:</b> Caffeine, alcohol, sugary drinks"))

    story.append(sub("Probiotics (Evidence-Supported)"))
    story.append(body("<b>Lactobacillus-based probiotics</b> have evidence for preventing pelvic radiation diarrhea. "
                      "A randomized trial (Linn et al., 2019) found that Lactobacillus + Bifidobacterium reduced diarrhea "
                      "incidence from 82% to 54%."))
    story.append(bullet("<b>Best options:</b> VSL#3 (~$50\u201360) or Culturelle (~$20)"))
    story.append(bullet("<b>When to start:</b> Begin on the first day of treatment. Continue throughout."))
    story.append(callout("Note: Yeast-based probiotics (S. boulardii) are NOT effective for pelvic RT diarrhea. "
                          "Stick with Lactobacillus/Bifidobacterium strains."))

    story.append(sub("Tracking Bowel Movements"))
    story.append(body("Keep a simple log: frequency, consistency, blood/mucus, urgency. Bring to each visit."))

    # ── SECTION 5: BLADDER CARE ──────────────────────────
    story.append(section("Section 5 — Bladder Care"))
    story.append(callout("Urinary symptoms are common but treatable. Frequency, urgency, and burning usually peak in weeks 5\u20136."))

    story.append(sub("Urinary Frequency &amp; Urgency"))
    story.append(body("You may urinate more frequently and with greater urgency. This is temporary."))
    story.append(bullet("<b>Hydrate normally</b> despite frequency (dehydration makes symptoms worse)"))
    story.append(bullet("<b>Avoid bladder irritants:</b> Caffeine, alcohol, spicy foods, artificial sweeteners"))
    story.append(bullet("<b>Urinate on a schedule:</b> Every 2\u20133 hours during the day to maintain comfort"))

    story.append(sub("Urinary Burning (Dysuria)"))
    story.append(body("If urination burns, try:"))
    story.append(bullet("<b>Pyridium (phenazopyridine):</b> Over-the-counter pain reliever; turns urine orange"))
    story.append(bullet("<b>Cranberry juice or supplements:</b> May help prevent UTI"))
    story.append(bullet("<b>Sitting sitz baths:</b> 15 minutes 2\u20133 times daily"))
    story.append(bullet("<b>Urinating after intercourse:</b> Flushing bacteria reduces UTI risk"))

    story.append(sub("Signs of Urinary Tract Infection (UTI)"))
    story.append(body("<b>Call if you have:</b> Fever over 100.4\u00b0F, painful urination with urgency, blood in urine, "
                      "cloudy or foul-smelling urine, or inability to urinate for 8+ hours."))

    # ── SECTION 6: PAIN MANAGEMENT ───────────────────────
    story.append(section("Section 6 — Pain Management"))
    story.append(callout("Pain from GYN radiation is real and expected. Uncontrolled pain makes eating, sleeping, "
                          "and daily life impossible. We adjust your regimen at every visit."))

    story.append(sub("Pelvic &amp; Vulvar Pain"))
    story.append(body("Localized pain peaks in weeks 5\u20137. Management options:"))
    story.append(bullet("<b>Topical lidocaine cream:</b> Apply to vulva 3\u20134 times daily for numbing"))
    story.append(bullet("<b>Sitz baths:</b> 2\u20134 times daily with warm water"))
    story.append(bullet("<b>Gabapentin:</b> Prescription nerve pain medication; ask your doctor"))

    story.append(sub("Brachytherapy Cramping"))
    story.append(body("Cramping is expected and manageable:"))
    story.append(bullet("<b>Tylenol:</b> 500\u20131000 mg every 6 hours, scheduled"))
    story.append(bullet("<b>Ibuprofen:</b> 400\u2013600 mg every 6\u20138 hours (if not contraindicated)"))
    story.append(bullet("<b>Heating pad:</b> 15 minutes at a time, several times daily"))

    story.append(sub("Constipation Warning"))
    story.append(body("Opioid pain medications cause constipation. If prescribed opioids:"))
    story.append(bullet("Start Colace (docusate) and MiraLAX on the same day"))
    story.append(bullet("Increase fiber and fluids"))
    story.append(bullet("Do NOT wait for constipation — prevent it"))

    # ── SECTION 7: PREMATURE MENOPAUSE ───────────────────
    story.append(section("Section 7 — Premature Menopause"))
    story.append(callout("If your ovaries are in the treatment field, periods may stop and menopause symptoms may develop. "
                          "This can be sudden and more intense than natural menopause."))

    story.append(sub("Will My Periods Stop?"))
    story.append(body("If ovaries receive significant radiation, periods often stop during or shortly after treatment. "
                      "Periods may return months or years later, or may never return. Ask your team about your individual risk."))

    story.append(sub("Menopause Symptoms"))
    story.append(body("If periods stop, you may experience:"))
    story.append(bullet("<b>Hot flashes &amp; night sweats</b>"))
    story.append(bullet("<b>Mood changes, anxiety, depression</b>"))
    story.append(bullet("<b>Vaginal dryness &amp; low libido</b>"))
    story.append(bullet("<b>Fatigue, bone loss, thinning skin</b>"))
    story.append(body("These occur suddenly and can be more intense than natural menopause."))

    story.append(sub("Managing Hot Flashes"))
    story.append(body("Non-medication strategies:"))
    story.append(bullet("Wear layered, breathable clothing"))
    story.append(bullet("Keep your bedroom cool; sleep with lightweight blankets"))
    story.append(bullet("Avoid caffeine, alcohol, spicy foods, hot drinks"))
    story.append(bullet("Stay hydrated; keep cool water nearby"))
    story.append(body("Medication options (discuss with your oncologist):"))
    story.append(bullet("<b>Venlafaxine (antidepressant):</b> Reduces hot flashes by 50\u201370%"))
    story.append(bullet("<b>Gabapentin:</b> Effective for hot flashes and nerve pain"))
    story.append(bullet("<b>Clonidine:</b> Blood pressure medication that helps some women"))

    story.append(sub("Mood Changes &amp; Emotional Support"))
    story.append(body("Mood changes are a normal reaction to sudden menopause plus cancer treatment. Seek support:"))
    story.append(bullet("Counseling or therapy (individual or support groups)"))
    story.append(bullet("Antidepressants if recommended by your oncologist or psychiatrist"))
    story.append(bullet("Support groups (Foundation for Women\u2019s Cancer, CancerCare)"))

    story.append(sub("Bone Health"))
    story.append(body("Sudden menopause increases osteoporosis risk. Your oncologist may recommend:"))
    story.append(bullet("<b>DEXA scan:</b> Baseline bone density testing"))
    story.append(bullet("<b>Calcium + vitamin D:</b> Daily supplementation"))
    story.append(bullet("<b>Weight-bearing exercise:</b> Walking, resistance training"))

    story.append(sub("Hormone Replacement Therapy (HRT)"))
    story.append(body("HRT can significantly improve menopausal symptoms (hot flashes, vaginal dryness, bone loss). "
                      "Safety depends on your cancer type:"))
    story.append(bullet("<b>Cervical cancer (squamous cell):</b> HRT is generally considered safe and is often encouraged, "
                        "as these tumors are not hormone-driven."))
    story.append(bullet("<b>Endometrial cancer:</b> HRT is more controversial. Some oncologists allow it for low-grade, "
                        "early-stage disease after treatment, but this requires careful discussion with your team."))
    story.append(bullet("<b>Discuss with both your oncologist and gynecologist</b> to weigh benefits vs. risks for your specific situation."))

    story.append(sub("Ovarian Preservation"))
    story.append(body("If you had <b>ovarian transposition</b> (surgical relocation of ovaries out of the radiation field) "
                      "before treatment, your ovarian function may be preserved. Ask your team if this was done."))

    story.append(sub("Immunotherapy: Pembrolizumab (If Prescribed)"))
    story.append(body("The KEYNOTE-A18 trial demonstrated that adding pembrolizumab to chemoradiation "
                      "improved progression-free survival in locally advanced cervical cancer. If your team "
                      "prescribes pembrolizumab, be aware of potential <b>immune-related adverse events (irAEs)</b>:"))
    story.append(bullet("<b>Thyroid dysfunction:</b> Fatigue, weight changes, feeling cold or hot. Blood tests will monitor this."))
    story.append(bullet("<b>Skin rash:</b> Can range from mild to severe. Report any new rash promptly."))
    story.append(bullet("<b>Colitis:</b> Diarrhea beyond what is expected from radiation. Report if diarrhea worsens suddenly."))
    story.append(bullet("<b>Hepatitis:</b> Liver inflammation detected on blood work. Regular labs will monitor."))
    story.append(bullet("<b>Pneumonitis:</b> New cough or shortness of breath not explained by other causes."))
    story.append(callout("<b>Key point:</b> irAEs can occur weeks to months after starting immunotherapy and may mimic "
                          "radiation side effects. Report ANY new or worsening symptoms promptly\u2014early detection is critical "
                          "for safe management. Most irAEs are reversible when caught early."))
    story.append(spacer(4))

    story.append(sub("INTERLACE: Induction Chemotherapy Timing"))
    story.append(body("The INTERLACE trial showed that giving induction chemotherapy (carboplatin + paclitaxel) "
                      "<b>before</b> chemoradiation (rather than concurrent chemo alone) improved survival in locally "
                      "advanced cervical cancer. If your team uses this approach, expect 6 weeks of induction chemo "
                      "before starting radiation. Side effects of induction (nausea, neuropathy, hair thinning) will be "
                      "managed before radiation begins."))
    story.append(spacer(4))

    story.append(sub("Brachytherapy: Types and What to Expect"))
    story.append(body("Most patients receive intracavitary brachytherapy (applicator placed in the uterus/vagina). "
                      "Some patients with bulky or parametrial disease may need <b>hybrid interstitial/intracavitary</b> "
                      "brachytherapy, which uses additional needles placed through the perineum under anesthesia. "
                      "Your team will explain which approach is planned for you."))
    story.append(spacer(4))

    # ── SECTION 8: NUTRITION & HYDRATION ──────────────────
    story.append(section("Section 8 — Nutrition &amp; Hydration"))
    story.append(callout("Good nutrition fuels healing. Poor nutrition slows recovery and increases side effects."))

    story.append(sub("Weight Tracking"))
    story.append(body("Weigh yourself weekly and report any loss of 5+ pounds to your team. "
                      "Unintended weight loss may indicate inadequate nutrition or hidden complications."))

    story.append(sub("Protein Targets"))
    story.append(body("Aim for 1.2\u20131.5 g protein per kg body weight daily. Protein repairs radiation damage."))
    story.append(bullet("<b>Easy sources:</b> Greek yogurt, eggs, cheese, chicken, fish, nuts, seeds, protein shakes"))
    story.append(bullet("<b>Protein supplements:</b> Boost VHC (24g protein, ~$55/27pk) or Ensure Max Protein (30g, ~$28/12pk)"))

    story.append(sub("Hydration"))
    story.append(body("Drink 8\u201312 cups of fluid daily. On cisplatin chemo days: drink 3 liters."))
    story.append(bullet("<b>Water:</b> Preferred, but boring"))
    story.append(bullet("<b>Pedialyte or electrolyte drinks:</b> Better than water alone for dehydration"))
    story.append(bullet("<b>Broth:</b> Warm and nourishing"))
    story.append(bullet("<b>Herbal tea:</b> Decaffeinated only (caffeine dehydrates)"))

    story.append(sub("Freezer Meal Prep"))
    story.append(body("When fatigue peaks (weeks 5\u20137), home-cooked meals disappear. Before treatment starts:"))
    story.append(bullet("Cook and freeze single-serving portions of low-residue meals"))
    story.append(bullet("Reheat in microwave when too tired to cook"))
    story.append(bullet("Include: chicken + rice, pasta with mild sauce, lean ground turkey"))

    story.append(sub("Avoid During Treatment"))
    story.append(bullet("<b>Herbal supplements:</b> Interactions with chemotherapy are unknown"))
    story.append(bullet("<b>Raw or undercooked foods:</b> Immunosuppression increases infection risk"))
    story.append(bullet("<b>High-dose vitamin C or antioxidants:</b> May interfere with chemo efficacy"))

    # ── SECTION 9: FATIGUE, EXERCISE & EMOTIONAL SUPPORT ─
    story.append(section("Section 9 — Fatigue, Exercise &amp; Emotional Support"))
    story.append(callout("Fatigue often feels worse than the pain. It\u2019s real, expected, and temporary. "
                          "Light activity (not rest) helps."))

    story.append(sub("Exercise During Treatment"))
    story.append(body("Walking 20\u201330 minutes daily reduces fatigue and improves GI and mood symptoms."))
    story.append(bullet("<b>Pace yourself:</b> 20 minutes is better than nothing; 10 minutes is still valuable"))
    story.append(bullet("<b>Walking partners:</b> Bring a friend for accountability and company"))
    story.append(bullet("<b>Paced exertion:</b> If exhausted, rest. If energized, do a little more."))

    story.append(sub("Sleep Hygiene"))
    story.append(body("Sleep quality often suffers due to diarrhea, hot flashes, or anxiety."))
    story.append(bullet("<b>Consistent bedtime:</b> 10:30 pm or 11 pm nightly"))
    story.append(bullet("<b>Cool, dark room:</b> Especially if having hot flashes"))
    story.append(bullet("<b>Avoid screens:</b> 1 hour before bed"))
    story.append(bullet("<b>Bathroom plan:</b> If diarrhea wakes you, have a comfortable routine set up"))

    story.append(sub("Body Image &amp; Femininity"))
    story.append(body("Cancer in intimate areas, plus menopause symptoms, hair loss, and surgical scars can profoundly affect "
                      "self-image. This is normal. Seek support:"))
    story.append(bullet("<b>Professional counseling:</b> Individual therapy or psychology services"))
    story.append(bullet("<b>Support groups:</b> Foundation for Women\u2019s Cancer, CancerCare, local hospital programs"))
    story.append(bullet("<b>Partner communication:</b> Honest conversations about fears and needs"))
    story.append(bullet("<b>Gradual intimacy:</b> Rebuilding sexual confidence takes time; rushing is unhelpful"))

    story.append(sub("Not Radioactive"))
    story.append(body("After external radiation ends (and always during brachytherapy), you are <b>not radioactive.</b> "
                      "You are safe to be hugged, kissed, and held by anyone — partners, children, grandchildren."))

    story.append(sub("Caregiver Support"))
    story.append(body("Caregivers often experience anxiety, fatigue, and helplessness. Include them in visits. "
                      "Suggest they:"))
    story.append(bullet("Attend appointments to hear directly from your team"))
    story.append(bullet("Help with meal prep, medication timing, and symptom tracking"))
    story.append(bullet("Listen without judgment about fears and discomfort"))
    story.append(bullet("Care for themselves — burnout does not help you"))

    # ── SECTION 10: FERTILITY & CONTRACEPTION ────────────
    story.append(section("Section 10 — Fertility &amp; Contraception"))
    story.append(callout("Radiation can damage eggs and sperm. Birth control is essential during treatment. "
                          "Discuss fertility preservation BEFORE treatment if it\u2019s important to you."))

    story.append(sub("Fertility Preservation BEFORE Treatment"))
    story.append(body("If you want future pregnancies, discuss options with a reproductive endocrinologist <b>before</b> radiation begins:"))
    story.append(bullet("<b>Egg freezing (oocyte cryopreservation):</b> Harvest eggs, freeze for future use"))
    story.append(bullet("<b>Embryo freezing:</b> Fertilize eggs with partner\u2019s sperm, freeze embryos"))
    story.append(bullet("<b>Ovarian transposition:</b> Surgically move ovaries out of radiation field to preserve function"))
    story.append(body("These options are time-sensitive. Discuss immediately if you\u2019re of reproductive age."))

    story.append(sub("Birth Control During &amp; After Treatment"))
    story.append(body("Effective contraception is mandatory during treatment and for 1\u20132 years after (depending on cancer type). "
                      "Discuss best options with your oncologist and gynecologist."))
    story.append(bullet("<b>Intrauterine device (IUD):</b> Copper (non-hormonal) is safe for most cancers"))
    story.append(bullet("<b>Hormonal methods:</b> Discuss safety with your oncologist — depends on cancer type"))

    story.append(sub("Permanent Menopause"))
    story.append(body("If permanent menopause occurs (no periods for 12 months), you are unlikely to have future pregnancies. "
                      "Referral to a reproductive endocrinologist can discuss remaining options."))

    # ── RED FLAGS ────────────────────────────────────────
    story.append(PageBreak())
    story.append(section("Red Flags: When to Call Immediately"))
    story.append(callout("<b>Do NOT wait if you experience any of the following:</b>"))

    red_flag_data = [
        ["Fever over 100.4\u00b0F", "May indicate serious infection"],
        ["Heavy vaginal bleeding\n(soaking pad/hour)", "Needs immediate evaluation"],
        ["Unable to keep liquids down\nfor 24 hours", "Severe dehydration"],
        ["6+ watery stools per day", "Severe diarrhea; dehydration risk"],
        ["Blood in urine or stool", "Hemorrhagic cystitis or rectal bleeding"],
        ["No urination for 8+ hours", "Severe dehydration or urinary retention"],
        ["Uncontrolled pain", "Stronger medications available; don\u2019t suffer"],
        ["Foul-smelling vaginal discharge\nwith fever", "Possible infection"],
        ["New leg swelling (one side only)", "Possible DVT or lymphedema"],
        ["Severe abdominal pain", "May indicate serious complication"],
    ]

    rf_table = Table(
        [[Paragraph("Red Flag", ST["table_header"]),
          Paragraph("Why It Matters", ST["table_header"])]] +
        [[Paragraph(flag, ST["table_cell_bold"]),
          Paragraph(reason, ST["table_cell"])]
         for flag, reason in red_flag_data],
        colWidths=[2.2*inch, 4.3*inch],
        repeatRows=1,
    )
    rf_table.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0), RED_ALERT),
        ("TEXTCOLOR",   (0, 0), (-1, 0), WHITE),
        ("GRID",        (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, GRAY_LIGHT]),
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",(0, 0), (-1, -1), 8),
        ("TOPPADDING",  (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0),(-1, -1), 6),
    ]))
    story.append(rf_table)
    story.append(spacer(10))
    story.append(bold("When in doubt, call. We\u2019d rather hear from you and reassure you than have you suffer in silence."))

    # ── SECTION 11: LONG-TERM FOLLOW-UP ──────────────────
    story.append(section("Section 11 — Long-Term Follow-Up"))
    story.append(callout("Survivorship planning begins now. Your long-term quality of life depends on proactive care."))

    story.append(sub("Vaginal Dilation (Lifelong)"))
    story.append(body("Continue vaginal dilation 3\u20135 times weekly for life. Skipping more than 2 weeks risks stenosis."))

    story.append(sub("Pelvic Floor Physical Therapy"))
    story.append(body("Your oncologist may refer you to a pelvic floor PT specialist (typically a physical therapist with "
                      "specialized training). PT can address pain, tension, and sexual dysfunction."))

    story.append(sub("Sexual Health Rehabilitation"))
    story.append(body("Sexual function rarely returns spontaneously after treatment. Rehabilitation strategies include:"))
    story.append(bullet("Gradual exposure (touching, non-penetrative intimacy, then intercourse)"))
    story.append(bullet("Adequate lubrication (always)"))
    story.append(bullet("Communication with partner"))
    story.append(bullet("Professional sex therapy if dysfunctions persist"))

    story.append(sub("Lymphedema Monitoring"))
    story.append(body("Pelvic radiation and lymph node dissection can damage lymphatic drainage, increasing risk "
                      "of lower-extremity swelling (lymphedema). Prevention and early detection are key:"))
    story.append(bullet("<b>Prevention:</b> Regular walking, leg elevation when resting, avoid prolonged standing/sitting, "
                        "maintain healthy weight."))
    story.append(bullet("<b>Early signs:</b> Heaviness, tightness, or mild swelling in one or both legs. Shoes feeling tight."))
    story.append(bullet("<b>Treatment:</b> Compression garments, manual lymphatic drainage (specialized PT), and elevation. "
                        "Tell your team immediately if you notice any swelling."))

    story.append(sub("Bowel Habits"))
    story.append(body("Your \u201cnew normal\u201d bowel habit (frequency, consistency) may differ from pre-treatment. "
                      "Report persistent diarrhea or constipation to your team \u2014 management options exist."))

    story.append(sub("Bone Health"))
    story.append(body("If premature menopause occurred: DEXA scan, calcium + vitamin D supplementation, weight-bearing exercise."))

    story.append(sub("Cancer Surveillance"))
    story.append(body("Follow your oncologist\u2019s surveillance schedule (pap smears, imaging, exams). Early detection of recurrence "
                      "significantly impacts outcomes."))

    # ── PRODUCTS TABLE ───────────────────────────────────
    story.append(section("Recommended Products &amp; Costs"))
    products = [
        ["Skin Care", "Calmoseptine barrier cream", "~$12", "pharmacies, Amazon"],
        ["Skin Care", "Aquaphor ointment", "~$12", "drugstores"],
        ["Perineal", "Peri-bottle kit", "~$10", "pharmacies"],
        ["Perineal", "Tucks medicated pads", "~$8", "drugstores"],
        ["Perineal", "Sitz bath basin", "~$15", "Amazon, drugstores"],
        ["Vaginal Health", "Vaginal dilator set (progressive)", "~$35", "medical suppliers, Amazon"],
        ["Vaginal Health", "Replens moisturizer", "~$15", "pharmacies"],
        ["Vaginal Health", "Astroglide lubricant", "~$8", "drugstores"],
        ["Diarrhea", "Imodium (loperamide)", "~$10", "OTC"],
        ["Diarrhea", "Pedialyte electrolyte drink", "~$8", "pharmacies"],
        ["Probiotics", "Culturelle (Lactobacillus)", "~$20", "pharmacies"],
        ["Probiotics", "VSL#3 (multi-strain)", "~$55", "pharmacies, Amazon"],
        ["Nutrition", "Boost VHC", "~$55/27pk", "Amazon, drugstores"],
        ["Nutrition", "Ensure Max Protein", "~$28/12pk", "Amazon, drugstores"],
        ["Menopause", "Cooling towels (evaporative)", "~$10", "Amazon"],
        ["Menopause", "Memory foam wedge pillow", "~$30", "Amazon"],
    ]
    prod_table = Table(
        [[Paragraph("Category", ST["table_header"]),
          Paragraph("Product", ST["table_header"]),
          Paragraph("Cost", ST["table_header"]),
          Paragraph("Where to Buy", ST["table_header"])]] +
        [[Paragraph(cat, ST["table_cell_bold"]),
          Paragraph(prod, ST["table_cell"]),
          Paragraph(cost, ST["table_cell"]),
          Paragraph(link, ST["table_cell"])]
         for cat, prod, cost, link in products],
        colWidths=[0.95*inch, 2.1*inch, 0.75*inch, 2.8*inch],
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
    story.append(callout("Prescriptions (pain medications, anti-nausea, gabapentin, antiemetics) will be sent to your pharmacy "
                          "by your care team."))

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
        title="GYN Radiotherapy — Supportive Care Guide",
        author=cfg["doctor_name"],
        subject="Patient Supportive Care Guide",
    )

    def on_first_page(c, doc):
        """Draw the cover page background."""
        c.saveState()
        # Full-bleed gradient-like background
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
    parser = argparse.ArgumentParser(description="Generate GYN Supportive Care Guide PDF")
    parser.add_argument("-o", "--output", default="GYN_Supportive_Care_Guide.pdf")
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
