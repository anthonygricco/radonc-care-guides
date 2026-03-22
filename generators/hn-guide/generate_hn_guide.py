#!/usr/bin/env python3
"""
Head & Neck Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF from the v3 guide content.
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
    version       = "3.1",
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

    if cfg["patient_name"]:
        story.append(Paragraph(f"Prepared for: <b>{cfg['patient_name']}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    story.append(Paragraph(cfg["doctor_name"], ST["cover_author"]))
    story.append(Paragraph(cfg["specialty"], ST["cover_author"]))
    story.append(Paragraph(f"{cfg['institution']}" + (f" — {cfg['locations']}" if cfg.get('locations') else ""), ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {cfg['version']}  |  {cfg['version_date']}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based protocols from MASCC/ISOO, ASTRO, NCCN guidelines<br/>"
                            "and recent clinical trials (ROMAN, EAT, DARS, MOM protocol studies)",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Week 1"))
    opening = ("You are about to start a challenging but survivable journey. "
               "The side effects of radiation are <b>cumulative</b> — they start slow "
               "and build over 6–7 weeks, often peaking 1–2 weeks <i>after</i> treatment "
               "ends before improving.")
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
        ["Recovery", "3–6 post-RT", "Side effects may worsen before improving. Recovery varies by individual."],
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
         "Even when it hurts, you must swallow daily. If you stop swallowing, your throat "
         "muscles will stiffen with scar tissue (fibrosis), which may become difficult to reverse. "
         "Do your swallowing exercises every day."),
        ("3. Protein is Repair",
         "High-protein intake (1.2–1.5 g/kg body weight daily) is required to repair radiation "
         "damage. Protein shakes, Greek yogurt, eggs, and fortified foods are your medicine right now."),
        ("4. Stay Ahead of Pain",
         "Take your pain medications on schedule, not just when the pain gets severe. "
         "Chasing pain is harder than preventing it."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))

    story.append(PageBreak())

    # ── SECTION 1: SKIN CARE ────────────────────────────────
    story.append(section("Section 1 — Skin Care"))
    story.append(callout('The \u201cDecolonization\u201d Protocol \u2014 Recent clinical trials show that '
                          'preventing bacterial infection is the key to avoiding severe skin breakdown.'))

    story.append(sub("The Bacterial Decolonization Protocol"))
    story.append(body("We use this routine to remove <i>Staphylococcus aureus</i> bacteria from your "
                      "skin and nose. In a randomized clinical trial (Kost et al., <i>JAMA Oncology</i> 2023), "
                      "this reduced severe skin reactions from 23% to <b>0%</b>."))
    story.append(bold("We will prescribe these medications for you:"))
    story.append(bullet("Mupirocin 2% ointment (for your nose)"))
    story.append(bullet("Chlorhexidine 4% cleanser (body wash only — NOT for oral rinse)"))
    story.append(spacer(4))
    story.append(bold("The Schedule:"))
    story.append(bullet("Before treatment starts: Use for 5 consecutive days"))
    story.append(bullet("During treatment: Repeat the 5-day cycle every other week"))
    story.append(spacer(4))
    story.append(bold("Daily Instructions (during 5-day cycles):"))
    story.append(numbered(1, "<b>Nose:</b> Apply a pea-sized amount of Mupirocin inside each nostril, "
                             "2 times daily. Pinch nostrils together to spread."))
    story.append(numbered(2, "<b>Body:</b> Wash with Chlorhexidine cleanser once daily, focusing on the "
                             "neck and treatment area. Let it sit on skin for 1\u20132 minutes before rinsing."))
    story.append(callout("<b>Important:</b> STOP Chlorhexidine washes if your skin breaks down (open sores, "
                          "moist desquamation, blistering). Resume only when the skin has healed. "
                          "Continue Mupirocin nasal ointment unless instructed otherwise."))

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

    story.append(sub("Topical Steroid Cream (Mometasone Furoate 0.1%)"))
    story.append(body("A randomized trial (Liao et al., <i>Medicine</i> 2019) showed that applying "
                      "mometasone furoate 0.1% cream once daily to the treatment area significantly "
                      "reduced skin reaction severity, pain, and itch during H&amp;N radiotherapy."))
    story.append(bold("How to use:"))
    story.append(bullet("Apply a thin layer to the treatment area <b>once daily</b>, starting on the first day of radiation."))
    story.append(bullet("Continue until 2 weeks after treatment ends, or until the skin breaks down (whichever comes first)."))
    story.append(bullet("Do NOT apply to open wounds or broken skin."))
    story.append(callout("Note: Your radiation oncologist will prescribe this if appropriate for your treatment plan. "
                          "Not all patients need it — we will assess your individual risk."))

    story.append(sub("Long-Term Sun Protection"))
    story.append(body("Your treated skin will remain <b>permanently sun-sensitive</b>. "
                      "Use SPF 45+ sunscreen on the treated area for life, or cover with clothing."))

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
    story.append(bullet("<b>Product example:</b> BLIS ThroatHealth K12 lozenges"))
    story.append(bullet("<b>How to take:</b> Dissolve 1 lozenge slowly, 1–2x daily"))
    story.append(bullet("<b>Timing:</b> Avoid eating/drinking for 30 minutes after"))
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
                      "is applied directly to the oral mucosa before or after radiation and has strong evidence "
                      "for reducing mucositis severity. MASCC/ISOO guidelines recommend it."))
    story.append(callout("<b>Availability note:</b> PBM is NOT widely available. The equipment is expensive "
                          "and requires trained staff, so most community centers do not offer it. "
                          "Ask your team if it is available at your center. If not, focus on the other "
                          "high-yield interventions above \u2014 they are equally important."))

    story.append(section("Pain Relief"))
    story.append(body("Pain from H&amp;N radiation is real and expected. It is <b>not a sign of weakness</b> "
                      "to need medication. Our goal is to keep you eating, drinking, and swallowing \u2014 "
                      "and uncontrolled pain makes all of that impossible."))

    story.append(sub("The Pain Ladder"))
    pain_data = [
        ["Mild\n(Weeks 1\u20132)",     "Minor soreness",
         "Tylenol (acetaminophen) 500\u2013"
         "1000 mg every 6 hours, scheduled."],
        ["Moderate\n(Weeks 3\u20135)",  "Pain with\nswallowing",
         "Magic Mouthwash or Poor Man\u2019s "
         "MW (see below): swish 5\u201310 mL, "
         "15 min before meals. Gabapentin "
         "300\u2013900 mg at bedtime for "
         "nerve-type (burning/tingling) pain. Higher doses (up to 3600 mg/day) may be used."],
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
    story.append(bullet("<b>Stay ahead of pain.</b> Take meds on a schedule, not just when pain spikes. "
                        "Chasing pain is always harder than preventing it."))
    story.append(bullet("<b>Time it around meals.</b> Take pain meds or swish mouthwash 15\u201330 minutes "
                        "before eating so you can actually get food down."))
    story.append(bullet("<b>Report pain honestly.</b> We adjust your regimen at every visit. "
                        "If you are skipping meals because of pain, tell us immediately."))

    story.append(sub('The \u201cPoor Man\u2019s Magic Mouthwash\u201d'))
    story.append(body("If you cannot get a compounded Magic Mouthwash prescription filled, this "
                      "simple two-ingredient version works well:"))
    story.append(bold("Recipe (equal parts):"))
    story.append(bullet("<b>Viscous Lidocaine 2%</b> (prescription) \u2014 numbs the throat"))
    story.append(bullet("<b>Mylanta or Maalox</b> (over-the-counter) \u2014 coats and soothes"))
    story.append(spacer(2))
    story.append(body("<b>How to use:</b> Mix equal amounts (e.g. 5 mL each). Swish gently for "
                      "1\u20132 minutes, coating all sore areas. Spit (do not swallow unless directed). "
                      "Use 15\u201330 minutes before meals, up to 4\u20136 times daily."))
    story.append(callout("Your doctor will prescribe viscous lidocaine 2%. Mylanta/Maalox is available "
                          "at any pharmacy without a prescription. Some formulations add liquid Benadryl "
                          "(diphenhydramine) as a third ingredient \u2014 ask your team."))

    story.append(sub("Topical Morphine 0.2% Mouthwash (If Prescribed)"))
    story.append(body("For patients with severe mucositis pain unresponsive to standard mouthwashes, "
                      "your team may prescribe <b>topical morphine 0.2% mouthwash</b>. This is applied "
                      "directly to the oral mucosa and has shown benefit in clinical studies for reducing "
                      "mucositis pain with minimal systemic absorption. MASCC/ISOO guidelines suggest this "
                      "as an option for refractory oral mucositis pain."))
    story.append(callout("<b>Note:</b> This is a specialized compounded medication and may not be available "
                          "at all pharmacies. Your care team will arrange this if appropriate."))

    story.append(sub("Constipation Warning"))
    story.append(body("If you are taking opioid pain medications, <b>you will become constipated</b>. "
                      "This is not a maybe \u2014 it happens to nearly everyone. Start a stool softener "
                      "(Colace/docusate) and a gentle laxative (MiraLAX/Senna) the same day you start opioids. "
                      "Do not wait until you are already constipated."))

    # ── SECTION 3: SWALLOWING EXERCISES ─────────────────────
    story.append(section('Section 3 \u2014 Swallowing Exercises (\u201cPre-Hab\u201d)'))
    story.append(body("Your Speech-Language Pathologist will teach you these. "
                      "Practice them <b>3 times daily</b>."))
    story.append(sub("Why This Matters"))
    story.append(body("If you stop swallowing during treatment, your throat muscles will stiffen "
                      "with scar tissue (fibrosis). This can cause <b>permanent swallowing problems</b> "
                      "requiring a feeding tube for life."))

    exercises = [
        ("Exercise 1 — Effortful Swallow", [
            "Take a small sip of water (or just saliva).",
            "Swallow as hard as you can, squeezing all your throat muscles.",
            "Imagine you are trying to swallow a whole grape.",
            "Repeat 10 times, 3 times daily.",
        ]),
        ("Exercise 2 — Masako Maneuver (Tongue-Hold Swallow)", [
            "Gently hold the tip of your tongue between your front teeth.",
            "Keep your tongue in place and swallow.",
            "You will feel your throat muscles working harder than normal.",
            "Repeat 10 times, 3 times daily.",
        ]),
        ("Exercise 3 — Mendelsohn Maneuver", [
            "Swallow normally, but when your Adam's apple rises to its highest point…",
            "Hold it there for 2–3 seconds by squeezing your throat muscles.",
            "Then relax and let it drop.",
            "Repeat 10 times, 3 times daily.",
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
        "Repeat 10 times, 3 times daily.",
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
    story.append(body("The <b>EAT Trial</b> showed that patients who focused on nutrition had "
                      "better 5-year survival. Food is medicine."))

    story.append(sub("The Rules"))
    story.append(numbered(1, "<b>Protein first.</b> Every meal should include protein. "
                             "Aim for <b>30 kcal/kg/day</b> total calories and <b>1.2–1.5 g/kg/day</b> protein (per ASPEN 2026 cancer nutrition guidelines)."))
    story.append(numbered(2, '<b>Soft &amp; moist textures.</b> Think \u201cfork-mashable\u201d: scrambled eggs, '
                             "Greek yogurt, mashed potatoes, oatmeal, smoothies, cream soups."))
    story.append(numbered(3, "<b>Avoid irritants:</b> Spicy, acidic (tomatoes, citrus), crunchy "
                             "(chips, toast), and very hot foods."))
    story.append(numbered(4, "<b>Small, frequent meals.</b> 6 small meals are easier than 3 large ones."))

    story.append(sub("Weight Tracking"))
    story.append(body("<b>Weigh yourself weekly</b>, same day, same time, same clothing. "
                      "Write it down. Report any loss of <b>5+ pounds in a week</b> to your care team immediately. "
                      "Weight loss during H&amp;N RT is expected \u2014 but rapid loss signals we need to intervene "
                      "(supplement shakes, PEG tube discussion, IV fluids)."))
    story.append(callout("<b>Pro tip:</b> Before treatment starts, spend a weekend batch-cooking and freezing "
                          "soft, high-protein meals (soups, stews, mac &amp; cheese, smoothie packs). "
                          "You will not feel like cooking during weeks 4\u20137. Your future self will thank you."))

    story.append(sub("Hydration Goals"))
    story.append(bullet("<b>Baseline:</b> 64 oz (2 liters) of water daily — this is your FLOOR."))
    story.append(bullet("<b>If on Cisplatin chemotherapy:</b> Aim for 3 liters (100 oz) daily."))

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

    story.append(sub("Daily Care"))
    story.append(numbered(1, "<b>Clean the site:</b> Wash around the tube with warm water and mild soap "
                             "daily. Pat dry. Check for redness, swelling, or drainage."))
    story.append(numbered(2, "<b>Flush the tube:</b> Flush with 30\u201360 mL of warm water before and after "
                             "every feeding, and after every medication. This prevents clogging."))
    story.append(numbered(3, "<b>Rotate the tube:</b> Gently rotate the external bumper 360\u00b0 once daily "
                             "to prevent the tube from embedding in the skin."))
    story.append(numbered(4, "<b>Secure the tube:</b> Tape it to your abdomen to prevent pulling or dislodging."))

    story.append(sub("Feeding Tips"))
    story.append(bullet("Sit upright (at least 30\u00b0) during feeding and for 30\u201360 minutes after."))
    story.append(bullet("Infuse formula slowly. Rushing causes cramping, nausea, and diarrhea."))
    story.append(bullet("Use only commercial formulas (Jevity, Osmolite, etc.) or those prescribed by your dietitian."))
    story.append(bullet("<b>Do NOT put blended food</b> through the tube unless specifically instructed \u2014 it clogs."))

    story.append(sub("Critical Rule: Keep Swallowing"))
    story.append(body("<b>A PEG tube is a bridge, not a replacement for your mouth.</b> You MUST continue "
                      "swallowing exercises and attempt oral intake daily (even if it is just sips of water). "
                      "Patients who stop swallowing entirely are much harder to wean off the tube."))

    story.append(sub("When to Call"))
    story.append(bullet("Tube falls out or is pulled out \u2014 <b>come in immediately</b> (the hole can close within hours)"))
    story.append(bullet("Redness, pus, or foul odor around the tube site"))
    story.append(bullet("Persistent nausea, vomiting, or abdominal distension after feeds"))
    story.append(bullet("Tube is clogged and will not flush"))

    # ── SECTION 6: DRY MOUTH, TASTE, SECRETIONS ─────────────
    story.append(section("Section 6 \u2014 Dry Mouth, Taste Changes &amp; Thick Secretions"))

    story.append(sub("Thick Secretions (Weeks 3\u20134)"))
    story.append(body("Your saliva will first become <b>thick, sticky, and ropy</b> \u2014 sometimes with "
                      "small amounts of blood (this is normal). This is one of the most annoying side effects."))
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
    story.append(section("Section 7 — If You Are Receiving Chemotherapy (Cisplatin)"))
    story.append(callout("If you are receiving concurrent chemotherapy, these additional precautions apply."))

    story.append(sub("Hydration is Critical"))
    story.append(body("Cisplatin is <b>toxic to your kidneys</b>. You must drink at least <b>3 liters "
                      "of fluid daily</b> on chemo days and the day after."))

    story.append(sub("Nausea Prevention"))
    story.append(body("Take your anti-nausea medications (Zofran, Compazine, Emend) <b>on schedule</b>, "
                      "not just when you feel sick."))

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
    story.append(bold("Call us immediately if you experience any of the following:"))
    story.append(spacer(4))

    red_flags = [
        ["Fever over 100.4°F",              "May indicate infection requiring antibiotics"],
        ["Unable to swallow liquids",        "Risk of severe dehydration"],
        ["Stridor (squeaky breathing)",      "Airway swelling — EMERGENCY"],
        ["Rapid neck swelling",              "Could indicate bleeding or infection"],
        ["No urination in 8+ hours",         "Severe dehydration"],
        ["Uncontrolled pain",                "We have stronger options available"],
        ["Bright red bleeding (>1 tbsp)",    "May need evaluation"],
        ["New hearing loss / ringing",       "Ototoxicity — may need dose adjustment"],
        ["Fever + cough + choking",          "Possible aspiration pneumonia"],
        ["Jaw \"locking\"",                  "Severe trismus developing"],
    ]
    rf_table = Table(
        [[Paragraph("Symptom", ST["red_flag_header"]),
          Paragraph("Why It Matters", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]), Paragraph(w, ST["table_cell"])]
         for s, w in red_flags],
        colWidths=[2.8*inch, 3.9*inch],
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
    story.append(body("Your risk of radiation cavities is <b>lifelong</b>. Continue fluoride trays "
                      "daily — forever. See your dentist every 3–4 months. <b>NEVER have a tooth "
                      "extracted without calling us first.</b>"))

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
    story.append(body("Below are commonly recommended products. These are suggestions, not endorsements — "
                      "equivalent brands work fine. Links are provided for convenience."))
    story.append(spacer(4))

    products = [
        ["Skin Care", "Aquaphor Healing Ointment",  "~$12",
         "amazon.com/s?k=Aquaphor+Healing+Ointment"],
        ["Skin Care", "Eucerin Original (lighter option)", "~$10",
         "amazon.com/s?k=Eucerin+Original+Healing+Cream"],
        ["Oral Care", "Biotene Dry Mouth Spray",    "~$8",
         "amazon.com/s?k=Biotene+Dry+Mouth+Spray"],
        ["Oral Care", "XyliMelts Dry Mouth Discs",  "~$12",
         "amazon.com/s?k=XyliMelts+Dry+Mouth+Discs"],
        ["Oral Care", "Mylanta (for mouthwash mix)", "~$10",
         "amazon.com/s?k=Mylanta+Antacid"],
        ["Probiotics", "BLIS ThroatHealth K12",      "~$25",
         "amazon.com/s?k=BLIS+ThroatHealth+K12"],
        ["Trismus",   "OraStretch Press (budget)",   "~$150",
         "craniorehab.com/orastretch-press"],
        ["Trismus",   "TheraBite (if insured)",      "~$400+",
         "amazon.com/s?k=TheraBite+Jaw+Rehabilitation"],
        ["Nutrition", "Boost VHC (530 cal/8 oz)",    "~$55/27pk",
         "amazon.com/s?k=Boost+VHC+Very+High+Calorie"],
        ["Nutrition", "Ensure Max Protein (30g)",    "~$28/12pk",
         "amazon.com/s?k=Ensure+Max+Protein+30g"],
    ]
    prod_table = Table(
        [[Paragraph("Category", ST["table_header"]),
          Paragraph("Product", ST["table_header"]),
          Paragraph("Cost", ST["table_header"]),
          Paragraph("Link", ST["table_header"])]] +
        [[Paragraph(cat, ST["table_cell_bold"]),
          Paragraph(prod, ST["table_cell"]),
          Paragraph(cost, ST["table_cell"]),
          Paragraph(link, ST["table_cell"])]
         for cat, prod, cost, link in products],
        colWidths=[0.95*inch, 2.2*inch, 0.75*inch, 2.8*inch],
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
    story.append(callout("Prescriptions (Mupirocin, Chlorhexidine, Mometasone, Magic Mouthwash, Gabapentin) "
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
