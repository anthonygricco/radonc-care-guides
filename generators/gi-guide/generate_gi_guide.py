#!/usr/bin/env python3
"""
Supportive Care During Rectal or Anal Cancer Radiation — PDF Generator
Generates a polished, patient-facing PDF with GI-specific content.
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
    PageBreak, KeepTogether, HRFlowable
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

def table_red_header(header_row, data_rows, col_widths=None):
    """Build a table with red header (for Red Flags)."""
    all_rows = [
        [Paragraph(c, ST["red_flag_header"]) for c in header_row]
    ] + [
        [Paragraph(c, ST["table_cell_bold"] if (i == 0 or i == len(row) - 1) else ST["table_cell"])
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
                        "Supportive Care During Rectal or Anal Cancer Radiation")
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
    story.append(Paragraph("Supportive Care During Rectal or Anal Cancer Radiation", ST["cover_sub"]))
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
    story.append(Paragraph("Practical guidance based on current guidelines, clinical experience, "
                            "and available evidence",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Week 1"))
    opening = ("Your treatment plan depends on your cancer type. Anal cancer often uses radiation "
               "and chemotherapy together. Rectal cancer may use short-course radiation, long-course "
               "radiation, chemotherapy, surgery, or close follow-up after a complete response. "
               "For patients with mismatch-repair-deficient (dMMR / MSI-H) locally advanced rectal "
               "cancer, FDA-approved immunotherapy alone (such as dostarlimab) is now an option that "
               "may allow some patients to avoid chemoradiation and surgery, with close surveillance "
               "\u2014 ask your oncology team about MMR/MSI biomarker testing. Ask your care team to "
               "write your exact plan and timeline here.")
    story.append(body(opening))
    story.append(body("This guide contains the practical guidance we use to protect your skin, "
                      "manage diarrhea, handle pain, and support your overall health through treatment. "
                      "<b>Read it. Follow it. Ask questions.</b>"))
    story.append(spacer(6))

    # Timeline table
    story.append(sub("Typical Timeline for Long-Course Chemoradiation"))
    timeline_data = [
        ["The Setup",    "Weeks 1\u20132",     "Minimal symptoms. Establish preventive routines now."],
        ["The Ramp Up",  "Weeks 3\u20134",     "Diarrhea begins. Skin irritation starts. Fatigue increases."],
        ["The Peak",     "Weeks 5\u20137",     "Diarrhea, skin reaction, pain at maximum. Lean on your team."],
        ["The Recovery", "1\u20136 weeks\npost-RT", "Perineal skin soreness, bowel looseness, and fatigue often stay at their worst for 1\u20132 weeks after finishing, then improve over 2\u20136 weeks. For anal cancer, tumors continue shrinking for up to 26 weeks from the start of treatment."],
    ]
    story.append(table_simple(
        ["Phase", "Timing", "What to Expect"],
        timeline_data,
        col_widths=[1.4*inch, 1.3*inch, 4.0*inch],
    ))
    story.append(spacer(10))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(section("The Golden Rules"))

    rules = [
        ("1. Protect Your Skin Down There",
         "Perineal hygiene is the #1 priority. No dry toilet paper. Use sitz baths, peri-bottles, "
         "or bidets. Barrier creams prevent breakdown and infection."),
        ("2. Stay Ahead of Diarrhea",
         "Do not wait until diarrhea is severe. Keep eating a balanced diet you tolerate (see Section 2). "
         "Take loperamide proactively after loose stools. Track frequency and consistency."),
        ("3. Hydrate Smart",
         "Diarrhea + concurrent chemotherapy = dehydration risk. Follow the fluid goal from your care team "
         "(many patients aim for 8\u201310 cups daily, or more with diarrhea, unless heart or kidney limits apply). "
         "Use Pedialyte or electrolyte solutions, not just water."),
        ("4. Keep Moving",
         "Walking 20\u201330 minutes daily reduces fatigue and improves GI symptoms. Light activity is "
         "medicine during this time."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))


    # ── SECTION 1: PERINEAL & SKIN CARE ──────────────────────
    story.append(section("Section 1 — Perineal &amp; Skin Care"))
    story.append(callout("Perineal skin care is critical. The perineum is warm, moist, and prone to "
                          "breakdown. Aggressive prevention now means fewer complications later."))

    story.append(sub("Gentle Cleansing (No Dry Toilet Paper)"))
    story.append(body("Avoid dry toilet paper. Wash gently with lukewarm water and a mild, fragrance-free cleanser. "
                      "Pat dry and avoid rubbing. Use only the moisturizer, barrier product, or dressing your radiation "
                      "team approves. Do not use powders. Ask your care team whether a steroid cream is right "
                      "for you. Open or wet skin needs care-team review. Call the same day for blisters, pus, "
                      "bad odor, spreading redness, fever, or worsening pain."))
    story.append(bullet("<b>Baby wipes:</b> Unscented, alcohol-free (Pampers Swaddlers, Water Wipes)"))
    story.append(bullet("<b>Peri-bottle:</b> Plastic squeeze bottle filled with lukewarm water (available at any pharmacy)"))
    story.append(bullet("<b>Bidet or bidet attachment:</b> Affordable bidet seats ($30\u2013100) attach to your toilet"))
    story.append(bullet("<b>Tucks medicated pads:</b> Witch hazel-soaked pads, for after bowel movements"))

    story.append(sub("Sitz Baths"))
    story.append(body("Warm water soaking is a comfort care measure that reduces pain and promotes healing. "
                      "While evidence is largely experiential rather than from randomized trials, sitz baths are "
                      "widely recommended by colorectal surgeons and radiation oncologists for symptom relief."))
    story.append(bullet("<b>How often:</b> 2\u20134 times daily, especially after bowel movements"))
    story.append(bullet("<b>Temperature:</b> Warm (not hot), comfortable to touch"))
    story.append(bullet("<b>Duration:</b> 15 minutes per soak"))
    story.append(bullet("<b>Timing:</b> Start from day 1 of treatment, not just when problems arise"))
    story.append(callout("Tip: Fill a basin in your bathtub, or buy a sitz bath kit ($10\u201315). "
                          "The repetitive soaking is remarkably soothing and therapeutic."))

    story.append(sub("Barrier Cream Protocol"))
    story.append(body("If your radiation team approves, apply barrier cream after <b>every</b> bowel movement and before bed:"))
    story.append(bullet("<b>Zinc oxide cream:</b> Classic, effective, inexpensive (~$12)"))
    story.append(bullet("<b>Calmoseptine barrier cream:</b> Formulated for this purpose (~$12)"))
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
    story.append(body("If the skin becomes raw, blistered, weepy, or has open sores: <b>Tell your nurse immediately.</b> "
                      "We may prescribe:"))
    story.append(bullet("Silver sulfadiazine cream (only if your team chooses it)"))
    story.append(bullet("Hydrogel dressings"))
    story.append(bullet("Mepilex foam pads (advanced wound care)"))

    story.append(sub("Practical Tips"))
    story.append(bullet("<b>Adult protective pads:</b> If you experience rectal bleeding or incontinence, "
                        "use absorbent pads (Depends, Poise, or similar). No shame \u2014 this is temporary."))
    story.append(bullet("<b>Cushioned seating:</b> Use a soft donut cushion or memory foam pad for sitting. "
                        "Prolonged sitting on hard surfaces worsens perineal irritation."))
    story.append(bullet("<b>Sun protection:</b> If treated skin will be sun-exposed, use <b>SPF 45+</b> "
                        "sunscreen permanently or cover with clothing."))

    # ── SECTION 2: DIARRHEA MANAGEMENT ──────────────────────
    story.append(section("Section 2 — Diarrhea Management"))
    story.append(callout("Diarrhea is the #1 side effect of pelvic radiation. It is almost always treatable. "
                          "The key is staying ahead of it with diet, hydration, and medications."))

    story.append(sub("Eating During Treatment"))
    story.append(body("Keep eating a balanced diet that you tolerate. Do not start a strict lower-fiber diet "
                      "just because radiation begins unless your dietitian recommends it. If diarrhea develops, "
                      "cut back for a short time on foods that clearly make it worse. Bananas, rice, applesauce, "
                      "and toast may be easy to tolerate, but they are not a complete diet. Ask for dietitian help "
                      "if you are eating very little."))
    story.append(bold("Foods that may be easier to tolerate if diarrhea develops:"))
    story.append(bullet("White rice, pasta, white bread, plain bagels"))
    story.append(bullet("Bananas, applesauce, canned peaches (no skin)"))
    story.append(bullet("Boiled potatoes WITHOUT skin, sweet potatoes (small amounts)"))
    story.append(bullet("Chicken, fish, turkey, eggs"))
    story.append(bullet("Plain oatmeal, Cream of Rice (not whole grain)"))
    story.append(bullet("Broth-based soups (not dairy)"))
    story.append(spacer(3))
    story.append(bold("Foods that may make diarrhea worse for some people:"))
    story.append(bullet("Raw vegetables and salads"))
    story.append(bullet("Whole grains, bran, seeds, nuts"))
    story.append(bullet("Beans, legumes, lentils"))
    story.append(bullet("Dairy products (milk, ice cream, yogurt) if lactose intolerant"))
    story.append(bullet("Spicy foods, fried foods, high-fat foods"))
    story.append(bullet("Caffeine (coffee, tea, chocolate, cola)"))
    story.append(bullet("Alcohol"))
    story.append(bullet("Artificial sweeteners (sorbitol, xylitol)"))

    story.append(sub("Loperamide (Imodium) Protocol"))
    story.append(body("Loperamide is available over the counter. Follow the package label: take 4 mg after "
                      "the first loose stool, then 2 mg after each additional loose stool. Do not take more "
                      "than 8 mg in 24 hours. Use a higher limit only with a written plan from us. "
                      "Call us if diarrhea lasts more than 2 days."))
    story.append(bullet("<b>Escalation if loperamide is insufficient:</b> Contact your team. Options include "
                        "Lomotil (diphenoxylate/atropine), cholestyramine for bile salt diarrhea, or octreotide "
                        "for refractory cases. Do not escalate on your own."))
    story.append(callout("Important: Do NOT use loperamide if you have fever or blood in stool (may indicate infection). "
                          "Call us first."))
    story.append(callout("<b>Note on sucralfate:</b> While sometimes prescribed for radiation proctitis, "
                          "a 2005 randomized study and meta-analysis (Hovdenak et al.) found no benefit from "
                          "sucralfate for acute radiation proctitis. Your team will discuss "
                          "evidence-based options if rectal symptoms develop."))

    story.append(sub("Hydration Strategy"))
    story.append(body("Diarrhea + chemotherapy = dehydration risk. Follow the fluid goal from your care team."))
    story.append(bullet("<b>Daily fluid goal:</b> Many patients aim for 8\u201310 cups daily (more with diarrhea), unless heart or kidney limits apply"))
    story.append(bullet("<b>Electrolyte replacement:</b> Pedialyte, Gatorade, or coconut water (better than water alone)"))
    story.append(bullet("<b>Broth:</b> Warm chicken or vegetable broth provides fluid + sodium"))
    story.append(bullet("<b>Avoid:</b> Caffeine, alcohol, sugary drinks (makes diarrhea worse)"))

    story.append(sub("Probiotics"))
    story.append(body("Probiotics may help some people, but study results depend on the exact product and are "
                      "mixed. They may not be safe when white blood cell counts are low or infection risk is high. "
                      "Ask your oncology team before starting any probiotic."))

    story.append(sub("Tracking Bowel Movements"))
    story.append(body("Keep a simple log:"))
    story.append(bullet("<b>Frequency:</b> How many bowel movements per day?"))
    story.append(bullet("<b>Consistency:</b> Formed, loose, or watery?"))
    story.append(bullet("<b>Blood or mucus:</b> Yes or no?"))
    story.append(bullet("<b>Urgency:</b> Can you control it?"))
    story.append(body("Bring this log to each visit. It helps us adjust your medications."))

    story.append(sub("Red Flag: When Diarrhea Needs Urgent Intervention"))
    story.append(body("Call your oncology team the same day if bowel movements increase well above your usual "
                      "number, diarrhea wakes you at night, you have new bowel leakage, or symptoms are getting "
                      "worse. Call sooner for blood, fever, strong belly pain, repeated vomiting, dizziness, very "
                      "dark urine, much less urine, or trouble drinking. If you take capecitabine or 5-FU, follow "
                      "the chemotherapy safety plan your team gave you."))


    # ── SECTION 3: NAUSEA MANAGEMENT ────────────────────────
    story.append(section("Section 3 — Nausea Management"))
    story.append(callout("Nausea often accompanies pelvic radiation, especially with concurrent chemotherapy "
                          "(such as 5-FU, capecitabine, or mitomycin). It is highly treatable."))

    story.append(sub("Prevention Strategy"))
    story.append(body("Nausea plans depend on your radiation area and chemotherapy. Pelvic radiation alone often "
                      "needs a different plan from chemotherapy and radiation together. Ask your care team for a "
                      "written plan that shows which medicine to use and when to call."))
    story.append(bullet("<b>Eat small, frequent meals</b> instead of large meals"))
    story.append(bullet("<b>Eat cold or room-temperature foods</b> — hot food smells trigger nausea"))
    story.append(bullet("<b>Avoid greasy, spicy, or high-fat foods</b>"))

    story.append(sub("Home Remedies"))
    story.append(bullet("<b>Ginger:</b> Ginger tea or ginger chews (check with your care team if you take blood thinners)"))
    story.append(bullet("<b>Flat ginger ale</b> in small sips"))
    story.append(bullet("<b>Peppermint tea</b> or peppermint aromatherapy"))
    story.append(bullet("<b>Rest position:</b> Stay upright for 30 minutes after eating"))


    story.append(sub("Before Capecitabine or 5-FU: DPD Testing"))
    story.append(body("Before capecitabine or 5-FU, ask whether testing for DPD deficiency was completed. This "
                      "inherited problem can make these medicines much more toxic. Testing lowers risk but cannot "
                      "predict every severe reaction. <b>Call 911 or go to the emergency department now</b> for chest "
                      "pain, severe trouble breathing, fainting, confusion, or sudden major weakness. Call your "
                      "oncology team early for severe diarrhea, repeated vomiting, or painful mouth sores."))

    story.append(sub("Hand-Foot Syndrome (If on Capecitabine)"))
    story.append(body("If you are taking capecitabine, you may develop redness, swelling, tingling, or peeling "
                      "on the palms and soles (hand-foot syndrome, also called palmar-plantar erythrodysesthesia)."))
    story.append(bullet("<b>Prevention:</b> Moisturize hands and feet frequently. Avoid friction, hot water, and tight shoes."))
    story.append(bullet("A phase III study found that topical diclofenac may lower the risk of capecitabine-related "
                        "hand-foot syndrome. It is not safe for everyone. Ask your medical-oncology team before using "
                        "it, especially if you have kidney disease, ulcers, bleeding risk, an aspirin or NSAID allergy, "
                        "or take blood thinners."))
    story.append(bullet("<b>Report immediately:</b> Blistering, cracking, or pain that limits daily activities."))
    story.append(spacer(4))

    # ── SECTION 4: PAIN MANAGEMENT ──────────────────────────
    story.append(section("Section 4 — Pain Management"))
    story.append(callout("Rectal and anal pain often begins in weeks 3\u20134 and peaks in weeks 5\u20136. "
                          "Pain is predictable and treatable. Do not suffer in silence."))

    story.append(sub("The Pain Ladder"))
    pain_data = [
        ["Mild\n(Weeks 1\u20132)",
         "Mild soreness or\nirritation",
         "Ask your care team whether acetaminophen is safe for you and how much to take. Check every "
         "medicine label because many cold, flu, and prescription pain medicines also contain "
         "acetaminophen. Ask first if you have liver disease, drink alcohol regularly, or have a low "
         "body weight. Sitz baths may help with comfort."],
        ["Moderate\n(Weeks 3\u20135)",
         "Pain with bowel\nmovements",
         "Ask your care team which pain medicines are safe for you and how to use them. Sitz baths may "
         "help with comfort."],
        ["Severe\n(Weeks 5\u20137+)",
         "Cannot have bowel\nmovement without pain",
         "Severe pain needs a same-day call. Your team may prescribe an oral or liquid pain medicine. "
         "Ask your oncology team before using any rectal suppository or enema. Opioids can cause "
         "constipation, but your bowel plan must match your current stool pattern. Ask your team for a "
         "written plan."],
    ]
    story.append(table_simple(
        ["Level", "Symptoms", "Treatment"],
        pain_data,
        col_widths=[1.2*inch, 1.4*inch, 3.9*inch],
    ))
    story.append(spacer(4))

    story.append(sub("Three-Step Comfort Plan"))
    story.append(body("For moderate pain, this 3-step routine is remarkably effective:"))
    story.append(numbered(1, "<b>Sitz bath:</b> Warm water soak, 15 minutes"))
    story.append(numbered(2, "<b>Skin care:</b> Use only the product or dressing your care team approves"))
    story.append(numbered(3, "<b>Pain medicine:</b> Ask your care team what is safe and how much to take"))
    story.append(body("Ask your care team how to time this plan around bowel movements."))

    story.append(sub("Pain Medicines"))
    story.append(body("Your team may prescribe a numbing ointment (lidocaine) or a nerve-pain medicine (gabapentin). "
                      "Ask your care team which pain medicines are safe for you and exactly how to use them. "
                      "Damaged or open skin can absorb more lidocaine. Gabapentin can cause sleepiness, dizziness, "
                      "falls, or slow breathing, especially with opioids or other sedating medicines. Kidney "
                      "problems may change whether it is safe."))


    # ── SECTION 5: BLADDER CARE ─────────────────────────────
    story.append(section("Section 5 — Bladder Care"))
    story.append(callout("Urinary frequency and burning are common by weeks 2\u20133 of pelvic radiation."))

    story.append(sub("Hydration &amp; Dilution"))
    story.append(body("Dilute urine reduces irritation. Follow the fluid goal from your care team (many patients aim for 8\u201310 cups daily unless heart or kidney limits apply)."))

    story.append(sub("Bladder Irritants to Avoid"))
    story.append(bullet("Caffeine (coffee, tea, cola, chocolate)"))
    story.append(bullet("Alcohol"))
    story.append(bullet("Spicy foods"))
    story.append(bullet("Artificial sweeteners (aspartame, sucralose)"))
    story.append(bullet("Acidic foods (tomatoes, citrus)"))

    story.append(sub("Cranberry Products and Phenazopyridine"))
    story.append(body("Cranberry products do not treat radiation irritation or a urinary infection and are not "
                      "risk-free for everyone. New or worsening burning may need a urine test. Phenazopyridine "
                      "can change urine color and stain clothing, but it only eases symptoms and "
                      "does not treat an infection. Ask your care team whether it is safe if you have kidney problems."))

    story.append(sub("Red Flags: When to Call"))
    story.append(bullet("Blood in urine"))
    story.append(bullet("Inability to urinate for 8+ hours"))
    story.append(bullet("Fever with urinary symptoms"))
    story.append(bullet("Severe abdominal or pelvic pain with urinary symptoms"))


    # ── SECTION 6: NUTRITION & HYDRATION ────────────────────
    story.append(section("Section 6 — Nutrition &amp; Hydration"))

    story.append(sub("Protein Requirements"))
    story.append(body("High protein intake (1.0\u20131.2 g/kg body weight daily) helps repair radiation damage. "
                      "Your dietitian sets your exact target."))
    story.append(bullet("Example: a 150-lb person often aims for about 68\u201382 grams of protein daily"))
    story.append(bullet("Protein shakes, eggs, chicken, fish, yogurt (if tolerated)"))

    story.append(sub("Weight Tracking"))
    story.append(body("<b>Weigh yourself weekly.</b> Report any rapid or unintended weight loss (such as 5+ pounds) to your team."))

    story.append(sub("Nutritional Supplements"))
    story.append(body("If eating solid food becomes difficult:"))
    story.append(bullet("<b>Ensure Max Protein:</b> ~$28 for 12-pack"))
    story.append(bullet("<b>Boost VHC (Very High Calorie):</b> ~$55 for 27-pack"))
    story.append(body("Nutrition drinks can be an important tool to help prevent malnutrition if eating solid food is hard."))

    story.append(sub("Do NOT Take Certain Supplements"))
    story.append(body("During treatment, avoid:"))
    story.append(bullet("<b>High-dose antioxidants</b> (vitamin C >1000 mg/day, vitamin E, beta-carotene) — may interfere with radiation"))
    story.append(bullet("<b>Herbal supplements</b> unless approved by your oncologist"))
    story.append(callout("Ask us before starting any new supplement or vitamin. Some interact with chemotherapy or radiation."))

    story.append(sub("Electrolyte Replacement"))
    story.append(bullet("Pedialyte, Gatorade, or coconut water"))
    story.append(bullet("Broth-based soups"))

    story.append(sub("Freezer Meal Prep Tip"))
    story.append(body("Weeks 4\u20136 are the hardest. Before treatment, prepare and freeze small portions of "
                      "low-residue foods (rice, chicken, pasta, etc.). It is much easier to reheat "
                      "than to cook when fatigued and in pain."))


    # ── SECTION 7: FATIGUE & EXERCISE ────────────────────────
    story.append(section("Section 7 — Fatigue &amp; Exercise"))

    story.append(sub("Walking is Medicine"))
    story.append(body("Daily walking reduces fatigue, improves GI symptoms, and lifts mood."))
    story.append(bullet("<b>Target:</b> 20\u201330 minutes daily, or as tolerated"))
    story.append(bullet("<b>Intensity:</b> Gentle — not exhausting"))
    story.append(bullet("<b>Timing:</b> Morning or early afternoon (avoid late evening if sleep is an issue)"))

    story.append(sub("Pacing & Rest"))
    story.append(bullet("<b>Don\u2019t overcommit.</b> Cancel non-essential activities during weeks 4\u20137."))
    story.append(bullet("<b>Naps are OK.</b> 20\u201330 minute power naps can recharge you."))
    story.append(bullet("<b>Ask for help.</b> Delegate cooking, childcare, household tasks."))

    story.append(sub("Sleep Hygiene"))
    story.append(bullet("Maintain a regular sleep schedule"))
    story.append(bullet("Dark, cool, quiet bedroom"))
    story.append(bullet("Avoid screens 1 hour before bed"))
    story.append(bullet("If pain wakes you, ask your care team how to manage it safely before returning to bed"))


    # ── SECTION 8: SEXUAL HEALTH & FERTILITY ────────────────
    story.append(section("Section 8 — Sexual Health &amp; Fertility"))

    story.append(sub("Are You Radioactive?"))
    story.append(body("<b>No. You are NOT radioactive.</b> You can be sexually active, hug your children, "
                      "share meals, and sleep in the same bed. External beam radiation does not make you radioactive."))

    story.append(sub("Vaginal Changes (if applicable)"))
    story.append(body("Pelvic radiation can affect vaginal tissue:"))
    story.append(bullet("<b>Dryness and discomfort:</b> Use <b>vaginal moisturizers</b> (Replens, Hyalo GYN) "
                        "nightly \u2014 these are different from lubricants. Lubricants (Astroglide, K-Y Jelly) "
                        "are for use during sexual activity."))
    story.append(bullet("<b>Narrowing (stenosis)</b> \u2014 vaginal dilators may help after the area has healed"))
    story.append(bullet("<b>Discharge or odor</b> \u2014 mild discharge can be temporary, but tell your care team if odor or discharge is new, worsening, or foul-smelling"))
    story.append(spacer(3))
    story.append(body("<b>Vaginal dilator plan:</b>"))
    story.append(bullet("After the area has healed, your care team can teach you how to use a vaginal dilator "
                        "safely and will build your plan."))
    story.append(bullet("Start with the smallest size and progress only when comfortable. Never force a dilator. "
                        "Stop and call your care team for significant pain or bleeding."))
    story.append(bullet("We provide dilators or recommend dilator sets (~$30\u201350)"))

    story.append(sub("Anal Stenosis Prevention (if applicable)"))
    story.append(body("Anal cancer treatment can cause narrowing of the anal canal from scar tissue. "
                      "This makes bowel movements difficult and painful."))
    story.append(bullet("<b>Stool softeners:</b> Docusate (Colace) or fiber supplements (such as Metamucil) may help "
                        "keep stools soft and reduce straining against narrowed tissue, <b>only if you are NOT having "
                        "diarrhea; ask your team so your bowel plan matches your current stool pattern.</b> Note: "
                        "evidence for fiber supplementation during pelvic RT is mixed\u2014discuss with your dietitian."))
    story.append(bullet("<b>Anal dilators:</b> Your doctor may prescribe graduated anal dilators if stenosis develops. "
                        "Start small, progress slowly, use with lubricant."))
    story.append(bullet("<b>Finger dilation:</b> Some patients use gentle digital dilation as an alternative \u2014 "
                        "your care team can instruct you."))
    story.append(callout("Report increasing difficulty with bowel movements or pencil-thin stools. "
                          "Early intervention prevents severe stenosis."))

    story.append(sub("Pelvic Floor Physical Therapy"))
    story.append(body("<b>Pelvic floor PT</b> can be transformative for both sexual health and bowel/bladder "
                      "function after pelvic radiation. A specialist can help with:"))
    story.append(bullet("Muscle relaxation techniques (radiation causes tightness, not weakness)"))
    story.append(bullet("Coordinated movement for easier bowel movements"))
    story.append(bullet("Pain during intercourse"))
    story.append(bullet("Urinary urgency and frequency"))
    story.append(body("<b>Ask your team for a referral.</b> Look for therapists certified through the "
                      "APTA Pelvic Health or International Pelvic Pain Society directories."))

    story.append(sub("Erectile Changes (if applicable)"))
    story.append(body("Pelvic radiation can affect blood flow and nerve function. Erectile dysfunction "
                      "may develop months or years after treatment."))
    story.append(bullet("<b>Medications available:</b> Sildenafil (Viagra), tadalafil (Cialis)"))
    story.append(bullet("<b>Referral:</b> We will refer you to urology if this becomes an issue"))

    story.append(sub("Fertility &amp; Contraception"))
    story.append(body("<b>If you want children:</b> Discuss fertility preservation (egg/sperm banking, ovarian transposition) "
                      "<b>BEFORE treatment starts.</b> We can refer you to reproductive specialists."))
    story.append(body("Cancer treatment can harm eggs, sperm, or a pregnancy. "
                      "Your care team should give you a written birth-control plan based on the "
                      "medicines you receive and whether you or your partner could become pregnant."))


    # ── SECTION 9: EMOTIONAL SUPPORT ────────────────────────
    story.append(section("Section 9 — Emotional Support &amp; Resources"))

    story.append(sub("Cancer in an Intimate Area is Uniquely Stressful"))
    story.append(body("Many patients with rectal or anal cancer experience shame, embarrassment, or emotional distress. "
                      "These feelings are normal. <b>You are not alone.</b>"))

    story.append(sub("Resources Available"))
    story.append(bullet("<b>Social worker:</b> Ask for referral to oncology social work — they specialize in cancer counseling"))
    story.append(bullet("<b>Support groups:</b> In-person or online groups for rectal/anal cancer survivors"))
    story.append(bullet("<b>Anal Cancer Foundation:</b> RESET program — peer support and educational resources "
                        "(www.analcancerfoundation.org)"))
    story.append(bullet("<b>Therapist or counselor:</b> Cancer-focused therapy helps many patients"))
    story.append(bullet("<b>Spiritual support:</b> Chaplain or spiritual advisor available"))

    story.append(sub("Caregiver Support"))
    story.append(body("If a loved one is helping you:"))
    story.append(bullet("<b>Communicate your needs clearly.</b> Say what you need, not just \u201cI\u2019m fine.\u201d"))
    story.append(bullet("<b>Accept help with household tasks.</b> Cooking, cleaning, childcare — let them handle it."))
    story.append(bullet("<b>Reassure them.</b> Remind your caregiver that perineal skin breakdown and incontinence "
                        "are temporary side effects, not a reflection on you or your hygiene."))
    story.append(bullet("<b>Give yourself grace.</b> Mood changes, irritability, and emotional fatigue are expected during treatment."))

    story.append(PageBreak())

    # ── SECTION 10: RED FLAGS ────────────────────────────────
    story.append(section("Section 10 \u2014 Red Flags: When to Call Us"))
    story.append(body("<b>Call 911 immediately</b> for chest pain, severe trouble breathing, fainting, new confusion, "
                      "or sudden major weakness (especially if taking capecitabine or 5-FU, which can rarely cause "
                      "severe DPD toxicity)."))
    story.append(body("<b>Go to the emergency department now</b> for heavy rectal bleeding, severe abdominal pain, "
                      "suspected fistula (stool or urine leaking from an unexpected place), inability to urinate, or a "
                      "<b>fever of 100.4\u00b0F (38.0\u00b0C) or higher</b> while on chemotherapy with known or possible low "
                      "white blood cell counts (neutropenia), shaking chills, or feeling very ill (tell the ER you are "
                      "on chemotherapy)."))
    story.append(body("<b>Call our clinic the same day</b> for the other warning signs below (including a fever of "
                      "100.4\u00b0F (38.0\u00b0C) or higher if you are not on chemotherapy and feel otherwise stable)."))
    story.append(spacer(4))

    red_flag_data = [
        ["Chest pain, severe trouble breathing, fainting, confusion, or sudden major weakness",
         "Possible life-threatening emergency or severe 5-FU/capecitabine (DPD) toxicity",
         "Call 911"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "May indicate serious infection; neutropenic fever risk on chemotherapy",
         "Go to ER now if on chemo w/ possible neutropenia or shaking chills; otherwise call clinic same day"],
        ["Heavy rectal bleeding",
         "Risk of significant blood loss; needs urgent evaluation",
         "Go to ER now"],
        ["Severe abdominal pain or swelling",
         "Possible bowel complication, obstruction, or severe infection",
         "Go to ER now"],
        ["Fecal or urinary leaking from an unexpected location",
         "Possible fistula \u2014 urgent evaluation needed",
         "Go to ER now"],
        ["Blood or mucus in stool with cramping or diarrhea",
         "Possible infection or severe colitis (do not take loperamide before calling)",
         "Call clinic same day (Go to ER if heavy bleeding)"],
        ["Repeated vomiting, trouble drinking, dizziness, or very dark/little urine",
         "Risk of dehydration or kidney injury",
         "Call clinic same day (Go to ER if fainting or unable to keep fluids down)"],
        ["Diarrhea much worse than usual, waking you at night, or with new leakage",
         "Needs medication and hydration adjustment",
         "Call clinic same day"],
        ["Blood in urine or unable to urinate",
         "Possible radiation cystitis or urinary retention",
         "Call clinic same day (Go to ER now if unable to urinate)"],
        ["Uncontrolled pain or skin breakdown with pus or foul odor",
         "Stronger pain options or infection care needed",
         "Call clinic same day"],
    ]
    story.append(table_red_header(
        ["Red Flag", "Why It Matters", "Action"],
        red_flag_data,
        col_widths=[1.95*inch, 2.85*inch, 1.9*inch],
    ))


    # ── SECTION 11: LONG-TERM FOLLOW-UP ──────────────────────
    story.append(section("Section 11 — Long-Term Follow-Up"))

    story.append(sub("Bowel Habit Changes"))
    story.append(body("Bowel changes may last after treatment, but do not assume they are permanent or untreatable. "
                      "Ask for an evaluation if diarrhea, urgency, leakage, gas, bloating, bleeding, or pain lasts, "
                      "begins after you had been improving, or interferes with daily life."))
    story.append(bullet("Frequency may increase (2\u20134 stools/day instead of 1\u20132)"))
    story.append(bullet("Consistency may be looser"))
    story.append(bullet("Urgency may persist"))
    story.append(body("These changes are usually mild and manageable. If chronic diarrhea becomes severe, "
                      "we refer you to gastroenterology."))

    story.append(sub("Chronic Diarrhea Management"))
    story.append(body("If diarrhea persists beyond 3 months post-treatment, we may recommend:"))
    story.append(bullet("Gastroenterology referral"))
    story.append(bullet("Cholestyramine or other advanced medications"))
    story.append(bullet("Dietary modifications tailored to your needs"))

    story.append(sub("Bladder and Urinary Changes"))
    story.append(body("Urinary frequency or urgency may persist. Most improve over months to years."))
    story.append(bullet("<b>Urology referral</b> if symptoms significantly impact quality of life"))

    story.append(sub("Sexual Health Rehabilitation"))
    story.append(body("Vaginal stenosis prevention and erectile dysfunction treatment require ongoing attention."))
    story.append(bullet("<b>Vaginal dilator use:</b> Your care team will build your plan after the area has healed"))
    story.append(bullet("<b>Pelvic floor physical therapy:</b> May improve sexual function and bladder control"))
    story.append(bullet("<b>Urology referral:</b> If erectile dysfunction affects quality of life"))

    story.append(sub("Bone Health"))
    story.append(body("Pelvic radiation can weaken bones in the pelvis and hips (insufficiency fractures). "
                      "This is especially important for older women and anyone with osteoporosis risk."))
    story.append(bullet("<b>DEXA scan:</b> We may order a baseline bone density scan"))
    story.append(bullet("<b>Calcium + Vitamin D:</b> Discuss supplementation with your team "
                        "(do not self-prescribe high doses)"))
    story.append(bullet("<b>Weight-bearing exercise:</b> Walking, dancing, stair climbing. These trigger bone growth."))
    story.append(bullet("<b>Report:</b> New hip, groin, or pelvic pain \u2014 may indicate a stress fracture"))

    story.append(sub("Lymphedema (Leg Swelling)"))
    story.append(body("Pelvic radiation (especially combined with lymph node dissection) can cause "
                      "lymphedema in one or both legs. This may appear <b>months to years</b> after treatment."))
    story.append(bullet("<b>Warning signs:</b> Heaviness in one leg, tight/hard skin, new aching, "
                        "reduced joint movement, or clothing/shoes fitting tighter on one side"))
    story.append(bullet("<b>Urgent signs:</b> Fever of 100.4\u00b0F (38.0\u00b0C) or higher with leg swelling, new unexplained pain, "
                        "or signs of infection (redness, warmth) \u2014 call your care team the same day (or go to the ER if shaking chills or on chemo)"))
    story.append(bullet("<b>Treatment:</b> Compression garments, manual lymphatic drainage therapy, "
                        "specialized physical therapy. Early treatment is more effective."))
    story.append(bullet("<b>Prevention:</b> Avoid prolonged standing/sitting, elevate legs when resting, "
                        "stay active, maintain healthy weight"))

    story.append(sub("Secondary Cancer Screening"))
    story.append(body("Pelvic radiation slightly increases the risk of secondary malignancies in the pelvis (usually "
                      "after 10+ years). Maintain regular screening:"))
    story.append(bullet("Follow-up is different after rectal-cancer surgery, local excision, or watch-and-wait care. "
                        "Colonoscopy, a short rectal scope, MRI, and CT answer different questions. Your cancer team "
                        "will give you a written calendar based on your treatment and response."))
    story.append(bullet("After anal cancer, follow-up usually includes regular rectal exams and anoscopy; your care "
                        "team will give you a written calendar."))
    story.append(bullet("Annual gynecologic exams (if applicable)"))
    story.append(bullet("Discuss with your oncologist at follow-up visits"))


    # ── RECOMMENDED PRODUCTS TABLE ──────────────────────────
    story.append(section("Recommended Products &amp; Costs"))
    story.append(callout("Approximate retail costs change over time; no brand is required or endorsed. Ask your team before starting any supplement or probiotic."))

    product_data = [
        ["<b>Perineal Care</b>",        "Calmoseptine barrier cream",      "~$12"],
        ["",                             "Peri-bottle (squeeze bottle)",     "~$10\u201320"],
        ["",                             "Bidet attachment",                 "~$30\u2013100"],
        ["",                             "Sitz bath basin",                  "~$15"],
        ["",                             "Tucks medicated pads (100ct)",     "~$8"],
        ["",                             "Baby wipes (fragrance-free)",      "~$15/case"],
        ["<b>Skin Care</b>",             "Aquaphor (14 oz)",                 "~$12"],
        ["",                             "Zinc oxide cream",                 "~$10"],
        ["<b>Pain Relief</b>",           "Lidocaine 5% ointment (Rx)",       "Varies (covered by insurance)"],
        ["<b>Diarrhea</b>",              "Imodium (loperamide, OTC)",        "~$10\u201315"],
        ["",                             "Pedialyte (8-pack)",               "~$8"],
        ["<b>Probiotics</b>",            "Ask your oncology team first",     "Varies"],
        ["<b>Nutrition</b>",             "Ensure Max Protein (12-pack)",     "~$28"],
        ["",                             "Boost VHC (27-pack)",              "~$55"],
        ["<b>Sexual Health</b>",         "Vaginal dilator set",              "~$30\u201350"],
        ["",                             "Astroglide lubricant",             "~$8"],
    ]
    story.append(table_simple(
        ["Category", "Product", "Cost"],
        product_data,
        col_widths=[1.5*inch, 3.0*inch, 1.8*inch],
    ))

    story.append(spacer(10))

    # ── CONTACT INFORMATION ─────────────────────────────────
    _contact_block = [section("Contact Information &amp; Resources")]
    _id_lines = [p for p in [
        f"<b>{esc(cfg['doctor_name'])}</b>" if cfg.get("doctor_name") else "",
        esc(cfg["specialty"]) if cfg.get("specialty") else "",
        esc(cfg["institution"]) if cfg.get("institution") else "",
    ] if p]
    if _id_lines:
        _contact_block.append(body("<br/>".join(_id_lines)))
    if cfg.get("locations"):
        _contact_block.append(Paragraph(f"<b>{esc(cfg['locations'])}</b>", ST["body"]))
    if cfg.get("phone"):
        _contact_block.append(Paragraph(f"<b>Phone:</b> {esc(cfg['phone'])}", ST["body"]))
    else:
        _contact_block.append(Paragraph("<b>Phone:</b> Your care team phone: ___________________________", ST["body"]))
    _contact_block.append(Paragraph("<b>Emergency:</b> Call <b>911</b> for any life-threatening emergency.", ST["body"]))
    if cfg.get("address_1"):
        _lbl = "Address 1" if cfg.get("address_2") else "Address"
        _contact_block.append(Paragraph(f"<b>{_lbl}:</b> {esc(cfg['address_1'])}", ST["body"]))
    if cfg.get("address_2"):
        _contact_block.append(Paragraph(f"<b>Address 2:</b> {esc(cfg['address_2'])}", ST["body"]))
    story.append(KeepTogether(_contact_block))

    story.append(spacer(12))
    story.append(section("Evidence Sources"))
    story.append(Paragraph(
        "\u2022 NCCN Anal Cancer Guidelines (2026)<br/>"
        "\u2022 NCCN Rectal Cancer Guidelines (2026)<br/>"
        "\u2022 Memorial Sloan Kettering pelvic radiation patient education<br/>"
        "\u2022 Anal Cancer Foundation RESET Program<br/>"
        "\u2022 OncoLink survivorship resources<br/>"
        "\u2022 Peer-reviewed literature: toxicity management, diarrhea prevention, sexual health",
        ST["body"]
    ))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("gi")))

    # ── BUILD PDF ───────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Supportive Care During Rectal or Anal Cancer Radiation",
        author=cfg["doctor_name"],
        subject="Patient Supportive Care Guide",
    )

    # Cover page styling: navy/teal background
    def _cover_page(canvas, doc):
        canvas.saveState()
        # Navy top 65%
        canvas.setFillColor(NAVY)
        canvas.rect(0, PAGE_H * 0.35, PAGE_W, PAGE_H * 0.65, fill=True, stroke=False)
        # Teal bottom 35%
        canvas.setFillColor(TEAL)
        canvas.rect(0, 0, PAGE_W, PAGE_H * 0.35, fill=True, stroke=False)
        # Gold accent line at the boundary
        canvas.setStrokeColor(GOLD)
        canvas.setLineWidth(2)
        canvas.line(PAGE_W * 0.2, PAGE_H * 0.35, PAGE_W * 0.8, PAGE_H * 0.35)
        canvas.restoreState()

    def _later_pages(canvas, doc):
        pass  # handled by PageNumCanvas

    doc.build(
        story,
        onFirstPage=_cover_page,
        onLaterPages=_later_pages,
        canvasmaker=lambda *a, **kw: PageNumCanvas(*a, cfg=cfg, **kw),
    )
    return output_path


def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="Generate Supportive Care During Rectal or Anal Cancer Radiation PDF"
    )
    parser.add_argument("--patient", type=str, default="",
                        help="Patient name (blank = generic guide)")
    parser.add_argument("--doctor", type=str, default=DEFAULTS["doctor_name"],
                        help="Doctor name")
    parser.add_argument("--institution", type=str, default=DEFAULTS["institution"],
                        help="Institution name")
    parser.add_argument("--locations", type=str, default=DEFAULTS["locations"],
                        help="Treatment locations")
    parser.add_argument("--phone", type=str, default=DEFAULTS["phone"],
                        help="Phone number")
    parser.add_argument("-o", "--output", type=str, default="GI_Supportive_Care_Guide.pdf",
                        help="Output PDF path")

    args = parser.parse_args()

    cfg = {
        "doctor_name": args.doctor,
        "patient_name": args.patient,
        "institution": args.institution,
        "locations": args.locations,
        "phone": args.phone,
    }

    build_guide(args.output, cfg)
    print(f"PDF generated: {args.output}")


if __name__ == "__main__":
    main()
