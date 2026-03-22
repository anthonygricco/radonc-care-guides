#!/usr/bin/env python3
"""
GI (Rectal & Anal) Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF with GI-specific content.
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

def table_red_header(header_row, data_rows, col_widths=None):
    """Build a table with red header (for Red Flags)."""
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
                        "GI Radiotherapy — Supportive Care Guide")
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
    story.append(Paragraph("GI (Rectal &amp; Anal) Radiotherapy", ST["cover_sub"]))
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
    story.append(Paragraph("Evidence-based protocols from NCCN guidelines, MSK patient education,<br/>"
                            "Anal Cancer Foundation RESET program, and peer-reviewed literature",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Week 1"))
    opening = ("You are about to start a challenging but survivable journey. "
               "GI radiotherapy typically lasts 5\u20137 weeks, and side effects are <b>cumulative</b> "
               "\u2014 they start mild and build over time, often peaking <i>during</i> treatment "
               "and 1\u20132 weeks after before gradually improving.")
    story.append(body(opening))
    story.append(body("This guide contains the evidence-based protocols we use to protect your skin, "
                      "manage diarrhea, handle pain, and support your overall health through treatment. "
                      "<b>Read it. Follow it. Ask questions.</b>"))
    story.append(spacer(6))

    # Timeline table
    story.append(sub("The Treatment Timeline"))
    timeline_data = [
        ["The Setup",    "Weeks 1\u20132",     "Minimal symptoms. Establish preventive routines now."],
        ["The Ramp Up",  "Weeks 3\u20134",     "Diarrhea begins. Skin irritation starts. Fatigue increases."],
        ["The Peak",     "Weeks 5\u20137",     "Diarrhea, skin reaction, pain at maximum. Lean on your team."],
        ["The Recovery", "2\u20136 weeks\npost-RT", "Side effects often persist briefly, then slowly improve."],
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
         "Do not wait until diarrhea is severe. Start a low-residue diet in week 1. Take loperamide "
         "proactively after loose stools. Track frequency and consistency."),
        ("3. Hydrate Aggressively",
         "Diarrhea + concurrent chemotherapy = dehydration risk. Drink 8\u201312 cups of fluid daily. "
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

    story.append(sub("The No Dry Toilet Paper Rule"))
    story.append(body("This is non-negotiable. Dry toilet paper causes microabrasions and irritation."))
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
    story.append(body("Apply barrier cream after <b>every</b> bowel movement and before bed:"))
    story.append(bullet("<b>Zinc oxide cream:</b> Classic, effective, inexpensive (~$12)"))
    story.append(bullet("<b>Calmoseptine barrier cream:</b> Formulated for this purpose (~$12)"))
    story.append(bullet("<b>Aquaphor:</b> Gentle moisturizer, apply liberally 2\u20133x daily"))

    story.append(sub("Clothing & Moisture Management"))
    story.append(bullet("<b>Underwear:</b> Loose, cotton only. No thongs. Consider going commando at home."))
    story.append(bullet("<b>Cornstarch powder:</b> In skin folds (groin, gluteal folds) to prevent moisture breakdown. "
                        "Use sparingly to avoid caking."))
    story.append(bullet("<b>Avoid:</b> Tight pants, synthetic fabrics, prolonged sitting"))

    story.append(sub("Gentle Washing"))
    story.append(body("Keep the area clean but not over-washed."))
    story.append(bullet("<b>Soap:</b> Dove Sensitive or Cetaphil only. Fragrance-free."))
    story.append(bullet("<b>Technique:</b> Hands only, lukewarm water, gentle pat dry"))
    story.append(bullet("<b>Frequency:</b> Once daily, plus after bowel movements with peri-bottle"))

    story.append(sub("When Skin Breaks Down"))
    story.append(body("If the skin becomes raw, blistered, weepy, or has open sores: <b>Tell your nurse immediately.</b> "
                      "We may prescribe:"))
    story.append(bullet("Silver sulfadiazine cream (for bacterial prevention)"))
    story.append(bullet("Hydrogel dressings"))
    story.append(bullet("Mepilex foam pads (advanced wound care)"))
    story.append(callout("Do NOT use hydrocortisone or other topical steroids without prescription. "
                          "Do NOT apply home remedies (honey, tea tree oil, etc.) without asking us first."))

    story.append(sub("Exit Site Awareness"))
    story.append(body("Radiation beams pass through your body. The skin on the <b>opposite side</b> "
                      "(front if treating from behind, or vice versa) may also become sore. "
                      "Apply the same skin care to exit sites as to the main treatment area."))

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

    story.append(sub("Dietary Strategy: Low-Residue/Low-Fiber Diet"))
    story.append(body("Start a low-residue diet in <b>week 1</b>, not after diarrhea begins. "
                      "Low-residue foods reduce stool bulk and frequency."))
    story.append(bold("Safe Foods (eat these):"))
    story.append(bullet("White rice, pasta, white bread, plain bagels"))
    story.append(bullet("Bananas, applesauce, canned peaches (no skin)"))
    story.append(bullet("Boiled potatoes WITHOUT skin, sweet potatoes (small amounts)"))
    story.append(bullet("Chicken, fish, turkey, eggs"))
    story.append(bullet("Plain oatmeal, Cream of Rice (not whole grain)"))
    story.append(bullet("Broth-based soups (not dairy)"))
    story.append(spacer(3))
    story.append(bold("Avoid (increases diarrhea):"))
    story.append(bullet("Raw vegetables and salads"))
    story.append(bullet("Whole grains, bran, seeds, nuts"))
    story.append(bullet("Beans, legumes, lentils"))
    story.append(bullet("Dairy products (milk, ice cream, yogurt) if lactose intolerant"))
    story.append(bullet("Spicy foods, fried foods, high-fat foods"))
    story.append(bullet("Caffeine (coffee, tea, chocolate, cola)"))
    story.append(bullet("Alcohol"))
    story.append(bullet("Artificial sweeteners (sorbitol, xylitol)"))

    story.append(sub("The BRAT Diet When Diarrhea Strikes"))
    story.append(body("If diarrhea starts or worsens, switch immediately to BRAT:"))
    story.append(bullet("<b>B</b>ananas"))
    story.append(bullet("<b>R</b>ice (white, plain)"))
    story.append(bullet("<b>A</b>pplesauce"))
    story.append(bullet("<b>T</b>oast (white bread only)"))

    story.append(sub("Loperamide (Imodium) Protocol"))
    story.append(body("Loperamide is the first-line over-the-counter antidiarrheal. Use it proactively:"))
    story.append(bullet("<b>Dose:</b> 4 mg after the first loose stool of the day"))
    story.append(bullet("<b>Then:</b> 2 mg after each additional loose stool"))
    story.append(bullet("<b>Maximum:</b> 16 mg per day"))
    story.append(bullet("<b>Escalation if loperamide is insufficient:</b> Contact your team. Options include "
                        "Lomotil (diphenoxylate/atropine), cholestyramine for bile salt diarrhea, or octreotide "
                        "for refractory cases. Do not escalate on your own."))
    story.append(callout("Important: Do NOT use loperamide if you have fever or blood in stool (may indicate infection). "
                          "Call us first."))
    story.append(callout("<b>Note on sucralfate enemas:</b> While sometimes prescribed for radiation proctitis, "
                          "a 2005 Cochrane review found insufficient evidence to recommend sucralfate enemas "
                          "for prevention or treatment of acute radiation proctitis. Your team will discuss "
                          "evidence-based options if rectal symptoms develop."))

    story.append(sub("Hydration Strategy"))
    story.append(body("Diarrhea + chemotherapy = severe dehydration risk."))
    story.append(bullet("<b>Daily fluid intake:</b> 8\u201312 cups minimum"))
    story.append(bullet("<b>Electrolyte replacement:</b> Pedialyte, Gatorade, or coconut water (better than water alone)"))
    story.append(bullet("<b>Broth:</b> Warm chicken or vegetable broth provides fluid + sodium"))
    story.append(bullet("<b>Avoid:</b> Caffeine, alcohol, sugary drinks (makes diarrhea worse)"))

    story.append(sub("Probiotics (Evidence-Supported)"))
    story.append(body("<b>Lactobacillus-based probiotics</b> have the strongest evidence for preventing "
                      "pelvic radiation diarrhea. A randomized trial (Linn et al., 2019) found that "
                      "Lactobacillus + Bifidobacterium reduced diarrhea incidence from 82% to 54% "
                      "and significantly reduced need for anti-diarrheal medications."))
    story.append(bullet("<b>Best options:</b> Culturelle (~$20) or a multi-strain Lactobacillus/Bifidobacterium "
                        "product. The original VSL#3 formulation studied in clinical trials is no longer commercially "
                        "available under that name (now sold as Visbiome); generic \u201cVSL#3\u201d products may differ "
                        "in composition. Lactobacillus-based strains have stronger evidence than yeast-based (S. boulardii)."))
    story.append(bullet("<b>When to start:</b> Begin on the first day of treatment. Continue throughout."))
    story.append(bullet("<b>How to use:</b> Follow package directions. Keep refrigerated."))
    story.append(callout("Note: A 2025 RCT found yeast-based probiotics (S. boulardii) were NOT effective "
                          "for pelvic RT diarrhea. Stick with Lactobacillus/Bifidobacterium strains."))

    story.append(sub("Tracking Bowel Movements"))
    story.append(body("Keep a simple log:"))
    story.append(bullet("<b>Frequency:</b> How many bowel movements per day?"))
    story.append(bullet("<b>Consistency:</b> Formed, loose, or watery?"))
    story.append(bullet("<b>Blood or mucus:</b> Yes or no?"))
    story.append(bullet("<b>Urgency:</b> Can you control it?"))
    story.append(body("Bring this log to each visit. It helps us adjust your medications."))

    story.append(sub("Red Flag: When Diarrhea Needs Urgent Intervention"))
    story.append(body("<b>Call immediately if:</b> 6+ watery stools per day, unable to leave home, "
                      "blood in stool, severe abdominal pain, or signs of dehydration (dizziness, dark urine, extreme thirst)."))


    # ── SECTION 3: NAUSEA MANAGEMENT ────────────────────────
    story.append(section("Section 3 — Nausea Management"))
    story.append(callout("Nausea often accompanies pelvic radiation, especially with concurrent chemotherapy "
                          "(5-FU, capecitabine, or mitomycin per RTOG 0529/RTOG 9811 regimens). It is highly treatable."))

    story.append(sub("Prevention Strategy"))
    story.append(bullet("<b>If receiving concurrent chemo (CRT):</b> Take anti-nausea meds on schedule, "
                        "not just when nausea occurs. Ondansetron (Zofran) is standard; dexamethasone may be added "
                        "for cisplatin-based regimens."))
    story.append(bullet("<b>If receiving RT alone:</b> Nausea is less common and often milder. "
                        "Ondansetron or Prochlorperazine (Compazine) as needed may be sufficient."))
    story.append(bullet("<b>Eat small, frequent meals</b> instead of large meals"))
    story.append(bullet("<b>Eat cold or room-temperature foods</b> — hot food smells trigger nausea"))
    story.append(bullet("<b>Avoid greasy, spicy, or high-fat foods</b>"))

    story.append(sub("Home Remedies"))
    story.append(bullet("<b>Ginger:</b> Ginger tea or ginger chews, 3\u20134 times daily"))
    story.append(bullet("<b>Flat ginger ale</b> in small sips"))
    story.append(bullet("<b>Peppermint tea</b> or peppermint aromatherapy"))
    story.append(bullet("<b>Rest position:</b> Stay upright for 30 minutes after eating"))


    story.append(sub("Hand-Foot Syndrome (If on Capecitabine)"))
    story.append(body("If you are taking capecitabine (Xeloda), you may develop redness, swelling, "
                      "tingling, or peeling on the palms and soles (hand-foot syndrome/palmar-plantar erythrodysesthesia)."))
    story.append(bullet("<b>Prevention:</b> Moisturize hands and feet frequently. Avoid friction, hot water, and tight shoes."))
    story.append(bullet("<b>Treatment:</b> Topical urea cream (10\u201320%). Some centers use topical diclofenac gel based on "
                        "small studies suggesting benefit, though evidence is preliminary. Dose reduction of capecitabine "
                        "is the primary management for grade 2+ HFS."))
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
         "Tylenol (acetaminophen) 500\u20131000 mg every 6 hours. Sitz baths for comfort."],
        ["Moderate\n(Weeks 3\u20135)",
         "Pain with bowel\nmovements",
         "Topical lidocaine 5% ointment before BM. Gabapentin 300\u2013900 mg at bedtime for burning pain. Sitz baths before and after BM."],
        ["Severe\n(Weeks 5\u20137+)",
         "Cannot have bowel\nmovement without pain",
         "Opioid medications (liquid or suppository). Call us immediately — do not suffer."],
    ]
    story.append(table_simple(
        ["Level", "Symptoms", "Treatment"],
        pain_data,
        col_widths=[1.2*inch, 1.4*inch, 3.9*inch],
    ))
    story.append(spacer(4))

    story.append(sub("The Poor Man\u2019s Pain Relief"))
    story.append(body("For moderate pain, this 3-step routine is remarkably effective:"))
    story.append(numbered(1, "<b>Sitz bath:</b> Warm water soak, 15 minutes"))
    story.append(numbered(2, "<b>Topical lidocaine 5%:</b> Apply ointment to the perianal area"))
    story.append(numbered(3, "<b>Tylenol:</b> 500\u20131000 mg by mouth"))
    story.append(body("Do this 30 minutes before you expect a bowel movement. The pain will be manageable."))

    story.append(sub("Topical Lidocaine"))
    story.append(body("Prescription-strength topical lidocaine 5% ointment numbs the area without systemic side effects."))
    story.append(bullet("<b>How to use:</b> Apply a small amount to the perianal area before bowel movements"))
    story.append(bullet("<b>Frequency:</b> As needed, up to 4\u20136 times daily"))
    story.append(bullet("<b>Onset:</b> Works within 5 minutes"))

    story.append(sub("Gabapentin for Neuropathic Pain"))
    story.append(body("If pain is burning or tingling (neuropathic), gabapentin is highly effective."))
    story.append(bullet("<b>Typical dose:</b> 300\u2013900 mg at bedtime (adjusted by us based on your response)"))
    story.append(bullet("<b>Note:</b> Takes 3\u20137 days to build up in your system, so start early"))

    story.append(sub("Constipation Warning with Opioids"))
    story.append(body("If prescribed opioids, constipation will follow. Start preventive measures immediately:"))
    story.append(bullet("<b>Docusate (Colace):</b> 100 mg twice daily (stool softener)"))
    story.append(bullet("<b>Miralax:</b> 1 capful (17g) daily in any beverage"))
    story.append(bullet("<b>Avoid:</b> Loperamide (Imodium) with opioids — increases constipation risk"))


    # ── SECTION 5: BLADDER CARE ─────────────────────────────
    story.append(section("Section 5 — Bladder Care"))
    story.append(callout("Urinary frequency and burning are common by weeks 2\u20133 of pelvic radiation."))

    story.append(sub("Hydration & Dilution"))
    story.append(body("Dilute urine reduces irritation. Drink plenty of water (but not so much you become overhydrated)."))
    story.append(bullet("<b>Daily fluid:</b> 8\u201310 cups"))

    story.append(sub("Bladder Irritants to Avoid"))
    story.append(bullet("Caffeine (coffee, tea, cola, chocolate)"))
    story.append(bullet("Alcohol"))
    story.append(bullet("Spicy foods"))
    story.append(bullet("Artificial sweeteners (aspartame, sucralose)"))
    story.append(bullet("Acidic foods (tomatoes, citrus)"))

    story.append(sub("Cranberry Supplements"))
    story.append(body("Limited scientific evidence, but commonly used. May help prevent UTI. No harm in trying."))

    story.append(sub("Pyridium (Phenazopyridine)"))
    story.append(body("If prescribed for severe burning: <b>Your urine will turn bright orange or brown. This is normal</b> "
                      "and not dangerous. It stains underwear and clothing, so plan accordingly."))

    story.append(sub("Red Flags: When to Call"))
    story.append(bullet("Blood in urine"))
    story.append(bullet("Inability to urinate for 8+ hours"))
    story.append(bullet("Fever with urinary symptoms"))
    story.append(bullet("Severe abdominal or pelvic pain with urinary symptoms"))


    # ── SECTION 6: NUTRITION & HYDRATION ────────────────────
    story.append(section("Section 6 — Nutrition &amp; Hydration"))

    story.append(sub("Protein Requirements"))
    story.append(body("High protein intake (1.0\u20131.2 g/kg body weight daily) is required to repair radiation damage."))
    story.append(bullet("A 150-lb person needs 68\u201382 grams of protein daily"))
    story.append(bullet("Protein shakes, eggs, chicken, fish, yogurt (if tolerated)"))

    story.append(sub("Weight Tracking"))
    story.append(body("<b>Weigh yourself weekly.</b> Report any loss of 5+ pounds to your team."))

    story.append(sub("Nutritional Supplements"))
    story.append(body("If eating solid food becomes difficult:"))
    story.append(bullet("<b>Ensure Max Protein:</b> ~$28 for 12-pack"))
    story.append(bullet("<b>Boost VHC (Very High Calorie):</b> ~$55 for 27-pack"))
    story.append(body("These are not optional — they prevent malnutrition during treatment."))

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
    story.append(bullet("If pain wakes you, use sitz bath + topical lidocaine before returning to bed"))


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
    story.append(bullet("<b>Narrowing (stenosis)</b> \u2014 prevented by vaginal dilator use starting 2\u20134 weeks post-RT"))
    story.append(bullet("<b>Discharge or odor</b> \u2014 usually temporary, resolves in 1\u20132 months"))
    story.append(spacer(3))
    story.append(body("<b>Vaginal dilator protocol (critical for long-term health):</b>"))
    story.append(bullet("Start 2\u20134 weeks after radiation ends"))
    story.append(bullet("Use dilator 3\u20135 times weekly, 10\u201315 minutes per session"))
    story.append(bullet("Start with the smallest size. Progress to the next size when comfortable."))
    story.append(bullet("<b>Lifelong maintenance</b> \u2014 skip more than 2 weeks and stenosis returns"))
    story.append(bullet("We provide dilators or recommend dilator sets (~$30\u201350)"))

    story.append(sub("Anal Stenosis Prevention (if applicable)"))
    story.append(body("Anal cancer treatment can cause narrowing of the anal canal from scar tissue. "
                      "This makes bowel movements difficult and painful."))
    story.append(bullet("<b>Stool softeners:</b> Docusate (Colace) and fiber supplements (Metamucil) may help "
                        "keep stools soft and reduce straining against narrowed tissue. Note: evidence for fiber "
                        "supplementation during pelvic RT is mixed\u2014some studies (Wedlake et al.) suggest benefit "
                        "but results are not consistent across trials. Discuss with your dietitian."))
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
                      "APTA Pelvic Health or Pelvic Pain Society directories."))

    story.append(sub("Erectile Changes (if applicable)"))
    story.append(body("Pelvic radiation can affect blood flow and nerve function. Erectile dysfunction "
                      "may develop months or years after treatment."))
    story.append(bullet("<b>Medications available:</b> Sildenafil (Viagra), tadalafil (Cialis)"))
    story.append(bullet("<b>Referral:</b> We will refer you to urology if this becomes an issue"))

    story.append(sub("Fertility &amp; Contraception"))
    story.append(body("<b>If you want children:</b> Discuss fertility preservation (egg/sperm banking, ovarian transposition) "
                      "<b>BEFORE treatment starts.</b> We can refer you to reproductive specialists."))
    story.append(body("<b>Birth control required:</b> During treatment and for 1\u20132 years after, use reliable contraception. "
                      "Radiation and chemotherapy are teratogenic (harmful to pregnancy)."))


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
    story.append(section("Section 10 — Red Flags: When to Call Us"))
    story.append(callout("Do not wait. Call immediately if you experience any of these:"))

    red_flag_data = [
        ["Fever over 100.4\u00b0F",                  "May indicate infection"],
        ["Bright red blood in stool\n(>1 tablespoon)",
                                                         "Requires evaluation"],
        ["Unable to keep liquids down\nfor 24 hours",  "Dehydration risk"],
        ["6+ watery stools per day",                  "Severe diarrhea — needs intervention"],
        ["Blood in urine",                            "Hemorrhagic cystitis"],
        ["No urination in 8+ hours",                  "Severe dehydration"],
        ["Uncontrolled pain",                         "Stronger medications available"],
        ["Skin breakdown with pus\nor foul odor",     "Possible infection"],
        ["Severe rectal bleeding",                    "Come in immediately"],
        ["Fecal or urinary leaking from\nunexpected location",
                                                         "Possible fistula — URGENT"],
    ]
    story.append(table_red_header(
        ["Red Flag", "Why It Matters"],
        red_flag_data,
        col_widths=[2.5*inch, 3.8*inch],
    ))


    # ── SECTION 11: LONG-TERM FOLLOW-UP ──────────────────────
    story.append(section("Section 11 — Long-Term Follow-Up"))

    story.append(sub("Bowel Habit Changes"))
    story.append(body("Many patients notice permanent changes in bowel habits after pelvic radiation. "
                      "This is called the \u201cnew normal.\u201d"))
    story.append(bullet("Frequency may increase (2\u20134 stools/day instead of 1\u20132)"))
    story.append(bullet("Consistency may be looser"))
    story.append(bullet("Urgency may persist"))
    story.append(body("These changes are usually mild and manageable. If chronic diarrhea becomes severe, "
                      "we refer you to gastroenterology."))

    story.append(sub("Chronic Diarrhea Management"))
    story.append(body("If diarrhea persists beyond 3 months post-treatment, we may recommend:"))
    story.append(bullet("Gastroenterology referral"))
    story.append(bullet("Cholestyramine or other advanced medications"))
    story.append(bullet("Dietary modifications tailored to your \u201cnew normal\u201d"))

    story.append(sub("Bladder and Urinary Changes"))
    story.append(body("Urinary frequency or urgency may persist. Most improve over months to years."))
    story.append(bullet("<b>Urology referral</b> if symptoms significantly impact quality of life"))

    story.append(sub("Sexual Health Rehabilitation"))
    story.append(body("Vaginal stenosis prevention and erectile dysfunction treatment require ongoing attention."))
    story.append(bullet("<b>Vaginal dilator use:</b> Lifelong, 3\u20135 times weekly"))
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
    story.append(bullet("<b>Urgent signs:</b> Fever over 100.5\u00b0F with leg swelling, new unexplained pain, "
                        "or signs of infection (redness, warmth) \u2014 call immediately"))
    story.append(bullet("<b>Treatment:</b> Compression garments, manual lymphatic drainage therapy, "
                        "specialized physical therapy. Early treatment is more effective."))
    story.append(bullet("<b>Prevention:</b> Avoid prolonged standing/sitting, elevate legs when resting, "
                        "stay active, maintain healthy weight"))

    story.append(sub("Secondary Cancer Screening"))
    story.append(body("Pelvic radiation slightly increases the risk of secondary malignancies in the pelvis (usually "
                      "after 10+ years). Maintain regular screening:"))
    story.append(bullet("Annual colonoscopy (if you had rectal cancer)"))
    story.append(bullet("Annual gynecologic exams (if applicable)"))
    story.append(bullet("Discuss with your oncologist at follow-up visits"))


    # ── RECOMMENDED PRODUCTS TABLE ──────────────────────────
    story.append(section("Recommended Products &amp; Costs"))
    story.append(callout("These are approximate retail costs as of March 2026. Most are available at pharmacies or Amazon."))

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
        ["<b>Probiotics</b>",            "Visbiome/Culturelle",                            "~$50\u201360"],
        ["",                             "Culturelle",                       "~$20"],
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
    story.append(section("Contact Information &amp; Resources"))
    story.append(body(f"<b>{cfg['doctor_name']}</b><br/>{cfg['specialty']}<br/>{cfg['institution']}"))
    story.append(Paragraph(f"<b>{cfg['locations']}</b>", ST["body"]))
    story.append(Paragraph(f"<b>Phone:</b> {cfg['phone']}", ST["body"]))
    story.append(Paragraph(f"<b>Address 1:</b> {cfg['address_1']}", ST["body"]))
    story.append(Paragraph(f"<b>Address 2:</b> {cfg['address_2']}", ST["body"]))

    story.append(spacer(12))
    story.append(section("Evidence Sources"))
    story.append(Paragraph(
        "\u2022 NCCN Anal Cancer Guidelines (2025)<br/>"
        "\u2022 NCCN Rectal Cancer Guidelines (2025)<br/>"
        "\u2022 Memorial Sloan Kettering pelvic radiation patient education<br/>"
        "\u2022 Anal Cancer Foundation RESET Program<br/>"
        "\u2022 OncoLink survivorship resources<br/>"
        "\u2022 Peer-reviewed literature: toxicity management, diarrhea prevention, sexual health",
        ST["body"]
    ))

    # ── BUILD PDF ───────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T,
        bottomMargin=MARGIN_B,
        canvasmaker=lambda f: PageNumCanvas(f, cfg=cfg),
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

    doc.build(story, onFirstPage=_cover_page)


def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="Generate GI Radiotherapy Supportive Care Guide PDF"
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
