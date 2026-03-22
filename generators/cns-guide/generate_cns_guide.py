#!/usr/bin/env python3
"""
Primary Brain Tumor (Glioma) Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF for GBM/glioma radiation therapy.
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
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 1.4 * inch))
    story.append(Paragraph("YOUR TREATMENT", ST["cover_title"]))
    story.append(Paragraph("TOOLKIT", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Primary Brain Tumor (Glioma)", ST["cover_sub"]))
    story.append(Paragraph("Radiotherapy Supportive Care Guide", ST["cover_sub"]))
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
    story.append(body("<b>Standard regimen:</b> 6 weeks of external beam radiation therapy (60 Gy in 30 fractions) "
                      "with concurrent daily temozolomide (TMZ), followed by adjuvant TMZ cycles. "
                      "<b>Hypofractionated regimen:</b> 40 Gy in 15 fractions for elderly patients or poor performance status."))
    story.append(spacer(6))

    timeline_data = [
        ["Week 1",       "Setup",         "Imaging, planning. Begin anti-seizure meds, steroids, TMZ. Minimal symptoms."],
        ["Weeks 2\u20133", "Ramp Up",       "Radiation side effects begin. Fatigue, steroid effects emerge."],
        ["Weeks 4\u20136", "Peak",         "Worst fatigue, cognitive changes, steroid effects. Focus on compliance."],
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
         "This chemotherapy is essential to your survival. Take it at bedtime on an empty stomach, "
         "with anti-nausea medication. Blood counts will be monitored weekly during radiation."),
        ("2. Steroids: Take Them, Taper Them",
         "Dexamethasone controls brain swelling (edema). Never stop abruptly — it must be tapered. "
         "Follow your oncologist\u2019s dosing exactly."),
        ("3. No Driving — Seizure Risk",
         "Brain tumors carry seizure risk. Even if you don\u2019t have seizures yet, your neurologist will "
         "restrict driving for safety. Your health is worth the inconvenience."),
        ("4. Protect Your Immune System",
         "TMZ + radiation suppresses white blood cells and lymphocytes. Avoid sick people, report fever "
         "immediately, and take PJP prophylaxis (Bactrim) as prescribed until your counts recover."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))


    # ── SECTION 1: TEMOZOLOMIDE (TMZ) ────────────────────────
    story.append(section("Section 1 — Temozolomide (TMZ) Chemotherapy"))
    story.append(callout("Temozolomide is <b>the</b> most important part of your treatment. The STUPP trial "
                         "(Stupp et al., NEJM 2005) showed it improves 5-year survival from 10% to 27% "
                         "when combined with radiation."))

    story.append(sub("How It Works"))
    story.append(body("TMZ is an oral chemotherapy taken daily during radiation (75 mg/m\u00b2), then in "
                      "monthly cycles after (150\u2013200 mg/m\u00b2 for 5 days every 28 days). It damages DNA "
                      "in cancer cells, preventing them from dividing."))

    story.append(sub("How to Take It"))
    story.append(numbered(1, "<b>Timing:</b> Take at bedtime on an empty stomach. Wait 2 hours after your last meal. "
                            "This improves absorption and reduces nausea."))
    story.append(numbered(2, "<b>Anti-nausea:</b> Many people tolerate TMZ best at bedtime on an empty stomach. If your team prescribes an anti-nausea medication (such as ondansetron), take it exactly as directed before TMZ."))
    story.append(numbered(3, "<b>Blood count monitoring:</b> Weekly labs during radiation, before each adjuvant cycle. "
                            "CBC (complete blood count) tells us your white cells, red cells, and platelets."))
    story.append(numbered(4, "<b>PJP prophylaxis:</b> You will be prescribed Bactrim (trimethoprim-sulfamethoxazole) "
                            "to prevent <i>Pneumocystis jirovecii</i> pneumonia. Take as directed during the concurrent "
                            "TMZ + RT phase and continue until your blood counts recover \u2014 your team will tell you "
                            "exactly when it is safe to stop."))
    story.append(spacer(4))

    story.append(sub("Side Effects"))
    story.append(bullet("<b>Nausea:</b> Usually mild if you take Zofran prophylactically and TMZ at bedtime. "
                        "Ginger chews, peppermint tea, and small frequent meals help."))
    story.append(bullet("<b>Fatigue:</b> Very common. This is expected and does not mean you should skip your dose."))
    story.append(bullet("<b>Low blood counts (myelosuppression):</b> TMZ typically causes a mild to moderate drop "
                        "in white blood cells and platelets. Nadir (lowest point) is usually day 21\u201328. "
                        "Severe drops requiring dose delays are uncommon with TMZ."))
    story.append(bullet("<b>Liver function:</b> Rarely, TMZ affects liver enzymes. We will monitor liver function tests."))
    story.append(spacer(4))

    story.append(sub("When to Report Symptoms"))
    story.append(bullet("<b>Fever over 100.4\u00b0F:</b> Do NOT take Tylenol and wait. Call immediately."))
    story.append(bullet("<b>Easy bruising, bleeding, or nosebleeds:</b> Sign of low platelets."))
    story.append(bullet("<b>Mouth sores (oral mucositis):</b> Uncommon with TMZ but possible."))
    story.append(bullet("<b>Uncontrolled nausea:</b> We have stronger anti-nausea options available."))

    # ── SECTION 2: STEROIDS ──────────────────────────────────
    story.append(section("Section 2 — Steroids (Dexamethasone)"))
    story.append(body("Brain swelling (edema) is common with tumors and radiation. Dexamethasone controls swelling "
                      "and prevents increased intracranial pressure. <b>This is essential medication — do not skip or "
                      "reduce it without consulting your oncologist.</b>"))

    story.append(sub("Why You Need It"))
    story.append(body("Brain tumors and radiation cause fluid buildup in surrounding tissue. Steroids reduce this swelling. "
                      "Without them, intracranial pressure can rise, causing headaches, vomiting, weakness, or worse."))

    story.append(sub("How to Take It"))
    story.append(numbered(1, "<b>Dose schedule:</b> Your dose will be individualized. Never adjust on your own."))
    story.append(numbered(2, "<b>Timing:</b> Take early in the morning (6\u20138 AM) to minimize insomnia."))
    story.append(numbered(3, "<b>Food:</b> Take with food to minimize stomach upset."))
    story.append(numbered(4, "<b>Tapering:</b> Steroids are usually tapered down over weeks as brain swelling resolves. "
                            "Your team will provide a tapering schedule. <b>NEVER stop abruptly</b> — this can cause "
                            "adrenal insufficiency."))
    story.append(spacer(4))

    story.append(sub("Side Effects (Expect These)"))
    story.append(bullet("<b>Increased appetite:</b> Steroids dramatically increase hunger. Choose nutritious foods."))
    story.append(bullet("<b>Insomnia:</b> Steroids are stimulating. Take them early in the day."))
    story.append(bullet("<b>Mood changes:</b> Irritability, anxiety, or euphoria. Usually reversible."))
    story.append(bullet("<b>Moon face and weight gain:</b> Fluid retention + appetite. Will reverse with tapering."))
    story.append(bullet("<b>Blood sugar changes:</b> If diabetic, monitor closely. We may adjust diabetes medications."))
    story.append(bullet("<b>Muscle weakness and bone loss:</b> Long-term steroids cause these. We monitor and mitigate."))
    story.append(bullet("<b>Increased infection risk:</b> Steroids suppress immune function. Avoid sick people."))
    story.append(spacer(4))

    story.append(sub("Management Tips"))
    story.append(bullet("Low-sodium diet minimizes fluid retention and swelling."))
    story.append(bullet("Regular blood glucose monitoring if diabetic."))
    story.append(bullet("Calcium and vitamin D supplementation for bone health."))
    story.append(bullet("Follow your oncologist\u2019s tapering schedule precisely."))

    # ── SECTION 3: SEIZURE MANAGEMENT ────────────────────────
    story.append(section("Section 3 — Seizure Management"))
    story.append(body("Brain tumors increase seizure risk, especially cortical (surface) tumors and low-grade gliomas. "
                      "Anti-seizure medication is typically prescribed if you have had a seizure or around the time of surgery. Your neurologist will decide whether you need it based on your specific situation."))

    story.append(sub("Common Anti-Seizure Medications"))
    story.append(bullet("<b>Levetiracetam (Keppra):</b> First-line. Possible side effects include irritability, "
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
    story.append(bullet("<b>Driving restrictions:</b> State laws vary, but typically you cannot drive if you have "
                        "had a seizure. Your neurologist will advise when it is safe (usually 6+ months seizure-free)."))
    story.append(spacer(4))

    story.append(sub("If You Have a Seizure"))
    story.append(numbered(1, "Stay calm. Do not panic."))
    story.append(numbered(2, "If convulsing >5 minutes, call 911."))
    story.append(numbered(3, "Lay the person on their side to keep airway clear."))
    story.append(numbered(4, "Do NOT restrain or put anything in their mouth."))
    story.append(numbered(5, "After the seizure, let them rest and call their neurologist and oncologist."))

    # ── SECTION 4: FATIGUE & COGNITIVE CHANGES ───────────────
    story.append(section("Section 4 — Fatigue & Cognitive Changes"))
    story.append(callout("Fatigue and cognitive changes are often the <b>hardest side effects</b> of brain tumor "
                         "treatment. They are very real, not \u201cin your head,\u201d and they improve over time."))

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
    story.append(body("Many patients experience memory problems, concentration difficulties, slow processing, "
                      "or word-finding difficulties. This can feel terrifying — like losing yourself. "
                      "Be reassured: most cognitive effects improve significantly over 3\u20126 months after treatment."))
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
    story.append(body("Scalp skin in the radiation field will become red, itchy, and may peel. Hair loss occurs in "
                      "the treatment field and may be permanent."))

    story.append(sub("Expected Skin Reaction"))
    story.append(bullet("Weeks 1\u20132: Skin turns pink, itching begins."))
    story.append(bullet("Weeks 3\u20134: Redness intensifies, dry desquamation (peeling)."))
    story.append(bullet("Weeks 5+: May progress to moist desquamation (raw, weepy areas)."))
    story.append(spacer(4))

    story.append(sub("Scalp Care Protocol"))
    story.append(numbered(1, "<b>Gentle washing:</b> Use baby shampoo or Cetaphil. Pat dry gently. No hair dryer."))
    story.append(numbered(2, "<b>Moisturize liberally:</b> Aquaphor or CeraVe cream, 2\u20133 times daily."))
    story.append(numbered(3, "<b>NO scratching:</b> Itching is maddening, but scratching causes infection. "
                            "Apply moisturizer instead."))
    story.append(numbered(4, "<b>Soft headwear:</b> Loose cotton hats only. No tight scalp coverings."))
    story.append(numbered(5, "<b>SPF 45+ sunscreen or hat:</b> Treated scalp is permanently sun-sensitive."))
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
    story.append(body("You will be prescribed Bactrim (trimethoprim-sulfamethoxazole) to prevent "
                      "<i>Pneumocystis jirovecii</i> pneumonia (PJP). This is <b>essential.</b> "
                      "Continue it until your blood counts recover — your team will tell you exactly when it is safe to stop based on your lab results, not a fixed calendar date."))
    story.append(bullet("<b>Typical dose:</b> Double-strength tablet (800/160 mg) once or twice daily."))
    story.append(bullet("<b>Side effects:</b> Mild nausea, rash (report immediately if rash develops)."))
    story.append(bullet("<b>Drug interactions:</b> Tell all your doctors you are on Bactrim."))
    story.append(spacer(4))

    story.append(sub("Infection Prevention Strategies"))
    story.append(numbered(1, "<b>Hand hygiene:</b> Wash frequently, especially after public places or before meals."))
    story.append(numbered(2, "<b>Avoid sick contacts:</b> No visits from people with colds, flu, or infections."))
    story.append(numbered(3, "<b>Food safety:</b> Avoid raw/undercooked meat, unpasteurized dairy, raw vegetables "
                            "(if CD4 <50, which is rare with TMZ). Ask your oncologist."))
    story.append(numbered(4, "<b>No live vaccines:</b> Flu shot (inactivated, not nasal) is OK. Ask before any vaccines."))
    story.append(numbered(5, "<b>Oral care:</b> Brush teeth gently, use soft toothbrush. Report mouth sores."))
    story.append(spacer(4))

    story.append(sub("Fever: The Red Flag"))
    story.append(body("<b>Fever over 100.4\u00b0F during TMZ is a medical emergency.</b> "
                      "Do NOT take Tylenol and wait. Call immediately or go to the ED. "
                      "You may have a neutropenic infection requiring IV antibiotics."))

    # ── SECTION 7: NUTRITION & WEIGHT ────────────────────────
    story.append(section("Section 7 — Nutrition & Weight"))
    story.append(body("Steroids increase appetite dramatically. TMZ causes nausea. Fatigue makes cooking impossible. "
                      "Planned nutrition prevents malnutrition during treatment."))

    story.append(sub("Steroid Appetite & Weight"))
    story.append(body("Expect significant appetite increase, often within days of starting dexamethasone. "
                      "This is <b>not</b> loss of willpower — steroids increase hunger hormones."))
    story.append(bullet("<b>Choose wisely:</b> High-protein, lower-sugar options. Greek yogurt, nuts, eggs, lean meats."))
    story.append(bullet("<b>Limit salt and sweets:</b> Both worsen steroid side effects."))
    story.append(bullet("<b>Hydration:</b> 8+ cups of water daily minimum. Steroids worsen dehydration."))
    story.append(spacer(4))

    story.append(sub("Nausea from TMZ"))
    story.append(body("Nausea is usually mild if you take TMZ at bedtime on empty stomach and take Zofran beforehand. "
                      "Ginger chews, peppermint tea, and small frequent meals help."))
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
    story.append(bullet("<b>Help with logistics:</b> Drive to appointments, manage medications, handle appointments."))
    story.append(bullet("<b>Cognitive reminders:</b> Help with memory (lists, calendars) without being patronizing."))
    story.append(bullet("<b>Emotional support:</b> Listen without fixing. Your presence is enough."))
    story.append(bullet("<b>Respite care:</b> Ask social work about respite care options to give yourself breaks."))
    story.append(bullet("<b>Take care of yourself:</b> Your health matters too. Use support groups, therapy."))

    # ── RED FLAGS ────────────────────────────────────────────
    story.append(PageBreak())
    story.append(section("Red Flags: When to Call Us"))
    story.append(bold("Contact your team IMMEDIATELY if you experience any of the following:"))
    story.append(spacer(4))

    red_flags = [
        ["Fever over 100.4\u00b0F",            "Possible neutropenic infection \u2014 URGENT"],
        ["New or worsening headache with vomiting", "Increased intracranial pressure"],
        ["New seizure or status epilepticus (>5 min)", "Call 911 if lasting >5 minutes"],
        ["New weakness, numbness, or speech difficulty", "Possible tumor progression"],
        ["Confusion, personality change, or extreme mood swings", "Needs urgent evaluation"],
        ["Vision changes or eye pain",        "Needs evaluation"],
        ["Difficulty walking, loss of balance", "Needs evaluation"],
        ["Easy bruising, nosebleeds, blood in stool", "Low platelets \u2014 call us"],
        ["Severe nausea/vomiting preventing food intake", "Dehydration risk"],
        ["New rash (especially if on Bactrim)", "Possible drug reaction"],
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
    story.append(body("CBC (complete blood count) before each TMZ cycle to monitor for myelosuppression."))

    story.append(sub("Cognitive Rehabilitation"))
    story.append(body("Occupational therapy and neuro-cognitive rehabilitation can help with memory, concentration, "
                      "and processing speed. Recovery typically continues for 6\u201312 months post-treatment."))

    story.append(sub("Seizure Management"))
    story.append(body("Anti-seizure medications are continued per your neurologist\u2019s plan. Long-term use is common. "
                      "Driving restrictions persist until cleared by neurology."))

    story.append(sub("Endocrine Monitoring"))
    story.append(body("Radiation to the brain can affect pituitary function (growth hormone, cortisol, thyroid, "
                      "reproductive hormones). Annual screening and monitoring are recommended."))

    story.append(sub("Thyroid Function"))
    story.append(body("If your thyroid is in the radiation field, TSH will be monitored periodically. "
                      "Hypothyroidism can develop weeks to years after treatment."))

    story.append(sub("Quality of Life"))
    story.append(body("Report cognitive changes, fatigue, mood changes, headaches, or other long-term effects to your team. "
                      "Many are treatable."))

    story.append(sub("Tumor Treating Fields (TTFields / Optune)"))
    story.append(body("Some patients are offered Tumor Treating Fields (Optune) after radiation. This device "
                      "delivers low-intensity electrical fields to the scalp that interfere with tumor cell division. "
                      "In the EF-14 trial, TTFields combined with TMZ improved both progression-free and overall "
                      "survival compared to TMZ alone. The main supportive-care consideration is scalp skin "
                      "irritation from the arrays, which is usually mild to moderate. Your neuro-oncologist "
                      "will discuss whether TTFields is right for you."))

    story.append(sub("MGMT Methylation"))
    story.append(body("Your team may mention MGMT methylation status. This is a tumor biomarker: if your tumor "
                      "has MGMT methylation, it tends to respond better to temozolomide and is associated with a "
                      "better prognosis. It does not change your day-to-day supportive care, but patients commonly "
                      "ask about it and it helps your team make treatment decisions."))

    story.append(sub("Pseudoprogression"))
    story.append(body("After chemoradiation, MRI can sometimes look worse even when the tumor is not truly growing. "
                      "This is called <b>pseudoprogression</b>. It is seen in about 20\u201330% of patients overall, "
                      "and among scans that look newly progressive, roughly 36% prove to be pseudoprogression rather "
                      "than true tumor growth. Most cases occur in the first few months after treatment, though the "
                      "window can extend beyond 3 months. It can be hard to distinguish from real progression \u2014 "
                      "advanced imaging (MR perfusion, MR spectroscopy, PET) and careful clinical monitoring help "
                      "your team make the right call. <b>Do not panic if your first post-treatment MRI shows changes.</b>"))

    # ── RECOMMENDED PRODUCTS ─────────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Below are commonly recommended products. These are suggestions, not endorsements — "
                      "equivalent brands work fine."))
    story.append(spacer(4))

    products = [
        ["Chemotherapy", "Pill organizer (daily TMZ)",      "~$8",
         "amazon.com/s?k=pill+organizer"],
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
    story.append(callout("Prescriptions (TMZ, Dexamethasone, anti-seizure meds, Bactrim, Zofran) "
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
