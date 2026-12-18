#!/usr/bin/env python3
"""
Grade 4 Diffuse Glioma Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF for GBM/glioma radiation therapy.
Customizable: doctor name, institution, contact info, version date.
"""
from __future__ import annotations

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, CondPageBreak, KeepTogether, HRFlowable, Frame, PageTemplate
)
from reportlab.pdfgen import canvas as canvasmod
from xml.sax.saxutils import escape as xml_escape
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
                        "Primary Brain Tumor \u2014 Supportive Care Guide")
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
    esc = lambda k: xml_escape(str(cfg.get(k) or ""))
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 1.4 * inch))
    story.append(Paragraph("YOUR TREATMENT", ST["cover_title"]))
    story.append(Paragraph("TOOLKIT", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Radiation and Temozolomide Support Guide for Adults With Grade 4 Diffuse Glioma", ST["cover_sub"]))
    story.append(Paragraph("Radiotherapy Supportive Care Guide", ST["cover_sub"]))
    story.append(spacer(30))

    if cfg.get("patient_name"):
        story.append(Paragraph(f"Prepared for: <b>{esc('patient_name')}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    if cfg.get("doctor_name"):
        story.append(Paragraph(esc("doctor_name"), ST["cover_author"]))
    if cfg.get("specialty"):
        story.append(Paragraph(esc("specialty"), ST["cover_author"]))
    _cover_loc = " \u2014 ".join(p for p in [esc("institution"), esc("locations")] if p)
    if _cover_loc:
        story.append(Paragraph(_cover_loc, ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {esc('version')}  |  {esc('version_date')}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based protocols from NCCN, ASTRO, American Brain Tumor Association,"
                            "<br/>and recent clinical trials (STUPP, MGMT methylation studies)",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Treatment"))
    story.append(body("A primary brain tumor diagnosis is serious, but modern radiation therapy combined with "
                      "chemotherapy offers meaningful survival benefit. This guide outlines evidence-based strategies "
                      "to manage treatment side effects and optimize your quality of life during and after therapy."))
    story.append(spacer(6))

    story.append(sub("Your Treatment Plan"))
    story.append(body("Radiation and Temozolomide Support Guide for Adults With Grade 4 Diffuse Glioma. This "
                      "guide is mainly for adults receiving radiation and temozolomide for glioblastoma or "
                      "another grade 4 diffuse glioma. Other brain tumors and lower-grade gliomas may use a "
                      "different plan. Ask your care team to write down your exact tumor name, grade, key test "
                      "results, and personal treatment calendar."))
    story.append(spacer(6))

    timeline_data = [
        ["Week 1",       "Setup",         "Planning scans and treatment setup. Not everyone needs dexamethasone or an "
                                           "antiseizure medicine. Dexamethasone is used when swelling causes symptoms. "
                                           "Antiseizure medicine is usually used after a seizure or for a specific "
                                           "surgical reason. Ask your care team why each medicine is needed."],
        ["Weeks 2\u20133", "Ramp Up",       "Radiation side effects begin. Fatigue begins; steroid effects if you take steroids."],
        ["Weeks 4\u20136", "Peak",         "Worst fatigue, cognitive changes, and steroid effects (if you take steroids). Stay in close touch with your team about symptoms. (If your plan uses a shorter course, your calendar will differ.)"],
        ["Weeks 1\u20134 post-RT", "Recovery", "Side effects may worsen briefly, then slowly improve over months."],
    ]
    story.append(table_simple(
        ["Phase", "Timeframe", "What to Expect"],
        timeline_data,
        col_widths=[1.2*inch, 1.1*inch, 4.4*inch],
    ))
    story.append(spacer(10))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(section("The Golden Rules"))

    rules = [
        ("1. Take Temozolomide Exactly as Directed",
         "Follow the written medicine plan from your oncology team, and take your anti-nausea medication "
         "if one is prescribed. If you miss or vomit a dose, do not take extra \u2014 call your team. "
         "Blood tests will be checked on a schedule your team gives you."),
        ("2. Steroids: Never Stop Them on Your Own",
         "If your team prescribes dexamethasone for brain swelling (edema), never stop it abruptly \u2014 it must be "
         "tapered. Follow your oncologist\u2019s instructions exactly."),
        ("3. Driving Safety",
         "Do not drive after a seizure or when vision, thinking, strength, balance, sleepiness, or another "
         "symptom could make driving unsafe."),
        ("4. Protect Your Immune System",
         "TMZ + radiation suppresses white blood cells and lymphocytes. Avoid sick people, report a fever of "
         "100.4\u00b0F (38.0\u00b0C) or higher right away, and during combined radiation and temozolomide take the "
         "Pneumocystis pneumonia (PJP) prevention medicine your team prescribes until they confirm it is safe to stop."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))


    # ── SECTION 1: TEMOZOLOMIDE (TMZ) ────────────────────────
    story.append(section("Section 1 — Temozolomide (TMZ) Chemotherapy"))
    story.append(callout("Temozolomide can help some grade 4 gliomas, but its likely benefit differs by tumor "
                         "type, MGMT result, age, health, and treatment goals. In the landmark study, adding "
                         "temozolomide to radiation raised survival at 2 years from about 10% to 27%. These are "
                         "group averages, not a prediction for one person. Ask your care team whether "
                         "temozolomide is part of your plan and how to take it."))

    story.append(sub("How to Take It"))
    story.append(numbered(1, "Follow the written medicine plan from your oncology team. Keep temozolomide in its "
                            "original labeled container or a pharmacy-prepared dose pack. Swallow capsules whole; "
                            "do not open, crush, chew, or dissolve them. If a capsule is damaged, a dose is missed "
                            "or vomited, or you are unsure which capsules to take, do not take extra medicine. Ask "
                            "your care team what to do."))
    story.append(numbered(2, "<b>Anti-nausea:</b> Many people tolerate TMZ best at bedtime on an empty stomach. If your team prescribes an anti-nausea medication (such as ondansetron), take it exactly as directed before TMZ."))
    story.append(numbered(3, "Blood tests check infection-fighting cells, red blood cells, platelets, and liver "
                            "health before and during treatment and after the last temozolomide dose. The schedule "
                            "depends on your treatment phase and results. Ask your care team when each blood test "
                            "is due and what symptoms should prompt an earlier test."))
    story.append(numbered(4, "<b>PJP prophylaxis:</b> During combined radiation and temozolomide, your team will "
                            "prescribe Pneumocystis pneumonia (PJP) prevention medicine\u2014take only the specific "
                            "medicine and schedule on your prescription, and continue until your team tells you it is "
                            "safe to stop based on your blood counts."))
    story.append(spacer(4))

    story.append(sub("Side Effects"))
    story.append(bullet("<b>Nausea:</b> Usually mild if you take Zofran prophylactically and TMZ at bedtime. "
                        "Ginger chews, peppermint tea, and small frequent meals help."))
    story.append(bullet("<b>Fatigue:</b> Very common. This is expected and does not mean you should skip your dose."))
    story.append(bullet("Temozolomide can lower infection-fighting cells, red blood cells, and platelets. Most "
                        "changes can be managed, but severe and rarely life-threatening blood-count or liver "
                        "problems can occur. Blood tests help your team decide whether treatment should continue, "
                        "change, or pause. Call your care team now for fever, shaking chills, unusual bleeding or "
                        "bruising, black or bloody stool, shortness of breath, yellow skin or eyes, dark urine, or "
                        "severe weakness."))
    story.append(spacer(4))

    story.append(sub("When to Report Symptoms"))
    story.append(bullet("<b>Fever of 100.4\u00b0F (38.0\u00b0C) or higher:</b> Do NOT take acetaminophen (Tylenol) "
                        "and wait. If you are on chemotherapy with known or possible low white blood cell counts "
                        "(neutropenia), shaking chills, or feel very ill, go to the emergency department now and tell "
                        "them you are on chemotherapy; otherwise call your oncology team immediately / the same day."))
    story.append(bullet("<b>Easy bruising, bleeding, or nosebleeds:</b> Sign of low platelets."))
    story.append(bullet("<b>Mouth sores (oral mucositis):</b> Uncommon with TMZ but possible."))
    story.append(bullet("<b>Uncontrolled nausea:</b> We have stronger anti-nausea options available."))

    # ── SECTION 2: STEROIDS ──────────────────────────────────
    story.append(section("Section 2 — Steroids (Dexamethasone)"))
    story.append(body("Dexamethasone can ease symptoms caused by swelling around a brain tumor or treatment area. "
                      "Not everyone needs it. It can affect sleep, mood, blood sugar, muscles, bones, and infection "
                      "risk. Do not change or stop it on your own. Ask your care team why you need it, how to take "
                      "it, and what to do if symptoms return while it is being reduced."))

    story.append(sub("How to Take It"))
    story.append(numbered(1, "<b>Dose schedule:</b> Your dose will be individualized. Never adjust on your own."))
    story.append(numbered(2, "<b>Timing:</b> Take steroids on the schedule your doctor gives you (often earlier in the day to reduce sleep trouble)."))
    story.append(numbered(3, "<b>Food:</b> Take with food to minimize stomach upset."))
    story.append(numbered(4, "<b>Tapering:</b> Steroids are usually tapered down over weeks as brain swelling resolves. "
                            "Your team will provide a tapering schedule. <b>NEVER stop abruptly</b> \u2014 this can cause "
                            "adrenal insufficiency."))
    story.append(spacer(4))

    story.append(sub("Possible Side Effects"))
    story.append(bullet("<b>Increased appetite:</b> Steroids can strongly increase hunger. Choose nutritious foods."))
    story.append(bullet("<b>Insomnia:</b> Steroids can be stimulating. Follow the timing schedule your doctor gives you (often earlier in the day)."))
    story.append(bullet("<b>Mood changes:</b> Irritability, anxiety, or euphoria. Often improves as the dose is safely tapered under your doctor\u2019s guidance."))
    story.append(bullet("<b>Moon face and weight gain:</b> Fluid retention and increased appetite. Often improves as the dose is safely tapered under your doctor\u2019s guidance."))
    story.append(bullet("<b>Blood sugar changes:</b> If diabetic, monitor closely. We may adjust diabetes medications."))
    story.append(bullet("<b>Muscle weakness and bone loss:</b> Long-term steroids can cause these. We monitor and help manage them."))
    story.append(bullet("<b>Increased infection risk:</b> Steroids suppress immune function. Avoid sick people."))
    story.append(spacer(4))

    story.append(sub("Management Tips"))
    story.append(bullet("A lower-sodium diet may help reduce fluid retention and swelling."))
    story.append(bullet("Regular blood glucose monitoring if diabetic."))
    story.append(bullet("Ask your doctor whether calcium, vitamin D, or bone-health monitoring is right for you."))
    story.append(bullet("Follow your oncologist\u2019s tapering schedule precisely."))

    # ── SECTION 3: SEIZURE MANAGEMENT ────────────────────────
    story.append(section("Section 3 — Seizure Management"))
    story.append(body("Antiseizure medicine is usually started after a seizure. It is not routinely used only to "
                      "prevent a first seizure, although selected patients may receive it around surgery. Ask your "
                      "care team whether you need it. Do not drive after a seizure or when vision, thinking, strength, "
                      "balance, sleepiness, or another symptom could make driving unsafe. State rules differ and can "
                      "change. Ask your clinician and state licensing agency when you may drive again."))

    story.append(sub("Common Anti-Seizure Medications"))
    story.append(bullet("<b>Levetiracetam (Keppra):</b> Commonly used. Possible side effects include irritability, "
                        "agitation, anxiety, aggression, or mood changes (sometimes called behavioral side effects). "
                        "Report these to your team \u2014 alternative medications are available. Does NOT require blood level monitoring."))
    story.append(bullet("<b>Lacosamide (Vimpat):</b> Newer option, better tolerated by some patients."))
    story.append(bullet("<b>Valproic acid (Depakote):</b> Older agent, effective but requires blood level monitoring "
                        "and carries more side effects."))
    story.append(spacer(4))

    story.append(sub("Important Notes"))
    story.append(bullet("<b>Do NOT stop suddenly.</b> Abruptly stopping anti-seizure meds increases seizure risk. "
                        "Only your neurologist decides when to discontinue."))
    story.append(bullet("<b>Medication interactions:</b> Some seizure meds interact with other drugs. "
                        "Always inform all your doctors (primary care, neuro-oncology, neurology) of all medications."))
    story.append(spacer(4))

    story.append(sub("If You Have a Seizure"))
    story.append(numbered(1, "Stay calm. Move hard or sharp objects away and cushion the head."))
    story.append(numbered(2, "Call 911 for a first or new seizure, a seizure lasting 5 minutes or longer, repeated seizures without recovery, trouble breathing or waking, an injury, or a seizure in water."))
    story.append(numbered(3, "Lay the person on their side when safe to keep the airway clear."))
    story.append(numbered(4, "Do NOT restrain or put anything in their mouth."))
    story.append(numbered(5, "After the seizure, let them rest and call their neurologist and oncologist."))

    # ── SECTION 4: FATIGUE & COGNITIVE CHANGES ───────────────
    story.append(section("Section 4 — Fatigue & Cognitive Changes"))
    story.append(sub("Fatigue"))
    story.append(body("The combination of radiation + TMZ + steroids + the tumor itself causes profound fatigue. "
                      "Most patients report severe fatigue weeks 4\u20136 and for weeks after treatment ends, "
                      "gradually improving over 2\u20134 months."))
    story.append(bullet("<b>Expect it.</b> This is <b>not</b> laziness or depression (though depression can co-exist)."))
    story.append(bullet("<b>Pace yourself.</b> Work with your employer on a temporary reduced schedule or leave."))
    story.append(bullet("<b>Exercise helps.</b> Even 10\u201320 minutes of gentle walking reduces fatigue if you can manage it."))
    story.append(bullet("<b>Sleep hygiene:</b> Keep regular sleep schedule. Limit screens before bed."))
    story.append(bullet("<b>Nutritional support:</b> Adequate protein and calories support energy."))
    story.append(spacer(4))

    story.append(sub("Cognitive Changes (\u201cChemo Brain\u201d / \u201cRadiation Brain\u201d)"))
    story.append(body("The tumor, treatment, seizures, sleep, mood, and medicines can affect energy, memory, speech, "
                      "and thinking. Some changes improve, while others may last or need treatment. Tell your care "
                      "team early about changes so they can look for a treatable cause and arrange speech, "
                      "occupational, physical, or cognitive rehabilitation."))
    story.append(bullet("<b>Short-term memory:</b> Difficulty remembering recent conversations, appointments, names."))
    story.append(bullet("<b>Concentration:</b> Hard to focus, easy distraction, difficulty reading or following meetings."))
    story.append(bullet("<b>Processing speed:</b> Thinking feels \u201cslower.\u201d Decisions take longer."))
    story.append(bullet("<b>Word-finding:</b> You know what you want to say but can\u2019t retrieve the word."))
    story.append(spacer(4))

    story.append(sub("Cognitive Strategies"))
    story.append(numbered(1, "<b>External memory aids:</b> Lists, calendars, phone reminders. Keep them visible."))
    story.append(numbered(2, "<b>Routines:</b> Keeping a consistent daily schedule reduces cognitive load."))
    story.append(numbered(3, "<b>Simplified schedules:</b> Make fewer decisions per day. Batch similar tasks."))
    story.append(numbered(4, "<b>Occupational therapy:</b> Ask your team for referral to neuro-cognitive rehabilitation."))
    story.append(numbered(5, "<b>Brain exercises:</b> Crosswords, puzzles, reading may help with recovery (limited evidence)."))
    story.append(spacer(4))

    story.append(sub("Critical: Driving Safety"))
    story.append(body("<b>Do NOT drive if cognitively impaired or on seizure precautions.</b> Cognitive slowing increases "
                      "accident risk. Arrange alternative transportation (family, Uber, public transit, medical transport)."))

    story.append(sub("Work & School"))
    story.append(body("Many patients need temporary leave during and after treatment. Work with your employer on FMLA "
                      "accommodation if eligible. Some patients can work part-time; others need full leave. This is OK."))

    # ── SECTION 5: SKIN & SCALP CARE ─────────────────────────
    story.append(section("Section 5 — Skin & Scalp Care"))
    story.append(body("Hair loss and skin changes depend on the area and amount of radiation. Your scalp may become "
                      "pink, dry, itchy, sore, or peel, but some people have little skin reaction. Wash gently with "
                      "lukewarm water and a mild, fragrance-free product. Ask your care team which creams or hair-care "
                      "products are safe. Report pain, blisters, drainage, or open skin."))

    story.append(sub("Possible Skin Reaction"))
    story.append(bullet("Weeks 1\u20132: Skin may turn pink, and itching may begin."))
    story.append(bullet("Weeks 3\u20134: Redness may increase, with dry peeling (desquamation)."))
    story.append(spacer(4))

    story.append(sub("Scalp Care Protocol"))
    story.append(numbered(1, "<b>Moisturize if approved:</b> If your team approves, gentle creams or ointments (such as Aquaphor or CeraVe) may soothe dryness."))
    story.append(numbered(2, "<b>NO scratching:</b> Itching can be frustrating, but scratching causes infection. "
                            "Apply an approved moisturizer instead."))
    story.append(numbered(3, "<b>Soft headwear:</b> Loose cotton hats only. No tight scalp coverings."))
    story.append(numbered(4, "<b>SPF 50+ sunscreen or sun-protective hat:</b> Treated scalp can be extra sun-sensitive."))
    story.append(spacer(4))

    story.append(sub("Hair Loss"))
    story.append(body("Hair loss begins weeks 2\u20133 in the radiation field. Complete loss takes weeks to months. "
                      "Hair may regrow (often thinner) after 3\u20136 months, but regrowth is not guaranteed."))
    story.append(bullet("If significant hair loss is distressing, a wig may help. Cranial prosthetics are often covered by insurance."))
    story.append(bullet("Scarves, hats, and head coverings are another option."))
    story.append(spacer(4))

    story.append(sub("When Skin Breaks Down"))
    story.append(body("If your scalp becomes raw or weepy: tell your nurse immediately. "
                      "We may prescribe silver sulfadiazine cream, hydrogel dressings, or other wound care."))

    # ── SECTION 6: IMMUNE SYSTEM & INFECTION PREVENTION ───────
    story.append(section("Section 6 — Immune System & Infection Prevention"))
    story.append(body("TMZ + radiation cause lymphopenia (low lymphocytes), suppressing your immune system for months. "
                      "This is temporary but requires vigilance to prevent serious infections."))

    story.append(sub("PJP Prophylaxis (Critical)"))
    story.append(body("During combined radiation and temozolomide, your team will prescribe Pneumocystis pneumonia "
                      "(PJP) prevention medicine\u2014take only the specific medicine and schedule on your prescription. "
                      "Continue it until your blood counts recover\u2014your team will tell you when it is safe to "
                      "stop based on your lab results, not a fixed calendar date."))
    story.append(bullet("Schedules and medications vary by patient (for example, allergies or lab values). Do "
                        "not choose a dose or schedule from this guide. Ask your care team how and when to take it "
                        "and when it is safe to stop. Call right away for a new or spreading rash, blisters, peeling "
                        "skin, mouth sores, facial swelling, trouble breathing, fever, or much less urine."))
    story.append(bullet("<b>Drug interactions:</b> Tell all your doctors and pharmacists which PJP-prevention medicine you are taking."))
    story.append(spacer(4))

    story.append(sub("Infection Prevention Strategies"))
    story.append(numbered(1, "<b>Hand hygiene:</b> Wash frequently, especially after public places or before meals."))
    story.append(numbered(2, "<b>Avoid sick contacts:</b> No visits from people with colds, flu, or infections."))
    story.append(numbered(3, "<b>Food safety:</b> Wash produce thoroughly, avoid raw/undercooked meat and "
                            "unpasteurized dairy, and ask your oncologist if you need any extra food precautions."))
    story.append(numbered(4, "<b>No live vaccines:</b> Flu shot (inactivated, not nasal) is OK. Ask before any vaccines."))
    story.append(numbered(5, "<b>Oral care:</b> Brush teeth gently, use soft toothbrush. Report mouth sores."))
    story.append(spacer(4))

    story.append(sub("Fever: The Red Flag"))
    story.append(body("<b>Fever of 100.4\u00b0F (38.0\u00b0C) or higher during temozolomide is urgent.</b> "
                      "Do NOT take acetaminophen (Tylenol) and wait. If you have known or possible low white blood "
                      "cell counts (neutropenia), shaking chills, or feel very ill, go to the emergency department "
                      "now and tell them you are on chemotherapy; otherwise call your oncology team immediately / "
                      "the same day."))

    # ── SECTION 7: NUTRITION & WEIGHT ────────────────────────
    story.append(section("Section 7 — Nutrition & Weight"))
    story.append(body("Steroids increase appetite dramatically. TMZ causes nausea. Fatigue makes cooking impossible. "
                      "Planned nutrition prevents malnutrition during treatment."))

    story.append(sub("Steroid Appetite & Weight"))
    story.append(body("Expect significant appetite increase, often within days of starting dexamethasone. "
                      "This is <b>not</b> loss of willpower — steroids increase hunger hormones."))
    story.append(bullet("<b>Choose wisely:</b> High-protein, lower-sugar options. Greek yogurt, nuts, eggs, lean meats."))
    story.append(bullet("<b>Limit salt and sweets:</b> Both worsen steroid side effects."))
    story.append(bullet("<b>Hydration:</b> Ask your care team about your daily fluid goal, especially if you have heart or kidney disease or swelling."))
    story.append(spacer(4))

    story.append(sub("Nausea from TMZ"))
    story.append(body("Nausea is often mild if you take TMZ at bedtime on an empty stomach and take your prescribed anti-nausea medicine beforehand. "
                      "Ginger chews (check with your team first if on blood thinners or low platelets), peppermint tea, and small frequent meals may help."))
    story.append(bullet("<b>Avoid:</b> Strong food smells, fatty foods, high-fiber foods (if diarrhea develops)."))
    story.append(bullet("<b>Try:</b> Soft, bland foods: crackers, broth, rice, applesauce, yogurt."))
    story.append(spacer(4))

    story.append(sub("Weight Monitoring"))
    story.append(body("Weigh yourself weekly (same day, same time). Most patients <b>gain</b> weight on steroids. "
                      "This is expected. Do <b>not</b> severely restrict calories — your body needs nutrition. "
                      "Report significant changes (10+ pounds in a week) to your team."))

    story.append(sub("Nutritional Shakes"))
    story.append(body("If you cannot eat full meals due to nausea or fatigue:"))
    story.append(bullet("<b>Boost VHC:</b> 530 calories, 22g protein per 8 oz. Highest calorie option."))
    story.append(bullet("<b>Ensure Max Protein:</b> 30g protein, only 150 calories. Good if not losing weight."))
    story.append(bullet("<b>Fairlife Core Power:</b> 42g protein, tastes better to some patients."))
    story.append(spacer(4))

    story.append(callout("<b>Avoid supplements without asking:</b> Grapefruit juice and high-dose antioxidants can "
                         "interfere with seizure meds and chemotherapy. A standard multivitamin is OK — ask your team."))

    # ── SECTION 8: EMOTIONAL SUPPORT & CAREGIVER CARE ────────
    story.append(section("Section 8 — Emotional Support & Planning"))
    story.append(body("Primary brain tumor diagnosis is life-altering. Fear, sadness, anger, and loss are "
                      "<b>completely normal</b> — not weakness."))

    story.append(sub("For You"))
    story.append(bullet("<b>Acknowledge your feelings.</b> A cancer diagnosis and 6+ weeks of treatment is genuinely hard."))
    story.append(bullet("<b>Talk to your team:</b> Nurse, social worker, chaplain, psychologist. They are here."))
    story.append(bullet("<b>Support groups:</b> American Brain Tumor Association, National Brain Tumor Society offer groups."))
    story.append(bullet("<b>Therapy/counseling:</b> If anxiety or depression develops, we can prescribe medication or refer you."))
    story.append(bullet("<b>Advance directives:</b> It is wise to establish a healthcare proxy and advance directive early. "
                        "This gives you control over your care decisions if things change."))
    story.append(bullet("<b>Family meetings:</b> Bring close family together to discuss care plans, fears, and expectations."))
    story.append(spacer(4))

    story.append(sub("For Caregivers & Family"))
    story.append(body("Caring for someone with a brain tumor is emotionally and physically exhausting. "
                      "Caregiver burnout is <b>real.</b>"))
    story.append(bullet("<b>Batch-cook and freeze meals</b> before treatment starts. Weeks 4\u20136 are hardest."))
    story.append(bullet("<b>Help with logistics:</b> Drive to appointments and manage medications."))
    story.append(bullet("<b>Cognitive reminders:</b> Help with memory (lists, calendars) without being patronizing."))
    story.append(bullet("<b>Emotional support:</b> Listen without fixing. Your presence is enough."))
    story.append(bullet("<b>Respite care:</b> Ask social work about respite care options to give yourself breaks."))
    story.append(bullet("<b>Take care of yourself:</b> Your health matters too. Use support groups, therapy."))

    # ── RED FLAGS ────────────────────────────────────────────
    story.append(CondPageBreak(2.5*inch))
    story.append(section("Red Flags: When to Call 911, Go to the ER, or Call Us"))
    story.append(bold("<b>Call 911 now</b> for a first or new seizure, a seizure lasting 5 minutes or longer, "
                      "repeated seizures without recovery, trouble breathing or waking, sudden weakness or numbness "
                      "on one side, new trouble speaking or understanding speech, a sudden severe headache, fainting, "
                      "or sudden severe confusion. Do not drive yourself or wait for the oncology office to call back. "
                      "<b>Go to the emergency department now</b> for a fever of 100.4\u00b0F (38.0\u00b0C) or higher "
                      "if you are on chemotherapy with known or possible low white blood cell counts (neutropenia), "
                      "shaking chills, or feeling very ill (tell the ED you are on chemotherapy). "
                      "<b>Call your oncology team immediately / the same day</b> for the other urgent symptoms below."))
    story.append(spacer(4))

    red_flags = [
        ["First or new seizure, seizure lasting 5 minutes or longer, repeated seizures without recovery, or trouble breathing",
         "Medical emergency \u2014 needs immediate stabilization",
         "Call 911"],
        ["Sudden one-sided weakness/numbness, trouble speaking, sudden severe headache, or fainting",
         "Possible stroke, bleeding, or acute brain swelling",
         "Call 911"],
        ["Shortness of breath, chest pain, or trouble breathing",
         "Possible blood clot, lung infection (including PJP), or severe reaction",
         "Call 911 if severe / Go to ER now"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "Possible serious infection or low white blood cells (do not mask with Tylenol and wait)",
         "Go to ER now if low counts, chills, or very ill (tell ED you are on chemo); otherwise call oncology immediately"],
        ["Yellowing of skin or eyes, or dark urine",
         "Possible liver injury from temozolomide",
         "Call clinic same day / ER if severe"],
        ["Black/tarry or bloody stools, unusual bruising, or bleeding that will not stop",
         "Possible low platelets or internal bleeding",
         "Go to ER now for heavy bleeding or black stools / Call clinic same day for new bruising"],
        ["New or worsening headache with vomiting",
         "Possible rising intracranial pressure or swelling",
         "Call clinic same day / ER if severe"],
        ["Confusion, personality change, or extreme mood swings",
         "Needs urgent evaluation for swelling, seizure, or medication effect",
         "Call 911 if sudden or severe / Call clinic same day"],
        ["New vision changes, eye pain, trouble walking, or loss of balance",
         "Needs prompt neurologic evaluation",
         "Call clinic same day / ER if sudden or severe"],
        ["Severe nausea/vomiting preventing fluids or medicines",
         "Dehydration risk",
         "Call clinic same day / Go to ER if unable to keep fluids down"],
        ["New or spreading rash, blisters, mouth sores, or facial swelling",
         "Possible serious drug reaction (e.g., PJP medicine or antiseizure drug)",
         "Go to ER now if blisters, facial swelling, or trouble breathing / Call clinic same day for mild rash"],
    ]
    rf_table = Table(
        [[Paragraph("Symptom", ST["red_flag_header"]),
          Paragraph("Why It Matters", ST["red_flag_header"]),
          Paragraph("Action", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]),
          Paragraph(w, ST["table_cell"]),
          Paragraph(a, ST["table_cell_bold"])]
         for s, w, a in red_flags],
        colWidths=[2.1*inch, 2.5*inch, 2.1*inch],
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

    # ── LONG-TERM FOLLOW-UP ──────────────────────────────────
    story.append(spacer(12))
    story.append(section("Long-Term Follow-Up"))
    story.append(callout("Treatment ending is not the end of your care. Brain tumor surveillance is lifelong."))

    story.append(sub("MRI Surveillance"))
    story.append(body("After treatment, you will have MRIs every 2\u20133 months while on adjuvant TMZ, then per "
                      "your oncologist\u2019s plan (typically every 3\u20134 months initially, expanding over time if stable). "
                      "Pseudoprogression (apparent worsening on imaging at 2\u20133 months) often reflects treatment effect, "
                      "not true progression. Your team will interpret this."))

    story.append(sub("Blood Count Monitoring"))
    story.append(body("Blood tests check infection-fighting cells, red blood cells, platelets, and liver health "
                      "before and during treatment and after the last temozolomide dose. The schedule depends on "
                      "your treatment phase and results. Ask your care team when each blood test is due."))

    story.append(sub("Cognitive Rehabilitation"))
    story.append(body("Occupational therapy and neuro-cognitive rehabilitation can help with memory, concentration, "
                      "and processing speed."))

    story.append(sub("Seizure Management"))
    story.append(body("Anti-seizure medications are continued per your neurologist\u2019s plan. Long-term use is common. "
                      "Ask your clinician and state licensing agency when you may drive again."))

    story.append(sub("Endocrine Monitoring"))
    story.append(body("Radiation to the brain can affect pituitary function (growth hormone, cortisol, thyroid, "
                      "reproductive hormones) depending on the treated area. Ask your care team whether periodic "
                      "hormone testing is right for you based on your radiation plan and symptoms."))

    story.append(sub("Thyroid Function"))
    story.append(body("If your thyroid is in the radiation field, TSH will be monitored periodically. "
                      "Hypothyroidism can develop weeks to years after treatment."))

    story.append(sub("Quality of Life"))
    story.append(body("Report cognitive changes, fatigue, mood changes, headaches, or other long-term effects to your team. "
                      "Many are treatable."))

    story.append(sub("Tumor Treating Fields (TTFields / Optune)"))
    story.append(body("Tumor Treating Fields may be offered to selected adults with a glioblastoma in the upper "
                      "part of the brain after chemoradiation, usually with maintenance temozolomide. The device "
                      "uses adhesive arrays on a shaved scalp and must be worn for many hours each day. Ask your care "
                      "team about the possible benefit, skin care, daily workload, cost, and whether it fits your goals. "
                      "In the EF-14 trial, TTFields combined with TMZ improved both progression-free and overall "
                      "survival compared to TMZ alone."))

    story.append(sub("MGMT Methylation"))
    story.append(body("Your team may mention MGMT methylation status. This is a tumor biomarker: if your tumor "
                      "has MGMT methylation, it tends to respond better to temozolomide and is associated with a "
                      "better prognosis. It does not change your day-to-day supportive care, but patients commonly "
                      "ask about it and it helps your team make treatment decisions."))

    story.append(sub("Pseudoprogression"))
    story.append(body("After chemoradiation, an MRI may look worse because of treatment changes rather than tumor "
                      "growth. This is called pseudoprogression and is most common in the first few months. If you "
                      "are stable, your team may repeat the MRI before deciding what it means. Other scans may help, "
                      "but no single test is perfect. Call promptly for new or worsening symptoms."))

    # ── RECOMMENDED PRODUCTS ─────────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Below are commonly recommended products. These are suggestions, not endorsements — "
                      "equivalent brands work fine."))
    story.append(spacer(4))

    products = [
        ["Anti-nausea", "Ginger chews (natural)",           "~$8",
         "amazon.com/s?k=Ginger+Chews"],
        ["Scalp Care", "Baby shampoo (Cetaphil)",           "~$5",
         "amazon.com/s?k=Cetaphil+Baby+Shampoo"],
        ["Scalp Care", "Aquaphor ointment",                 "~$12",
         "amazon.com/s?k=Aquaphor+Healing+Ointment"],
        ["Scalp Care", "SPF 50 hat or visor",               "~$15",
         "amazon.com/s?k=spf+hat"],
        ["Infection Prevention", "Hand sanitizer",          "~$5",
         "amazon.com/s?k=hand+sanitizer"],
        ["Infection Prevention", "Digital thermometer",     "~$10",
         "amazon.com/s?k=digital+thermometer"],
        ["Fatigue", "Comfortable walking shoes",            "~$50",
         ""],
        ["Nutrition", "Boost VHC (530 cal/8oz)",            "~$55/27pk",
         "amazon.com/s?k=Boost+VHC+Very+High+Calorie"],
        ["Nutrition", "Ensure Max Protein",                 "~$28/12pk",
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
    story.append(callout("Prescriptions your care team orders (such as temozolomide, PJP-prevention medicine, "
                          "anti-nausea medicine, and, if needed, dexamethasone or anti-seizure meds) will be sent to your pharmacy."))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    _org_sub = " \u2014 ".join(p for p in [esc("institution"), esc("specialty")] if p)
    if _org_sub:
        story.append(sub(_org_sub))
    if cfg.get("address_1"):
        story.append(body(esc("address_1")))
        story.append(spacer(4))
    if cfg.get("address_2"):
        story.append(body(esc("address_2")))
        story.append(spacer(4))

    story.append(sub("Phone"))
    if cfg.get("phone"):
        story.append(bold(f"Phone: {esc('phone')}"))
    else:
        story.append(bold("Your care team phone: ___________________________"))
    story.append(spacer(10))
    story.append(bold("If you are experiencing a life-threatening emergency, call 911."))

    story.append(spacer(8))
    story.append(hr())
    _loc = " \u2014 ".join(p for p in [esc("institution"), esc("locations")] if p)
    _closing_lines = [p for p in [
        f"<b>{esc('doctor_name')}</b>" if cfg.get("doctor_name") else "",
        esc("specialty"),
        _loc,
        f"Document Version {esc('version')}  |  {esc('version_date')}",
    ] if p]
    story.append(Paragraph("<br/>".join(_closing_lines),
                            ParagraphStyle("closing", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=9, leading=13,
                                           textColor=GRAY_MED)))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("cns")))

    # ── BUILD ───────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Primary Brain Tumor — Supportive Care Guide",
        author=cfg["doctor_name"],
        subject="Patient Supportive Care Guide",
    )

    def on_first_page(c, doc):
        """Draw the cover page background."""
        c.saveState()
        # Full-bleed navy top 65%, teal bottom 35%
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
    parser = argparse.ArgumentParser(description="Generate CNS/Primary Brain Tumor Supportive Care Guide PDF")
    parser.add_argument("-o", "--output", default="CNS_Supportive_Care_Guide.pdf")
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
