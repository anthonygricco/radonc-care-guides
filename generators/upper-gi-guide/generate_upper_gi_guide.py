#!/usr/bin/env python3
"""
Upper-GI & Hepatobiliary Radiotherapy Supportive Care Guide — PDF Generator
Covers pancreas, primary liver, liver metastases, biliary, and gastric radiation.
Customizable: doctor name, institution, contact info, version date.
"""
from __future__ import annotations

import os
import sys
from xml.sax.saxutils import escape as xml_escape

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas as canvasmod
from reportlab.platypus import (
    CondPageBreak,
    HRFlowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from journal_pages import build_journal_story, journal_config_for_guide


def esc(val) -> str:
    return xml_escape(str(val or ""))


# ── Design tokens ──────────────────────────────────────────────
NAVY = HexColor("#1B2A4A")
TEAL = HexColor("#1A7A6D")
TEAL_LIGHT = HexColor("#E6F5F2")
GOLD = HexColor("#D4A843")
GRAY_DARK = HexColor("#333333")
GRAY_MED = HexColor("#666666")
GRAY_LIGHT = HexColor("#F5F5F5")
RED_ALERT = HexColor("#C0392B")
WHITE = white

PAGE_W, PAGE_H = letter
MARGIN_L = 0.85 * inch
MARGIN_R = 0.85 * inch
MARGIN_T = 0.75 * inch
MARGIN_B = 0.85 * inch
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R  # 6.8 in


# ── Defaults (overridable) ─────────────────────────────────────
DEFAULTS = dict(
    doctor_name="Anthony Ricco, MD",
    specialty="Radiation Oncology",
    institution="Main Line Health",
    locations="Lankenau Medical Center & Riddle Hospital",
    phone="Lankenau 484.476.2436 \u00b7 Riddle 484.227.2150 (day and after hours)",
    address_1="100 East Lancaster Ave \u00b7 Rosengarten Bldg, Basement \u00b7 Wynnewood, PA 19096",
    address_2="1078 West Baltimore Pike \u00b7 Health Center 1, Ground Floor \u00b7 Media, PA 19063",
    version="1.4",
    version_date="December 2026",
    patient_name="",
)


# ── Styles ─────────────────────────────────────────────────────
def make_styles():
    s = {}
    s["cover_title"] = ParagraphStyle(
        "cover_title",
        fontName="Helvetica-Bold",
        fontSize=28,
        leading=34,
        textColor=WHITE,
        alignment=TA_CENTER,
        spaceAfter=6,
    )
    s["cover_sub"] = ParagraphStyle(
        "cover_sub",
        fontName="Helvetica",
        fontSize=15,
        leading=20,
        textColor=HexColor("#D0E8E4"),
        alignment=TA_CENTER,
        spaceAfter=4,
    )
    s["cover_author"] = ParagraphStyle(
        "cover_author",
        fontName="Helvetica",
        fontSize=12,
        leading=16,
        textColor=HexColor("#B0C8C4"),
        alignment=TA_CENTER,
    )
    s["section_title"] = ParagraphStyle(
        "section_title",
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=22,
        textColor=NAVY,
        spaceBefore=16,
        spaceAfter=7,
        keepWithNext=True,
    )
    s["subsection"] = ParagraphStyle(
        "subsection",
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=16,
        textColor=TEAL,
        spaceBefore=12,
        spaceAfter=4,
        keepWithNext=True,
    )
    s["body"] = ParagraphStyle(
        "body",
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        textColor=GRAY_DARK,
        alignment=TA_JUSTIFY,
        spaceAfter=6,
    )
    s["body_bold"] = ParagraphStyle(
        "body_bold",
        parent=s["body"],
        fontName="Helvetica-Bold",
    )
    s["bullet"] = ParagraphStyle(
        "bullet",
        parent=s["body"],
        leftIndent=18,
        bulletIndent=6,
        spaceBefore=2,
        spaceAfter=2,
    )
    s["numbered"] = ParagraphStyle(
        "numbered",
        parent=s["body"],
        leftIndent=22,
        bulletIndent=6,
        spaceBefore=2,
        spaceAfter=2,
    )
    s["callout"] = ParagraphStyle(
        "callout",
        fontName="Helvetica-Oblique",
        fontSize=10,
        leading=14,
        textColor=GRAY_MED,
        leftIndent=12,
        rightIndent=8,
        spaceBefore=4,
        spaceAfter=8,
    )
    s["golden_rule"] = ParagraphStyle(
        "golden_rule",
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=NAVY,
        spaceBefore=6,
        spaceAfter=2,
        keepWithNext=True,
    )
    s["golden_body"] = ParagraphStyle(
        "golden_body",
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        textColor=GRAY_DARK,
        leftIndent=6,
        spaceAfter=7,
    )
    s["table_header"] = ParagraphStyle(
        "th",
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=13,
        textColor=WHITE,
        alignment=TA_CENTER,
    )
    s["table_cell"] = ParagraphStyle(
        "tc",
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=GRAY_DARK,
    )
    s["table_cell_bold"] = ParagraphStyle(
        "tcb",
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=13,
        textColor=GRAY_DARK,
    )
    s["red_flag_header"] = ParagraphStyle(
        "rfh",
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=13,
        textColor=WHITE,
    )
    return s


ST = make_styles()


# ── Helper builders ────────────────────────────────────────────
def hr():
    return HRFlowable(
        width="100%",
        thickness=0.5,
        color=HexColor("#CCCCCC"),
        spaceBefore=6,
        spaceAfter=10,
    )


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
    t = Table([[Paragraph(text, ST["callout"])]], colWidths=[CONTENT_W])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), TEAL_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#BFDCD7")),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return t


def spacer(h=6):
    return Spacer(1, h)


def table_simple(header_row, data_rows, col_widths=None):
    """Build a styled table with navy header."""
    all_rows = [[Paragraph(c, ST["table_header"]) for c in header_row]] + [
        [
            Paragraph(c, ST["table_cell_bold"] if i == 0 else ST["table_cell"])
            for i, c in enumerate(row)
        ]
        for row in data_rows
    ]
    t = Table(all_rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
                ("TOPPADDING", (0, 0), (-1, 0), 7),
                ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, GRAY_LIGHT]),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 1), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 1), (-1, -1), 5),
            ]
        )
    )
    return t


def table_red_flag(data_rows, col_widths=None):
    """Build a 3-column red-flag table with red header and explicit Action column."""
    widths = col_widths or [2.25 * inch, 2.55 * inch, 2.0 * inch]
    all_rows = [
        [
            Paragraph("Red-Flag Symptom", ST["red_flag_header"]),
            Paragraph("Why It Matters", ST["red_flag_header"]),
            Paragraph("Action", ST["red_flag_header"]),
        ]
    ] + [
        [
            Paragraph(row[0], ST["table_cell_bold"]),
            Paragraph(row[1], ST["table_cell"]),
            Paragraph(f"<b>{row[2]}</b>", ST["table_cell"]),
        ]
        for row in data_rows
    ]
    t = Table(all_rows, colWidths=widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), RED_ALERT),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, HexColor("#FDF2F2")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return t


# ── Page callbacks ─────────────────────────────────────────────
class PageNumCanvas(canvasmod.Canvas):
    """Adds running header and page numbers on every content page."""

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
            if i > 0:
                self._draw_header_footer(i + 1, num_pages)
            canvasmod.Canvas.showPage(self)
        canvasmod.Canvas.save(self)

    def _draw_header_footer(self, page_num, total_pages=None):
        self.saveState()
        self.setStrokeColor(TEAL)
        self.setLineWidth(1.5)
        self.line(
            MARGIN_L,
            PAGE_H - MARGIN_T + 14,
            PAGE_W - MARGIN_R,
            PAGE_H - MARGIN_T + 14,
        )
        self.setFont("Helvetica", 8)
        self.setFillColor(GRAY_MED)
        self.drawString(
            MARGIN_L,
            PAGE_H - MARGIN_T + 18,
            "Upper-GI & Hepatobiliary Radiotherapy \u2014 Supportive Care Guide",
        )
        if self.cfg.get("doctor_name"):
            self.drawRightString(
                PAGE_W - MARGIN_R,
                PAGE_H - MARGIN_T + 18,
                self.cfg["doctor_name"],
            )
        self.setFont("Helvetica", 8)
        self.setFillColor(GRAY_MED)
        self.drawCentredString(PAGE_W / 2, MARGIN_B - 20, f"Page {page_num - 1}")
        self.restoreState()


# ── Document builder ───────────────────────────────────────────
def build_guide(output_path: str, cfg: dict | None = None):
    cfg = {**DEFAULTS, **(cfg or {})}
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 1.35 * inch))
    story.append(Paragraph("YOUR TREATMENT", ST["cover_title"]))
    story.append(Paragraph("TOOLKIT", ST["cover_title"]))
    story.append(spacer(10))
    story.append(
        Paragraph("Upper-GI &amp; Hepatobiliary Radiotherapy", ST["cover_sub"])
    )
    story.append(
        Paragraph(
            "Pancreas, Liver, Biliary &amp; Gastric Supportive Care Guide",
            ST["cover_sub"],
        )
    )
    story.append(spacer(26))

    if cfg.get("patient_name"):
        story.append(
            Paragraph(
                f"Prepared for: <b>{esc(cfg['patient_name'])}</b>",
                ST["cover_author"],
            )
        )
        story.append(spacer(8))

    if cfg.get("doctor_name"):
        story.append(Paragraph(esc(cfg["doctor_name"]), ST["cover_author"]))
    if cfg.get("specialty"):
        story.append(Paragraph(esc(cfg["specialty"]), ST["cover_author"]))
    _cov_loc = " \u2014 ".join(
        p for p in [esc(cfg["institution"]), esc(cfg["locations"])] if p
    )
    if _cov_loc:
        story.append(Paragraph(_cov_loc, ST["cover_author"]))

    story.append(spacer(36))
    story.append(
        Paragraph(
            f"Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}",
            ST["cover_author"],
        )
    )
    story.append(
        Paragraph(
            "Evidence-informed guidance from ASTRO Pancreatic (2026) &amp; Primary Liver Cancer Guidelines,<br/>"
            "NCCN, MASCC/ESMO Antiemetics, ESPEN/ASPEN Nutrition, and U.S. PERT Consensus",
            ParagraphStyle(
                "ev",
                parent=ST["cover_author"],
                fontSize=9,
                leading=13,
            ),
        )
    )
    story.append(PageBreak())

    # ── WELCOME & PATHWAY OVERVIEW ──────────────────────────
    story.append(section("Welcome to Your Upper-Abdominal Treatment"))
    story.append(
        body(
            "Radiation to the upper abdomen \u2014 including the <b>pancreas, liver, bile ducts, "
            "or stomach</b> \u2014 sits near sensitive digestive organs such as the stomach, duodenum "
            "(first part of the small intestine), normal liver, and kidneys. Modern precision techniques "
            "(daily 3D imaging, breath-hold or breathing motion tracking, and adaptive planning when used) "
            "focus radiation closely on the target while protecting nearby organs."
        )
    )
    story.append(
        body(
            "Because pancreas, primary liver, liver metastasis, biliary, and gastric plans differ widely, "
            "not every section in this booklet applies to every person. Ask your radiation oncologist to "
            "circle the pathway and modules that match your plan."
        )
    )
    story.append(spacer(4))

    pathway_rows = [
        [
            "Pancreas<br/>(Pre-op, Post-op, Locally Advanced, or Palliative)",
            "Often follows induction chemotherapy (such as FOLFIRINOX or gemcitabine/nab-paclitaxel). "
            "Per the ASTRO 2026 guideline, courses range from <b>5-treatment SBRT</b> or <b>15-treatment "
            "hypofractionation</b> (3 weeks) to <b>25\u201330 treatments</b> (5\u20136 weeks) with a "
            "radiosensitizer (often oral capecitabine or 5-FU). Dose-escalated 5-, 15-, or 25-treatment "
            "plans require strict daily image guidance or adaptive planning, and SBRT is generally avoided "
            "when tumor directly invades the stomach or bowel. Short palliative courses may be used for "
            "bleeding or pain, and single-visit celiac plexus radiosurgery is an option specifically for "
            "severe cancer-related pain.",
        ],
        [
            "Primary Liver &amp; Biliary<br/>(HCC, Bile Duct, or Gallbladder)",
            "Typically <b>3\u20135 SBRT treatments</b> over 1\u20132 weeks or <b>15 hypofractionated "
            "treatments</b> over 3 weeks (or ~<b>25\u201328 treatments</b> with capecitabine after "
            "surgery for bile-duct or gallbladder cancer). Plan safety depends closely on your baseline "
            "liver function (Child-Pugh score), normal liver volume spared, and any prior liver-directed "
            "therapy (such as Y-90 radioembolization or chemoembolization).",
        ],
        [
            "Liver Metastases",
            "Often <b>3\u20135 SBRT treatments</b> (or 10\u201315 treatments near central bile ducts or bowel) "
            "coordinated around systemic therapy breaks. Acute fatigue and mild nausea are most common.",
        ],
        [
            "Gastric (Stomach) or Gastroesophageal Junction",
            "Usually <b>25 treatments</b> (5 weeks) with concurrent chemotherapy, or shorter palliative "
            "courses for bleeding or obstruction. Nausea, heartburn, early fullness, and weight protection "
            "are the top priorities.",
        ],
    ]
    story.append(
        table_simple(
            ["Treatment Site", "Typical Pathways &amp; What Makes It Distinct"],
            pathway_rows,
            col_widths=[1.85 * inch, 4.95 * inch],
        )
    )
    story.append(spacer(8))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(section("Your 5 Golden Rules"))
    rules = [
        (
            "1. Prevent Nausea Before It Starts",
            "Upper-abdominal radiation has a moderate risk of triggering nausea. If your team prescribes "
            "anti-nausea medicine before treatments (such as ondansetron, sometimes paired with a short "
            "steroid course), take it on the schedule they give you \u2014 preventing nausea is much easier "
            "than catching up after vomiting starts.",
        ),
        (
            "2. Protect Your Stomach &amp; Duodenum",
            "Avoid over-the-counter NSAID pain relievers (ibuprofen/Advil/Motrin, naproxen/Aleve, "
            "meloxicam, or non-prescribed aspirin) unless your oncology or cardiology team specifically "
            "approves them \u2014 they raise ulcer and bleeding risk in irradiated tissue. Take any prescribed "
            "acid-suppressing medicine (PPI or H2 blocker) exactly as directed.",
        ),
        (
            "3. Follow Your Exact Prep &amp; Breathing Instructions",
            "Some upper-abdominal plans ask you to fast for a few hours before simulation and treatment, "
            "or to practice breath-holds, so your stomach and target sit in the same spot every day. "
            "There is no single fasting rule for everyone \u2014 follow the written prep sheet for your plan, "
            "and ask how to time diabetes medicines on fasting days.",
        ),
        (
            "4. Guard Your Weight, Enzymes &amp; Hydration",
            "Small, frequent, protein-rich meals work better than large heavy meals. If you have pancreatic "
            "disease and greasy/floating stools, gas, or weight loss, ask about pancreatic enzyme replacement "
            "therapy (PERT) and an oncology dietitian referral early.",
        ),
        (
            "5. Know Biliary, Bleeding &amp; Liver Warning Signs",
            "Call 911 or go to the ER immediately for vomiting blood, black/tarry stools, sudden "
            "confusion, or fever of 100.4\u00b0F (38.0\u00b0C) or higher with jaundice or chills "
            "(possible bile-duct infection/stent blockage). Call our clinic the same day for new "
            "yellowing of skin/eyes or rapid belly swelling without fever.",
        ),
    ]
    for title_r, txt_r in rules:
        story.append(
            KeepTogether([
                Paragraph(title_r, ST["golden_rule"]),
                Paragraph(txt_r, ST["golden_body"]),
            ])
        )

    # ── SECTION 1: TIMELINE ─────────────────────────────────
    story.append(CondPageBreak(2.6 * inch))
    story.append(section("Section 1 \u2014 What to Expect Over Time"))
    story.append(
        body(
            "Your side-effect timing depends on whether you are receiving a short high-precision course "
            "(such as 5-treatment SBRT over 1\u20132 weeks) or a multi-week course (3\u20136 weeks, often with "
            "chemotherapy). Most radiation effects build gradually and peak near the end of treatment or "
            "1\u20132 weeks after finishing."
        )
    )
    timeline_rows = [
        [
            "Before &amp; Early Treatment<br/>(SBRT Days 1\u20135 or Weeks 1\u20132)",
            "Often minimal symptoms. Possible mild fatigue or queasiness after treatments. "
            "Establish your anti-nausea routine, fasting/breath-hold prep, and baseline weight.",
        ],
        [
            "Mid to Late Treatment<br/>(Post-SBRT Weeks 1\u20132 or Weeks 3\u20136)",
            "Peak window for fatigue, nausea, reduced appetite, mild upper-belly cramping, "
            "heartburn/indigestion, or looser stools. Report uncontrolled nausea, pain, or dehydration early.",
        ],
        [
            "Early Recovery<br/>(2\u20136 Weeks After RT)",
            "Acute nausea, heartburn, and fatigue usually improve steadily. Follow up with your "
            "radiation, medical, and surgical oncology teams for restaging scans or next steps.",
        ],
        [
            "Delayed Watch Window<br/>(2 Weeks to 6+ Months After RT)",
            "Late effects are uncommon with modern imaging and organ limits, but stay alert for: "
            "<b>radiation-induced liver disease (RILD)</b> (typically 2 weeks to 4 months after liver RT: "
            "belly swelling/fluid, rapid weight gain, fatigue, or jaundice), <b>delayed stomach or duodenal "
            "ulcer/bleeding</b> (persistent upper-belly pain, black stools, or vomiting blood), or "
            "<b>biliary stent blockage</b>. Black stools, vomiting blood, or fever with jaundice are "
            "emergencies (see Section 6); call our clinic the same day for the other warning signs.",
        ],
    ]
    story.append(
        table_simple(
            ["Phase", "Typical Experience &amp; Key Priorities"],
            timeline_rows,
            col_widths=[1.85 * inch, 4.95 * inch],
        )
    )
    story.append(spacer(6))

    # ── SECTION 2: NAUSEA, HEARTBURN & ULCER PREVENTION ────
    story.append(CondPageBreak(2.4 * inch))
    story.append(section("Section 2 \u2014 Nausea, Stomach Irritation &amp; Ulcer Protection"))

    story.append(sub("Preventing Radiation-Related Nausea"))
    story.append(
        body(
            "Because the upper abdomen is a moderate emetic-risk area, guidelines (MASCC/ESMO and NCCN) "
            "recommend preventive anti-nausea medication tailored to your treatment:"
        )
    )
    story.append(
        bullet(
            "<b>Before radiation treatments:</b> Your team commonly prescribes a 5-HT3 blocker (such as "
            "ondansetron) taken before treatment, sometimes paired with a short course of dexamethasone "
            "during the first week. Take only the exact drug and schedule prescribed for you."
        )
    )
    story.append(
        bullet(
            "<b>If you receive concurrent chemotherapy:</b> Your anti-nausea plan follows whichever "
            "treatment carries the higher nausea risk (some regimens add an NK1 blocker or olanzapine). "
            "Always confirm your full schedule so you do not accidentally duplicate medicines."
        )
    )
    story.append(
        bullet(
            "<b>If nausea breaks through:</b> Use your prescribed rescue medication and call your team "
            "the same day if vomiting continues or you cannot keep fluids down. Persistent nausea can "
            "also signal dehydration, stomach-emptying blockage, infection, or bile-duct trouble \u2014 "
            "do not simply keep repeating pills without letting us evaluate you."
        )
    )
    story.append(
        bullet(
            "<b>Gentle food habits:</b> Cold or room-temperature bland foods (crackers, toast, applesauce, "
            "broth, yogurt, protein shakes) have less odor than hot greasy meals. Ginger tea or chews "
            "may help mild queasiness (check with your team first if you take blood thinners)."
        )
    )

    story.append(sub("Protecting Your Stomach &amp; Duodenum (Acid Suppression &amp; Ulcer Safety)"))
    story.append(
        body(
            "Radiation near the stomach or duodenum can irritate the lining (radiation gastritis or "
            "duodenitis) and, uncommonly, cause a late ulcer months later. Modern image-guided planning "
            "and strict bowel dose limits are the primary protection. Your care team may also discuss:"
        )
    )
    story.append(
        bullet(
            "<b>Acid-suppressing medicines (PPIs or H2 blockers):</b> Not every asymptomatic patient "
            "needs a proton pump inhibitor (such as omeprazole or pantoprazole), so do not start or stop "
            "one on your own. Your team will prescribe acid suppression if you have a prior ulcer history, "
            "develop heartburn, upper-belly burning, or gastritis, or need it alongside certain pancreatic "
            "enzymes \u2014 and will tell you how long to take it."
        )
    )
    story.append(
        bullet(
            "<b>Avoid NSAIDs and alcohol:</b> Skip ibuprofen, naproxen, ketorolac, and heavy alcohol, "
            "which irritate the stomach lining and increase bleeding risk. Do not stop prescribed heart "
            "aspirin without asking your doctor, and check before taking non-prescribed aspirin or herbal supplements."
        )
    )
    story.append(
        bullet(
            "<b>When late pain needs evaluation:</b> Upper-belly pain, burning, or fullness starting or "
            "worsening months to a year after treatment deserves prompt medical review (sometimes "
            "an upper endoscopy) to rule out a treatable ulcer."
        )
    )

    # ── SECTION 3: DISEASE-SPECIFIC MODULES ─────────────────
    story.append(CondPageBreak(2.5 * inch))
    story.append(section("Section 3 \u2014 Site-Specific Care Modules"))

    story.append(sub("Module A: Pancreas \u2014 Enzymes (PERT), Blood Sugar &amp; Biliary Stents"))
    story.append(
        bullet(
            "<b>Pancreatic Enzyme Replacement Therapy (PERT):</b> Pancreatic tumors, prior surgery "
            "(such as Whipple), or duct blockage often reduce digestive enzymes (exocrine pancreatic "
            "insufficiency). Signs include greasy, pale, floating, or foul-smelling stools, cramping, "
            "excess gas, bloating after meals, or unexplained weight loss. Your team can start "
            "prescription pancrelipase based on symptoms without waiting for specialized stool tests."
        )
    )
    story.append(
        bullet(
            "<b>How to take PERT effectively:</b> Enzymes are dosed in <b>lipase units</b> tailored to "
            "your anatomy, meal fat, and symptoms (not a one-size capsule count). Take them <b>spread "
            "throughout every meal</b> (with the first bite, midway, and near the end) and roughly half "
            "the mealtime dose with snacks or fat-containing drinks/shakes. Swallow capsules whole with "
            "cool or room-temperature liquids \u2014 do not crush or chew enteric-coated beads. Follow up "
            "within 1\u20132 weeks of starting so your team can adjust the dose (or add acid suppression) "
            "if greasy stools or gas persist; constipation alone does not mean your enzyme dose is too "
            "high. Note: FDA-approved PERT capsules are pork-derived (tell your team if you have "
            "religious or dietary concerns), and ask about copay-assistance programs rather than "
            "substituting unregulated over-the-counter enzyme supplements."
        )
    )
    story.append(
        bullet(
            "<b>Blood sugar &amp; diabetes:</b> Pancreatic cancer, surgery, poor appetite, fasting prep, "
            "and steroid anti-nausea medicines (dexamethasone) can swing blood sugars high or low. "
            "Follow your oncology and diabetes team's testing plan, and ask before your first fasting "
            "radiation day whether insulin or diabetes pills need temporary adjustment."
        )
    )
    story.append(
        bullet(
            "<b>Biliary stents &amp; cholangitis watch:</b> If you have a plastic or metal bile-duct "
            "stent, stents can occasionally narrow or clog. <b>Go to the emergency department now</b> for "
            "a fever of 100.4\u00b0F (38.0\u00b0C) or higher or shaking chills \u2014 especially with "
            "yellowing of the skin/eyes (jaundice) or right-upper-belly pain (possible acute cholangitis, "
            "a serious bile-duct infection). <b>Call our clinic the same day</b> for new or worsening "
            "jaundice, dark tea-colored urine, or pale clay-colored stools without fever."
        )
    )

    story.append(sub("Module B: Liver &amp; Biliary \u2014 Protecting Liver Reserve &amp; Watching for RILD"))
    story.append(
        bullet(
            "<b>Know your liver baseline &amp; viral hepatitis:</b> Primary liver cancers (HCC, "
            "cholangiocarcinoma) often occur alongside cirrhosis or hepatitis, whereas liver metastases "
            "may occur in a healthier liver or after heavy chemotherapy. If you take <b>hepatitis B "
            "antiviral medicine</b>, keep taking it without skipping \u2014 liver radiation, steroids, or "
            "chemotherapy can reactivate hepatitis B. Avoid alcohol completely, avoid unapproved herbal "
            "or bodybuilding supplements, and ask your doctor before taking any acetaminophen (Tylenol) "
            "\u2014 your safe daily limit depends on your liver function (do not guess a ceiling)."
        )
    )
    story.append(
        bullet(
            "<b>Radiation-Induced Liver Disease (RILD):</b> Uncommon with modern SBRT and liver-sparing "
            "limits, but serious when it occurs. Classic RILD usually appears <b>2 weeks to 4 months "
            "after radiation ends</b> with increasing belly swelling (fluid/ascites), rapid fluid weight "
            "gain, right-upper-belly fullness, and fatigue. In patients with cirrhosis or underlying "
            "liver disease, liver injury can show up as worsening jaundice, rising liver tests, "
            "confusion, or easy bruising/bleeding."
        )
    )
    story.append(
        bullet(
            "<b>Report early \u2014 no home waiting:</b> There is no guarantee liver injury reverses on "
            "its own, and symptoms can also reflect infection, portal vein clot, or fluid imbalance. "
            "Call your care team the same day for new belly swelling, rapid weight gain over a few days, "
            "or new yellowing of skin/eyes; call 911 or go to the ER for confusion, severe drowsiness, "
            "vomiting blood, or fever of 100.4\u00b0F (38.0\u00b0C) or higher with belly pain."
        )
    )

    story.append(sub("Module C: Stomach (Gastric) \u2014 Early Fullness, Acid &amp; Bleeding Watch"))
    story.append(
        bullet(
            "<b>Eat small, frequent meals:</b> Radiation swelling in the stomach wall can make you feel "
            "uncomfortably full after just a few bites. Aim for 5\u20136 small meals or high-calorie "
            "shakes daily, sip liquids mostly between meals rather than filling up on water before "
            "eating, and stay upright for 30\u201360 minutes after eating."
        )
    )
    story.append(
        bullet(
            "<b>Gastric bleeding or blockage signs:</b> Vomiting blood or dark coffee-ground material, "
            "black/tarry stools, or repeated vomiting of undigested food hours after eating need "
            "immediate emergency evaluation."
        )
    )

    # ── SECTION 4: CONCURRENT CHEMO & MOTION PREP ───────────
    story.append(CondPageBreak(2.3 * inch))
    story.append(section("Section 4 \u2014 Concurrent Chemotherapy, Prep &amp; Daily Logistics"))

    story.append(sub("If You Are Receiving Concurrent Chemotherapy"))
    story.append(
        body(
            "Multi-agent regimens like FOLFIRINOX are given before or after radiation, not usually "
            "simultaneously with radiation. When chemotherapy is paired concurrently with upper-GI "
            "radiation, it is most often oral <b>capecitabine</b>, continuous-infusion <b>5-FU</b>, "
            "or another radiosensitizer chosen by your medical oncologist:"
        )
    )
    story.append(
        bullet(
            "<b>Capecitabine / 5-FU cautions:</b> Stop capecitabine and call your medical oncologist "
            "the same day for painful mouth sores, worsening diarrhea, or redness/peeling/pain on your "
            "palms or soles (hand-foot syndrome) \u2014 these often require a dose hold or adjustment. "
            "<b>Call 911 immediately</b> for chest pain or pressure (rarely, fluoropyrimidines can "
            "cause coronary artery spasm). Rarely, severe early toxicity (DPD deficiency) causes rapid "
            "severe diarrhea, severe mouth sores, confusion, or extreme weakness \u2014 stop the pills "
            "and go to the emergency department right away."
        )
    )
    story.append(
        bullet(
            "<b>Infection &amp; blood counts:</b> Chemotherapy can temporarily lower white blood cells "
            "(neutropenia). Check your temperature whenever you feel warm, chilled, or unwell. "
            "A fever of <b>100.4\u00b0F (38.0\u00b0C) or higher</b> while on chemotherapy with known or "
            "possible low white blood cell counts, shaking chills, or feeling very ill is an "
            "emergency \u2014 go to the ER now and tell triage you are on chemotherapy."
        )
    )

    story.append(sub("Simulation, Fasting &amp; Breathing Prep"))
    story.append(
        bullet(
            "<b>Why consistency matters:</b> Your pancreas, liver, and stomach move every time you "
            "breathe and shift depending on how full your stomach is. Your team may use a 4D CT scan, "
            "MRI guidance, small internal markers (fiducials), gentle abdominal compression, or coached "
            "breath-holds so the beam hits the tumor accurately every visit."
        )
    )
    story.append(
        bullet(
            "<b>Follow your center's written prep:</b> Fasting windows vary by plan (some ask for "
            "2\u20134 hours without food before simulation/treatment; others do not). Always take "
            "essential heart, blood pressure, anti-nausea, and seizure medicines with a small sip of "
            "water unless told otherwise, and verify diabetes medication timing."
        )
    )

    # ── SECTION 5: NUTRITION, HYDRATION, PAIN & FATIGUE ─────
    story.append(CondPageBreak(2.3 * inch))
    story.append(section("Section 5 \u2014 Nutrition, Hydration, Pain &amp; Fatigue"))

    story.append(sub("Nutrition &amp; Hydration"))
    story.append(
        bullet(
            "<b>Calories &amp; protein first:</b> Aim for adequate daily protein (commonly around "
            "1.0\u20131.5 g/kg/day during cancer treatment). <b>Your dietitian sets your exact target</b> "
            "based on your weight, muscle mass, liver/kidney function, and surgical history."
        )
    )
    story.append(
        bullet(
            "<b>No rigid one-size diet:</b> Keep your usual foods if you tolerate them, and limit only "
            "items that clearly worsen nausea, heartburn, gas, or diarrhea (often very greasy, fried, "
            "spicy, acidic, or heavily caffeinated foods). A plain BRAT diet is not nutritionally "
            "complete long-term, and dairy does not need to be cut out unless it worsens your symptoms."
        )
    )
    story.append(
        bullet(
            "<b>Personal hydration goal:</b> Sip fluids steadily across the day (water, broth, oral "
            "rehydration drinks, ginger tea). Your team will set your personal fluid target \u2014 do "
            "not force extra fluids if you have ascites, heart failure, kidney disease, or low sodium "
            "with a fluid limit."
        )
    )
    story.append(
        bullet(
            "<b>Feeding tubes when needed:</b> Some patients with gastric obstruction, severe weight "
            "loss, or swallowing trouble benefit from a feeding tube (such as a J-tube or PEG). Tube "
            "type, formula, and flush volumes depend on your exact anatomy and surgery \u2014 follow "
            "your tube-care team's written plan."
        )
    )

    story.append(sub("Pain, Bowels &amp; Fatigue"))
    story.append(
        bullet(
            "<b>Abdominal or back pain:</b> Upper-GI cancers can cause nagging mid-belly or mid-back "
            "pain. Radiation (including palliative courses or celiac plexus radiosurgery) often helps "
            "ease tumor pain over weeks. Take prescribed pain medicines as directed, never add NSAIDs "
            "without approval, and tell us if pain escalates or pain medicines make you overly drowsy."
        )
    )
    story.append(
        bullet(
            "<b>Bowel management:</b> Pain opioids cause constipation; radiation, chemo, or low "
            "pancreatic enzymes can cause diarrhea. Ask your team for a bowel plan that matches your "
            "current stool pattern, and never start over-the-counter anti-diarrhea medicine without "
            "checking if you have fever, bloody stools, or severe cramping."
        )
    )
    story.append(
        bullet(
            "<b>Fatigue &amp; light movement:</b> Radiation fatigue is common and peaks near the end "
            "of treatment. Short, gentle daily walks and brief rest breaks help preserve strength and "
            "appetite better than all-day bed rest. Stop and call 911 for chest pain or severe trouble "
            "breathing; call our clinic the same day for dizziness or new shortness of breath."
        )
    )

    # ── SECTION 6: RED FLAGS TABLE ──────────────────────────
    story.append(CondPageBreak(3.2 * inch))
    story.append(section("Section 6 \u2014 Red Flags: When to Call 911, Go to the ER, or Call Us"))
    _phone_inline = esc(cfg["phone"]) if cfg.get("phone") else "___________________________"
    story.append(
        body(
            "<b>Call 911 immediately</b> for vomiting bright red blood or large dark clots, fainting "
            "or collapse, chest pain, severe trouble breathing, seizure, sudden severe confusion or "
            "trouble waking, or uncontrolled bleeding. "
            "<b>Go to the emergency department now</b> for black/tarry stools, severe or sudden rigid "
            "belly pain (with or without vomiting), persistent vomiting with inability to keep fluids "
            "down, fever of 100.4\u00b0F (38.0\u00b0C) or higher with jaundice or chills (possible "
            "cholangitis/stent infection), or fever of 100.4\u00b0F (38.0\u00b0C) or higher while on "
            "chemotherapy with known or possible low white blood cell counts (neutropenia), shaking "
            "chills, or feeling very ill (tell the ED you are on chemotherapy). "
            "<b>Call our clinic the same day</b> for the other urgent symptoms in the Action column below. "
            f"Clinic phone: <b>{_phone_inline}</b>."
        )
    )
    story.append(spacer(4))

    red_flags = [
        [
            "Vomiting blood, dark coffee-ground vomit, fainting, or uncontrolled bleeding",
            "Possible active upper-GI ulcer or variceal hemorrhage \u2014 life-threatening emergency",
            "Call 911 now",
        ],
        [
            "Chest pain, severe trouble breathing, seizure, or sudden confusion / hard to wake",
            "Possible heart/lung emergency (incl. 5-FU vasospasm or pulmonary embolism) or hepatic encephalopathy",
            "Call 911 now",
        ],
        [
            "Fever of 100.4\u00b0F (38.0\u00b0C) or higher with jaundice, chills, or right-upper-belly pain",
            "Possible acute cholangitis or blocked bile-duct stent \u2014 urgent antibiotics/drainage",
            "Go to ER now",
        ],
        [
            "Fever of 100.4\u00b0F (38.0\u00b0C) or higher while on chemotherapy",
            "Possible neutropenic infection (tell triage you are on chemotherapy)",
            "Go to ER now if low counts, chills, or very ill; otherwise call clinic the same day",
        ],
        [
            "Black, tarry stools (melena) or maroon/bloody stools",
            "Possible stomach or duodenal bleeding even without fainting",
            "Go to ER now",
        ],
        [
            "Severe or sudden rigid belly pain (with or without vomiting), or inability to pass stool or gas",
            "Possible bowel obstruction, perforation, or pancreatitis",
            "Go to ER now",
        ],
        [
            "One-sided leg swelling, warmth, or calf pain",
            "Possible blood clot (DVT) \u2014 higher risk in pancreatic and gastric cancers",
            "Call clinic same day (Call 911 if chest pain or sudden trouble breathing)",
        ],
        [
            "Rapid severe diarrhea, severe mouth sores, or painful peeling palms/soles on capecitabine or 5-FU",
            "Possible severe fluoropyrimidine / DPD toxicity \u2014 needs urgent hold and evaluation",
            "Stop pills and call clinic same day (Go to ER if severe or dehydrated)",
        ],
        [
            "New or worsening yellowing of skin/eyes (jaundice), dark urine, or pale/clay stools (without fever)",
            "Possible bile-duct narrowing/stent issue or liver inflammation",
            "Call clinic same day",
        ],
        [
            "Rapid belly swelling (ascites) or fast fluid weight gain over a few days",
            "Possible radiation-induced liver disease (RILD) or fluid retention",
            "Call clinic same day",
        ],
        [
            "Persistent vomiting, trouble keeping fluids down, very dark/little urine, or dizziness on standing",
            "Dehydration \u2014 may need IV fluids and anti-nausea reassessment",
            "Call clinic same day (Go to ER now if unable to keep fluids down or very weak)",
        ],
        [
            "Uncontrolled belly/back pain, persistent greasy stools/weight loss, or blood-sugar swings",
            "Needs medication, enzyme (PERT), nutrition, or diabetes adjustment",
            "Call clinic same day",
        ],
    ]
    story.append(table_red_flag(red_flags))
    story.append(spacer(8))

    # ── SECTION 7: AFTER TREATMENT & SUPPLIES ───────────────
    story.append(CondPageBreak(2.6 * inch))
    story.append(section("Section 7 \u2014 After Treatment &amp; Helpful Supplies"))
    story.append(
        body(
            "After your final treatment, follow up closely with radiation oncology, medical oncology, "
            "and surgery (if applicable) for your personalized scan, lab, and nutrition plan. Keep "
            "watching for delayed stomach pain, dark stools, jaundice, or rapid belly swelling over "
            "the months to a year after treatment, and tell every clinician (including dentists "
            "and ER doctors) that you received upper-abdominal radiation."
        )
    )
    story.append(spacer(4))

    supplies_rows = [
        [
            "Temperature check",
            "Digital oral thermometer",
            "Check anytime you feel warm, chilled, or off",
        ],
        [
            "Weight &amp; fluid watch",
            "Home scale (weigh 1\u20132x/week or as directed)",
            "Tracks both nutritional weight loss and sudden fluid gain (ascites)",
        ],
        [
            "Nausea &amp; hydration",
            "Oral electrolyte drinks, clear broths, ginger tea/chews",
            "Check with team before ginger if on blood thinners",
        ],
        [
            "Protein &amp; calories",
            "High-protein / high-calorie nutrition shakes (e.g., Ensure, Boost, or plant-based)",
            "Ask your dietitian which option fits your blood sugar and fat tolerance",
        ],
        [
            "Skin comfort",
            "Mild fragrance-free cleanser and plain moisturizer (e.g., Aquaphor, CeraVe)",
            "Ask your team about moisturizer timing; keep off open skin",
        ],
        [
            "Prescription kit",
            "Prescribed anti-nausea pills, acid blocker (if ordered), PERT enzymes (if ordered)",
            "Sent by your care team; review exact timing before Day 1",
        ],
    ]
    story.append(
        table_simple(
            ["Need", "Helpful Item Examples", "Notes"],
            supplies_rows,
            col_widths=[1.4 * inch, 2.7 * inch, 2.7 * inch],
        )
    )
    story.append(spacer(8))

    # ── CONTACT INFO & SOURCES (KeepTogether) ───────────────
    contact_block: list = [
        section("Important Contact Information"),
        spacer(4),
    ]
    _hdr = " \u2014 ".join(
        p for p in [esc(cfg["institution"]), esc(cfg["specialty"])] if p
    )
    if _hdr:
        contact_block.append(sub(_hdr))
    if cfg.get("address_1"):
        contact_block.append(body(esc(cfg["address_1"])))
        contact_block.append(spacer(2))
    if cfg.get("address_2"):
        contact_block.append(body(esc(cfg["address_2"])))
        contact_block.append(spacer(2))

    contact_block.append(sub("Phone &amp; Emergency"))
    if cfg.get("phone"):
        contact_block.append(bold(f"Phone: {esc(cfg['phone'])}"))
    else:
        contact_block.append(
            bold("Your care team phone: ___________________________")
        )
    contact_block.append(spacer(4))
    contact_block.append(
        bold("If you are experiencing a life-threatening emergency, call 911.")
    )
    contact_block.append(
        body(
            "For emotional distress or a mental health crisis, call or text <b>988</b> "
            "(Suicide &amp; Crisis Lifeline)."
        )
    )
    contact_block.append(spacer(6))
    contact_block.append(sub("Key Evidence Sources"))
    contact_block.append(
        body(
            "ASTRO Clinical Practice Guideline: Radiation Therapy for Pancreatic Cancer (2026); "
            "ASTRO Clinical Practice Guideline: External Beam Radiation Therapy for Primary Liver Cancers; "
            "NCCN Guidelines for Pancreatic, Hepatobiliary, Gastric, and Antiemesis; "
            "MASCC/ESMO Radiotherapy Antiemetic Consensus; U.S. PERT Consensus in Pancreatic Cancer (2026); "
            "ESPEN/ASPEN Clinical Nutrition in Cancer."
        )
    )
    contact_block.append(spacer(8))
    contact_block.append(hr())
    _loc = " \u2014 ".join(
        p for p in [esc(cfg["institution"]), esc(cfg["locations"])] if p
    )
    _close_lines = [
        p
        for p in [
            f"<b>{esc(cfg['doctor_name'])}</b>" if cfg.get("doctor_name") else "",
            esc(cfg["specialty"]) if cfg.get("specialty") else "",
            _loc,
            f"Document Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}",
        ]
        if p
    ]
    contact_block.append(
        Paragraph(
            "<br/>".join(_close_lines),
            ParagraphStyle(
                "closing",
                parent=ST["body"],
                alignment=TA_CENTER,
                fontSize=9,
                leading=13,
                textColor=GRAY_MED,
            ),
        )
    )
    story.append(KeepTogether(contact_block))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("upper-gi")))

    # ── BUILD PDF ───────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,
        bottomMargin=MARGIN_B,
        title="Upper-GI & Hepatobiliary Radiotherapy — Supportive Care Guide",
        author=cfg["doctor_name"],
        subject="Patient Supportive Care Guide",
    )

    def on_first_page(c, doc_obj):
        c.saveState()
        c.setFillColor(NAVY)
        c.rect(0, PAGE_H * 0.35, PAGE_W, PAGE_H * 0.65, fill=True, stroke=False)
        c.setFillColor(TEAL)
        c.rect(0, 0, PAGE_W, PAGE_H * 0.35, fill=True, stroke=False)
        c.setStrokeColor(GOLD)
        c.setLineWidth(2)
        c.line(PAGE_W * 0.2, PAGE_H * 0.35, PAGE_W * 0.8, PAGE_H * 0.35)
        c.restoreState()

    def on_later_pages(c, doc_obj):
        pass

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

    parser = argparse.ArgumentParser(
        description="Generate Upper-GI & Hepatobiliary Supportive Care Guide PDF"
    )
    parser.add_argument(
        "-o", "--output", default="Upper_GI_Supportive_Care_Guide.pdf"
    )
    parser.add_argument("--patient", default="", help="Patient name (blank = generic)")
    parser.add_argument("--doctor", default=DEFAULTS["doctor_name"])
    parser.add_argument("--institution", default=DEFAULTS["institution"])
    parser.add_argument("--locations", default=DEFAULTS["locations"])
    parser.add_argument("--phone", default=DEFAULTS["phone"])
    args = parser.parse_args()

    cfg = {
        **DEFAULTS,
        "patient_name": args.patient,
        "doctor_name": args.doctor,
        "institution": args.institution,
        "locations": args.locations,
        "phone": args.phone,
    }
    path = build_guide(args.output, cfg)
    print(f"Generated: {path}")
