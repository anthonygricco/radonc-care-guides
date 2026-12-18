#!/usr/bin/env python3
"""
Head & Neck Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF from the v3 guide content.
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
    version       = "3.4",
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
        leading=24, textColor=NAVY, spaceBefore=18, spaceAfter=8, keepWithNext=True,
    )
    s["subsection"] = ParagraphStyle(
        "subsection", fontName="Helvetica-Bold", fontSize=13,
        leading=17, textColor=TEAL, spaceBefore=14, spaceAfter=4, keepWithNext=True,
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
        leading=15, textColor=NAVY, spaceBefore=6, spaceAfter=2, keepWithNext=True,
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
                        "Head & Neck Radiotherapy — Supportive Care Guide")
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
    # We'll draw a full-bleed navy/teal cover via a special flowable
    story.append(Spacer(1, 1.4 * inch))
    # Title block (white on dark – handled via onFirstPage)
    story.append(Paragraph("YOUR TREATMENT", ST["cover_title"]))
    story.append(Paragraph("TOOLKIT", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Head &amp; Neck Radiotherapy", ST["cover_sub"]))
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
    story.append(Paragraph("Patient guidance informed by MASCC/ISOO, ASTRO, and NCCN guidelines",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Week 1"))
    opening = ("Side effects differ from person to person. They often build during treatment "
               "and may get worse for a short time after radiation ends. Healing then happens "
               "over weeks to months. Safe swallowing practice can help keep your throat muscles "
               "working, but your plan may change during treatment. Your care team will check "
               "you often and help if swallowing becomes harder.")
    story.append(body(opening))
    story.append(body("This guide contains the evidence-based protocols we use to protect "
                      "your skin, your swallowing ability, and your long-term health. "
                      "<b>Read it. Follow it. Ask questions.</b>"))
    story.append(spacer(6))

    # Timeline table
    story.append(sub("The Treatment Timeline"))
    timeline_data = [
        ["The Setup",    "1–2",         "Minimal symptoms. Start all preventive routines NOW."],
        ["The Ramp Up",  "3–4",         "Sore throat begins. Saliva thickens. Skin turns pink."],
        ["The Peak",     "5–7",         "Pain and skin reaction are strongest. Lean on your team."],
        ["Recovery", "1–6 weeks\npost-RT", "Side effects often worsen for 1–2 weeks before improving over weeks 2–6. Recovery varies by individual."],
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
        ("1. No Smoking. No Alcohol.",
         "Smoking during radiation significantly reduces your chance of cure and worsens "
         "all side effects. Alcohol irritates healing tissue and causes dehydration. "
         "If you are still smoking: <b>tell us today.</b> We have resources to help you quit immediately."),
        ('2. Keep Swallowing (\u201cUse It or Lose It\u201d)',
         "Keep your throat active in the way your speech-language pathologist says is safe. "
         "Safe swallowing practice can help keep your throat muscles working, and stiffening "
         "of the throat muscles (fibrosis) may be hard to reverse. Do not try water, food, or "
         "a new exercise if you were told not to swallow. Follow your personal swallowing plan "
         "(see Section 3)."),
        ("3. Protein is Repair",
         "High-protein intake (1.2–1.5 g/kg body weight daily) helps repair radiation damage. "
         "Protein shakes, Greek yogurt, eggs, and fortified foods are your medicine right now. "
         "Your dietitian sets your exact target."),
        ("4. Stay Ahead of Pain",
         "Tell us when pain is starting to build, before it gets severe. Ask your care team "
         "which pain medicines are safe for you and how to take them. Chasing pain is harder "
         "than preventing it."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))

    # ── SECTION 1: SKIN CARE ────────────────────────────────
    story.append(section("Section 1 — Skin Care"))
    story.append(sub("Infection-Prevention Skin Care for Selected Patients"))
    story.append(body("Routine bacterial decolonization (such as a prescription nasal ointment and "
                      "antibacterial skin wash) is not used for every person receiving head-and-neck "
                      "radiation \u2014 most trial evidence so far is in breast radiation \u2014 but some teams "
                      "consider it selectively for patients at higher risk of skin infection. Ask your "
                      "care team whether any special infection-prevention skin care applies to you. "
                      "Keep any prescribed antibacterial skin wash away from your eyes, ears, nose, and mouth, and do "
                      "not use it on open or wet skin unless your care team gives specific instructions."))

    story.append(sub("Daily Skin Maintenance"))
    story.append(bullet("<b>Wash:</b> Lukewarm water with mild, fragrance-free soap (Dove Sensitive, Cetaphil). "
                        "Use hands only — no washcloths. Pat dry."))
    story.append(bullet('<b>Moisturize:</b> Apply liberally 2\u20133 times daily. Recommended: Aquaphor, Eucerin, '
                        'CeraVe, or Calendula cream. <i>Note: The old \u201cnothing before RT\u201d rule is outdated.</i>'))
    story.append(bullet("<b>Shaving:</b> STOP using manual razors. Use an electric shaver only."))
    story.append(bullet("<b>Clothing:</b> Soft, loose cotton shirts. Avoid tight collars."))

    story.append(sub("When Skin Breaks Down"))
    story.append(body("If your skin becomes raw, blistered, or weepy (usually weeks 4–6): "
                      "<b>Tell your nurse immediately.</b> We may prescribe silver sulfadiazine cream, "
                      "hydrogel dressings, or Mepilex foam."))

    story.append(sub("Steroid Cream for Selected Patients"))
    story.append(body("Some people at higher risk of a strong skin reaction may be prescribed a "
                      "steroid cream. Ask your care team whether it is right for you and how to use it. "
                      "Use it only on skin that is not open, wet, or infected. Stop and call your care "
                      "team if the skin breaks down or becomes more painful."))

    story.append(sub("Long-Term Sun Protection"))
    story.append(body("Your treated skin will remain <b>permanently sun-sensitive</b>. "
                      "Use broad-spectrum SPF 30 or higher sunscreen on the treated area for life, or cover with clothing."))

    # ── SECTION 2: MOUTH & THROAT CARE ──────────────────────
    story.append(section("Section 2 — Mouth &amp; Throat Care"))

    story.append(sub("The Salt &amp; Soda Rinse (MASCC/ISOO Guideline)"))
    story.append(body("This is the <b>single most important thing</b> you can do for your mouth."))
    story.append(bold("Recipe:"))
    story.append(bullet("1 quart (32 oz) of water"))
    story.append(bullet("1 teaspoon of table salt"))
    story.append(bullet("1 teaspoon of baking soda"))
    story.append(spacer(2))
    story.append(body("<b>Instructions:</b> Mix fresh daily. Rinse, swish for 30 seconds, and spit. "
                      "<b>Frequency: 6–8 times daily</b> (after every meal, between meals, and before bed)."))

    story.append(sub("The Probiotic Protocol (Optional)"))
    story.append(body('Some studies suggest oral probiotics (including <b>Streptococcus salivarius K12 / '
                      '\u201cBLIS K12\u201d</b>) may modestly reduce the severity of oral mucositis.'))
    story.append(bullet("<b>Product type:</b> K12-strain oral probiotic lozenges — ask your care team "
                        "for a specific recommendation"))
    story.append(bullet("<b>How to take:</b> Follow the product label and your care team's advice. "
                        "<b>Safety note:</b> Do not start probiotics on your own if your white blood cell "
                        "counts are low (neutropenia) or if you have a central line — ask your care team first."))
    story.append(callout("Evidence update: A 2024 meta-analysis of 8 randomized trials (Lin et al., Microbial "
                          "Pathogenesis, 691 patients) found probiotics significantly reduced severe oral mucositis "
                          "(40% reduction, p=0.0002), though not overall mucositis incidence. Multi-strain "
                          "probiotics outperformed single-strain. We treat this as an evidence-supported add-on — "
                          "not a substitute for the high-yield core interventions (salt/soda rinses, oral hygiene, "
                          "pain control, nutrition, swallow therapy)."))

    story.append(sub("The MOM Protocol (Maxillofacial &amp; Oral Massage)"))
    story.append(body("This massage routine stimulates blood flow and reduces mucositis severity. "
                      "Perform <b>3–5 times per day</b>."))
    story.append(bullet("<b>External Massage:</b> Gently massage cheeks, upper/lower jaw, and lips "
                        "for ~1 minute each."))
    story.append(bullet("<b>Internal Massage:</b> Using a soft silicone finger-brush, gently massage "
                        "tongue, palate, gums, and inside of cheeks for ~1 minute each."))

    story.append(sub("Photobiomodulation (Low-Level Laser Therapy)"))
    story.append(body("<b>Photobiomodulation (PBM)</b> — also called low-level laser therapy (LLLT) — "
                      "is applied directly to the oral mucosa by trained staff to help prevent mouth sores "
                      "during head-and-neck radiation. MASCC/ISOO guidelines recommend it for prevention when "
                      "a tested protocol is followed."))
    story.append(callout("<b>Availability note:</b> PBM is NOT widely available. The equipment is expensive "
                          "and requires trained staff, so most community centers do not offer it. "
                          "Ask your team if it is available at your center. If not, focus on the other "
                          "high-yield interventions above (salt/soda rinses, oral hygiene, pain control, "
                          "nutrition, and safe swallowing exercises)."))

    story.append(section("Pain Relief"))
    story.append(body("Pain from H&amp;N radiation is real and expected. It is <b>not a sign of weakness</b> "
                      "to need medication. Our goal is to keep you eating, drinking, and swallowing \u2014 "
                      "and uncontrolled pain makes all of that impossible."))

    story.append(sub("The Pain Ladder"))
    pain_data = [
        ["Mild\n(Weeks 1\u20132)",     "Minor soreness",
         "Ask your care team which medicines are safe for you and how to take them."],
        ["Moderate\n(Weeks 3\u20135)",  "Pain with\nswallowing",
         "Call your care team if pain is not controlled."],
        ["Severe\n(Weeks 5\u20137+)",   "Cannot swallow\nliquids",
         "Opioid pain medications (liquid "
         "formulations available). Call us \u2014 "
         "do not suffer in silence."],
    ]
    story.append(table_simple(
        ["Level", "Symptoms", "Treatment"],
        pain_data,
        col_widths=[1.1*inch, 1.5*inch, 4.1*inch],
    ))
    story.append(spacer(4))
    story.append(bold("Key principles:"))
    story.append(body("Ask your care team which medicines are safe for you and how to take them. "
                      "Do not raise a dose or start a new medicine on your own. Some pain medicines "
                      "can make swallowing less safe or cause sleepiness, dizziness, falls, or "
                      "constipation. Do not eat or drink while your mouth or throat is numb. Call "
                      "your care team if pain, nausea, or constipation is not controlled."))
    story.append(bullet("<b>Report pain honestly.</b> We adjust your regimen at every visit. "
                        "If you are skipping meals because of pain, tell us immediately."))

    story.append(sub('The \u201cPoor Man\u2019s Magic Mouthwash\u201d'))
    story.append(body("If you cannot get a compounded Magic Mouthwash prescription filled, this "
                      "simple two-ingredient version works well:"))
    story.append(bold("Recipe (equal parts):"))
    story.append(bullet("<b>Viscous Lidocaine 2%</b> (prescription) \u2014 numbs the throat"))
    story.append(bullet("<b>Mylanta or Maalox</b> (over-the-counter) \u2014 coats and soothes"))
    story.append(spacer(2))
    story.append(body("If your care team prescribes viscous lidocaine, do not eat for 60 minutes "
                      "after you use it. Mouth and throat numbness can make swallowing less safe."))
    story.append(callout("Your care team may prescribe viscous lidocaine 2%. Mylanta/Maalox is available "
                          "at any pharmacy without a prescription. Some formulations add liquid Benadryl "
                          "(diphenhydramine) as a third ingredient \u2014 ask your team."))

    # ── SECTION 3: SWALLOWING EXERCISES ─────────────────────
    story.append(section('Section 3 \u2014 Swallowing Exercises (\u201cPre-Hab\u201d)'))
    story.append(body("Follow your personal swallowing plan. Keep your throat active in the way your "
                      "speech-language pathologist says is safe. Do not try water, food, or a new "
                      "exercise if you were told not to swallow. Stop and call your care team if you "
                      "cough, choke, have a wet or gurgly voice, or feel short of breath when eating "
                      "or drinking."))

    exercises = [
        ("Exercise 1 — Effortful Swallow", [
            "Use the liquid or saliva your speech-language pathologist says is safe.",
            "Swallow as hard as you can, squeezing all your throat muscles.",
            "Imagine you are trying to swallow a whole grape.",
            "Repeat as directed by your speech-language pathologist.",
        ]),
        ("Exercise 2 — Masako Maneuver (Tongue-Hold Swallow)", [
            "Gently hold the tip of your tongue between your front teeth.",
            "Keep your tongue in place and swallow.",
            "You will feel your throat muscles working harder than normal.",
            "Repeat as directed by your speech-language pathologist.",
        ]),
        ("Exercise 3 — Mendelsohn Maneuver", [
            "Swallow normally, but when your Adam's apple rises to its highest point…",
            "Hold it there for 2–3 seconds by squeezing your throat muscles.",
            "Then relax and let it drop.",
            "Repeat as directed by your speech-language pathologist.",
        ]),
    ]
    for title, steps in exercises:
        story.append(sub(title))
        for i, s in enumerate(steps, 1):
            story.append(numbered(i, s))
        story.append(spacer(4))

    # ── SECTION 4: TRISMUS ──────────────────────────────────
    story.append(section("Section 4 — Trismus Prevention (Jaw Stiffness)"))
    story.append(body('\u201cTrismus\u201d means you cannot open your mouth fully. Severe trismus makes it '
                      'impossible to eat, speak clearly, or receive dental care. It is <b>much easier '
                      'to prevent than to treat</b>.'))

    story.append(sub("Daily Jaw Exercises (Start Week 1)"))
    for i, s in enumerate([
        "Open your mouth as wide as possible.",
        "Hold for 5 seconds.",
        "Close and relax.",
        "Repeat as often as your care team or therapist recommends.",
    ], 1):
        story.append(numbered(i, s))

    story.append(sub("Tongue Depressor Stacking"))
    story.append(body("Stack wooden tongue depressors vertically between your front teeth. "
                      "Start with as many as you can comfortably fit, hold for 30 seconds. "
                      "Each week, try to add 1 more depressor."))

    story.append(sub("Jaw Stretching Devices"))
    story.append(body('If prescribed a jaw device, use the <b>\u201c7-7-7 Protocol\u201d</b>: 7 stretches, '
                      "hold each for 7 seconds, 7 times per day."))
    story.append(bullet("<b>TheraBite</b> (~$400+): A well-studied option, but expensive. Often covered by insurance "
                        "(HCPCS code E1700). Ask your team to check your coverage."))
    story.append(bullet("<b>OraStretch Press</b> (~$150): Same insurance code, similar mechanism, "
                        "significantly cheaper. A good alternative if cost is a barrier."))
    story.append(bullet("<b>Tongue depressors</b> (free): Always start here. Stack them between your teeth "
                        "and hold for 30 seconds. Add one per week. Zero cost, proven effective."))

    # ── SECTION 5: NUTRITION ────────────────────────────────
    story.append(section("Section 5 — Nutrition &amp; Hydration"))
    story.append(body("Meet with a cancer dietitian before treatment and regularly during radiation. "
                      "Your calorie, protein, and fluid goals depend on your weight, swallowing, kidneys, "
                      "blood sugar, and treatment. Call early if eating or tube feeding is getting harder; "
                      "do not wait for a large weight loss."))

    story.append(sub("The Rules"))
    story.append(numbered(1, '<b>Soft &amp; moist textures.</b> Think \u201cfork-mashable\u201d: scrambled eggs, '
                             "Greek yogurt, mashed potatoes, oatmeal, smoothies, cream soups."))
    story.append(numbered(2, "<b>Avoid irritants:</b> Spicy, acidic (tomatoes, citrus), crunchy "
                             "(chips, toast), and very hot foods."))
    story.append(numbered(3, "<b>Small, frequent meals.</b> 6 small meals are easier than 3 large ones."))

    story.append(sub("Weight Tracking"))
    story.append(body("<b>Weigh yourself weekly</b>, same day, same time, same clothing. "
                      "Write it down. <b>If you are losing weight quickly or cannot eat, call your care team right away.</b> "
                      "Weight loss during H&amp;N RT is common \u2014 but rapid loss signals we need to intervene early "
                      "(supplement shakes, PEG tube discussion, IV fluids)."))
    story.append(callout("<b>Pro tip:</b> Before treatment starts, spend a weekend batch-cooking and freezing "
                          "soft, high-protein meals (soups, stews, mac &amp; cheese, smoothie packs). "
                          "You will not feel like cooking during weeks 4\u20137. Your future self will thank you."))

    story.append(sub("Hydration Goals"))
    story.append(body("Your fluid goal is personal. Ask your care team how much fluid to drink or put "
                      "through your tube. Do not force extra fluid if you have a fluid limit, heart "
                      "trouble, kidney trouble, or low sodium. Call for very dark urine, much less urine, "
                      "dizziness, confusion, swelling, shortness of breath, or trouble keeping fluids down."))

    story.append(sub("Supplements &amp; Shakes"))
    story.append(body("If you cannot finish meals, nutritional shakes are your lifeline. "
                      "Drink them cold or over ice to soothe the throat."))
    story.append(bullet("<b>If losing weight rapidly:</b> <b>Boost Very High Calorie (VHC)</b> \u2014 "
                        "530 calories and 22g protein per 8 oz. This is the highest calorie-per-ounce "
                        "option available."))
    story.append(bullet("<b>If maintaining weight but need protein:</b> <b>Ensure Max Protein</b> \u2014 "
                        "30g protein for only 150 calories and 1g sugar."))
    story.append(bullet("<b>Other good options:</b> Fairlife Core Power (42g protein), Orgain Organic, "
                        "Kate Farms (plant-based)."))
    story.append(callout("<b>Important:</b> Do NOT take herbal supplements, high-dose vitamins, or "
                          "antioxidant supplements during treatment without asking your care team \u2014 "
                          "some can interfere with radiation effectiveness. A standard daily multivitamin is OK."))

    # ── PEG TUBE CARE ─────────────────────────────────────
    story.append(section("PEG Tube Care (If Applicable)"))
    story.append(body("Not every patient needs a feeding tube. But if your weight drops significantly "
                      "or you cannot swallow enough to stay hydrated, we may place a <b>PEG tube</b> "
                      "(percutaneous endoscopic gastrostomy) \u2014 a small tube through your abdominal wall "
                      "into your stomach."))
    story.append(body("Feeding tubes are not all cared for in the same way. Follow the written plan "
                      "from the team that placed your tube. Do not turn, push, or pull the tube unless "
                      "they taught you to do so. Ask your care team what may safely go through your tube. "
                      "If the tube comes out, cover the site and call the tube team right away because "
                      "the opening can start to close within hours."))

    story.append(sub("Daily Care"))
    story.append(numbered(1, "<b>Clean the site:</b> Wash around the tube with warm water and mild soap "
                             "daily. Pat dry. Check for redness, swelling, or drainage."))
    story.append(numbered(2, "<b>Flush the tube:</b> Flush your tube using the exact water amount and schedule "
                             "your tube-care team gave you (different tube types need different flush volumes)."))
    story.append(numbered(3, "<b>Secure the tube:</b> Tape it to your abdomen to prevent pulling or dislodging."))

    story.append(sub("Feeding Tips"))
    story.append(bullet("Sit upright (at least 30\u00b0) during feeding and for 30\u201360 minutes after."))
    story.append(bullet("Infuse formula slowly. Rushing causes cramping, nausea, and diarrhea."))

    story.append(sub("When to Call"))
    story.append(bullet("Tube falls out or is pulled out \u2014 <b>cover the site and call the tube team right away</b> "
                        "(the opening can start to close within hours)"))
    story.append(bullet("Redness, pus, or foul odor around the tube site"))
    story.append(bullet("Persistent nausea, vomiting, or abdominal distension after feeds"))
    story.append(bullet("Tube is clogged and will not flush"))

    # ── SECTION 6: DRY MOUTH, TASTE, SECRETIONS ─────────────
    story.append(section("Section 6 \u2014 Dry Mouth, Taste Changes &amp; Thick Secretions"))

    story.append(sub("Thick Secretions (Weeks 3\u20134)"))
    story.append(body("Your saliva may become thick and sticky around weeks 3\u20134. "
                      "A tiny streak of blood may come from dry or irritated tissue, but new, repeated, "
                      "or increasing bright-red blood needs a same-day call to your care team. Call 911 "
                      "for heavy or pulsing bleeding, blood filling the mouth, fainting, severe weakness, "
                      "or trouble breathing. Sit upright, lean forward, and do not drive yourself."))
    story.append(bullet("<b>Salt/soda rinse</b> loosens thick secretions. Rinse frequently."))
    story.append(bullet("<b>Flat diet ginger ale</b> \u2014 swish and gargle. Many patients find this breaks up "
                        "the thick mucus better than water."))
    story.append(bullet("<b>Cool mist humidifier</b> at night. This is essential."))
    story.append(bullet("<b>Sleep elevated at 30\u00b0</b> (use a wedge pillow or extra pillows). This prevents "
                        "gagging on secretions and reduces aspiration risk."))

    story.append(sub("Dry Mouth (Xerostomia)"))
    story.append(body("After the thick phase, your saliva production drops significantly. "
                      "The mouth becomes dry and acidic."))
    story.append(bullet("Sip water constantly. Carry a water bottle everywhere."))
    story.append(bullet("<b>Saliva substitutes:</b> Biotene spray/gel, Xylimelts, Moi-Stir, Oasis spray."))
    story.append(bullet("<b>Humidifier:</b> Use at night to prevent overnight dryness."))
    story.append(bullet("<b>Sugar-free gum/candy:</b> Stimulates remaining saliva production."))
    story.append(bullet("<b>Acupuncture:</b> Some patients report improved saliva flow with acupuncture \u2014 "
                        "ask your team for a referral if interested."))

    story.append(sub("Taste Changes"))
    story.append(body("If your tongue is in the treatment field, food will start tasting different "
                      "(metallic, bland, or \u201coff\u201d) by weeks 1\u20132."))
    story.append(bullet("Taste usually begins returning <b>1\u20132 months after treatment ends</b>."))
    story.append(bullet("Full recovery can take up to <b>1 year</b>. Some changes may be permanent."))
    story.append(bullet("Experiment with different flavors and temperatures. Cold foods often taste better."))

    story.append(sub("Long-Term Reality"))
    story.append(body("Dry mouth often improves over 6\u201312 months but <b>may never fully return to "
                      "normal</b>. Meticulous dental care (fluoride trays, regular cleanings every "
                      "3\u20134 months) is lifelong."))

    # ── VOICE & NOSE CARE ──────────────────────────────────
    story.append(sub("Voice Care"))
    story.append(bullet("Rest your voice as much as possible."))
    story.append(bullet("<b>Do NOT whisper</b> \u2014 whispering actually strains your vocal cords more than speaking softly."))
    story.append(bullet("Use a humidifier. Gargle with salt/soda rinse."))

    story.append(sub("Nose Care"))
    story.append(bullet("Keep the inside of your nose moist with <b>saline nasal spray</b> (available OTC)."))
    story.append(bullet("Use a humidifier at night. Avoid dry, forced-air environments when possible."))

    # ── SECTION 7: CHEMOTHERAPY ─────────────────────────────
    story.append(section("Section 7 — If You Are Receiving Chemotherapy or Immunotherapy"))
    story.append(callout("Some people now receive immunotherapy (such as pembrolizumab) before surgery, "
                          "during radiation after surgery, and afterward. <b>Call 911 or seek emergency care "
                          "right away</b> for trouble breathing, chest pain, fainting, or sudden severe muscle "
                          "weakness, drooping eyelids, or double vision. <b>Call your care team the same day</b> "
                          "for new diarrhea, yellow skin or eyes, dark urine, a severe rash, new confusion, or "
                          "worsening cough or weakness. These may be immune side effects \u2014 do not try to "
                          "treat them on your own."))

    story.append(sub("Hydration is Critical"))
    story.append(body("Follow the personal hydration plan your care team gave you."))

    story.append(sub("Nausea Prevention"))
    story.append(body("Call your care team if nausea is not controlled."))

    story.append(sub("Hearing Changes (Ototoxicity)"))
    story.append(body("Cisplatin can damage hearing. <b>Tell us immediately</b> if you notice ringing "
                      "in your ears, muffled hearing, or difficulty hearing conversations."))

    # ── SECTION 8: FATIGUE ──────────────────────────────────
    story.append(section("Section 8 — Fatigue Management"))
    story.append(body("More than 80% of patients experience fatigue during H&amp;N radiation. "
                      "<b>This is NOT laziness.</b>"))
    story.append(sub("What Helps (Evidence-Based)"))
    story.append(numbered(1, "<b>Light exercise:</b> Walking 20–30 minutes daily reduces fatigue."))
    story.append(numbered(2, "<b>Pacing:</b> Alternate activity with rest. Don't push through exhaustion."))
    story.append(numbered(3, "<b>Sleep hygiene:</b> Keep a regular schedule, avoid screens before bed."))
    story.append(numbered(4, "<b>Accept help:</b> Let family and friends assist with meals, errands, chores."))

    # ── EMOTIONAL SUPPORT ──────────────────────────────────
    story.append(sub("Emotional &amp; Mental Health"))
    story.append(body("A cancer diagnosis and 7 weeks of daily treatment are <b>genuinely hard</b>. "
                      "Feeling anxious, sad, angry, or overwhelmed is normal \u2014 not weakness."))
    story.append(bullet("Talk to your nurse, social worker, or chaplain. They are here for this."))
    story.append(bullet("Ask about support groups for H&amp;N cancer patients."))
    story.append(bullet("If anxiety or depression is interfering with daily life, we can prescribe medication."))
    story.append(bullet("<b>You are not radioactive.</b> It is safe to be close to family, partners, children, "
                        "and pets throughout your treatment."))

    story.append(sub("For Caregivers &amp; Family"))
    story.append(bullet("<b>Batch-cook and freeze meals before treatment starts.</b> Weeks 4\u20137 are the hardest "
                        "\u2014 having ready-made soft foods in the freezer is a lifesaver."))
    story.append(bullet("Create a simple <b>task list for visitors</b> (grocery runs, laundry, pharmacy pickups). "
                        "People want to help but often don't know how."))
    story.append(bullet("Drive the patient to daily treatments if possible. Fatigue + pain meds = unsafe driving."))
    story.append(bullet("Remind them to do their <b>swallowing exercises and mouth rinses</b> \u2014 "
                        "compliance drops when patients feel terrible, but these are the most important times."))
    story.append(bullet("Take care of yourself too. Caregiver burnout is real. Ask about respite care."))

    story.append(sub("Healing Timeline (What to Expect After Treatment)"))
    story.append(bullet("Weeks 1\u20132 post-RT: Side effects often <b>worsen</b> before improving. This is normal."))
    story.append(bullet("Weeks 2\u20134 post-RT: Mouth ulcers and skin begin healing."))
    story.append(bullet("Weeks 6\u201310 post-RT: Most mouth/throat ulcers fully healed."))
    story.append(bullet("Months 1\u20132: Taste starts returning. Energy improves."))
    story.append(bullet("Months 6\u201312: Dry mouth and swallowing gradually improve (variable)."))
    story.append(bullet("Year 1+: Ongoing dental care, thyroid monitoring, and surveillance."))

    # ── SECTION 9: RED FLAGS ────────────────────────────────
    story.append(PageBreak())
    story.append(section("Section 9 — Red Flags: When to Call Us"))
    story.append(bold("Call 911 right away for trouble breathing, noisy or squeaky breathing (stridor), "
                      "rapidly worsening neck or throat swelling, coughing or vomiting bright red blood or "
                      "heavy mouth/neck bleeding, inability to swallow saliva (drooling), chest pain, or "
                      "fainting. Go to the ER now if you are on chemotherapy with known or possible low "
                      "white blood cells (neutropenia) and have a fever of 100.4\u00b0F (38.0\u00b0C) or higher, "
                      "shaking chills, or feel very ill \u2014 tell them you are on chemotherapy. Call our clinic "
                      "the same day for the remaining symptoms below. The Action column tells you which."))
    story.append(spacer(4))

    red_flags = [
        ["Stridor (noisy/squeaky breathing) or trouble breathing",
         "Airway swelling \u2014 life-threatening emergency",
         "Call 911"],
        ["Heavy mouth/neck bleeding, or coughing/vomiting bright red blood",
         "Risk of serious bleeding (for small repeated streaks, call clinic same day)",
         "Call 911 / Go to ER now"],
        ["Rapidly worsening neck or throat swelling",
         "Could indicate bleeding, airway swelling, or infection",
         "Call 911 / Go to ER now"],
        ["Unable to swallow saliva (drooling)",
         "Risk of airway compromise or severe dehydration",
         "Call 911 / Go to ER now"],
        ["Chest pain or fainting",
         "Possible heart, breathing, or severe dehydration emergency",
         "Call 911"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "May indicate infection requiring urgent evaluation or antibiotics",
         "Go to ER now if on chemo with possible neutropenia or chills; otherwise call clinic same day"],
        ["Fever + cough + choking while eating or drinking",
         "Possible aspiration pneumonia",
         "Go to ER now if short of breath or chills; otherwise call clinic same day"],
        ["Unable to swallow liquids, or no urination in 8+ hours",
         "Risk of severe dehydration \u2014 may need IV fluids",
         "Call clinic same day (Go to ER if dizzy or confused)"],
        ["Uncontrolled pain",
         "Stronger options and liquid formulations are available",
         "Call clinic same day"],
        ["New hearing loss or ringing in ears",
         "Possible cisplatin ototoxicity \u2014 may need dose adjustment",
         "Call clinic same day"],
        ['Jaw "locking"',
         "Severe trismus developing \u2014 needs early therapy",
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

    # ── SECTION 10: LONG-TERM FOLLOW-UP ─────────────────────
    story.append(spacer(12))
    story.append(section("Section 10 — Long-Term Follow-Up"))
    story.append(callout("Treatment ending is not the end of your care. These are lifelong considerations."))

    story.append(sub("Thyroid Monitoring"))
    story.append(body("Radiation to the neck can damage your thyroid gland (occurs in 20–50% of patients). "
                      "We will check your TSH every 6–12 months for life."))

    story.append(sub("Dental Care (CRITICAL)"))
    story.append(body("See a dentist experienced with head-and-neck radiation before treatment starts. "
                      "Your risk of radiation cavities is <b>lifelong</b>. Continue prescription topical "
                      "fluoride long term as your dentist directs, and see your dentist regularly "
                      "(typically every 3–6 months). <b>NEVER have a tooth extracted without calling us first.</b>"))

    story.append(sub("Lymphedema &amp; Fibrosis"))
    story.append(body("Radiation can cause swelling (lymphedema) and tissue stiffening (fibrosis) in the "
                      "neck and face. These may develop months to years after treatment."))
    story.append(bullet("<b>Prevention:</b> Continue your jaw exercises and swallowing exercises long-term."))
    story.append(bullet("<b>Signs to watch for:</b> Persistent neck/face swelling, tightness, difficulty "
                        "turning your head, or skin that feels hard or thick."))
    story.append(bullet("<b>Treatment:</b> Specialized physical therapy (manual lymphatic drainage, "
                        "compression) is available. Report symptoms early — earlier treatment works better."))

    story.append(sub("Second Cancer Screening"))
    story.append(body("You are at higher risk for second cancers. Avoid tobacco and alcohol permanently. "
                      "Report any new lumps, non-healing sores, or unexplained voice changes."))

    # ── RECOMMENDED PRODUCTS ───────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Product names in this guide are examples only. Ask your care team which type of skin "
                      "moisturizer, dry-mouth product, nutrition drink, or jaw-stretch device fits "
                      "your needs and budget. Prices and online links change, so check current "
                      "prices and coverage before you buy."))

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
    _phone_text = esc(cfg["phone"]) if cfg.get("phone") else "___________________________"
    story.append(body(f"Radiation oncology: {_phone_text}. "
                      "Medical oncology or infusion center: ________. Dietitian: ________. "
                      "Speech-language pathologist: ________. For severe breathing trouble, heavy "
                      "bleeding, fainting, or another life-threatening emergency, call 911."))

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
    story.extend(build_journal_story(journal_config_for_guide("hn")))

    # ── BUILD ───────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Head & Neck Radiotherapy — Supportive Care Guide",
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
    parser = argparse.ArgumentParser(description="Generate H&N Supportive Care Guide PDF")
    parser.add_argument("-o", "--output", default="HN_Supportive_Care_Guide.pdf")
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
