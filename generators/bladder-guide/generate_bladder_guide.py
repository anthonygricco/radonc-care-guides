#!/usr/bin/env python3
"""
Bladder Cancer Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF guide.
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
                        "Bladder Radiotherapy \u2014 Supportive Care Guide")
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
    story.append(Paragraph("YOUR TREATMENT TOOLKIT", ST["cover_title"]))
    story.append(Paragraph("Bladder Radiotherapy", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Supportive Care Guide", ST["cover_sub"]))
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
    story.append(Paragraph("Evidence-based protocols from ASTRO 2026, BC2001, BCON, EAU 2026, NCCN, and clinical practice guidelines",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Your Treatment"))
    story.append(body("You have been diagnosed with bladder cancer. Your treatment is <b>trimodality therapy: "
                      "transurethral resection (TURBT) plus concurrent chemoradiation</b>. This is a "
                      "<b>guideline-supported treatment intended to cure</b> for selected people with "
                      "muscle-invasive bladder cancer. It may allow you to keep your bladder instead of having "
                      "bladder-removal surgery. Ask your care team why this approach fits your cancer and health."))
    story.append(spacer(6))

    story.append(body("Under the 2026 ASTRO bladder cancer guideline, both <b>55 Gy in 20 treatments (about 4 weeks)</b> "
                      "and <b>64\u201364.8 Gy in 32\u201336 treatments (about 6\u20137 weeks)</b> are standard guideline-recommended "
                      "schedules for bladder-only trimodality therapy, paired with concurrent radiosensitizing chemotherapy. "
                      "Your care team selects the radiation schedule and chemotherapy medicine that best fit your cancer and health."))
    story.append(spacer(6))

    story.append(body("Studies suggest that carefully selected people may have cancer outcomes similar to people "
                      "who have bladder-removal surgery. No completed randomized trial has shown that the treatments "
                      "are equal. Many short-term side effects improve after treatment, but some people have lasting "
                      "urinary or bowel changes or later need bladder surgery. Ask your team what outcomes are most "
                      "relevant to you."))
    story.append(spacer(6))

    # ── TIMELINE ─────────────────────────────────────────────
    story.append(section("Your Treatment Timeline"))
    story.append(body("Most patients on a 4-week schedule follow this symptom pattern (if your plan is 6\u20137 weeks, "
                      "peak symptoms occur later in treatment). Your experience may vary, but this gives you a roadmap:"))
    story.append(spacer(4))

    timeline_data = [
        ["The Setup\n(Week 1)",
         "Minimal urinary symptoms. Mild or no bowel changes. Start a bladder diary now. Ask your care team "
         "whether pelvic floor physical therapy is right for you."],
        ["The Ramp Up\n(Weeks 2\u20133)",
         "Urinary frequency increases. Mild urgency and mild burning with urination may begin. "
         "Loose stools or early fatigue may start. Mild skin irritation may occur, depending on the area treated."],
        ["The Peak\n(Weeks 3\u20134)",
         "You may urinate more often, feel a sudden need to go, or have burning with urination. You may also "
         "wake more often at night, have loose stools, or feel tired. Symptoms are often strongest near the "
         "end of treatment. Report blood in the urine to your care team."],
        ["The Recovery\n(2\u20138 weeks post-RT)",
         "Urinary symptoms gradually improve. Frequency decreases, urgency eases, and burning usually improves. "
         "Bowel symptoms often improve within a few weeks. Fatigue persists but steadily improves. "
         "Most acute effects improve by 6\u201312 weeks, though some symptoms can persist."],
    ]
    story.append(table_green(
        ["Phase", "What Happens"],
        timeline_data,
        col_widths=[1.3*inch, 5.4*inch],
    ))

    # ── GOLDEN RULES ───────────────────────────────────────────
    story.append(section("The Golden Rules"))
    story.append(body("These four principles protect your bladder function and manage side effects:"))
    story.append(spacer(6))

    rules = [
        ("1. Track Your Bladder with a Diary",
         "A bladder diary can help you and your team track symptoms. During treatment, urinate when you need "
         "to and do not force yourself to hold painful urgency."),
        ("2. Stay Ahead of Urinary Symptoms",
         "Burning, urgency, bladder spasms, and a weak urine stream can have several causes. Tell your care "
         "team before taking a bladder medicine. They may test your urine, check your kidney function, or see "
         "whether your bladder is emptying. Some medicines can cause dizziness, constipation, confusion, or "
         "trouble passing urine. Take only the medicine on your personal medication list. Ask your care team "
         "how and when to take it."),
        ("3. Hydrate Smart",
         "Follow the fluid goal from your care team. Your needs may change with diarrhea, vomiting, kidney or "
         "heart disease, urinary blockage, or chemotherapy. Keep your usual diet while your bowels feel well. "
         "If diarrhea starts, try smaller meals and limit only the foods that clearly make symptoms worse. Ask "
         "for an oncology dietitian if you are losing weight, eating very little, or unsure what to eat."),
        ("4. Protect Your Pelvic Floor",
         "Pelvic floor therapy may help some people with leakage, urgency, pelvic pain, or sexual concerns. "
         "A therapist can tell whether strengthening, relaxation, or another approach fits your symptoms. "
         "Kegels are not right for every bladder problem."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))

    # ── SECTION 1: URINARY SYMPTOMS ──────────────────────────
    story.append(section("1. Managing Urinary Symptoms"))
    story.append(body("Urinary toxicity is the primary side effect of bladder RT. Here is how to manage each symptom:"))
    story.append(spacer(4))

    story.append(sub("Frequency &amp; Urgency"))
    story.append(body("You may urinate far more often than usual during peak weeks. "
                      "Urgency (sudden, hard-to-control need to go) is often the most bothersome symptom."))
    story.append(bullet("<b>Listen to your bladder:</b> During treatment, urinate when you need to and do not force "
                        "yourself to hold painful urgency. Use a bladder diary to share patterns with your team."))
    story.append(bullet("<b>Bladder medicines:</b> Tell your care team before taking any bladder medicine (see Golden "
                        "Rule 2). They may test your urine or check bladder emptying first, and will review safe options for you."))
    story.append(bullet("<b>Fluid management:</b> Sip fluids throughout the day following your care team\u2019s fluid goal. "
                        "Limit drinks such as caffeine or alcohol if they clearly worsen your bladder symptoms."))
    story.append(spacer(4))

    story.append(sub("Dysuria (Burning with Urination)"))
    story.append(body("This is radiation cystitis\u2014the bladder lining is inflamed, often peaking near the end of treatment."))
    story.append(bullet("<b>Medications:</b> Tell your care team before taking any urinary pain or bladder medicine "
                        "(see Golden Rule 2). They will check for infection before recommending relief options."))
    story.append(bullet("<b>Sitz baths:</b> Warm (not hot) water soaks may soothe irritation; ask your care team how often."))
    story.append(bullet("<b>Hydration:</b> Follow your care team\u2019s fluid goal\u2014dilute urine generally irritates less than concentrated urine."))
    story.append(spacer(4))

    story.append(sub("Hematuria (Blood in Urine)"))
    story.append(body("Blood in the urine can happen during or after treatment, but it should still be reported. Call "
                      "your care team the same day for new or increasing blood. Go to the emergency department now "
                      "if you cannot urinate, pass large clots, have heavy bleeding, feel faint, or have trouble "
                      "breathing. Blood after treatment must be checked for causes such as infection, a stone, "
                      "treatment injury, or cancer."))
    story.append(bullet("<b>Go to the emergency department now if:</b> You cannot urinate due to clots, bleeding is heavy/continuous, "
                        "or you pass large clots. <b>Call 911</b> if you faint or have severe trouble breathing."))
    story.append(spacer(4))

    story.append(sub("Incontinence"))
    story.append(body("Stress (leakage with cough/sneeze) or urge (sudden leakage) incontinence can occur during or after "
                      "treatment. Pelvic floor physical therapy may help some people manage leakage or urgency."))
    story.append(bullet("<b>Pads:</b> Use absorbent pads (such as Depend or Tena). They are protection, not weakness."))
    story.append(bullet("<b>Individualized pelvic floor care:</b> Kegels are not right for every bladder problem. Ask "
                        "your care team or a pelvic floor physical therapist whether strengthening, relaxation, or "
                        "another approach fits your symptoms."))
    story.append(bullet("<b>Pelvic floor PT:</b> Ask your team for a referral to a pelvic floor physical therapist for "
                        "a personalized evaluation."))

    # ── SECTION 2: BLADDER HEALTH & PELVIC FLOOR ──────────────
    story.append(section("2. Bladder Health &amp; Pelvic Floor Support"))

    story.append(sub("Keeping a Bladder Diary"))
    story.append(body("Tracking your urinary symptoms for 3\u20135 days can help your care team tailor your plan. Bring your notes to appointments:"))
    story.append(bullet("<b>Void times:</b> Approximate time of each urination"))
    story.append(bullet("<b>Volumes:</b> Estimate (e.g., \u201cfull stream\u201d vs. \u201csmall void\u201d)"))
    story.append(bullet("<b>Incontinence episodes:</b> Time, amount, and trigger (cough, urgency, etc.)"))
    story.append(bullet("<b>Symptoms:</b> Burning, urgency level (1\u201310 scale), and nighttime voids"))
    story.append(spacer(4))

    story.append(sub("Pelvic Floor Therapy &amp; Bladder Habits"))
    story.append(body("During treatment, urinate when you need to and do not force yourself to hold painful urgency. "
                      "Pelvic floor therapy may help some people with leakage, urgency, pelvic pain, or sexual concerns. "
                      "<b>Kegels are not right for every bladder problem</b>\u2014tight or irritated pelvic floor muscles "
                      "sometimes need relaxation rather than strengthening. Ask your care team or a pelvic floor "
                      "physical therapist which approach and timing fit your symptoms."))
    story.append(spacer(4))

    story.append(sub("Pelvic Floor Physical Therapy"))
    story.append(body("A specialized pelvic floor physical therapist can evaluate your pelvic muscles, teach safe "
                      "strengthening or relaxation techniques, and create an individualized plan as you heal. "
                      "<b>Ask for a referral.</b> Many patients report meaningful improvement in urinary control."))
    story.append(spacer(4))

    story.append(sub("Cranberry for UTI Prevention"))
    story.append(body("Cranberry does not treat radiation irritation or an active urine infection. It may lower "
                      "infection risk for some people, but the best product is not known. Do not use it instead of a "
                      "urine test or antibiotics when an infection is suspected. Ask your care team before taking a "
                      "supplement."))
    story.append(bullet("<b>Note:</b> Does not treat active UTI. Tell your care team if you take warfarin or other blood thinners."))

    # ── SECTION 3: BOWEL CARE ────────────────────────────────
    story.append(section("3. Bowel &amp; Rectal Care"))
    story.append(body("Diarrhea or loose stools are common during pelvic radiation, often beginning mid-treatment. "
                      "Your care team can help manage these symptoms safely."))
    story.append(spacer(4))

    story.append(sub("Diet During Treatment"))
    story.append(body("Keep your usual balanced diet while your bowels feel well. If diarrhea starts, try smaller "
                      "meals and limit only the foods that clearly make symptoms worse. Ask for an oncology dietitian "
                      "if you are losing weight, eating very little, or unsure what to eat."))
    story.append(bold("If diarrhea develops, foods often easier to tolerate:"))
    story.append(bullet("White rice, white bread, pasta"))
    story.append(bullet("Lean proteins: chicken breast (no skin), fish, turkey, eggs"))
    story.append(bullet("Cooked vegetables without skin: carrots, zucchini, green beans"))
    story.append(bullet("Fruits: bananas, applesauce, canned peaches, melon"))
    story.append(bullet("Low-fat yogurt or dairy alternatives if tolerated"))
    story.append(spacer(4))
    story.append(bold("Common triggers some people limit temporarily during diarrhea:"))
    story.append(bullet("High-fiber foods: whole wheat, bran, beans, legumes, nuts, seeds, popcorn"))
    story.append(bullet("High-fat dairy (whole milk, cream, ice cream) if lactose sensitive"))
    story.append(bullet("Fatty, fried, or very spicy foods"))
    story.append(bullet("Alcohol, coffee, or carbonated drinks if they worsen bowel or bladder symptoms"))
    story.append(spacer(4))

    story.append(sub("Loperamide (Imodium)"))
    story.append(body("Loperamide can help radiation-related diarrhea when used safely."))
    story.append(bullet("Call your care team for new diarrhea so they can check the cause. Ask your care team whether "
                        "loperamide is safe for you and how to take it. Get urgent help for fever, blood in the stool, "
                        "severe belly pain or swelling, inability to drink, very little urine, or dizziness."))
    story.append(bullet("<b>When to STOP:</b> Do not take loperamide if you develop fever, severe abdominal pain, or "
                        "mucus/blood in stool\u2014call your care team first."))
    story.append(spacer(4))

    story.append(sub("Probiotics"))
    story.append(body("Some studies suggest certain Lactobacillus-based probiotics may help reduce pelvic radiation "
                      "diarrhea, though results vary by product. Ask your oncology team before starting any probiotic, "
                      "especially if your white blood cell counts are low or you have a port or central line."))
    story.append(spacer(4))

    story.append(sub("Hydration"))
    story.append(body("Follow the fluid goal from your care team. Your needs may change with diarrhea, vomiting, kidney "
                      "or heart disease, urinary blockage, or chemotherapy."))
    story.append(spacer(4))

    story.append(sub("Tenesmus &amp; Rectal Bleeding"))
    story.append(body("Tenesmus (feeling the urge to have a bowel movement even when the bowel is empty) and rectal "
                      "bleeding can happen during or after pelvic radiation. <b>Always report any rectal bleeding to "
                      "your care team</b> so they can check the cause rather than assuming it is from radiation."))
    story.append(bullet("<b>Urgent warning:</b> Go to the emergency department now for heavy continuous bleeding, "
                        "large blood clots, or feeling faint; call your care team the same day for any new rectal bleeding."))

    # ── SECTION 4: SKIN CARE ─────────────────────────────────
    story.append(section("4. Pelvic Skin Care"))
    story.append(body("Radiation therapy can cause skin redness or irritation in the pelvic/groin area, "
                      "especially if moisture from urinary leakage is present."))
    story.append(spacer(4))

    story.append(sub("Daily Skin Care Routine"))
    story.append(numbered(1, "<b>Gentle wash:</b> Once daily with lukewarm water and fragrance-free cleanser "
                              "(Cetaphil, CeraVe, or Dove Sensitive). Pat dry gently; do NOT rub."))
    story.append(numbered(2, "<b>Moisturize intact skin:</b> Apply a team-approved moisturizer (such as Aquaphor, "
                              "CeraVe, or Eucerin) to intact skin while slightly damp."))
    story.append(numbered(3, "<b>Clothing:</b> Loose cotton underwear. Avoid tight pants or synthetic fabrics. Change "
                              "damp pads promptly to protect skin from moisture."))
    story.append(numbered(4, "<b>Barrier cream on intact irritated skin:</b> If intact skin is irritated by moisture "
                              "from incontinence, ask your team whether a moisture barrier cream (such as Calmoseptine "
                              "or zinc oxide) is right for you."))
    story.append(spacer(4))

    story.append(sub("If Skin Breaks Down"))
    story.append(body("<b>Tell your nurse immediately</b> if skin becomes open, weeping, blistered, or raw. Do not try "
                      "to self-treat open skin breakdown before your team checks it. We will choose the right barrier "
                      "product or wound dressing to protect the area, prevent infection, and speed healing."))

    # ── SECTION 5: CONCURRENT CHEMOTHERAPY ───────────────────
    story.append(section("5. Managing Concurrent Chemotherapy"))
    story.append(body("Radiation may be paired with a medicine that helps it work better. The medicine, schedule, fluid "
                      "plan, and side effects differ from person to person. Follow the treatment and medication sheet "
                      "from your care team. Ask your care team about your fluid goal, especially if you have heart or "
                      "kidney disease. Call promptly for repeated vomiting, very little urine, new ringing or hearing "
                      "loss, or new numbness or tingling. Some nerve or hearing changes may last after treatment."))
    story.append(spacer(4))

    story.append(sub("Cisplatin-Based Chemotherapy"))
    story.append(bold("Key management points:"))
    story.append(bullet("<b>Kidney function monitoring:</b> Weekly creatinine, BUN, and electrolytes. If kidney function "
                        "declines, cisplatin may need to be skipped or dose-reduced."))
    story.append(bullet("<b>Hearing loss:</b> Cisplatin is ototoxic. Ask about audiometry baseline. Report any new tinnitus "
                        "or hearing loss."))
    story.append(spacer(4))

    story.append(sub("Alternative Regimens"))
    story.append(body("Some patients receive gemcitabine, 5-FU, or mitomycin-C instead of cisplatin. Each has different "
                      "side effects (blood count drops, GI toxicity). Ask your team which regimen you are receiving and "
                      "for specific management."))

    # ── SECTION 6: SEXUAL HEALTH ─────────────────────────────
    story.append(section("6. Sexual Health"))
    story.append(body("Pelvic RT affects sexual function in both men and women. These effects are manageable and often "
                      "reversible."))
    story.append(spacer(4))

    story.append(sub("For Men: Erectile Dysfunction"))
    story.append(body("ED affects 30\u201360% of men at 2+ years post-RT, depending on dose and age. The good news: "
                      "multiple effective treatments exist."))
    story.append(bullet("Medicines may help with erections, but they are not safe with some heart and blood-pressure "
                        "medicines. Ask your care team which option is safe for you and how to take it."))
    story.append(bullet("<b>Vacuum erection devices (penis pump):</b> Mechanical alternative. 70\u201380% success rate. "
                        "Cost: $50\u2013150 (one-time). No ongoing meds needed."))
    story.append(bullet("<b>Pelvic floor PT:</b> Helps ED by strengthening the muscles that trap blood in the penis. "
                        "Often used alongside PDE5 inhibitors."))
    story.append(bullet("<b>Penile injections:</b> Alprostadil (Caverject). Second-line option if oral meds fail."))
    story.append(spacer(4))

    story.append(sub("For Men: Fertility & Sperm Banking"))
    story.append(body("Cisplatin is toxic to sperm production. If fertility is important, <b>ask about sperm banking "
                      "BEFORE treatment starts.</b> Cost: ~$500 upfront + $200\u2013300/year storage."))
    story.append(spacer(4))

    story.append(sub("For Women: Vaginal Dryness & Stenosis"))
    story.append(body("Pelvic RT causes vaginal dryness (40\u201350%) and, over time, vaginal stenosis (narrowing/shortening). "
                      "<b>These are preventable with early intervention.</b>"))
    story.append(bullet("Radiation near the vagina may cause dryness, soreness, or narrowing. Do not start a home dilator "
                        "during treatment unless your radiation team asks you to use one for treatment setup. After the "
                        "tissue heals, your team may suggest a dilator or another option. Ask your care team when it is "
                        "safe to start and how to use it. Stop and call for severe pain or bleeding."))
    story.append(bullet("<b>Vaginal moisturizers:</b> For dryness. Hyalo Gyn, Replens (~$20, lasts ~12 weeks). "
                        "Apply 2\u20133x/week."))
    story.append(bullet("<b>Lubricants for sexual activity:</b> Water-based (Astroglide, KY Jelly) or silicone-based "
                        "(more durable). Cost: ~$10/bottle. Use with every sexual encounter."))
    story.append(bullet("<b>Topical estrogen:</b> If vaginal atrophy is severe and systemic HRT is not appropriate, "
                        "vaginal estrogen (estradiol cream, Vagifem) can help. Prescription."))
    story.append(bullet("<b>Pelvic floor PT:</b> Addresses pelvic pain, dyspareunia (painful sex), and improves "
                        "overall pelvic function."))
    story.append(spacer(4))

    story.append(sub("Emotional & Relationship Impact"))
    story.append(body("Sexual side effects can be psychologically distressing. <b>Talk to your oncology social worker.</b> "
                      "Counseling, couples therapy, and support groups all help. Your partner should know what to expect "
                      "and that these changes do NOT mean you are \u201cless\u201d\u2014only different temporarily."))

    # ── SECTION 7: FATIGUE & EXERCISE ───────────────────────
    story.append(section("7. Managing Fatigue & Staying Active"))
    story.append(body("50\u201380% of RT patients experience fatigue, which is cumulative and peaks mid-to-late treatment. "
                      "This is <b>not laziness</b>\u2014it is a real side effect from radiation and chemo."))
    story.append(spacer(4))

    story.append(sub("Understanding Fatigue"))
    story.append(body("Treatment can make you tired. Rest when you need to, and add light activity when you feel able. "
                      "Tell your team if tiredness is sudden, severe, or keeps you from basic daily tasks."))
    story.append(spacer(4))

    story.append(sub("Exercise During Treatment"))
    story.append(body("Walking 30 minutes, 3 times per week is proven to <b>reduce fatigue, preserve muscle, improve "
                      "mood, and maintain bowel/bladder function.</b> Any movement is better than none."))
    story.append(bullet("<b>Start now:</b> Even 10 min of walking counts."))
    story.append(bullet("<b>Pacing:</b> Alternate activity with rest. Some days you will have more energy than others; "
                        "that is normal."))
    story.append(bullet("<b>What to avoid:</b> New strenuous sports during RT. Gentle movement (walking, yoga, tai chi) is "
                        "ideal."))
    story.append(spacer(4))

    story.append(sub("Sleep, Nutrition &amp; Hydration"))
    story.append(body("All three support healing:"))
    story.append(bullet("<b>Sleep:</b> Aim for restful sleep nightly. Take short naps if needed."))
    story.append(bullet("<b>Nutrition:</b> Include protein at meals (chicken, fish, eggs, or plant proteins as tolerated). "
                        "Adequate protein helps tissue repair; ask for an oncology dietitian if you need a personal target."))
    story.append(bullet("<b>Hydration:</b> Follow the fluid goal from your care team (your needs depend on chemotherapy, "
                        "diarrhea, and heart or kidney health). If nighttime urination bothers you, ask about shifting "
                        "more fluids earlier in the day."))

    # ── SECTION 8: FOLLOW-UP & SURVEILLANCE ──────────────────
    story.append(section("8. Follow-Up &amp; Long-Term Surveillance"))
    story.append(body("Regular follow-up is critical to detect any recurrence early and monitor for late effects."))
    story.append(spacer(4))

    story.append(sub("Cystoscopy Schedule"))
    story.append(body("Your follow-up plan may include a camera exam of the bladder (cystoscopy) every 3 months for "
                      "the first 2 years, every 6 months through year 5, and then once a year through year 10. Your "
                      "team may also order urine tests and scans. Follow the schedule your care team gives you; timing "
                      "may change based on your cancer and health."))
    story.append(bullet("<b>Follow-up at 3 months:</b> Many patients achieve a complete response (no visible tumor). "
                        "If a tumor is seen, a biopsy guides next steps."))
    story.append(bullet("<b>What to expect:</b> Outpatient procedure; mild burning or light blood-tinged urine for "
                        "24\u201348 hours afterward can happen. Call your urologist for heavy bleeding, clots, fever, or trouble urinating."))
    story.append(bullet("<b>Salvage cystectomy:</b> Most carefully selected patients keep their bladders long-term, "
                        "though a minority later need bladder-removal surgery if cancer returns. Close follow-up allows "
                        "early action if needed."))
    story.append(spacer(4))

    story.append(sub("Why Follow-Up Matters"))
    story.append(body("Close cystoscopic monitoring and early detection of any recurrence are critical for long-term "
                      "bladder preservation and survival."))

    # ── SECTION 9: IMMUNOTHERAPY (if applicable) ──────────────
    story.append(section("9. Immunotherapy Research"))
    story.append(body("Immunotherapy research. Researchers are studying immunotherapy with bladder-preserving radiation "
                      "or chemoradiation. This approach is not routine care outside a clinical trial. Early studies "
                      "tested different medicines and cannot show that the approach is better than standard treatment."))

    # ── SECTION 10: LATE EFFECTS ────────────────────────────
    story.append(section("10. Late Effects: 6+ Months Post-RT"))
    story.append(body("Most acute side effects resolve by 6\u201312 weeks. A small percentage of patients develop chronic "
                      "complications (5\u201320% depending on dose and individual factors):"))
    story.append(spacer(4))

    story.append(sub("Contracted Bladder"))
    story.append(body("The bladder capacity shrinks (5\u201320% of patients). This can be managed with hydration, "
                      "anticholinergics, and pelvic floor PT. Rarely requires intervention."))
    story.append(spacer(4))

    story.append(sub("Chronic Hematuria (5\u201310%)"))
    story.append(body("Blood in the urine can happen during or after treatment, but it should still be reported. Call "
                      "your care team the same day for new or increasing blood. Go to the emergency department now "
                      "if you cannot urinate, pass large clots, have heavy bleeding, feel faint, or have trouble "
                      "breathing. Blood after treatment must be checked for causes such as infection, a stone, "
                      "treatment injury, or cancer."))
    story.append(spacer(4))

    story.append(sub("Radiation Cystitis"))
    story.append(body("Chronic irritative symptoms in a minority. Management: bladder instillations (hyaluronic acid, "
                      "chondroitin), hyperbaric oxygen, or rarely, surgical interventions."))
    story.append(spacer(4))

    story.append(sub("Ureteral Stricture (1\u20133%)"))
    story.append(body("Radiation can scar the ureters (tubes carrying urine from kidneys). Usually asymptomatic and found "
                      "on imaging. Treat only if causing obstruction."))
    story.append(spacer(4))

    story.append(sub("Long-Term Pelvic Floor &amp; Bladder Support"))
    story.append(body("Pelvic floor therapy may help some people with ongoing leakage, urgency, pelvic pain, or sexual "
                      "concerns after treatment. A therapist can tell whether strengthening, relaxation, or another "
                      "approach fits your symptoms. Kegels are not right for every bladder problem."))

    # ── RED FLAGS ────────────────────────────────────────────
    story.append(PageBreak())
    story.append(section("When to Call Your Care Team"))
    story.append(body("<b>Call 911 immediately</b> for chest pain, severe trouble breathing, fainting, or new confusion."))
    story.append(body("<b>Go to the emergency department now</b> if you cannot urinate, have heavy blood in your urine "
                      "with large clots, have severe belly or pelvic pain, or have a <b>fever of 100.4\u00b0F (38.0\u00b0C) or "
                      "higher</b> while on chemotherapy with known or possible low white blood cell counts (neutropenia), "
                      "shaking chills, or feeling very ill (tell the ER you are on chemotherapy)."))
    story.append(body("<b>Call our clinic the same day</b> for the other warning signs below (including a fever of "
                      "100.4\u00b0F (38.0\u00b0C) or higher if you are not on chemotherapy and feel otherwise stable)."))
    story.append(spacer(4))

    red_flags = [
        ["Chest pain, severe trouble breathing, fainting, or new confusion",
         "Possible life-threatening heart, lung, or medical emergency",
         "Call 911"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "May indicate urinary tract or systemic infection; neutropenia risk on chemo",
         "Go to ER now if on chemo w/ possible neutropenia or shaking chills; otherwise call clinic same day"],
        ["Unable to urinate",
         "Urinary retention emergency; may need a catheter right away",
         "Go to ER now"],
        ["Heavy blood in urine with large clots",
         "Risk of clot blockage or heavy blood loss; needs urgent evaluation",
         "Go to ER now"],
        ["Severe abdominal or pelvic pain",
         "Multiple possible urgent causes; needs prompt evaluation",
         "Go to ER now"],
        ["Uncontrolled diarrhea (more than 6x/day) or trouble drinking",
         "Risk of dehydration; needs fluid or medication adjustment",
         "Call clinic same day"],
        ["Signs of kidney problems (much less urine, leg swelling, shortness of breath)",
         "Possible chemo effect or urinary blockage",
         "Call clinic same day (Call 911 if severe trouble breathing)"],
        ["New or increasing mild blood in urine (without clots) or any rectal bleeding",
         "Needs evaluation for infection, radiation irritation, or other cause",
         "Call clinic same day"],
        ["New or worsening incontinence or persistent hematuria post-RT",
         "Evaluation and treatment options available",
         "Call clinic same day"],
    ]
    rf_table = Table(
        [[Paragraph("Warning Sign", ST["red_flag_header"]),
          Paragraph("What It Means", ST["red_flag_header"]),
          Paragraph("Action", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]),
          Paragraph(w, ST["table_cell"]),
          Paragraph(a, ST["table_cell_bold"])]
         for s, w, a in red_flags],
        colWidths=[1.95*inch, 2.95*inch, 1.8*inch],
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

    # ── RECOMMENDED PRODUCTS ─────────────────────────────────
    story.append(spacer(12))
    story.append(section("Recommended Products"))
    story.append(body("Below are commonly recommended products with estimated costs. These are suggestions, not "
                      "endorsements\u2014equivalent brands work equally well."))
    story.append(spacer(4))

    products = [
        ["Urinary",      "Phenazopyridine (Azo, standard)",     "~$8"],
        ["Urinary",      "Incontinence pads (Depend/Tena, 30-ct)", "~$15"],
        ["Urinary",      "Cranberry supplement (Natrol/Nature\u2019s Bounty)", "~$15"],
        ["Urinary",      "Oxybutynin (generic, 30-ct)",         "Rx"],
        ["Urinary",      "Tamsulosin (generic, 30-ct)",         "Rx"],
        ["Bowel",        "Loperamide (Imodium, generic)",       "~$8"],
        ["Bowel",        "Probiotic (Culturelle/Align)",        "~$25"],
        ["Skin",         "Aquaphor healing ointment",           "~$12"],
        ["Skin",         "Calmoseptine moisture barrier",       "~$12"],
        ["Skin",         "CeraVe moisturizing cream",           "~$15"],
        ["Sexual (M)",   "Sildenafil/Viagra generic (30-ct)",   "~$1\u20135 each Rx"],
        ["Sexual (M)",   "Vacuum erection device",              "~$50\u2013150"],
        ["Sexual (F)",   "Vaginal dilator set",                 "~$50\u2013150"],
        ["Sexual (F)",   "Vaginal moisturizer (Replens)",       "~$20"],
        ["Sexual (F)",   "Lubricant (Astroglide, 2.3oz)",       "~$10"],
        ["General",      "Bladder diary notebook",              "~$5"],
        ["General",      "Pelvic floor PT (check insurance)",   "Usually covered"],
    ]
    prod_table = Table(
        [[Paragraph("Category", ST["table_header"]),
          Paragraph("Product", ST["table_header"]),
          Paragraph("Est. Cost", ST["table_header"])]] +
        [[Paragraph(cat, ST["table_cell_bold"]),
          Paragraph(prod, ST["table_cell"]),
          Paragraph(cost, ST["table_cell"])]
         for cat, prod, cost in products],
        colWidths=[0.9*inch, 3.6*inch, 1.2*inch],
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
    story.append(callout("If your care team prescribes any medications (such as bladder, bowel, or sexual health "
                         "medicines), they will send them to your pharmacy and review how and when to take them."))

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
    _phone_line = (f"Radiation oncology phone: <b>{esc(cfg['phone'])}</b>."
                   if cfg.get("phone") else
                   "Your care team phone: ___________________________.")
    story.append(body(f"Call the cancer team the same day for a fever of 100.4\u00b0F (38.0\u00b0C) or higher (if not on "
                      "chemo with neutropenia risk), new or increasing blood in the urine or stool, repeated "
                      "vomiting, diarrhea that continues, very little urine, severe dizziness, new "
                      f"hearing changes, or new numbness. {_phone_line}"))
    story.append(body("<b>Call 911 immediately</b> for chest pain, severe trouble breathing, fainting, or new confusion. "
                      "<b>Go to the emergency department now</b> if you cannot urinate, have heavy bleeding "
                      "or large clots, have severe belly or pelvic pain, or have a fever of 100.4\u00b0F (38.0\u00b0C) or "
                      "higher while on chemotherapy with possible neutropenia or shaking chills."))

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
    story.extend(build_journal_story(journal_config_for_guide("bladder")))

    # ── BUILD ────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Bladder Radiotherapy \u2014 Supportive Care Guide",
        author=cfg["doctor_name"],
        subject="Patient Bladder Radiotherapy Guide",
    )

    def on_first_page(c, doc):
        """Draw the cover page background."""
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
    parser = argparse.ArgumentParser(description="Generate Bladder Cancer Radiotherapy Guide PDF")
    parser.add_argument("-o", "--output", default="Bladder_Radiotherapy_Guide.pdf")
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
