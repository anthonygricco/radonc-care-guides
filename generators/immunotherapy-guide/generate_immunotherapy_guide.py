#!/usr/bin/env python3
"""
Immune Checkpoint Medicines and Radiation — Treatment Guide PDF Generator
Generates a polished patient guide for combined immunotherapy + radiation therapy.
Covers checkpoint inhibitors, the abscopal effect, common combinations, irAEs by organ,
pneumonitis, home management, red flags, and long-term effects.
Customizable: doctor name, institution, contact info.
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
    PageBreak, KeepTogether, HRFlowable, Frame, PageTemplate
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
                        "Immune Checkpoint Medicines and Radiation — Treatment Guide")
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
    story.append(Spacer(1, 1.0 * inch))
    story.append(Paragraph("Immune Checkpoint Medicines and Radiation", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Understanding Your Combined Treatment, Side Effects &amp; Self-Monitoring", ST["cover_sub"]))
    story.append(spacer(40))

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
    story.append(Paragraph("Evidence-based guidance from NCCN (v1.2026 checkpoint toxicity), ASCO, ESMO-ESTRO, and landmark clinical trials",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── SECTION 1: HOW IMMUNOTHERAPY WORKS ──────────────────
    story.append(section("Section 1: How Immunotherapy Works"))
    story.append(body("<b>Immunotherapy is one of the most important advances in cancer treatment in the past decade.</b> "
                      "Unlike chemotherapy, which directly kills cancer cells, immunotherapy works by helping YOUR OWN immune system "
                      "recognize and attack cancer."))
    story.append(spacer(6))

    story.append(sub("Checkpoint Proteins & Cancer's Invisibility Cloak"))
    story.append(body("Your immune system has natural 'off switches' called checkpoint proteins. These prevent your immune system "
                      "from attacking healthy cells. But cancer cells are clever — they exploit these switches to hide, essentially putting "
                      "on an invisibility cloak. <b>Checkpoint inhibitors block these switches, releasing the brakes on your immune system.</b>"))
    story.append(spacer(6))

    story.append(sub("Two Main Types of Checkpoint Inhibitors"))
    story.append(bullet("<b>PD-1/PD-L1 inhibitors:</b> Pembrolizumab (Keytruda), nivolumab (Opdivo), durvalumab (Imfinzi), "
                        "atezolizumab (Tecentriq), cemiplimab (Libtayo), dostarlimab (Jemperli)"))
    story.append(bullet("<b>CTLA-4 inhibitors:</b> Ipilimumab (Yervoy), tremelimumab (Imjudo) \u2014 work earlier in immune activation and tend to have more side effects"))
    story.append(bullet("<b>How they are given:</b> Most are given by IV infusion, and some are also available as an injection under the skin; the same side-effect precautions apply."))
    story.append(spacer(6))

    story.append(callout("<b>Checkpoint inhibitors don't kill cancer directly.</b> They remove the 'invisibility cloak' cancer uses to hide "
                         "from your immune system. Your body's trained immune cells do the actual fighting."))

    story.append(PageBreak())

    # ── SECTION 2: RADIATION + IMMUNOTHERAPY SYNERGY ──────────
    story.append(section("Section 2: Why Radiation & Immunotherapy Work Together"))
    story.append(body("This guide is for checkpoint medicines such as pembrolizumab, nivolumab, durvalumab, "
                      "atezolizumab, cemiplimab, and ipilimumab. Radiation treats a planned area. Checkpoint medicine "
                      "helps immune cells attack cancer."))
    story.append(spacer(6))

    story.append(sub("How the Combination Works (Step by Step)"))
    story.append(numbered(1, "Radiation destroys tumor cells in the radiation field"))
    story.append(numbered(2, "This releases cancer antigens (like fingerprints of the tumor)"))
    story.append(numbered(3, "Your immune system's 'scout cells' (dendritic cells) pick up these antigens"))
    story.append(numbered(4, "T cells are activated and learn to recognize cancer throughout your body"))
    story.append(numbered(5, "Checkpoint inhibitors prevent cancer from suppressing these newly activated T cells"))
    story.append(numbered(6, "Using both has proven benefit for some cancers and stages. In other settings, the "
                             "combination is still being studied."))
    story.append(spacer(6))

    story.append(body("Radiation can sometimes help the immune system recognize cancer better — almost like an in-situ vaccine — "
                      "but true abscopal responses (tumors shrinking outside the radiation field) are uncommon and unpredictable. "
                      "The combination works best when both treatments are given as your oncologist plans."))
    story.append(spacer(6))

    story.append(callout("Shrinkage of tumors outside the radiation area after radiation is uncommon and cannot be promised."))
    story.append(callout("<b>Important note:</b> The PACIFIC-2 trial tested starting durvalumab concurrently with chemoradiation "
                         "(rather than after) and did not establish benefit. Consolidation after chemoradiation remains the standard "
                         "approach for stage III NSCLC."))

    story.append(PageBreak())

    # ── SECTION 3: COMMON COMBINATIONS ──────────────────────
    story.append(section("Section 3: Common Combinations by Cancer Type"))
    story.append(body("Some treatment plans use radiation and checkpoint medicine in the same course or one after the other. "
                      "The table labels each plan as an established or FDA-approved option, a guideline-supported option, "
                      "or research or individualized care. This is not a complete list."))
    story.append(spacer(4))

    combo_data = [
        ["Stage III non-small cell lung cancer", "Durvalumab (Imfinzi)",
         "Established option after chemoradiation if the cancer has not grown; tumor testing matters"],
        ["Limited-stage small cell lung cancer", "Durvalumab (Imfinzi)",
         "Established option after chemoradiation if the cancer has not grown"],
        ["Selected head and neck cancers", "Pembrolizumab (Keytruda)",
         "FDA-approved for selected PD-L1-positive cancers before surgery, with radiation after surgery, and then afterward"],
        ["Selected cervical cancers", "Pembrolizumab (Keytruda)",
         "Established option during and after chemoradiation"],
        ["Melanoma brain metastases", "Ipilimumab + nivolumab",
         "Radiation and checkpoint treatment may both be used; the best timing is individualized"],
        ["Muscle-invasive bladder cancer", "Durvalumab + tremelimumab",
         "Phase II research with bladder radiation; not a routine standard"],
        ["High-risk skin squamous cell cancer", "Cemiplimab (Libtayo)",
         "FDA-approved after surgery and radiation for selected cancers with a high risk of return"],
        ["Locally advanced dMMR/MSI-H rectal cancer", "Dostarlimab (Jemperli)",
         "FDA accelerated approval (Oct 2026) as an immunotherapy-first option for selected biomarker-positive tumors; may allow some patients to avoid chemotherapy, radiation, or surgery with close surveillance"],
    ]
    combo_table = table_simple(
        ["Cancer Type", "Checkpoint Medicine", "When It Is Used"],
        combo_data,
        col_widths=[1.65*inch, 1.55*inch, 3.5*inch],
    )
    combo_table.setStyle(TableStyle([
        ("TOPPADDING",    (0, 1), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
    ]))
    story.append(combo_table)
    story.append(spacer(4))

    story.append(body("For many people with unresectable stage III non-small cell lung cancer, durvalumab may be offered "
                      "after chemoradiation if the cancer has not grown. Tumor testing matters. Some cancers with specific "
                      "EGFR changes have a different approved medicine option after chemoradiation. Ask your care team which "
                      "option fits your cancer."))
    story.append(callout("<b>Evidence note:</b> Large studies support the established uses above. PACIFIC reported 5-year "
                         "overall survival of 42.9% with durvalumab versus 33.4% without it. KEYNOTE-689 reported 36-month "
                         "event-free survival of 57.6% versus 46.4% among all study participants. C-POST reported 2-year "
                         "disease-free survival of 87% versus 64%. These results describe groups and cannot predict what "
                         "will happen for one person."))

    story.append(callout("<b>Ask your radiation oncologist which combination is being used for YOUR specific cancer</b> and why this "
                         "specific timing was chosen. Every cancer and every patient is different."))

    story.append(PageBreak())

    # ── SECTION 4: SIDE EFFECTS OVERVIEW ────────────────────
    story.append(section("Section 4: Side Effects — What to Expect"))
    story.append(body("<b>Because immunotherapy activates your immune system broadly,</b> it can cause inflammation in virtually any organ. "
                      "These are called <b>immune side effects</b>. Most are manageable when caught early."))
    story.append(spacer(6))

    story.append(sub("What to Know"))
    story.append(body("Immune side effects can affect almost any organ and can start during treatment or after it ends. "
                      "Your risk and timing depend on the exact medicine, drug combination, cancer, radiation area, and prior "
                      "treatment. Most people do not develop a severe immune side effect, but rare problems can become serious "
                      "quickly. Ask your care team about your personal risk and report new symptoms early."))

    story.append(PageBreak())

    # ── SECTION 5: PNEUMONITIS ──────────────────────────────
    story.append(section("Section 5: Pneumonitis — The Critical Side Effect"))
    story.append(body("Pneumonitis is one important risk when checkpoint treatment is used with chest radiation. Radiation "
                      "and checkpoint medicine can both cause lung inflammation, and the causes may overlap. Infection, a blood "
                      "clot, cancer growth, aspiration, and heart problems can cause similar symptoms. Scan patterns and timing "
                      "may give clues, but they cannot prove the cause. Do not try to diagnose or treat this at home. Call 911 "
                      "or go to the emergency department now for chest pain or severe trouble breathing. Call your oncology "
                      "team the same day for a new or worsening cough, mild-to-moderate shortness of breath, fever (go to the "
                      "ER now if on chemotherapy with low white blood cell counts, chills, or feeling very ill), or a new low "
                      "oxygen reading. Ask your care team what evaluation and treatment you need."))
    story.append(spacer(8))

    story.append(sub("How Common Is Lung Inflammation?"))
    story.append(body("When checkpoint medicine follows chest chemoradiation (as in the PACIFIC lung cancer study), about "
                      "1 in 3 patients develop some lung inflammation; most cases are treatable, and severe cases are "
                      "uncommon when symptoms are reported early."))
    story.append(spacer(6))

    story.append(sub("Symptoms to Watch"))
    story.append(bullet("New persistent cough (not related to cold/infection)"))
    story.append(bullet("Worsening shortness of breath"))
    story.append(bullet("Chest pain when breathing"))
    story.append(bullet("Fever with respiratory symptoms"))
    story.append(spacer(6))

    story.append(callout("<b>Report ANY new respiratory symptoms to your care team immediately.</b> Early detection of pneumonitis "
                         "allows early treatment and better outcomes. Do not wait."))
    story.append(spacer(6))

    story.append(sub("Radiation Recall Pneumonitis"))
    story.append(body("Rarely, a medicine can trigger inflammation in an area treated with radiation months or years earlier. "
                      "This is called radiation recall. It can look like infection, treatment injury, or cancer on a scan, so your "
                      "care team must evaluate it. Tell every clinician where and when you received radiation."))

    story.append(PageBreak())

    # ── SECTION 6: MANAGING SIDE EFFECTS AT HOME ─────────────
    story.append(section("Section 6: Managing Side Effects at Home"))

    story.append(sub("Skin (Rash, Itching, Dermatitis)"))
    story.append(body("A rash only in the radiation area may be a radiation skin reaction. A rash elsewhere may be an immune "
                      "side effect or another problem. Show every new rash to your care team. Ask your care team which moisturizer, "
                      "cream, or medicine is safe and where to use it. Call 911 or go to the emergency department now for "
                      "facial, lip, or throat swelling, or widespread blistering, peeling skin, or painful mouth/eye sores with "
                      "fever. Call your oncology team the same day for a fast-spreading rash, skin pain, new blisters, or a "
                      "rash on the palms or soles."))
    story.append(spacer(6))

    story.append(sub("Gastrointestinal (Diarrhea, Colitis)"))
    story.append(body("Call your oncology team the same day for new diarrhea or more bowel movements than usual. Tell them how "
                      "many bowel movements you are having above your normal number and whether you have pain, fever, blood, mucus, "
                      "dizziness, vomiting, or trouble drinking. Do not start loperamide, probiotics, steroids, or another diarrhea "
                      "medicine unless your care team says it is safe. Ask your care team how to manage the diarrhea."))
    story.append(spacer(6))

    story.append(sub("Thyroid Dysfunction"))
    story.append(bullet("A thyroid problem can be a lasting immune side effect"))
    story.append(bullet("Often starts as hyperthyroidism (fatigue, palpitations, weight loss) and later transitions to hypothyroidism (fatigue, weight gain, cold intolerance)"))
    story.append(bullet("Symptoms: fatigue, weight changes, cold/heat intolerance, mood changes, constipation (hypo)"))
    story.append(bullet("Usually does NOT require stopping immunotherapy"))
    story.append(spacer(6))

    story.append(sub("Liver (Hepatitis)"))
    story.append(bullet("May have no symptoms \u2014 often detected on routine blood work"))
    story.append(bullet("Symptoms if present: jaundice (yellow skin/eyes), dark urine, right-sided abdominal pain, fatigue"))
    story.append(spacer(6))

    story.append(sub("Adrenal Insufficiency (Hypophysitis/Adrenalitis)"))
    story.append(bullet("Fatigue, low blood pressure, salt craving, dizziness, fainting"))
    story.append(body("Thyroid, liver, pituitary, and adrenal problems need blood tests and an individual treatment plan. Do not "
                      "start, stop, or change a steroid, thyroid medicine, or supplement on your own. Ask your care team what treatment "
                      "and follow-up you need. If you have confirmed adrenal insufficiency, ask for written sick-day instructions, an "
                      "emergency plan, and a medical alert card or bracelet. Go to the emergency department for fainting, confusion, "
                      "severe weakness, repeated vomiting, severe belly pain, or if you cannot keep your replacement medicine down."))
    story.append(spacer(6))

    story.append(sub("Heart, Muscle &amp; Nerve Overlap Syndrome (Emergency)"))
    story.append(body("<b>2026 FDA class warning \u2014 Myocarditis-Myositis-Myasthenia Gravis Overlap Syndrome:</b> "
                      "Rarely, checkpoint medicines can cause serious, overlapping inflammation of the heart muscle "
                      "(myocarditis), skeletal muscles (myositis), and nerve-muscle junction (myasthenia gravis). "
                      "This syndrome can worsen quickly and is a medical emergency. <b>Call 911 or go to the emergency "
                      "department now</b> for chest pain, irregular or racing heartbeat, severe muscle pain or weakness, "
                      "drooping eyelids, double vision, or trouble breathing, speaking, or swallowing."))

    story.append(PageBreak())

    # ── SECTION 7: THE STEROID QUESTION ─────────────────────
    story.append(section("Section 7: The Steroid Question"))
    story.append(body("<b>You may worry that steroids used to treat side effects could reduce the effectiveness of your immunotherapy.</b> "
                      "Here's what the evidence says."))
    story.append(spacer(6))

    story.append(sub("Steroids for Managing Immune Side Effects"))
    story.append(body("Steroids are used to treat many immune side effects. Starting them promptly when your care team recommends "
                      "them is often safer than waiting. An immune side effect does not show whether your cancer is responding. Report "
                      "possible side effects right away and accept treatment when your care team recommends it. Some immune side effects "
                      "need steroids, while some hormone problems need replacement medicine instead. Treatment and taper length depend "
                      "on the organ involved, how serious the problem is, and how it responds. Ask your care team about your plan."))
    story.append(spacer(6))

    story.append(sub("Baseline Steroids (Before Starting Checkpoint Treatment)"))
    story.append(body("Steroids can affect treatment in different ways depending on why you need them and your overall health. Tell "
                      "your oncology team about any steroid medicine before starting checkpoint treatment. Ask how it may affect your plan."))
    story.append(spacer(6))

    story.append(sub("If You Are Prescribed Steroids"))
    story.append(body("If you are prescribed steroids, follow your care team's written plan. <b>Never stop steroids abruptly.</b> "
                      "Ask your care team what symptoms to report and how your plan may change."))
    story.append(spacer(6))

    story.append(callout("<b>Don't be afraid of steroids for side effect management.</b> Controlling an immune side effect is more important than "
                         "the theoretical concern about immunosuppression. Trust your care team's judgment."))

    story.append(PageBreak())

    # ── SECTION 8: LONG-TERM & LATE-ONSET EFFECTS ─────────
    story.append(section("Section 8: Long-Term & Late-Onset Effects"))
    story.append(body("<b>Side effects can appear months or even years after your LAST dose of immunotherapy.</b> This can happen with checkpoint treatment "
                      "and requires ongoing vigilance. Your immune system has been 'trained' by the treatment."))
    story.append(spacer(6))

    story.append(sub("Late Immune Side Effects"))
    story.append(bullet("Immune side effects can start or continue after treatment ends\u2014even months or years later. Keep checkpoint "
                        "treatment on your medical history and report new, unexplained symptoms."))
    story.append(bullet("Most common delayed: joint pain/arthralgia, colitis, rash, pneumonitis"))
    story.append(bullet("Some immune side effects continue after treatment stops and may require ongoing care"))
    story.append(spacer(6))

    story.append(sub("Long-Term Endocrine Effects"))
    story.append(bullet("<b>Hypothyroidism:</b> Thyroid inflammation from checkpoint treatment often progresses to long-term hypothyroidism; your care team will decide if long-term thyroid hormone replacement is needed"))
    story.append(bullet("<b>Adrenal insufficiency:</b> Pituitary or adrenal inflammation can persist and may require long-term hormone replacement; your care team will guide your plan"))
    story.append(bullet("<b>Pituitary dysfunction:</b> May persist and require tailored hormone replacement; follow your care team\u2019s lab and medicine plan"))
    story.append(spacer(6))

    story.append(sub("What If I Had a Side Effect \u2014 Can I Restart Checkpoint Treatment?"))
    story.append(body("Restarting checkpoint treatment after an immune side effect is an individual decision. Some patients "
                      "have the same immune side effect return, or develop a different immune side effect, if treatment is "
                      "restarted. Your care team will consider the organ involved, how serious the problem was, whether it "
                      "recovered, what treatment was needed, other cancer choices, the expected benefit, and your goals. A low "
                      "grade number does not always mean restarting is safe. Some hormone problems that are controlled with "
                      "replacement medicine are an important exception."))
    story.append(spacer(6))

    story.append(sub("Follow-Up After Checkpoint Treatment"))
    story.append(body("There is no single visit or blood-test schedule for everyone after checkpoint treatment. Your plan depends "
                      "on the medicine, cancer follow-up, immune side effects, hormone treatment, and other health needs. Keep a record "
                      "of the checkpoint medicine and last treatment date. Ask your care team for your personal follow-up schedule, and "
                      "report new symptoms even between visits or years later."))
    story.append(spacer(6))

    story.append(callout("<b>Even after immunotherapy stops, continue reporting new symptoms to your care team indefinitely.</b> "
                         "Late immune side effects are treatable when caught early."))

    story.append(PageBreak())

    # ── SECTION 9: RED FLAGS ────────────────────────────────
    story.append(section("Section 9: Red Flags \u2014 When to Call 911, Go to the ER, or Call Us"))
    _phone_inline = esc("phone") if cfg.get("phone") else "___________________________"
    story.append(body("<b>Call 911 or go to the emergency department now</b> for severe trouble breathing, chest pain, "
                      "irregular or racing heartbeat, fainting, confusion, seizure, loss of consciousness, facial/lip/throat "
                      "swelling, widespread skin blistering or peeling with mouth/eye sores or fever, severe muscle "
                      "pain or new/worsening weakness, drooping eyelids, double vision, trouble speaking or swallowing, "
                      "repeated vomiting, severe belly pain, or vomiting with deep or fast breathing. "
                      "<b>Call your oncology team the same day</b> for a fever of 100.4\u00b0F (38.0\u00b0C) or higher even "
                      "without chills (go to the ER now if you are also on chemotherapy with known or possible low white "
                      "blood cell counts, shaking chills, or feeling very ill), new diarrhea, cough, mild-to-moderate shortness "
                      "of breath, rash or localized blisters/mouth sores, severe fatigue, dizziness, unusual headache, vision "
                      "change, extreme thirst, frequent urination, yellow skin or eyes, dark urine, or much less urine than usual. "
                      f"Your care team phone: {_phone_inline}. Ask your care team which number to use."))
    story.append(spacer(6))

    red_flags = [
        ["Chest pain, racing/irregular heartbeat, severe trouble breathing, or fainting",
         "Possible heart inflammation (myocarditis), severe pneumonitis, blood clot, or adrenal crisis",
         "Call 911"],
        ["Severe muscle pain or weakness, drooping eyelids, double vision, or trouble speaking/swallowing",
         "Possible myocarditis-myositis-myasthenia gravis overlap syndrome (2026 FDA class warning)",
         "Call 911 / Go to ER now"],
        ["Confusion, seizure, loss of consciousness, or vomiting with deep/fast breathing",
         "Possible brain inflammation, adrenal crisis, or diabetic ketoacidosis (DKA)",
         "Call 911 / Go to ER now"],
        ["Severe belly pain, repeated vomiting, or inability to keep fluids or steroids down",
         "Possible severe colitis, bowel injury, or adrenal crisis",
         "Go to ER now"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher (even without chills)",
         "Possible infection or immune reaction (urgent if also receiving chemotherapy)",
         "Go to ER now if on chemo with low counts, chills, or very ill; otherwise call clinic same day"],
        ["New or worsening cough, shortness of breath, or low oxygen reading",
         "Possible pneumonitis (lung inflammation) or infection",
         "Call clinic same day / Call 911 if severe"],
        ["New diarrhea, more bowel movements than usual, or blood/mucus in stool",
         "Possible immune colitis (do not self-start loperamide without asking)",
         "Call clinic same day / Go to ER if severe pain or dizziness"],
        ["Fast-spreading rash, skin pain, blisters, peeling, mouth/eye sores, or facial swelling",
         "Possible serious immune skin reaction",
         "Go to ER now if blisters, facial swelling, or trouble breathing / Call clinic same day"],
        ["Yellow skin or eyes, dark urine, extreme thirst, frequent urination, or severe headache/vision change",
         "Possible liver, diabetes/DKA, or pituitary inflammation",
         "Call clinic same day / Go to ER if severe"],
    ]
    story.append(table_red_flag(
        ["Symptom", "Why It Matters", "Action"],
        red_flags,
        col_widths=[2.2*inch, 2.5*inch, 2.0*inch],
    ))
    story.append(spacer(8))

    story.append(bold("<b>IMPORTANT:</b> Tell any ER or urgent-care clinician that you are receiving (or recently received) "
                      "immunotherapy. This information is critical for your emergency care."))

    story.append(PageBreak())

    # ── SECTION 10: PRODUCTS & RESOURCES ────────────────────
    story.append(section("Section 10: Safety & Resources"))
    story.append(body("Keep a thermometer, a current medicine list, your checkpoint treatment information, and daytime and after-hours "
                      "oncology phone numbers available. Ask your care team before using a cream, antihistamine, diarrhea medicine, "
                      "probiotic, vitamin, herb, or supplement. Product prices and insurance coverage change; ask a pharmacist or "
                      "financial navigator for help."))
    story.append(spacer(6))
    story.append(body("Carry a wallet card with the name of your checkpoint medicine, the date of your last treatment, your oncology "
                      "contacts, past immune side effects, current steroid or hormone medicines, and where and when you received "
                      "radiation. Show it whenever you receive urgent or emergency care."))
    story.append(spacer(6))

    story.append(PageBreak())

    # ── CONTACT INFORMATION ─────────────────────────────────
    story.append(hr())
    story.append(spacer(8))
    story.append(Paragraph("<b>Contact Information</b>", ST["section_title"]))
    if cfg.get("doctor_name"):
        story.append(body(esc("doctor_name")))
    if cfg.get("specialty"):
        story.append(body(esc("specialty")))
    if cfg.get("institution"):
        story.append(body(esc("institution")))
    if cfg.get("locations"):
        story.append(body(esc("locations")))
    story.append(spacer(4))
    if cfg.get("address_1"):
        story.append(body(esc("address_1")))
    if cfg.get("address_2"):
        story.append(body(esc("address_2")))
    story.append(spacer(4))
    if cfg.get("phone"):
        story.append(body(f"<b>Phone:</b> {esc('phone')}"))
    else:
        story.append(body("<b>Your care team phone:</b> ___________________________"))
    story.append(spacer(6))
    story.append(bold("If you are experiencing a life-threatening emergency, call 911."))
    story.append(spacer(12))

    story.append(callout("<b>Your care team is monitoring you closely.</b> Stay vigilant, report symptoms early, and know "
                         "that many immune side effects are manageable when caught quickly."))
    story.append(spacer(18))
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
    story.extend(build_journal_story(journal_config_for_guide("immunotherapy")))

    # ── Build PDF ───────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,
        bottomMargin=MARGIN_B,
        title="Immune Checkpoint Medicines and Radiation \u2014 Treatment Guide",
        author=cfg["doctor_name"],
        subject="Patient Supportive Care Guide",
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
    parser = argparse.ArgumentParser(description="Generate Immune Checkpoint Medicines and Radiation Guide PDF")
    parser.add_argument("-o", "--output", default="Immunotherapy_RT_Guide.pdf")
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
