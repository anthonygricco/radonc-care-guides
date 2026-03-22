#!/usr/bin/env python3
"""
Immunotherapy & Radiation Therapy — Combined Treatment Guide PDF Generator
Generates a polished patient guide for combined immunotherapy + radiation therapy.
Covers checkpoint inhibitors, the abscopal effect, common combinations, irAEs by organ,
pneumonitis, home management, red flags, and long-term effects.
Customizable: doctor name, institution, contact info.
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
                        "Immunotherapy & Radiation Therapy — Combined Treatment Guide")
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
    story.append(Paragraph("Immunotherapy & Radiation Therapy", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Understanding Your Combined Treatment, Side Effects & Self-Monitoring", ST["cover_sub"]))
    story.append(spacer(40))

    if cfg["patient_name"]:
        story.append(Paragraph(f"Prepared for: <b>{cfg['patient_name']}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    story.append(Paragraph(cfg["doctor_name"], ST["cover_author"]))
    story.append(Paragraph(cfg["specialty"], ST["cover_author"]))
    story.append(Paragraph(f"{cfg['institution']}" + (f" — {cfg['locations']}" if cfg.get('locations') else ""), ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {cfg['version']}  |  {cfg['version_date']}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based guidance from NCCN (v1.2026 ICI toxicity), ASCO (2021 irAE update), PACIFIC, ADRIATIC, KEYNOTE trials, and MSK",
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
                        "atezolizumab (Tecentriq), cemiplimab (Libtayo)"))
    story.append(bullet("<b>CTLA-4 inhibitors:</b> Ipilimumab (Yervoy) — works earlier in immune activation, tends to have more side effects"))
    story.append(spacer(6))

    story.append(callout("<b>Checkpoint inhibitors don't kill cancer directly.</b> They remove the 'invisibility cloak' cancer uses to hide "
                         "from your immune system. Your body's trained immune cells do the actual fighting."))

    story.append(PageBreak())

    # ── SECTION 2: RADIATION + IMMUNOTHERAPY SYNERGY ──────────
    story.append(section("Section 2: Why Radiation & Immunotherapy Work Together"))
    story.append(body("<b>The abscopal effect:</b> Radiation kills cancer in a specific area, but also releases cancer 'fingerprints' "
                      "(antigens) that prime your immune system to recognize cancer cells EVERYWHERE in your body."))
    story.append(spacer(6))

    story.append(sub("How the Combination Works (Step by Step)"))
    story.append(numbered(1, "Radiation destroys tumor cells in the radiation field"))
    story.append(numbered(2, "This releases cancer antigens (like fingerprints of the tumor)"))
    story.append(numbered(3, "Your immune system's 'scout cells' (dendritic cells) pick up these antigens"))
    story.append(numbered(4, "T cells are activated and learn to recognize cancer throughout your body"))
    story.append(numbered(5, "Checkpoint inhibitors prevent cancer from suppressing these newly activated T cells"))
    story.append(numbered(6, "The combination creates a body-wide anti-cancer immune response"))
    story.append(spacer(6))

    story.append(body("Radiation can sometimes help the immune system recognize cancer better — almost like an in-situ vaccine — "
                      "but true abscopal responses (tumors shrinking outside the radiation field) are uncommon and unpredictable. "
                      "The combination works best when both treatments are given as your oncologist plans."))
    story.append(spacer(6))

    story.append(callout("<b>Combining radiation with immunotherapy is increasingly the standard of care</b> across many cancers. "
                         "The two treatments amplify each other, leading to better outcomes than either alone."))
    story.append(callout("<b>Important note:</b> The PACIFIC-2 trial tested starting durvalumab concurrently with chemoradiation "
                         "(rather than after) and did not establish benefit. Consolidation after chemoradiation remains the standard "
                         "approach for stage III NSCLC."))

    story.append(PageBreak())

    # ── SECTION 3: COMMON COMBINATIONS ──────────────────────
    story.append(section("Section 3: Common Combinations by Cancer Type"))
    story.append(body("Different cancers use different checkpoint inhibitors at different times. Here are the most common combinations:"))
    story.append(spacer(6))

    combo_data = [
        ["Stage III NSCLC", "Durvalumab (Imfinzi)", "Consolidation after chemoradiotherapy", "PACIFIC: 5-yr OS 42.9% vs 33.4%"],
        ["Limited SCLC", "Durvalumab (Imfinzi)", "Consolidation after cCRT (no progression)", "ADRIATIC: median OS 55.9 vs 33.4 mo"],
        ["H&N SCC (PD-L1 CPS≥1)", "Pembrolizumab (Keytruda)", "Before, during, after surgery/RT", "KEYNOTE-689 (1st interim): 36-mo EFS 57.6% vs 46.4% (HR 0.73)"],
        ["Cervical (III-IVA)", "Pembrolizumab (Keytruda)", "During & after chemoRT", "KEYNOTE-A18: 3-yr OS 82.6% vs 74.8%"],
        ["Melanoma brain mets", "Ipi + Nivo", "With stereotactic radiosurgery", "Retrospective data: 1-yr LC ~92% vs 64% (no phase III yet)"],
        ["Muscle-invasive bladder", "Durvalumab + tremelimumab", "With radiotherapy", "IMMUNOPRESERVE (phase II): 2-yr bladder-intact DFS 65%"],
        ["High-risk skin SCC", "Cemiplimab (Libtayo)", "Adjuvant after surgery + RT (high recurrence risk)", "C-POST: 2-yr DFS 87% vs 64% (FDA approved Oct 2025)"],
    ]
    story.append(table_simple(
        ["Cancer Type", "Immunotherapy Drug", "How Combined", "Key Trial Data"],
        combo_data,
        col_widths=[1.3*inch, 1.7*inch, 1.9*inch, 1.6*inch],
    ))
    story.append(spacer(8))

    story.append(callout("<b>Ask your radiation oncologist which combination is being used for YOUR specific cancer</b> and why this "
                         "specific timing was chosen. Every cancer and every patient is different."))

    story.append(PageBreak())

    # ── SECTION 4: SIDE EFFECTS OVERVIEW ────────────────────
    story.append(section("Section 4: Side Effects — What to Expect"))
    story.append(body("<b>Because immunotherapy activates your immune system broadly,</b> it can cause inflammation in virtually any organ. "
                      "These are called <b>immune-related adverse events (irAEs)</b>. The good news: most are manageable when caught early."))
    story.append(spacer(6))

    story.append(sub("The Numbers"))
    story.append(bullet("Immune side effects of some kind are common; severity depends on the specific drugs used"))
    story.append(bullet("Severe events (Grade 3-4) are less common with single-agent PD-1/PD-L1 inhibitors"))
    story.append(bullet("Higher rates with combination IO (ipilimumab + nivolumab) or CTLA-4-containing regimens"))
    story.append(bullet("Most irAEs appear within 3-6 months, but can occur at ANY time — even months after stopping treatment"))
    story.append(spacer(6))

    story.append(sub("By Organ System"))
    organ_data = [
        ["Thyroid", "Hypo/hyperthyroidism", "32-40%", "4-10 weeks"],
        ["Skin", "Rash, itching, vitiligo", "20-30%", "2-6 weeks"],
        ["Gastrointestinal", "Diarrhea, colitis", "10-30%", "6-12 weeks"],
        ["Lung", "Pneumonitis (see Section 5)", "10-20%", "2-6 months"],
        ["Liver", "Hepatitis", "5-10%", "6-14 weeks"],
        ["Kidney", "Nephritis", "10-15%", "Variable"],
        ["Endocrine", "Adrenal insufficiency, pituitary", "5-10%", "Variable"],
        ["Heart", "Myocarditis", "1-5%", "2-8 weeks"],
        ["Nervous system", "Neuropathy, encephalitis", "1-5%", "Variable"],
    ]
    story.append(table_green(
        ["Organ System", "Common Side Effect", "Prevalence", "Typical Onset"],
        organ_data,
        col_widths=[1.4*inch, 2.0*inch, 1.2*inch, 1.4*inch],
    ))

    story.append(PageBreak())

    # ── SECTION 5: PNEUMONITIS ──────────────────────────────
    story.append(section("Section 5: Pneumonitis — The Critical Side Effect"))
    story.append(body("<b>This is THE most important side effect to understand when combining radiation and immunotherapy,</b> "
                      "especially for lung and chest cancers. Both radiation AND immunotherapy can cause lung inflammation. When combined, "
                      "the risk is additive."))
    story.append(spacer(6))

    story.append(sub("How to Tell Them Apart"))
    pn_data = [
        ["Onset", "1-3 months post-RT", "Unpredictable, any time"],
        ["Location on imaging", "Confined to radiation field, sharp borders", "Bilateral, multiple lobes, blurry borders"],
        ["Severity range", "Usually mild-moderate", "Can be severe"],
        ["Primary treatment", "Steroids, observation", "Hold IO + high-dose steroids"],
    ]
    story.append(table_simple(
        ["Feature", "Radiation Pneumonitis", "Immunotherapy Pneumonitis"],
        pn_data,
        col_widths=[1.5*inch, 2.0*inch, 2.0*inch],
    ))
    story.append(spacer(8))

    story.append(sub("PACIFIC Trial Data (Durvalumab + Chemoradiation)"))
    story.append(bullet("Any-grade pneumonitis/radiation pneumonitis: 33.9% (durvalumab) vs 24.8% (placebo)"))
    story.append(bullet("Grade ≥2 symptomatic pneumonitis: 19.8% vs 14.1% — the more clinically relevant number"))
    story.append(bullet("Grade 3-4 severe: only 3.4% vs 2.6% — rare"))
    story.append(bullet("<b>Critical finding:</b> Grade 2+ pneumonitis did NOT compromise survival benefit"))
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
    story.append(body("A reaction called <b>radiation recall</b> can occur when immunotherapy 'reactivates' inflammation in areas "
                      "previously treated with radiation — sometimes months or even years later. In a retrospective study of "
                      "80 previously irradiated lung cancer patients who received PD-1/PD-L1 inhibitors, radiation recall "
                      "pneumonitis occurred in <b>18.8%</b> (15/80)."))
    story.append(bullet("<b>Key concern:</b> On imaging, radiation recall can look like cancer recurrence — in one study, 53% of cases "
                        "were initially misdiagnosed"))
    story.append(bullet("If you develop new cough or shortness of breath after starting IO, tell your team about your prior radiation history"))
    story.append(bullet("Your radiation oncologist can help distinguish recall from true recurrence based on the imaging pattern"))

    story.append(PageBreak())

    # ── SECTION 6: MANAGING SIDE EFFECTS AT HOME ─────────────
    story.append(section("Section 6: Managing Side Effects at Home"))

    story.append(sub("Skin (Rash, Itching, Dermatitis)"))
    story.append(bullet("<b>Mild:</b> moisturizers (CeraVe, Cetaphil), avoid irritants, oatmeal baths, OTC hydrocortisone cream (1%)"))
    story.append(bullet("<b>Moderate:</b> prescription topical steroids, oral antihistamines (cetirizine, fexofenadine)"))
    story.append(bullet("<b>Call if:</b> rapidly spreading rash, blistering, signs of infection (warmth, pus, increasing redness)"))
    story.append(spacer(6))

    story.append(sub("Gastrointestinal (Diarrhea, Colitis)"))
    story.append(bullet("<b>Mild (<4 stools/day):</b> hydration, low-residue diet, loperamide (Imodium) if no blood"))
    story.append(bullet("<b>Moderate (4-6/day):</b> call your team — you may need prednisone, IO may be held temporarily"))
    story.append(bullet("<b>Call immediately:</b> blood in stool, severe abdominal pain, fever, dehydration"))
    story.append(spacer(6))

    story.append(sub("Thyroid Dysfunction"))
    story.append(bullet("Most common lasting irAE (32-40% of patients)"))
    story.append(bullet("Often starts as hyperthyroidism (fatigue, palpitations, weight loss) → transitions to hypothyroidism (fatigue, weight gain, cold intolerance)"))
    story.append(bullet("Symptoms: fatigue, weight changes, cold/heat intolerance, mood changes, constipation (hypo)"))
    story.append(bullet("Treatment: levothyroxine replacement — often <b>lifelong</b>"))
    story.append(bullet("Usually does NOT require stopping immunotherapy"))
    story.append(spacer(6))

    story.append(sub("Liver (Hepatitis)"))
    story.append(bullet("May have no symptoms — often detected on routine blood work"))
    story.append(bullet("Symptoms if present: jaundice (yellow skin/eyes), dark urine, right-sided abdominal pain, fatigue"))
    story.append(bullet("Treatment: hold IO + steroids if Grade 2+"))
    story.append(spacer(6))

    story.append(sub("Adrenal Insufficiency (Hypophysitis/Adrenalitis)"))
    story.append(bullet("Fatigue, low blood pressure, salt craving, dizziness, syncope"))
    story.append(bullet("Treatment: hydrocortisone replacement — often <b>lifelong</b>"))
    story.append(bullet("<b>CRITICAL:</b> NEVER skip doses — can cause life-threatening adrenal crisis"))
    story.append(bullet("Call if: severe dizziness, chest pain, confusion — go to ER"))

    story.append(PageBreak())

    # ── SECTION 7: THE STEROID QUESTION ─────────────────────
    story.append(section("Section 7: The Steroid Question"))
    story.append(body("<b>You may worry that steroids used to treat side effects could reduce the effectiveness of your immunotherapy.</b> "
                      "Here's what the evidence says."))
    story.append(spacer(6))

    story.append(sub("Steroids for Managing irAEs (After IO Has Started)"))
    story.append(body("Prednisone and related steroids are the standard treatment for many immune side effects. Starting them promptly "
                      "when your team recommends them is often safer than waiting. Developing an irAE may actually indicate your immune "
                      "system is responding to treatment. <b>Controlling a severe side effect is more important than the theoretical "
                      "concern about immunosuppression.</b> Steroids still require monitoring and are usually tapered slowly over "
                      "4–6 weeks or longer."))
    story.append(spacer(6))

    story.append(sub("Baseline Steroids (Before Starting IO)"))
    story.append(body("High-dose steroids (>10 mg prednisone) BEFORE starting immunotherapy may be associated with worse outcomes. "
                      "Discuss with your oncologist if you need steroids before starting IO."))
    story.append(spacer(6))

    story.append(sub("Prednisone Taper Protocol"))
    story.append(body("If you're prescribed steroids for an irAE, follow your taper schedule exactly. NEVER stop abruptly — this can cause "
                      "adrenal crisis. Your care team will provide a written schedule."))
    story.append(spacer(6))

    story.append(callout("<b>Don't be afraid of steroids for side effect management.</b> Controlling an irAE is more important than "
                         "the theoretical concern about immunosuppression. Trust your care team's judgment."))

    story.append(PageBreak())

    # ── SECTION 8: LONG-TERM & LATE-ONSET EFFECTS ─────────
    story.append(section("Section 8: Long-Term & Late-Onset Effects"))
    story.append(body("<b>Side effects can appear months or even a year after your LAST dose of immunotherapy.</b> This is unique to IO "
                      "and requires ongoing vigilance. Your immune system has been 'trained' by the treatment."))
    story.append(spacer(6))

    story.append(sub("Late Immune-Related Adverse Events"))
    story.append(bullet("Late irAEs are more common than many patients expect: a 2025 cohort found hospitalized irAEs presenting "
                        "6–12 months after first ICI exposure in 14.7%, and >1 year in 10.8%"))
    story.append(bullet("Most common delayed: joint pain/arthralgia, colitis, rash, pneumonitis"))
    story.append(bullet("Chronic irAEs persisting >3 months after stopping treatment are also common and may require ongoing management"))
    story.append(spacer(6))

    story.append(sub("Permanent Endocrine Effects"))
    story.append(bullet("<b>Hypothyroidism:</b> ICI thyroiditis often progresses to long-term hypothyroidism requiring lifelong levothyroxine replacement"))
    story.append(bullet("<b>Adrenal insufficiency:</b> Hypophysitis-related ACTH deficiency is often persistent and may require long-term hydrocortisone replacement"))
    story.append(bullet("<b>Pituitary dysfunction:</b> Often persistent; may require multiple hormone replacements (thyroid, cortisol, growth hormone)"))
    story.append(spacer(6))

    story.append(sub("What If I Had a Side Effect — Can I Restart IO?"))
    story.append(body("If immunotherapy was stopped due to a side effect, your oncologist may consider restarting it. Here's what the data shows:"))
    story.append(bullet("In the largest updated cohort, <b>31.8%</b> experienced recurrence of the same irAE after rechallenge"))
    story.append(bullet("Some patients develop a different irAE than the original one"))
    story.append(bullet("Rechallenge is generally considered safe after mild-moderate (Grade 1-2) irAEs"))
    story.append(bullet("<b>Usually NOT restarted</b> after cardiac (myocarditis), severe neurologic, or any Grade 4 irAE"))
    story.append(bullet("If restarted, side effects tend to appear sooner — your team will monitor you closely"))
    story.append(spacer(6))

    story.append(sub("Monitoring Schedule Post-IO"))
    story.append(bullet("First 3 months: monthly visits + labs"))
    story.append(bullet("Months 3-12: every 3 months (TSH, liver tests, creatinine, glucose)"))
    story.append(bullet("Year 1-2+: every 6 months, <b>lifelong thyroid monitoring</b>"))
    story.append(spacer(6))

    story.append(callout("<b>Even after immunotherapy stops, continue reporting new symptoms to your care team indefinitely.</b> "
                         "Late irAEs are treatable when caught early."))

    story.append(PageBreak())

    # ── SECTION 9: RED FLAGS ────────────────────────────────
    story.append(section("Section 9: Red Flags — When to Call Immediately"))
    story.append(body("These symptoms require urgent evaluation. If you're unsure, call. It's always better to check than to miss something serious."))
    story.append(spacer(6))

    red_flag_data = [
        ["New persistent cough or worsening SOB", "Possible pneumonitis; needs imaging"],
        ["Diarrhea >4 episodes/day or blood in stool", "Possible colitis; may need steroids/IO hold"],
        ["Jaundice (yellow skin/eyes) or dark urine", "Possible hepatitis; needs urgent labs"],
        ["Severe fatigue + dizziness + low BP", "Possible adrenal crisis; seek emergency care"],
        ["New chest pain, palpitations, fainting,\nor new profound muscle weakness", "Possible myocarditis/myositis overlap (mortality 30–50%); needs URGENT ECG + troponin + CK"],
        ["Severe headache + vision changes + fever", "Possible hypophysitis; needs MRI + hormone panel"],
        ["Rapidly spreading rash or blistering", "Possible severe dermatologic reaction; needs evaluation"],
        ["New weakness or numbness (limbs/face)", "Possible neurologic irAE; needs assessment"],
        ["Fever >100.4°F with chills", "Infection or inflammatory irAE; needs evaluation"],
        ["Confusion, seizures, or loss of consciousness", "EMERGENCY — go to ER immediately"],
    ]
    story.append(table_red_flag(
        ["Warning Sign", "What It May Mean"],
        red_flag_data,
        col_widths=[2.6*inch, 2.9*inch],
    ))
    story.append(spacer(8))

    story.append(callout("<b>When in doubt, CALL.</b> It's always better to report a symptom that turns out to be nothing than to miss "
                         "an irAE that needs treatment."))
    story.append(bold("<b>IMPORTANT:</b> Tell any ER or urgent-care clinician that you are receiving (or recently received) "
                      "immunotherapy. This information is critical for your emergency care."))

    story.append(PageBreak())

    # ── SECTION 10: PRODUCTS & RESOURCES ────────────────────
    story.append(section("Section 10: Recommended Products & Resources"))
    story.append(body("These products may help manage side effects. Most are over-the-counter; some may be covered by insurance."))
    story.append(spacer(6))

    products_data = [
        ["Skin care", "Fragrance-free moisturizer (CeraVe, Cetaphil)", "~$12-16"],
        ["Skin care", "OTC hydrocortisone cream (1%)", "~$8"],
        ["Skin care", "Oatmeal bath (Aveeno Oatmeal Bath)", "~$8"],
        ["GI", "Loperamide (Imodium)", "~$10"],
        ["GI", "Probiotics (if diarrhea)", "~$15-25"],
        ["Thyroid", "Levothyroxine (generic, if prescribed)", "~$10-20/month"],
        ["Monitoring", "Digital thermometer", "~$10"],
        ["Monitoring", "Home blood pressure monitor", "~$30-50"],
        ["Organization", "Medication tracking app", "Free"],
        ["Support", "CancerCare counseling", "Free"],
        ["Support", "Cancer Support Community", "Free"],
        ["Education", "National Cancer Institute IO resources (cancer.gov)", "Free"],
    ]
    story.append(table_simple(
        ["Category", "Product/Service", "Est. Cost"],
        products_data,
        col_widths=[1.6*inch, 2.5*inch, 1.4*inch],
    ))

    story.append(PageBreak())

    # ── CONTACT INFORMATION ─────────────────────────────────
    story.append(hr())
    story.append(spacer(8))
    story.append(Paragraph("<b>Contact Information</b>", ST["section_title"]))
    story.append(body(cfg["doctor_name"]))
    story.append(body(cfg["specialty"]))
    story.append(body(cfg["institution"]))
    story.append(body(cfg["locations"]))
    story.append(spacer(4))
    story.append(body(cfg["address_1"]))
    story.append(body(cfg["address_2"]))
    story.append(spacer(4))
    story.append(body(f"<b>Phone:</b> {cfg['phone']}"))
    story.append(spacer(12))

    story.append(callout("<b>Immunotherapy combined with radiation represents one of the most exciting advances in cancer treatment.</b> "
                         "Your care team is monitoring you closely. Stay vigilant, report symptoms early, and know that most side effects "
                         "are manageable when caught quickly. You've got this."))

    # ── Build PDF ───────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T,
        bottomMargin=MARGIN_B,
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
    parser = argparse.ArgumentParser(description="Generate Immunotherapy & Radiation Therapy Guide PDF")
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
