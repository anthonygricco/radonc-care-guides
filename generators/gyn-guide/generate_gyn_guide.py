#!/usr/bin/env python3
"""
GYN (Cervical, Uterine, Vaginal & Vulvar) Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF with GYN-specific content.
Customizable: doctor name, institution, contact info, version date.
"""
from __future__ import annotations

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from xml.sax.saxutils import escape as xml_escape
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

def esc(val) -> str:
    return xml_escape(str(val))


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
                        "Supportive Care During Cervical, Uterine, Vaginal, or Vulvar Radiation")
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
    story.append(Paragraph("Supportive Care During Cervical, Uterine, Vaginal, or Vulvar Radiation", ST["cover_sub"]))
    story.append(spacer(30))

    if cfg["patient_name"]:
        story.append(Paragraph(f"Prepared for: <b>{esc(cfg['patient_name'])}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    if cfg.get("doctor_name"):
        story.append(Paragraph(esc(cfg["doctor_name"]), ST["cover_author"]))
    if cfg.get("specialty"):
        story.append(Paragraph(esc(cfg["specialty"]), ST["cover_author"]))
    _cov_loc = " \u2014 ".join(p for p in [esc(cfg["institution"]), esc(cfg["locations"])] if p)
    if _cov_loc:
        story.append(Paragraph(_cov_loc, ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based protocols from NCCN guidelines, ASTRO consensus statements,<br/>"
                            "MSK sexual health rehabilitation, and Cancer Research UK pelvic radiation guides",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Week 1"))
    opening = ("Your schedule depends on your cancer and treatment plan. You may have external-beam radiation, "
               "internal radiation called brachytherapy, cancer medicines, or a combination. Some people have "
               "only a few treatments. Ask your care team to mark the parts of this guide that apply to you.")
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
        ["The Recovery", "1\u20136 weeks\npost-RT", "Bowel, bladder, and vaginal/vulvar soreness often stay at their worst for 1\u20132 weeks after finishing, then improve over 2\u20136 weeks."],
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
        ("1. Vaginal Health &amp; Dilators: Ask About a Plan",
         "Radiation can make the vagina shorter, tighter, or drier. After the tissue has healed, your care team may "
         "suggest a dilator or comfortable vaginal activity. A common example is 2\u20133 times weekly, but your plan "
         "should fit your body and goals."),
        ("2. Stay Ahead of Diarrhea",
         "Keep eating a balanced diet while your bowel movements are normal. If stools become loose, choose foods "
         "that are easy to tolerate for a short time and keep eating protein. Bananas, rice, applesauce, and toast "
         "may help, but they are not a complete diet. Call your care team if diarrhea is new, worsening, or hard "
         "to control."),
        ("3. Stay Hydrated",
         "Diarrhea or chemotherapy can increase dehydration risk. Your team will give you a personal hydration goal "
         "for treatment and chemo days, especially if you have heart or kidney conditions. Oral rehydration or "
         "electrolyte drinks can help if diarrhea develops."),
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
    story.append(body("A warm sitz bath may soothe soreness and rinse the area, but it does not prevent infection. "
                      "Wash gently, pat dry, and use only creams, powders, numbing medicines, or dressings approved "
                      "by your radiation team. Call the same day for wet or open skin, blisters, bleeding, bad odor, "
                      "pus, fever, or worsening pain."))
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
    story.append(bullet("<b>Avoid:</b> Tight pants, synthetic fabrics, prolonged sitting"))

    story.append(sub("Gentle Washing"))
    story.append(body("Keep the area clean but not over-washed."))
    story.append(bullet("<b>Soap:</b> Dove Sensitive or Cetaphil only. Fragrance-free."))
    story.append(bullet("<b>Technique:</b> Hands only, lukewarm water, gentle pat dry"))
    story.append(bullet("<b>Frequency:</b> Once daily, plus after bowel movements with peri-bottle"))

    story.append(sub("When Skin Breaks Down"))
    story.append(body("If skin becomes raw, blistered, weepy, or has open sores: <b>Tell your nurse immediately.</b>"))
    story.append(bullet("Hydrogel dressings"))
    story.append(bullet("Mepilex foam pads (advanced wound care)"))

    story.append(sub("Long-Term Sun Protection"))
    story.append(body("Your treated skin remains <b>permanently sun-sensitive</b>. Use SPF 45+ sunscreen on treated "
                      "areas for life, or cover with clothing."))

    # ── SECTION 2: VAGINAL HEALTH ────────────────────────
    story.append(section("Section 2 — Vaginal Health"))
    story.append(callout("<b>This is one of the most important sections of this guide.</b> Vaginal dilation may help prevent "
                          "stenosis. Reported rates of vaginal stenosis after pelvic RT range from 30\u201388% without "
                          "intervention. Dilation after healing may reduce this risk for some people, though the evidence is limited."))

    story.append(sub("The Vaginal Dilator Protocol"))
    story.append(bold("Why Dilators Matter"))
    story.append(body("Radiation causes scar tissue that can narrow and shorten the vagina. Without regular dilation, "
                      "vaginal stenosis may develop within weeks to months, making exams difficult and intimacy painful. "
                      "Dilators may help prevent this process, though some degree of change may still occur."))

    story.append(bold("When to Start"))
    story.append(body("Start only after the tissue has healed and your care team says it is safe. A common example "
                      "is 2\u20133 times each week after healing, but the start time, size, schedule, and length of use "
                      "should be individualized."))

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
    story.append(body("Radiation can make the vagina shorter, tighter, or drier. After the tissue has healed, a "
                      "dilator or comfortable vaginal activity may help keep it open for exams or sex. Your care "
                      "team should choose the start time, size, and schedule with you. Never force the dilator. Stop "
                      "and call for severe or worsening pain, heavy or repeated bleeding, fever, bad-smelling "
                      "discharge, or concern that the tissue has not healed. Tell your team if past trauma or pelvic "
                      "exams make this difficult so the plan can be changed or declined."))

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

    # ── SECTION 3: BRACHYTHERAPY ─────────────────────────
    story.append(section("Section 3 — Brachytherapy: What to Expect"))
    story.append(body("For locally advanced cervical cancer, image-guided brachytherapy is a key part of treatment "
                      "and cannot usually be replaced by external radiation alone. The full course of external "
                      "radiation and brachytherapy should usually finish within 56 days. Tell your care team right "
                      "away about missed visits or barriers such as transportation, pain, or scheduling."))

    story.append(sub("What Happens During the Procedure"))
    story.append(body("You will lie on a treatment table with your legs in stirrups (similar to a gynecology exam). "
                      "A speculum allows the doctor to place the applicator. You may feel pressure, cramping, or mild discomfort. "
                      "The procedure typically lasts 30\u201360 minutes."))

    story.append(sub("Cramping &amp; Pain Management"))
    story.append(body("Mild cramping is common during and shortly after the procedure, and your team can help keep "
                      "you comfortable. <b>Call us right away for severe or worsening pain, a fever of 100.4\u00b0F "
                      "(38.0\u00b0C) or higher, or heavy bleeding.</b>"))
    story.append(body("Follow the written fasting and medicine instructions for your procedure. Ask your care team "
                      "before eating or taking pain, anxiety, diabetes, or blood-thinning medicine. Some procedures "
                      "use anesthesia or sedation and require an adult to take you home."))
    story.append(bullet("<b>After the procedure:</b> Cramping usually subsides within a few hours. Heating pad helps."))

    story.append(sub("Vaginal Discharge After Brachytherapy"))
    story.append(body("You may have increased discharge, blood-tinged fluid, or spotting for 1\u20132 days after. This is common. "
                      "Use panty liners (not tampons). <b>Go to the emergency department now</b> for heavy bleeding "
                      "(soaking through more than 1 pad per hour); call your team for lighter persistent bleeding, "
                      "worsening pain, or a fever of 100.4\u00b0F (38.0\u00b0C) or higher."))

    # ── SECTION 4: DIARRHEA MANAGEMENT ──────────────────
    story.append(section("Section 4 \u2014 Diarrhea Management"))
    story.append(callout("Diarrhea is a common side effect of pelvic radiation and is usually manageable with "
                          "individualized diet, hydration, and team-guided medications."))

    story.append(sub("Eating During Treatment"))
    story.append(body("Keep eating a balanced diet while your bowel movements are normal. If stools become loose, "
                      "choose foods that are easy to tolerate for a short time and keep eating protein."))
    story.append(bold("If stools become loose, foods often easier to tolerate:"))
    story.append(bullet("White rice, pasta, white bread"))
    story.append(bullet("Bananas, applesauce, canned peaches (no skin)"))
    story.append(bullet("Boiled potatoes without skin"))
    story.append(bullet("Chicken, fish, turkey, eggs"))
    story.append(bullet("Plain oatmeal, Cream of Rice"))
    story.append(bullet("Broth-based soups"))
    story.append(spacer(3))
    story.append(bold("Foods that may worsen loose stools for some people:"))
    story.append(bullet("Raw vegetables, salads, whole grains, bran, seeds, nuts"))
    story.append(bullet("Beans, legumes, lentils"))
    story.append(bullet("Dairy if lactose intolerant"))
    story.append(bullet("Spicy, fried, or high-fat foods"))
    story.append(bullet("Caffeine, alcohol, artificial sweeteners"))

    story.append(sub("The BRAT Diet When Diarrhea Strikes"))
    story.append(body("Bananas, rice, applesauce, and toast may help, but they are not a complete diet. Call your care "
                      "team if diarrhea is new, worsening, or hard to control."))

    story.append(sub("Loperamide (Imodium)"))
    story.append(body("Do not take an anti-diarrhea medicine before symptoms begin unless your care team tells you "
                      "to. If diarrhea starts, call your care team and ask whether loperamide is safe for you and how "
                      "to take it. Do not take it before calling if you have fever, blood or mucus in the stool, "
                      "strong or worsening belly pain, a swollen belly, vomiting, or trouble passing gas."))
    story.append(callout("Important: Do NOT use loperamide if you have fever or blood in stool (may indicate infection). "
                          "Call us first."))

    story.append(sub("Hydration Strategy"))
    story.append(body("Diarrhea or chemotherapy can cause dehydration. Your team will give you a personal hydration "
                      "goal for treatment and chemo days, especially if you have heart or kidney conditions."))
    story.append(bullet("<b>Electrolyte replacement:</b> Pedialyte, Gatorade, or coconut water"))
    story.append(bullet("<b>Broth:</b> Warm chicken or vegetable broth for fluid + sodium"))
    story.append(bullet("<b>Limit if stools are loose:</b> Caffeine, alcohol, very sugary drinks"))

    story.append(sub("Probiotics (Ask Your Team First)"))
    story.append(body("Some studies (such as Linn et al., 2019) suggest certain <b>Lactobacillus/Bifidobacterium</b> "
                      "probiotics may lower pelvic radiation diarrhea, though study certainty is limited and products vary. "
                      "<b>Ask your oncology team before starting any probiotic</b>, especially if your white blood cell "
                      "counts are low or you have a port or central line."))

    story.append(sub("Tracking Bowel Movements"))
    story.append(body("Keep a simple log: frequency, consistency, blood/mucus, urgency. Bring to each visit."))

    # ── SECTION 5: BLADDER CARE ──────────────────────────
    story.append(section("Section 5 \u2014 Bladder Care"))
    story.append(callout("Urinary symptoms are common and treatable. Frequency, urgency, and burning often peak later in treatment."))

    story.append(sub("Urinary Frequency &amp; Urgency"))
    story.append(body("You may urinate more frequently and with greater urgency. This is usually temporary."))
    story.append(bullet("<b>Follow your fluid goal</b> despite frequency (dehydration makes bladder irritation worse)"))
    story.append(bullet("<b>Limit triggers that bother you:</b> Caffeine, alcohol, spicy foods, artificial sweeteners"))

    story.append(sub("Urinary Burning (Dysuria)"))
    story.append(body("Burning or urgency can come from radiation, dehydration, infection, or blockage. Call your "
                      "care team before using a urine-numbing medicine; it eases symptoms but does not treat an "
                      "infection."))
    story.append(body("Comfort steps that may help:"))
    story.append(bullet("<b>Sitz baths:</b> May soothe the area \u2014 ask your care team how often"))
    story.append(bullet("<b>After healing, once intercourse resumes:</b> Urinating afterward can help lower UTI risk"))

    story.append(sub("Trouble Passing Urine &amp; Signs of Infection"))
    story.append(body("<b>Go to the emergency department now</b> if you cannot pass urine and your lower belly feels "
                      "painful or full \u2014 do not wait eight hours. <b>Call your care team the same day</b> for signs "
                      "of a urinary tract infection, including cloudy or foul-smelling urine, burning with urgency, "
                      "blood in your urine, or a fever of 100.4\u00b0F (38.0\u00b0C) or higher."))

    # ── SECTION 6: PAIN MANAGEMENT ───────────────────────
    story.append(section("Section 6 \u2014 Pain Management"))
    story.append(callout("Pain from pelvic radiation is real and expected. Uncontrolled pain makes eating, sleeping, "
                          "and daily life difficult. We adjust your regimen at every visit."))

    story.append(sub("Pelvic &amp; Vulvar Pain"))
    story.append(body("Localized pain often peaks later in treatment."))
    story.append(body("Ask your care team for a written pain and bowel plan. Ask which pain medicine is safe, how to "
                      "use it, and what to do if it does not help. Do not put numbing medicine on raw or open skin "
                      "unless your care team approves it. If you start an opioid, ask your care team which "
                      "constipation medicine is right for your current bowel symptoms."))
    story.append(body("Other options to ask about:"))
    story.append(bullet("<b>Sitz baths:</b> Warm water soaks \u2014 ask your care team how often"))
    story.append(bullet("<b>Gabapentin:</b> Prescription nerve pain medication; ask your doctor"))

    story.append(sub("Brachytherapy Cramping"))
    story.append(body("Mild cramping is common and manageable. Call us right away for severe or worsening pain, fever "
                      "of 100.4\u00b0F (38.0\u00b0C) or higher, or heavy bleeding:"))
    story.append(bullet("<b>Heating pad:</b> 15 minutes at a time, several times daily"))

    story.append(sub("Constipation Warning"))
    story.append(body("Opioid pain medications can cause constipation, which must be balanced carefully if you also "
                      "have radiation diarrhea."))
    story.append(bullet("<b>Ask your care team how to manage constipation without worsening diarrhea</b> \u2014 do not "
                        "add high-fiber supplements or laxatives on your own without checking first."))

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
    story.append(body("Pembrolizumab is added to chemoradiation for selected stage III to IVA cervical cancers. "
                      "KEYNOTE-A18 found that it improved both the time before cancer worsened and overall survival. "
                      "It is not used for every cervical or gynecologic cancer. Ask your care team whether this "
                      "section applies to you."))
    story.append(bullet("<b>Thyroid dysfunction:</b> Fatigue, weight changes, feeling cold or hot. Blood tests will monitor this."))
    story.append(bullet("<b>Skin rash:</b> Can range from mild to severe. Report any new rash promptly."))
    story.append(bullet("<b>Colitis:</b> Diarrhea beyond what is expected from radiation. Report if diarrhea worsens suddenly."))
    story.append(bullet("<b>Hepatitis:</b> Liver inflammation detected on blood work. Regular labs will monitor."))
    story.append(bullet("<b>Pneumonitis:</b> New cough or shortness of breath not explained by other causes."))
    story.append(callout("Immune side effects can be serious or life-threatening. They can affect almost any organ "
                          "and may begin during treatment or after treatment ends. Some hormone problems may be "
                          "permanent. Call the same day for new or worsening diarrhea, belly pain, cough, trouble "
                          "breathing, rash, yellow skin or eyes, severe weakness, confusion, vision changes, or a "
                          "major change in thirst or urination."))
    story.append(spacer(4))

    story.append(sub("INTERLACE: Induction Chemotherapy Timing"))
    story.append(body("Some people with locally advanced cervical cancer receive carboplatin and paclitaxel before "
                      "chemoradiation. This improved survival in the INTERLACE trial but also caused more serious side "
                      "effects. It is not right for every stage or every patient, and side effects may continue into "
                      "radiation. INTERLACE treatment and pembrolizumab treatment are different strategies and should "
                      "not be combined automatically. Ask your care team which plan fits your cancer."))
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
    story.append(body("Aim for about 1.2\u20131.5 g of protein per kg body weight daily to help repair radiation damage. "
                      "Your dietitian sets your exact target."))
    story.append(bullet("<b>Easy sources:</b> Greek yogurt, eggs, cheese, chicken, fish, nuts, seeds, protein shakes (as tolerated)"))

    story.append(sub("Hydration"))
    story.append(body("<b>Your team will give you a personal hydration goal for treatment and chemo days</b>, "
                      "tailored to your regimen and any heart or kidney conditions."))
    story.append(bullet("<b>Water:</b> Good everyday choice"))
    story.append(bullet("<b>Pedialyte or electrolyte drinks:</b> Helpful if diarrhea or vomiting occurs"))
    story.append(bullet("<b>Broth:</b> Warm and nourishing"))
    story.append(bullet("<b>Decaffeinated tea:</b> Gentle option (limit caffeine if it worsens diarrhea or bladder symptoms)"))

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

    story.append(sub("Body Image, Identity &amp; Intimacy"))
    story.append(body("Cancer in intimate areas, plus menopause symptoms, hair loss, and surgical scars can profoundly affect "
                      "self-image. This is normal. Seek support:"))
    story.append(bullet("<b>Professional counseling:</b> Individual therapy or psychology services"))
    story.append(bullet("<b>Support groups:</b> Foundation for Women\u2019s Cancer, CancerCare, local hospital programs"))
    story.append(bullet("<b>Partner communication:</b> Honest conversations about fears and needs"))
    story.append(bullet("<b>Gradual intimacy:</b> Rebuilding sexual confidence takes time; rushing is unhelpful"))

    story.append(sub("Not Radioactive"))
    story.append(body("External-beam radiation does not make you radioactive. During high-dose-rate brachytherapy, "
                      "the radiation source is inside the applicator only during treatment and is removed before you "
                      "leave. Ask your care team whether your type of brachytherapy has any special safety rules."))

    story.append(sub("Caregiver Support"))
    story.append(body("Caregivers often experience anxiety, fatigue, and helplessness. Include them in visits. "
                      "Suggest they:"))
    story.append(bullet("Attend appointments to hear directly from your team"))
    story.append(bullet("Help with meal prep, medication timing, and symptom tracking"))
    story.append(bullet("Listen without judgment about fears and discomfort"))
    story.append(bullet("Care for themselves — burnout does not help you"))

    # ── SECTION 10: FERTILITY & CONTRACEPTION ────────────
    story.append(section("Section 10 — Fertility &amp; Contraception"))
    story.append(callout("Pelvic radiation can damage the ovaries and uterus and may make pregnancy difficult, unsafe, "
                          "or impossible. If future children may matter to you, or you are unsure, ask for an urgent "
                          "fertility visit before treatment. Options may include freezing eggs, embryos, or ovarian "
                          "tissue, or moving the ovaries. Moving the ovaries does not protect the uterus or guarantee "
                          "fertility."))

    story.append(sub("Fertility Preservation BEFORE Treatment"))
    story.append(body("If you want future pregnancies, discuss options with a reproductive endocrinologist <b>before</b> radiation begins:"))
    story.append(bullet("<b>Egg freezing (oocyte cryopreservation):</b> Harvest eggs, freeze for future use"))
    story.append(bullet("<b>Embryo freezing:</b> Fertilize eggs with partner\u2019s sperm, freeze embryos"))
    story.append(bullet("<b>Ovarian transposition:</b> Surgically move ovaries out of radiation field to preserve function"))
    story.append(body("These options are time-sensitive. Discuss immediately if you\u2019re of reproductive age."))

    story.append(sub("Birth Control During &amp; After Treatment"))
    story.append(body("Cancer treatment can harm a pregnancy. Ask your oncology team for a written birth-control plan "
                      "and a stop date based on your medicines and treatment. Do not assume that missed periods mean "
                      "pregnancy is impossible. Ask before placing, removing, or keeping an IUD during pelvic "
                      "radiation or brachytherapy."))
    story.append(bullet("<b>Hormonal methods:</b> Discuss safety with your oncologist — depends on cancer type"))

    story.append(sub("Permanent Menopause"))
    story.append(body("If permanent menopause occurs (no periods for 12 months), you are unlikely to have future pregnancies. "
                      "Referral to a reproductive endocrinologist can discuss remaining options."))

    # ── RED FLAGS ────────────────────────────────────────
    story.append(PageBreak())
    story.append(section("Red Flags: When to Call Immediately"))
    story.append(body("<b>Call 911 immediately</b> for chest pain, severe trouble breathing, fainting, coughing blood, "
                      "or sudden new confusion."))
    story.append(body("<b>Go to the emergency department now</b> for heavy vaginal bleeding (soaking through more "
                      "than 1 pad per hour), severe belly or pelvic pain, inability to pass urine, or a <b>fever of "
                      "100.4\u00b0F (38.0\u00b0C) or higher</b> while on chemotherapy with known or possible low white "
                      "blood cell counts (neutropenia), shaking chills, or feeling very ill (tell the ER you are on "
                      "chemotherapy). If you have one-sided leg swelling WITH chest pain or trouble breathing, call 911."))
    story.append(body("<b>Call our clinic the same day</b> for the other warning signs below (including a fever of "
                      "100.4\u00b0F (38.0\u00b0C) or higher if you are not on chemotherapy and feel otherwise stable)."))
    story.append(spacer(4))

    red_flag_data = [
        ["Chest pain, severe trouble breathing, or fainting",
         "Possible blood clot in lung (PE) or heart emergency",
         "Call 911"],
        ["Heavy vaginal bleeding\n(soaking more than 1 pad/hour)",
         "Risk of severe blood loss; needs emergency evaluation",
         "Go to ER now"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "May indicate serious infection; neutropenic fever risk on chemotherapy",
         "Go to ER now if on chemo w/ possible neutropenia or shaking chills; otherwise call clinic same day"],
        ["Severe abdominal or pelvic pain",
         "May indicate a serious procedural, bowel, or pelvic complication",
         "Go to ER now"],
        ["Unable to pass urine\n(painful or full lower belly)",
         "Urinary retention emergency \u2014 do not wait 8 hours",
         "Go to ER now"],
        ["New leg swelling (one side only), warmth, or calf pain",
         "Possible blood clot (DVT) or lymphedema",
         "Call clinic same day / urgent check (Call 911 if chest pain or trouble breathing)"],
        ["Blood in urine or stool, or cloudy/foul urine with burning &amp; urgency",
         "Possible urinary infection, radiation cystitis, or rectal bleeding",
         "Call clinic same day (Go to ER if heavy bleeding)"],
        ["Foul-smelling vaginal discharge",
         "Possible pelvic or vaginal infection",
         "Call clinic same day (Go to ER if fever of 100.4\u00b0F (38.0\u00b0C) or higher on chemo)"],
        ["Uncontrolled pain, repeated vomiting, or worsening diarrhea",
         "Needs stronger medicines, fluids, or immunotherapy toxicity review",
         "Call clinic same day"],
    ]

    rf_table = Table(
        [[Paragraph("Red Flag", ST["red_flag_header"]),
          Paragraph("Why It Matters", ST["red_flag_header"]),
          Paragraph("Action", ST["red_flag_header"])]] +
        [[Paragraph(flag, ST["table_cell_bold"]),
          Paragraph(reason, ST["table_cell"]),
          Paragraph(action, ST["table_cell_bold"])]
         for flag, reason, action in red_flag_data],
        colWidths=[1.95*inch, 2.85*inch, 1.9*inch],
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
    story.append(spacer(6))
    story.append(body("Call the oncology team the same day for repeated vomiting, trouble keeping liquids or medicines "
                      "down, much less urine, diarrhea that is new or clearly above your usual number, diarrhea that wakes "
                      "you at night, or any new ongoing diarrhea while receiving immunotherapy. Call sooner or go to the ER "
                      "for fever of 100.4\u00b0F (38.0\u00b0C) or higher on chemotherapy, heavy bleeding, severe belly pain "
                      "or swelling, dizziness, or confusion."))
    story.append(spacer(10))
    story.append(bold("When in doubt, call. We\u2019d rather hear from you and reassure you than have you suffer in silence."))

    # ── SECTION 11: LONG-TERM FOLLOW-UP ──────────────────
    story.append(section("Section 11 — Long-Term Follow-Up"))
    story.append(callout("Survivorship planning begins now. Your long-term quality of life depends on proactive care."))

    story.append(sub("Vaginal Dilation Over Time"))
    story.append(body("Your care team will help you decide how long to keep using a dilator or comfortable vaginal "
                      "activity. A common example is 2\u20133 times each week after healing, but the plan should be "
                      "individualized. If it is painful or not helping, tell your team so the plan can be changed."))

    story.append(sub("Pelvic Floor Physical Therapy"))
    story.append(body("Your oncologist may refer you to a pelvic floor PT specialist (typically a physical therapist with "
                      "specialized training). PT can address pain, tension, and sexual dysfunction."))

    story.append(sub("Sexual Health Rehabilitation"))
    story.append(body("Sexual comfort and intimacy often take time and support to rebuild after pelvic treatment. Rehabilitation strategies include:"))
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
    story.append(body("Your long-term bowel habit (frequency, consistency) may differ from pre-treatment. "
                      "Report persistent diarrhea or constipation to your team \u2014 management options exist."))

    story.append(sub("Bone Health"))
    story.append(body("If premature menopause occurred: DEXA scan, calcium + vitamin D supplementation, weight-bearing exercise."))

    story.append(sub("Cancer Surveillance"))
    story.append(body("Follow-up depends on your cancer, surgery, and treatment. Visits often include a symptom review "
                      "and an exam. Pap or HPV tests and scans are used only when they fit your diagnosis, anatomy, or "
                      "symptoms. Ask for a written follow-up schedule and call sooner for new bleeding, pelvic or back "
                      "pain, leg swelling, cough, trouble breathing, blood in urine or stool, or unexplained weight loss."))

    # ── PRODUCTS TABLE ───────────────────────────────────
    story.append(section("Supplies to Ask About"))
    story.append(body("Products and prices change. No brand is required or endorsed. Ask your care team which type of "
                      "skin product, vaginal moisturizer, lubricant, nutrition drink, or probiotic is safe for you."))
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
    story.append(callout("If your care team prescribes medications (such as pain or anti-nausea medicines), they "
                          "will send them to your pharmacy and review how to take them."))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    _hdr = " \u2014 ".join(p for p in [esc(cfg["institution"]), esc(cfg["specialty"])] if p)
    if _hdr:
        story.append(sub(_hdr))
    if cfg.get("address_1"):
        story.append(body(esc(cfg["address_1"])))
        story.append(spacer(4))
    if cfg.get("address_2"):
        story.append(body(esc(cfg["address_2"])))
        story.append(spacer(4))

    story.append(sub("Phone &amp; Emergency"))
    if cfg.get("phone"):
        story.append(bold(f"Phone: {esc(cfg['phone'])}"))
    else:
        story.append(bold("Your care team phone: ___________________________"))
    story.append(spacer(10))
    story.append(bold("If you are experiencing a life-threatening emergency, call 911."))

    story.append(spacer(30))
    story.append(hr())
    _loc = " \u2014 ".join(p for p in [esc(cfg["institution"]), esc(cfg["locations"])] if p)
    _close_lines = [p for p in [
        f"<b>{esc(cfg['doctor_name'])}</b>" if cfg.get("doctor_name") else "",
        esc(cfg["specialty"]) if cfg.get("specialty") else "",
        _loc,
        f"Document Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}",
    ] if p]
    story.append(Paragraph("<br/>".join(_close_lines),
                            ParagraphStyle("closing", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=9, leading=13,
                                           textColor=GRAY_MED)))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("gyn")))

    # ── BUILD ───────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Supportive Care During Cervical, Uterine, Vaginal, or Vulvar Radiation",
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
