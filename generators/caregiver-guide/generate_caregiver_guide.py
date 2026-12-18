#!/usr/bin/env python3
"""
Caregiver Guide for Radiation Therapy — PDF Generator
Generates a polished, caregiver-facing PDF guide for care partners of RT patients.
Customizable: doctor name, institution, contact info, version date.
Focus: Primary caregivers (spouse, parent, adult child, friend) supporting RT patients.
"""
from __future__ import annotations

import sys
import os
from xml.sax.saxutils import escape as xml_escape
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
        [Paragraph(c, ST["table_cell_bold"] if i in (0, len(row) - 1) else ST["table_cell"])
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
                        "Caregiver Guide — Radiation Therapy Support")
        self.drawRightString(PAGE_W - MARGIN_R, PAGE_H - MARGIN_T + 18,
                             self.cfg["doctor_name"])
        # footer
        self.setFont("Helvetica", 8)
        self.setFillColor(GRAY_MED)
        self.drawCentredString(PAGE_W / 2, MARGIN_B - 20, f"Page {page_num - 1}")
        self.restoreState()


def esc(val) -> str:
    return xml_escape(str(val))


# ── Document builder ───────────────────────────────────────────
def build_guide(output_path: str, cfg: dict | None = None):
    cfg = {**DEFAULTS, **(cfg or {})}
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 0.8 * inch))
    story.append(Paragraph("Your Guide to Caregiving", ST["cover_title"]))
    story.append(Paragraph("During Radiation Therapy", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Practical Support, Self-Care &amp; Resources for Care Partners", ST["cover_sub"]))
    story.append(spacer(30))

    if cfg.get("patient_name"):
        story.append(Paragraph(f"Prepared for: <b>{esc(cfg['patient_name'])}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    if cfg.get("doctor_name"):
        story.append(Paragraph(esc(cfg["doctor_name"]), ST["cover_author"]))
    if cfg.get("specialty"):
        story.append(Paragraph(esc(cfg["specialty"]), ST["cover_author"]))
    loc_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("locations"):
        loc_parts.append(esc(cfg["locations"]))
    if loc_parts:
        story.append(Paragraph(" \u2014 ".join(loc_parts), ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based guidance from NCCN, ASCO, MASCC skin-care guidance, Cancer Support Community, and caregiver research",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── SECTION 1: WELCOME — YOU MATTER TOO ─────────────────
    story.append(section("Section 1: Welcome — You Matter Too"))
    story.append(body("Many cancer caregivers have anxiety, sadness, poor sleep, money worries, or a heavy workload. "
                      "Caregiving may take a few hours a week or more than a full-time job. The workload depends on treatment, "
                      "symptoms, travel, household duties, and the help available. These concerns are common, and they deserve support."))
    story.append(spacer(6))

    story.append(body("As a primary caregiver during radiation therapy (RT), you are taking on one of the most meaningful "
                      "and challenging roles a person can undertake. This guide is designed specifically for you — whether you're "
                      "a spouse, parent, adult child, or friend."))
    story.append(spacer(6))

    story.append(sub("What Radiation Therapy Looks Like"))
    story.append(body("Radiation schedules vary. Some people have one treatment or a few visits. Others have treatment over several "
                      "weeks. Side effects depend on the body area treated, the treatment plan, other cancer medicines, and the person's "
                      "health. Some people need little help, while others need substantial help. Symptoms may build during treatment or "
                      "peak after it ends, and recovery can take longer than a few weeks. Use the written schedule and symptom plan from "
                      "the radiation team."))
    story.append(spacer(6))

    story.append(sub("Your Role as a Caregiver"))
    story.append(body("You are likely managing many responsibilities on top of your other life obligations:"))
    story.append(bullet("<b>Transportation:</b> To and from daily RT appointments, follow-up visits, labs"))
    story.append(bullet("<b>Medication management:</b> Tracking prescriptions, setting reminders, monitoring for side effects"))
    story.append(bullet("<b>Emotional support:</b> Being present during fear, anger, sadness, and uncertainty"))
    story.append(bullet("<b>Side effect monitoring:</b> Recognizing when symptoms warrant a phone call to the medical team"))
    story.append(bullet("<b>Nutrition &amp; meals:</b> Preparing small frequent meals, managing appetite loss, hydration"))
    story.append(bullet("<b>Appointment coordination:</b> Keeping schedules, managing insurance, organizing medical records"))
    story.append(bullet("<b>Household management:</b> Tasks that your loved one can't manage due to fatigue"))
    story.append(spacer(6))

    story.append(callout("<b>Core message:</b> Caring for someone during treatment is hard work. You matter. Your health matters. "
                         "Taking care of yourself so you can care for them is not selfish — it's essential."))

    # ── SECTION 2: WHAT TO EXPECT — THE RT TIMELINE ──────────
    story.append(section("Section 2: What to Expect — The Radiation Therapy Timeline"))
    story.append(body("Understanding the treatment timeline helps you anticipate what your loved one will experience and what "
                      "support they'll need at each phase:"))
    story.append(spacer(6))

    timeline_data = [
        ["Pre-Treatment\n(Simulation Week)",
         "Planning CT scan, positioning, marks on skin. Minimal symptoms. Your role: attend if possible to understand the process, "
         "ask questions about timeline and side effects."],
        ["Weeks 1-2\nEarly Treatment",
         "Mild or no side effects. Patient continues normal activities. Your role: establish transportation routine, start medication "
         "tracking system, monitor mood/anxiety (treatment anxiety often peaks early)."],
        ["Weeks 3-4\nBuilding Side Effects",
         "Fatigue emerges, site-specific effects begin (skin redness, sore throat, nausea). Patient may miss work/school for first time. "
         "Your role: prepare freezer-friendly meals, delegate household tasks, encourage gentle movement."],
        ["Weeks 5-7\n(If applicable)\nPeak Side Effects",
         "Fatigue at maximum, skin reactions worsen, appetite loss common. This is the hardest week for most patients emotionally. "
         "Your role: increase support, monitor red flags, celebrate reaching the finish line."],
        ["Long-Term\n(Months to Years)",
         "Late effects may emerge (cardiac, pulmonary, fertility issues depending on site). Your role: support follow-up appointments, "
         "healthy lifestyle habits, watch for delayed side effects."],
    ]
    story.append(table_green(
        ["Treatment Phase", "What Happens | Caregiver Focus"],
        timeline_data,
        col_widths=[1.4*inch, 5.3*inch],
    ))
    story.append(spacer(6))

    # ── SECTION 3: PRACTICAL CAREGIVING SKILLS ────────────────
    story.append(section("Section 3: Practical Caregiving Skills"))

    story.append(sub("3A. Medication Management"))
    story.append(body("Help with medicines only if the patient wants you to. Keep one current list of prescription medicines, "
                      "over-the-counter medicines, vitamins, and supplements. Follow the newest label and ask your care team whether "
                      "each medicine is scheduled or used only when needed. Before using a pill organizer, ask a pharmacist which "
                      "medicines may go in it. Keep oral cancer medicines in their original containers and ask the pharmacist how to "
                      "handle and store them safely. If an opioid is prescribed, ask your care team about constipation, sleepiness, "
                      "driving, locked storage, disposal, and naloxone. Call 911 if the patient cannot be awakened or has slow or "
                      "difficult breathing."))
    story.append(bullet("<b>Updated medication list:</b> Maintain a current list with drug names, doses, and purposes. Bring to every appointment."))
    story.append(bullet("<b>Pharmacy coordination:</b> Confirm refills are available before they run out. Some medications take days to fill."))
    story.append(bullet("<b>Track side effects:</b> Note which medications help which side effects (e.g., \"ondansetron stops nausea within 30 min\")."))
    story.append(spacer(6))

    story.append(sub("3B. Appointment Coordination"))
    story.append(body("Radiation visits can be frequent, so staying organized helps:"))
    story.append(bullet("<b>Shared calendar:</b> Use a physical or digital calendar (Google Calendar, shared app) that you both can access."))
    story.append(bullet("<b>Backup transportation:</b> Identify 2-3 people who can drive if you are unavailable. Illness happens."))
    story.append(bullet("<b>Organized medical folder:</b> Keep insurance cards, ID, recent lab results, medication list, previous imaging, "
                        "pathology reports in one folder for every visit."))
    story.append(bullet("<b>Question list:</b> Jot down side effect questions during the week to ask at RT clinic."))
    story.append(bullet("<b>Follow-up scheduling:</b> At the final RT appointment, ask: 'When is the next follow-up visit? What should "
                        "we watch for?'"))
    story.append(spacer(6))

    story.append(sub("3C. Nutrition Support"))
    story.append(body("Appetite loss, nausea, and difficulty swallowing are common. Your nutrition support is critical:"))
    story.append(bullet("<b>Frequent small meals:</b> 6 small meals per day instead of 3 large ones. Lower threshold = easier to eat."))
    story.append(bullet("<b>High-protein foods:</b> Eggs, Greek yogurt, nuts, nut butters, lean meats, fish, cheese, cottage cheese, beans."))
    story.append(bullet("<b>Freezer meal prep:</b> Designate one day per week (Sunday is common) to prepare and freeze 10-15 individual meals. "
                        "Soups, casseroles, and marinated proteins freeze well."))
    story.append(bullet("Food and fluid needs are different for each person. Ask your care team or dietitian for the patient's goals, "
                        "the safest food and drink textures, and the right nutrition drink. Follow any fluid limit for heart or kidney "
                        "problems. Call the care team if swallowing is unsafe, weight is falling, urine becomes very dark or scarce, or "
                        "the patient is drinking much less than usual. Ask the care team before using herbal teas or supplements, "
                        "since some can interact with medicines or worsen reflux."))
    story.append(spacer(6))

    story.append(sub("3D. Skin Care Assistance"))
    story.append(body("Radiation therapy causes cumulative skin changes that peak 1-2 weeks after treatment ends. Your role in skin "
                      "care is important:"))
    story.append(bullet("Follow the skin plan from the radiation clinic. Wash gently with lukewarm water and a mild cleanser, then pat "
                        "dry. Use only products the radiation team approves. The team may recommend a prescription cream or a protective "
                        "film for some treatment areas. Do not put steroid cream on open, wet, weeping, infected, or ulcerated skin unless "
                        "the radiation team tells you to. Call the team the same day for open or wet skin, drainage, bad odor, increasing "
                        "pain, warmth, swelling, spreading color change, or fever of 100.4\u00b0F (38.0\u00b0C) or higher."))
    story.append(bullet("<b>Loose, soft clothing:</b> Avoid tight bras, belts, or seams over treatment area. Cotton is best."))
    story.append(bullet("<b>Sun protection:</b> Protect the treated area from sun (shade, clothing, and broad-spectrum SPF 30 or higher once skin is healed and approved by the radiation team)."))
    story.append(bullet("<b>Monitor for open sores:</b> If blisters or open wounds develop, call the radiation team the same day for wound care."))

    # ── SECTION 4: MANAGING SIDE EFFECTS AT HOME ──────────────
    story.append(section("Section 4: Managing Side Effects at Home"))
    story.append(body("Most side effects can be managed at home with the right support. Below are the most common effects and what you can do:"))
    story.append(spacer(6))

    story.append(sub("Fatigue (Most Common — Affects 50-80% of Patients)"))
    story.append(body("<b>When it happens:</b> Usually starts week 3, peaks mid-to-late treatment. <b>It is NOT relieved by rest alone.</b>"))
    story.append(bullet("Fatigue is common, but it varies. Let the patient decide which activities they can safely do, offer help with "
                        "harder tasks, and build in rest breaks. Call the care team for a major change in alertness, trouble waking, "
                        "confusion, new weakness, shortness of breath, fever, or fatigue that prevents drinking or basic self-care. "
                        "Fatigue often improves after treatment, but it may last longer than several weeks."))
    story.append(bullet("<b>Exercise actually helps:</b> Even 10-20 minute walks improve fatigue and mood. Encourage gentle movement."))
    story.append(bullet("<b>Frequent small meals:</b> Low blood sugar amplifies fatigue. Keep snacks available."))
    story.append(bullet("<b>Celebrate progress:</b> Reaching the end of each week is a big deal. Mark milestones."))
    story.append(spacer(6))

    story.append(sub("Skin Reactions (Location-Dependent)"))
    story.append(body("<b>Progression:</b> Redness -> peaking 1-2 weeks AFTER RT ends -> possible blisters in higher-dose areas -> healing "
                      "with potential permanent darkening."))
    story.append(bullet("<b>Red/irritated skin:</b> Follow the skin plan and products approved by the radiation team; use loose cotton clothing, avoid hot water, and protect skin from sun."))
    story.append(bullet("<b>Possible blisters (rare):</b> Only in high-dose areas. If open sores develop, call the radiation team the same day for wound care."))
    story.append(bullet("<b>Post-RT darkening:</b> Some permanent pigmentation change is normal. Usually fades partially over 6-12 months."))
    story.append(spacer(6))

    story.append(sub("Nausea (10-40% Depending on Treatment Site)"))
    story.append(body("<b>Most common in:</b> Abdominal, pelvic, or thoracic RT."))
    story.append(bullet("<b>Ginger:</b> Ginger may help some people with nausea, but it should not replace prescribed medicine. Ask the care "
                        "team before using it, especially if the patient takes blood thinners."))
    story.append(bullet("<b>Small bland meals:</b> White rice, plain chicken, crackers, toast, broth. Avoid greasy foods."))
    story.append(spacer(6))

    story.append(sub("Pain (Site-Dependent: Throat, Chest, Abdomen)"))
    story.append(body("Pain location depends on treatment site."))
    story.append(bullet("Do not use heat, ice, or massage on the treatment area unless the radiation team says it is safe. Also ask first "
                        "if the area has open skin, reduced feeling, swelling, a recent operation, a blood clot, or weak bone. Stop and call "
                        "the care team if pain or skin changes worsen."))
    story.append(bullet("<b>Position changes:</b> Help your loved one find comfortable positions with extra pillows."))
    story.append(spacer(12))

    story.append(bold("RED FLAGS: Call 911, Go to the ER, or Call Our Clinic Same Day"))
    story.append(spacer(4))
    story.append(body("<b>Call 911 now</b> for a first or new seizure, a seizure lasting 5 minutes or longer, repeated seizures without "
                      "recovery, chest pain or pressure, severe trouble breathing, fainting, inability to wake, sudden confusion, signs of "
                      "stroke (face drooping, arm weakness, speech trouble), uncontrolled bleeding, or immediate danger of self-harm. "
                      "<b>Seizure first aid:</b> move hard objects away, protect the head, turn the person on their side if you can, do not "
                      "hold them down, and put nothing in their mouth."))
    story.append(body("<b>Go to the ER now</b> for a fever of 100.4\u00b0F (38.0\u00b0C) or higher with shaking chills/feeling very ill or "
                      "while on chemotherapy (possible low white blood cells — tell the ER team about chemotherapy), coughing up or vomiting "
                      "blood, or new leg weakness / loss of bladder or bowel control. <b>Call the oncology team the same day</b> for the "
                      "other red flags below — do not wait for a set number of hours if the patient is getting worse."))
    story.append(spacer(4))

    red_flags_data = [
        ["First or new seizure, seizure lasting 5 minutes or longer, or repeated seizures",
         "Neurologic emergency (protect head, turn on side, put nothing in mouth)",
         "Call 911"],
        ["Chest pain/pressure, severe trouble breathing, fainting, inability to wake, sudden confusion, stroke signs, or uncontrolled bleeding",
         "Life-threatening emergency",
         "Call 911"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher while on chemotherapy (possible low white blood cells) or with shaking chills / feeling very ill",
         "Possible serious infection (febrile neutropenia); tell ER team about chemotherapy",
         "Go to ER now"],
        ["New leg weakness, numbness, or loss of bladder or bowel control",
         "Possible spinal cord compression \u2014 needs urgent imaging",
         "Go to ER now"],
        ["Coughing up blood or vomiting blood",
         "Urgent airway or bleeding evaluation needed",
         "Go to ER now (Call 911 if heavy or trouble breathing)"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher (not on chemotherapy and feeling stable)",
         "Possible infection needing same-day check",
         "Call clinic same day"],
        ["Severe skin breakdown, open/wet sores, drainage, or spreading redness",
         "Needs same-day wound care or infection evaluation",
         "Call clinic same day"],
        ["Trouble swallowing liquids/medicines, repeated vomiting, very dark/little urine, new dizziness, or worsening diarrhea",
         "Risk of dehydration or malnutrition",
         "Call clinic same day"],
        ["Uncontrolled pain despite medication, or new minor bleeding/bruising",
         "Needs dose adjustment or blood count check",
         "Call clinic same day"],
    ]
    story.append(table_red_flag(
        ["Red Flag Symptom", "Why It Matters", "Action"],
        red_flags_data,
        col_widths=[2.35*inch, 2.65*inch, 1.70*inch],
    ))
    story.append(spacer(6))
    story.append(callout("<b>When in doubt, call.</b> The cancer center has a nurse line for exactly these questions. It's better to call "
                         "and have it be nothing than to wait and have a problem escalate."))

    # ── SECTION 5: EMOTIONAL SUPPORT ──────────────────────────
    story.append(section("Section 5: Emotional Support — What to Say (and What Not To)"))
    story.append(body("Emotional support is an important part of care, but different people want different kinds of support. Ask what "
                      "helps. Some phrases can feel dismissive to some people, while others may find them comforting. Pay attention to "
                      "the patient's response. Try asking, 'Do you want me to listen, help solve the problem, or simply sit with you?'"))
    story.append(spacer(6))

    story.append(sub("What Your Loved One May Be Feeling"))
    story.append(body("Cancer treatment triggers real emotional responses:"))
    story.append(bullet("<b>Fear:</b> Of recurrence, of dying, of treatment not working, of becoming a burden"))
    story.append(bullet("<b>Anger:</b> 'Why me?' at the unfairness of the diagnosis"))
    story.append(bullet("<b>Sadness &amp; grief:</b> Loss of health, loss of time, loss of the life they expected to have"))
    story.append(bullet("<b>Withdrawal &amp; isolation:</b> Not wanting to see friends, feeling unlike themselves"))
    story.append(bullet("<b>Loss of control:</b> Daily appointments, medical decisions, body changes — nothing feels in their control"))
    story.append(bullet("<b>Guilt:</b> 'I'm a burden to my family,' 'I should be stronger,' 'I should be more grateful'"))
    story.append(spacer(6))

    story.append(sub("What Actually Helps Most"))
    story.append(body("<b>Here's the good news:</b> Listening without judgment is more powerful than advice."))
    story.append(spacer(4))
    story.append(Paragraph("<b>&bull; 'I'm here to listen'</b>", ST["body_bold"]))
    story.append(callout("Listening without trying to fix or minimize is the most powerful support. Let them talk. Let them cry. "
                         "You don't have to solve their fear — you just have to witness it."))
    story.append(Paragraph("<b>&bull; 'How can I help today?'</b>", ST["body_bold"]))
    story.append(callout("Ask specific questions instead of vague offers. 'What's for dinner tonight?' is better than 'Let me know if you need anything.'"))
    story.append(Paragraph("<b>&bull; 'I'm not going anywhere'</b>", ST["body_bold"]))
    story.append(callout("Consistency matters more than intensity. Daily presence beats occasional grand gestures."))
    story.append(Paragraph("<b>&bull; 'Your feelings are valid'</b>", ST["body_bold"]))
    story.append(callout("Don't try to talk them out of their fear or sadness. Validate what they're feeling, even if you think they're being too negative."))
    story.append(Paragraph("<b>&bull; Sit together in silence</b>", ST["body_bold"]))
    story.append(callout("Presence matters more than words. Sometimes just being in the same room while they rest is exactly what they need."))
    story.append(spacer(6))

    story.append(sub("What to Avoid"))
    story.append(bullet("<b>'Stay positive!'</b> — Dismisses real emotions. Implies their fear is weakness. Avoid."))
    story.append(bullet("<b>'Everything happens for a reason'</b> — Often offensive. Implies this suffering is somehow deserved or meaningful. Avoid."))
    story.append(bullet("<b>'I know how you feel'</b> — You don't. Unless you've had cancer, don't claim to understand."))
    story.append(bullet("<b>'At least it's not...'</b> — Minimizes their experience. Cancer is cancer."))
    story.append(bullet("<b>'You'll be fine'</b> — False reassurance when they're expressing fear. Invalidates their worry."))
    story.append(bullet("<b>'Have you tried...' (alternative medicine, diet, supplements)</b> — Implies conventional treatment is insufficient. Avoid unsolicited advice."))
    story.append(spacer(6))

    story.append(callout("<b>Remember:</b> You don't need to fix their feelings. <b>Being present, consistent, and honest is the most powerful form of support.</b> "
                         "Your loved one doesn't need you to have all the answers. They need you to show up."))

    # ── SECTION 6: COMMUNICATING WITH THE MEDICAL TEAM ────────
    story.append(section("Section 6: Communicating with the Medical Team"))
    story.append(body("Ask the patient what help they want and what information may be shared. With the patient's agreement, you can "
                      "join visits, take notes, and help ask questions. It is normal for part of a visit to be private. Written permission "
                      "is usually needed for full record or portal access, so ask the clinic which form it uses. The patient can change "
                      "these choices at any time."))
    story.append(spacer(6))

    story.append(sub("Before Appointments"))
    story.append(bullet("<b>Write down questions</b> during the week. Patients under stress miss ~50% of what's discussed in appointments."))
    story.append(bullet("<b>Bring updated medication list</b> (including supplements and OTC drugs)."))
    story.append(bullet("<b>Clarify your role:</b> Will you be in the exam room? Clinic waiting room? Taking notes? Confirm with your loved one."))
    story.append(spacer(6))

    story.append(sub("During Appointments"))
    story.append(bullet("<b>'I have questions'</b> — Say this at the start so the doctor budgets time."))
    story.append(bullet("<b>Take notes</b> or ask if you can record (ask permission first). Write down: diagnosis details, treatment plan, "
                        "expected side effects, medications, red flags, when to call."))
    story.append(bullet("<b>Ask 'What warrants a phone call vs. manage at home?'</b> — Clear threshold prevents both unnecessary calls and missed problems."))
    story.append(bullet("<b>Repeat back:</b> 'So the plan is X, with appointment on Y date?' Confirms understanding."))
    story.append(spacer(6))

    story.append(sub("After Appointments"))
    story.append(bullet("<b>Schedule next visit</b> before leaving the clinic (or call within 48 hours if scheduling is delayed)."))
    story.append(bullet("<b>Pick up prescriptions same day</b> when possible, or confirm they're ready before the weekend."))
    story.append(bullet("<b>Summarize discussion</b> with your loved one if they didn't attend."))
    story.append(bullet("<b>File all paperwork</b> in your organized medical folder."))
    story.append(spacer(6))

    # ── SECTION 7: TAKING CARE OF YOURSELF ────────────────────
    story.append(section("Section 7: Taking Care of Yourself"))
    story.append(body("You cannot pour from an empty cup. Your health matters."))
    story.append(spacer(6))

    story.append(sub("Red Flags for Caregiver Burnout"))
    story.append(body("Do you recognize any of these?"))
    story.append(bullet("Persistent anxiety or sense of dread"))
    story.append(bullet("Sleep disturbance (insomnia, early waking, nightmares)"))
    story.append(bullet("Appetite changes or significant weight changes"))
    story.append(bullet("Inability to take breaks without guilt"))
    story.append(bullet("Feeling trapped or resentful"))
    story.append(bullet("Physical symptoms: headaches, body aches, chronic pain"))
    story.append(bullet("Losing interest in things you used to enjoy"))
    story.append(bullet("Difficulty concentrating at work"))
    story.append(bullet("Feeling like you're failing at caregiving (you're not)"))
    story.append(spacer(6))

    story.append(sub("What Actually Helps — Evidence-Based Strategies"))
    story.append(bullet("<b>Accept help &amp; build a team:</b> Identify 3-5 people (family, friends, neighbors) and assign specific tasks. "
                        "Example: 'Maria brings meals Mondays,' 'Bob handles yard work.' Don't turn down offers."))
    story.append(bullet("Choose one realistic way to care for your health. It might be movement, sleep, a meal, quiet time, a medical "
                        "visit, or asking someone else to take a task. Any safe amount of movement can count. Take breaks when you can; "
                        "a useful break may be brief or long. Self-care should lower your load, not become another test you can fail."))
    story.append(bullet("<b>Maintain YOUR medical appointments:</b> Your own health doesn't go on pause. Regular checkups, dentist, eye doctor — do them."))
    story.append(bullet("<b>Set boundaries:</b> It's okay to say no. It's okay to take a night off. It's okay to need alone time."))
    story.append(bullet("<b>Maintain social connections:</b> Don't isolate. Keep friendships active, even if briefly."))
    story.append(spacer(6))

    story.append(sub("Professional Support for You"))
    story.append(body("A distress rating can start a conversation, but there is no single caregiver cutoff that fits everyone. Ask for "
                      "help if worry, sadness, anger, poor sleep, substance use, hopelessness, or feeling trapped affects daily life. A "
                      "caregiver-specific screening tool can help match support to your needs, but it is not a diagnosis. If you may hurt "
                      "yourself or someone else, call or text 988 now. Call 911 for immediate danger."))
    story.append(bullet("<b>Oncology social worker:</b> Available at most cancer centers, usually free. They understand caregiver burden."))
    story.append(bullet("<b>CancerCare:</b> Free online caregiver support groups are open to anyone in the U.S. Free individual counseling is for New York and New Jersey residents. Call 1-800-813-4673 or visit cancercare.org"))
    story.append(bullet("<b>Cancer Support Community:</b> Free support groups for caregivers. In-person and virtual options."))
    story.append(bullet("<b>Therapy, counseling, or palliative care:</b> Ask what is available in person, by phone, or by video and what "
                        "your insurance covers. A large study found similar patient quality of life with video and in-person palliative "
                        "care, but it did not prove that all online therapy is identical to in-person care. Choose the format that fits "
                        "the person, the problem, and the services available."))
    story.append(bullet("<b>Your own doctor:</b> Talk to your primary care physician about caregiver burnout. Screening for depression is standard."))
    story.append(spacer(6))

    story.append(callout("<b>Remember:</b> Taking care of yourself is not selfish. It's essential. Your loved one needs you healthy and present more than they need you to martyr yourself."))

    # ── SECTION 8: FINANCIAL & LOGISTICAL RESOURCES ──────────
    story.append(section("Section 8: Financial &amp; Logistical Resources"))
    story.append(body("Cancer treatment is expensive. Many resources exist to help. Here are the most useful:"))
    story.append(spacer(6))

    story.append(sub("Transportation"))
    story.append(bullet("<b>Hospital-based transport:</b> Many cancer centers have partnerships with Uber Health or other rideshare programs. Ask social work."))
    story.append(bullet("<b>Rideshare programs:</b> Some insurance plans cover Uber/Lyft for medical appointments. Check your plan."))
    story.append(spacer(6))

    story.append(sub("Financial Assistance &amp; Grants"))
    story.append(bullet("<b>Family Reach:</b> Limited emergency help with non-medical costs; your care team or social worker applies for you. familyreach.org"))
    story.append(bullet("<b>Triage Cancer:</b> Free legal and financial education for cancer patients. triagecancer.org"))
    story.append(bullet("<b>Hospital financial counselor:</b> Most cancer centers have financial aid counselors. <b>Ask to speak with them.</b> "
                        "They know about grants and programs you may qualify for."))
    story.append(spacer(6))

    story.append(sub("FMLA (Family Medical Leave Act)"))
    story.append(body("<b>What it is:</b> Up to 12 weeks of unpaid leave per year to care for a spouse, child, or parent with a serious health condition."))
    story.append(body("Federal FMLA may provide unpaid, job-protected leave for eligible workers caring for a spouse, child, or parent. "
                      "Work history, hours, employer size, work location, and family relationship rules apply. State leave and employer "
                      "benefits are separate. Check with human resources and the U.S. Department of Labor. Grants, counseling, and "
                      "volunteer rides depend on eligibility, current funding, location, and availability. Ask an oncology social worker "
                      "or navigator to check what is open now, apply early, and make a backup transportation plan."))
    story.append(body("<b>Important:</b> FMLA does NOT provide income. You're unpaid during the leave. But your job is protected and health "
                      "insurance continues."))
    story.append(body("<b>Some states offer paid family leave:</b> California, New York, New Jersey, and others pay a percentage of your salary. "
                      "Check your state labor board."))
    story.append(spacer(6))

    story.append(sub("Insurance Navigation"))
    story.append(bullet("<b>Financial counselor at cancer center:</b> Ask to speak with the hospital's financial counselor or patient advocate. "
                        "They can help navigate insurance denials and find coverage."))
    story.append(bullet("<b>Insurance company case manager:</b> Many insurance plans assign a case manager for cancer patients. Ask your insurance "
                        "company for yours."))
    story.append(bullet("<b>Patient advocacy organizations:</b> Disease-specific groups (Leukemia &amp; Lymphoma Society, Breast Cancer Network, etc.) "
                        "often have navigators who help with insurance."))

    # ── SECTION 9: WHEN TREATMENT ENDS ───────────────────────
    story.append(section("Section 9: When Treatment Ends"))
    story.append(body("<b>Treatment ending is both relief and surprisingly anxiety-provoking.</b> Many caregivers and patients feel lost when "
                      "the daily structure and professional support disappear."))
    story.append(spacer(6))

    story.append(sub("Your Role Shifts"))
    story.append(body("You transition from medical coordinator to <b>wellness partner.</b> Instead of managing daily RT logistics, you're now supporting:"))
    story.append(bullet("<b>Healing:</b> Recovery can take longer than a few weeks. Be patient with slower-than-expected recovery."))
    story.append(bullet("<b>Follow-up compliance:</b> Oncology follow-ups, cardiac monitoring, thyroid screening (depending on RT site). "
                        "Keep these appointments religiously."))
    story.append(bullet("<b>Wellness habits:</b> Exercise together, prepare heart-healthy meals, maintain healthy weight, support stress management."))
    story.append(bullet("<b>Emotional adjustment:</b> Your loved one may experience post-treatment depression or anxiety when the treatment structure ends."))
    story.append(spacer(6))

    story.append(sub("Critical: Get a Survivorship Care Plan"))
    story.append(body("<b>At the final RT visit, ask:</b> 'Can we have a written follow-up plan? When are the next appointments? "
                      "What symptoms should we watch for? What are the late effects I need to monitor?'"))
    story.append(spacer(4))
    story.append(body("A good survivorship care plan includes:"))
    story.append(bullet("Follow-up schedule (when to see oncology, cardiology, other specialists)"))
    story.append(bullet("Screening tests by date (echocardiograms, cardiac stress tests, thyroid ultrasounds, etc.)"))
    story.append(bullet("Late effects to watch for (depends on RT site: cardiac, pulmonary, secondary cancers, fertility, etc.)"))
    story.append(bullet("Lifestyle recommendations (exercise, diet, smoking cessation, alcohol limits)"))
    story.append(bullet("Contact information for questions"))
    story.append(spacer(6))

    story.append(sub("Replace Daily RT with New Routines"))
    story.append(body("The daily RT appointments provide structure and a sense of 'doing something' to fight cancer. Ending that is disorienting. "
                      "Create new shared routines:"))
    story.append(bullet("<b>Walking together:</b> 30-minute walks 5 days/week. Exercise + quality time + outdoors."))
    story.append(bullet("<b>Heart-healthy cooking:</b> Prepare Mediterranean or DASH diet meals together."))
    story.append(bullet("<b>Regular check-ins:</b> Weekly conversations about how they're feeling, any concerning symptoms, emotional adjustments."))
    story.append(bullet("<b>Mark anniversaries:</b> 'It's been 6 months since your last RT treatment' milestones."))
    story.append(spacer(6))

    story.append(callout("<b>Late effects are real.</b> Side effects can appear months or years after RT ends (cardiac disease, secondary cancers, "
                         "pulmonary problems depending on site). Your support for follow-up compliance is as important as your support during treatment."))

    # ── WHEN TO SEEK HELP: ESCALATION GUIDE ─────────────────
    story.append(section("When to Seek Help: Escalation Guide"))
    story.append(body("As a caregiver, you need to know when to act. Here is a three-tier guide matching Section 4:"))
    story.append(spacer(4))

    story.append(sub("Call 911"))
    story.append(bullet("First or new seizure, seizure lasting 5 minutes or longer, or repeated seizures without recovery"))
    story.append(bullet("Loss of consciousness, fainting, or inability to wake"))
    story.append(bullet("Severe trouble breathing or chest pain / pressure"))
    story.append(bullet("Signs of stroke (face drooping, arm weakness, speech difficulty) or sudden confusion"))
    story.append(bullet("Uncontrolled bleeding, or immediate danger of self-harm (call or text 988 for crisis support)"))
    story.append(spacer(4))

    story.append(sub("Go to the ER Now"))
    story.append(bullet("Fever of 100.4\u00b0F (38.0\u00b0C) or higher with shaking chills / feeling very ill, or while on chemotherapy (possible low white blood cells)"))
    story.append(bullet("New weakness in legs, numbness, or loss of bladder/bowel control (possible spinal cord compression)"))
    story.append(bullet("Coughing up blood or vomiting blood (call 911 if heavy or trouble breathing)"))
    story.append(spacer(4))

    story.append(sub("Call the Radiation Team Same Day"))
    story.append(bullet("Fever of 100.4\u00b0F (38.0\u00b0C) or higher (if not on chemotherapy and feeling stable)"))
    story.append(bullet("New or worsening skin breakdown, open/wet sores, drainage, or spreading redness at the treatment site"))
    story.append(bullet("Persistent diarrhea (>4 loose stools/day), repeated vomiting, or trouble swallowing liquids/medicines"))
    story.append(bullet("New or worsening pain not controlled by current medications, or new minor bleeding/bruising"))
    story.append(bullet("Signs of dehydration (very dark or very little urine, dizziness on standing)"))
    story.append(spacer(4))

    story.append(callout("<b>Tell any ER or urgent-care clinician</b> about your loved one's cancer diagnosis, current treatment, "
                         "and all medications \u2014 especially immunotherapy, chemotherapy, or steroids."))

    # ── PALLIATIVE CARE vs HOSPICE ────────────────────────────
    story.append(section("Understanding Palliative Care vs. Hospice"))
    story.append(body("These terms are often confused, but they are different:"))
    story.append(spacer(4))

    story.append(sub("Palliative Care"))
    story.append(body("Palliative care helps with symptoms, stress, family communication, and quality of life while cancer treatment "
                      "continues. It can support both the patient and the caregiver. Ask for a referral when either person needs more "
                      "help. Do not guess how to lift, transfer, give tube feeding, manage a wound, or handle cancer medicine. Ask the "
                      "care team to teach the task and watch you show it back. Some insurance plans cover caregiver skills training when "
                      "it is part of the patient's care plan; ask what is available and covered."))
    story.append(spacer(4))

    story.append(sub("Hospice"))
    story.append(body("Hospice is for patients with a prognosis of <b>6 months or less</b> who choose to focus on comfort "
                      "rather than curative treatment. It provides comprehensive support (medical, emotional, spiritual) for "
                      "both the patient and family. Hospice does not mean 'giving up' \u2014 it means choosing quality of life "
                      "as the primary goal."))

    # ── SECTION 10: RESOURCES & PRODUCTS ──────────────────────
    story.append(section("Section 10: Recommended Resources &amp; Products"))
    story.append(body("Below are commonly helpful products and services with estimated costs. These are suggestions, not endorsements."))
    story.append(spacer(6))

    products = [
        ["Nutrition", "Boost VHC shakes (27-pack)",                  "~$55"],
        ["Nutrition", "Ensure Max Protein shakes",                   "~$30"],
        ["Skin Care", "CeraVe moisturizing cream",                   "~$16"],
        ["Skin Care", "Aquaphor healing ointment",                   "~$12"],
        ["Comfort", "Soft cotton clothing for treatment area",       "~$20–40"],
        ["Organization", "Weekly pill organizer",                    "~$8"],
        ["Organization", "Medical binder/folder system",             "~$10"],
        ["Caregiver Mental Health", "CancerCare counseling (NY/NJ residents)", "Free"],
        ["Caregiver Mental Health", "Cancer Support Community",      "Free"],
        ["Caregiver Mental Health", "Therapy/counseling",            "Insurance-dependent"],
        ["Transportation", "American Cancer Society Road to Recovery", "Free"],
        ["Exercise", "Home yoga mat + online classes (YouTube free)", "~$20 mat"],
    ]

    prod_table = Table(
        [[Paragraph("Category", ST["table_header"]),
          Paragraph("Product/Service", ST["table_header"]),
          Paragraph("Est. Cost", ST["table_header"])]] +
        [[Paragraph(cat, ST["table_cell_bold"]),
          Paragraph(prod, ST["table_cell"]),
          Paragraph(cost, ST["table_cell"])]
         for cat, prod, cost in products],
        colWidths=[1.0*inch, 3.5*inch, 1.2*inch],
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
    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    header_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("specialty"):
        header_parts.append(esc(cfg["specialty"]))
    if header_parts:
        story.append(sub(" \u2014 ".join(header_parts)))
    if cfg.get("address_1"):
        story.append(body(esc(cfg["address_1"])))
        story.append(spacer(4))
    if cfg.get("address_2"):
        story.append(body(esc(cfg["address_2"])))
        story.append(spacer(4))

    story.append(sub("Phone &amp; Emergency Numbers"))
    if cfg.get("phone"):
        story.append(bold(f"Phone: {esc(cfg['phone'])}"))
    else:
        story.append(bold("Your care team phone: ___________________________"))
    story.append(spacer(4))
    story.append(bold("Life-threatening emergency: Call 911."))
    story.append(body("<b>988 Suicide &amp; Crisis Lifeline:</b> Call or text 988 (24/7 free, confidential mental health and crisis support)"))
    story.append(body("<b>Poison Help:</b> 1-800-222-1222 (24/7 help for accidental medication errors or overdoses)"))
    story.append(spacer(6))

    story.append(sub("Caregiver Support Resources (All Free or Low-Cost)"))
    story.append(body("<b>CancerCare:</b> 1-800-813-4673 | Free online caregiver support groups (U.S.); free counseling for NY/NJ residents"))
    story.append(body("<b>Cancer Support Community:</b> 1-888-793-9355 | Free support groups"))
    story.append(body("<b>American Cancer Society:</b> 1-800-227-2345 | Transportation, lodging, support programs"))
    story.append(body("<b>Oncology Social Worker:</b> Ask your cancer center for a referral to an oncology social worker or local therapist"))
    story.append(spacer(20))

    story.append(hr())
    sig_lines = []
    if cfg.get("doctor_name"):
        sig_lines.append(f"<b>{esc(cfg['doctor_name'])}</b>")
    if cfg.get("specialty"):
        sig_lines.append(esc(cfg["specialty"]))
    _loc_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("locations"):
        _loc_parts.append(esc(cfg["locations"]))
    if _loc_parts:
        sig_lines.append(" \u2014 ".join(_loc_parts))
    sig_lines.append(f"Document Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}")
    story.append(Paragraph("<br/>".join(sig_lines),
                            ParagraphStyle("closing", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=9, leading=13,
                                           textColor=GRAY_MED)))

    story.append(spacer(12))
    story.append(Paragraph("<b>You are doing one of the hardest and most meaningful things a person can do. Take care of yourself "
                           "so you can take care of them.</b>",
                            ParagraphStyle("final", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=11, leading=15,
                                           textColor=TEAL, fontName="Helvetica-Bold")))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("caregiver")))

    # ── BUILD ────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Caregiver Guide — Radiation Therapy Support",
        author=cfg["doctor_name"],
        subject="Patient Caregiver Guide for Radiation Therapy",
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
    parser = argparse.ArgumentParser(description="Generate Caregiver Guide PDF")
    parser.add_argument("-o", "--output", default="Caregiver_Guide.pdf")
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
