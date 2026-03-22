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
                        "Caregiver Guide — Radiation Therapy Support")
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
    story.append(Spacer(1, 0.8 * inch))
    story.append(Paragraph("Your Guide to Caregiving", ST["cover_title"]))
    story.append(Paragraph("During Radiation Therapy", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Practical Support, Self-Care & Resources for Care Partners", ST["cover_sub"]))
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
    story.append(Paragraph("Evidence-based guidance from NCCN, ASCO, MASCC, Cancer Support Community, and caregiver research",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── SECTION 1: WELCOME — YOU MATTER TOO ─────────────────
    story.append(section("Section 1: Welcome — You Matter Too"))
    story.append(body("<b>Caregiver distress is common: about one-third of cancer caregivers report depression symptoms, "
                      "about one-third report anxiety symptoms, and roughly half report substantial caregiver burden.</b> "
                      "You are not alone, and this guide exists because your wellbeing matters as much as your loved one's."))
    story.append(spacer(6))

    story.append(body("As a primary caregiver during radiation therapy (RT), you are taking on one of the most meaningful "
                      "and challenging roles a person can undertake. This guide is designed specifically for you — whether you're "
                      "a spouse, parent, adult child, or friend."))
    story.append(spacer(6))

    story.append(sub("What Radiation Therapy Looks Like"))
    story.append(body("<b>Schedule:</b> Daily appointments, 5 days per week, for 2-7 weeks depending on the diagnosis and "
                      "treatment plan. Each session typically lasts 15-30 minutes, though the entire clinic visit may take 1-2 hours "
                      "with waiting time."))
    story.append(spacer(4))
    story.append(body("<b>Cumulative effects:</b> Unlike chemotherapy, which works systemically, radiation therapy side effects are "
                      "cumulative and location-specific. Side effects typically <b>peak mid-to-late treatment</b> and gradually resolve "
                      "over 2-6 weeks after RT ends. Overall, RT side effects are <b>significantly milder than chemotherapy.</b>"))
    story.append(spacer(6))

    story.append(sub("Your Role as a Caregiver"))
    story.append(body("You are likely managing many responsibilities on top of your other life obligations:"))
    story.append(bullet("<b>Transportation:</b> To and from daily RT appointments, follow-up visits, labs"))
    story.append(bullet("<b>Medication management:</b> Tracking prescriptions, setting reminders, monitoring for side effects"))
    story.append(bullet("<b>Emotional support:</b> Being present during fear, anger, sadness, and uncertainty"))
    story.append(bullet("<b>Side effect monitoring:</b> Recognizing when symptoms warrant a phone call to the medical team"))
    story.append(bullet("<b>Nutrition & meals:</b> Preparing small frequent meals, managing appetite loss, hydration"))
    story.append(bullet("<b>Appointment coordination:</b> Keeping schedules, managing insurance, organizing medical records"))
    story.append(bullet("<b>Household management:</b> Tasks that your loved one can't manage due to fatigue"))
    story.append(spacer(6))

    story.append(body("<b>Average caregiving burden:</b> 32.9 hours per week — equivalent to a full-time job <b>on top of your other "
                      "responsibilities.</b> This is significant, and it often goes unacknowledged."))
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
        ["Early Recovery\n(2-6 weeks post-RT)",
         "Side effects resolve dramatically. Energy returns. Back to normal activities. Your role: support follow-up compliance, help "
         "with continued nutrition, recognize and address post-treatment emotional shifts."],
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

    story.append(callout("<b>Key perspective:</b> Side effects from radiation therapy are generally <b>much milder than chemotherapy.</b> "
                         "Most patients continue working or going to school during treatment. Your primary support focus is transportation, "
                         "emotional presence, and nutrition — not intensive medical care."))

    # ── SECTION 3: PRACTICAL CAREGIVING SKILLS ────────────────
    story.append(section("Section 3: Practical Caregiving Skills"))

    story.append(sub("3A. Medication Management"))
    story.append(body("Tracking medications is one of your most critical tasks. Patients under stress miss or misremember doses."))
    story.append(bullet("<b>Weekly pill organizer:</b> Fill at the start of each week. Include all medications (prescription + OTC)."))
    story.append(bullet("<b>Phone reminders:</b> Set alarms for key medications (nausea meds before meals, pain meds on schedule)."))
    story.append(bullet("<b>Updated medication list:</b> Maintain a current list with drug names, doses, and purposes. Bring to every appointment."))
    story.append(bullet("<b>Pharmacy coordination:</b> Confirm refills are available before they run out. Some medications take days to fill."))
    story.append(bullet("<b>Track side effects:</b> Note which medications help which side effects (e.g., \"ondansetron stops nausea within 30 min\")."))
    story.append(spacer(6))

    story.append(sub("3B. Appointment Coordination"))
    story.append(body("5 appointments per week for 2-7 weeks requires systematic organization:"))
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
    story.append(bullet("<b>Anti-nausea foods:</b> Ginger tea, lemon water, peppermint candy, saltines. Keep bedside for morning nausea."))
    story.append(bullet("<b>High-calorie options if appetite loss:</b> Boost VHC, Ensure Max Protein, peanut butter, avocado, olive oil drizzled "
                        "on vegetables, full-fat yogurt. Aim for 2,000+ calories daily."))
    story.append(bullet("<b>Hydration tracking:</b> Dehydration is serious. Aim for 8-10 glasses of water daily. Use insulated tumbler with straw."))
    story.append(spacer(6))

    story.append(sub("3D. Skin Care Assistance"))
    story.append(body("Radiation therapy causes cumulative skin changes that peak 1-2 weeks after treatment ends. Your role in skin "
                      "care is important:"))
    story.append(bullet("<b>Gentle hand-washing only:</b> No washcloths, loofahs, or scrubbing on the treatment site. Warm (not hot) water and gentle soap."))
    story.append(bullet("<b>Fragrance-free moisturizer, 2x daily:</b> Apply after skin is patted (not rubbed) dry. Recommended: Cetaphil, "
                        "CeraVe, Aquaphor. Heavy creams work better than lotions."))
    story.append(bullet("<b>Loose, soft clothing:</b> Avoid tight bras, belts, or seams over treatment area. Cotton is best."))
    story.append(bullet("<b>Sun protection:</b> SPF 50+ year-round on the treated area for at least 1 year post-RT, even if skin appears healed."))
    story.append(bullet("<b>Monitor for open sores:</b> If blisters or open wounds develop, call the cancer center immediately for wound care."))

    # ── SECTION 4: MANAGING SIDE EFFECTS AT HOME ──────────────
    story.append(section("Section 4: Managing Side Effects at Home"))
    story.append(body("Most side effects can be managed at home with the right support. Below are the most common effects and what you can do:"))
    story.append(spacer(6))

    story.append(sub("Fatigue (Most Common — Affects 50-80% of Patients)"))
    story.append(body("<b>When it happens:</b> Usually starts week 3, peaks mid-to-late treatment. <b>It is NOT relieved by rest alone.</b>"))
    story.append(bullet("<b>Expect complete exhaustion:</b> Your loved one may sleep 12+ hours and still feel tired. This is normal and temporary."))
    story.append(bullet("<b>Exercise actually helps:</b> Even 10-20 minute walks improve fatigue and mood. Encourage gentle movement."))
    story.append(bullet("<b>Delegate household tasks:</b> Your loved one cannot do laundry, dishes, yard work, or heavy lifting during RT. "
                        "This is not laziness — it's biology."))
    story.append(bullet("<b>Frequent small meals:</b> Low blood sugar amplifies fatigue. Keep snacks available."))
    story.append(bullet("<b>Celebrate progress:</b> Reaching the end of each week is a big deal. Mark milestones."))
    story.append(bullet("<b>Timeline:</b> Fatigue resolves within 4-6 weeks post-RT for most patients."))
    story.append(spacer(6))

    story.append(sub("Skin Reactions (Location-Dependent)"))
    story.append(body("<b>Progression:</b> Redness → peaking 1-2 weeks AFTER RT ends → possible blisters in higher-dose areas → healing "
                      "with potential permanent darkening."))
    story.append(bullet("<b>Red/irritated skin:</b> Moisturize 2x daily (Cetaphil, CeraVe), loose clothing, SPF 50+ if exposed, avoid hot water."))
    story.append(bullet("<b>Peeling:</b> Expect dry, peeling skin. Resist the urge to pick. Continue moisturizing."))
    story.append(bullet("<b>Possible blisters (rare):</b> Only in high-dose areas. If open sores develop, call the cancer center for wound care immediately."))
    story.append(bullet("<b>Post-RT darkening:</b> Some permanent pigmentation change is normal. Usually fades partially over 6-12 months."))
    story.append(spacer(6))

    story.append(sub("Nausea (10-40% Depending on Treatment Site)"))
    story.append(body("<b>Most common in:</b> Abdominal, pelvic, or thoracic RT."))
    story.append(bullet("<b>Primary medication:</b> Ondansetron (Zofran) is usually prescribed. Take <b>on schedule</b>, not just when nauseous."))
    story.append(bullet("<b>Ginger tea:</b> Steep fresh ginger or use ginger candy/lozenges. Evidence-based for nausea relief."))
    story.append(bullet("<b>Small bland meals:</b> White rice, plain chicken, crackers, toast, broth. Avoid greasy foods."))
    story.append(bullet("<b>Red flag:</b> If unable to keep fluids down >24 hours, call the cancer center. Risk of dehydration."))
    story.append(spacer(6))

    story.append(sub("Pain (Site-Dependent: Throat, Chest, Abdomen)"))
    story.append(body("Pain location depends on treatment site:"))
    story.append(bullet("<b>Take prescribed pain medication on schedule</b> — don't wait for pain to worsen. Staying ahead of pain is easier than catching up."))
    story.append(bullet("<b>Ice packs:</b> 15-20 minutes, wrapped in a thin cloth (not directly on skin). Helpful for general muscle soreness."))
    story.append(bullet("<b>Gentle massage:</b> Light massage of shoulder/neck muscles can help if not directly on treatment site."))
    story.append(bullet("<b>Position changes:</b> Help your loved one find comfortable positions with extra pillows."))
    story.append(bullet("<b>Heat (carefully):</b> Warm (not hot) baths or heating pads can help muscle tension."))
    story.append(spacer(12))

    story.append(bold("RED FLAGS TABLE — When to Call Immediately:"))
    story.append(spacer(4))

    red_flags_data = [
        ["Fever ≥100.4°F", "Possible infection"],
        ["Unable to keep fluids down >24 hours", "Dehydration risk"],
        ["Severe skin breakdown/open sores", "Needs wound care evaluation"],
        ["Uncontrolled pain despite medication", "May need dose adjustment"],
        ["Sudden confusion or seizure", "ER immediately"],
        ["New bleeding or bruising", "Blood count check needed"],
        ["Difficulty swallowing/severe throat pain", "Urgent evaluation"],
        ["Coughing up blood", "Emergency evaluation"],
    ]
    story.append(table_red_flag(
        ["Red Flag Symptom", "Why Call"],
        red_flags_data,
        col_widths=[2.4*inch, 3.3*inch],
    ))
    story.append(spacer(6))
    story.append(callout("<b>When in doubt, call.</b> The cancer center has a nurse line for exactly these questions. It's better to call "
                         "and have it be nothing than to wait and have a problem escalate."))

    # ── SECTION 5: EMOTIONAL SUPPORT ──────────────────────────
    story.append(section("Section 5: Emotional Support — What to Say (and What Not To)"))
    story.append(body("Radiation therapy is psychologically difficult. Your emotional support may matter more than any medication. "
                      "But knowing what to say is hard."))
    story.append(spacer(6))

    story.append(sub("What Your Loved One May Be Feeling"))
    story.append(body("Cancer treatment triggers real emotional responses:"))
    story.append(bullet("<b>Fear:</b> Of recurrence, of dying, of treatment not working, of becoming a burden"))
    story.append(bullet("<b>Anger:</b> 'Why me?' at the unfairness of the diagnosis"))
    story.append(bullet("<b>Sadness & grief:</b> Loss of health, loss of time, loss of the life they expected to have"))
    story.append(bullet("<b>Withdrawal & isolation:</b> Not wanting to see friends, feeling unlike themselves"))
    story.append(bullet("<b>Loss of control:</b> Daily appointments, medical decisions, body changes — nothing feels in their control"))
    story.append(bullet("<b>Guilt:</b> 'I'm a burden to my family,' 'I should be stronger,' 'I should be more grateful'"))
    story.append(spacer(6))

    story.append(sub("What Actually Helps Most"))
    story.append(body("<b>Here's the good news:</b> Listening without judgment is more powerful than advice."))
    story.append(spacer(4))
    story.append(Paragraph("<b>✓ 'I'm here to listen'</b>", ST["body_bold"]))
    story.append(callout("Listening without trying to fix or minimize is the most powerful support. Let them talk. Let them cry. "
                         "You don't have to solve their fear — you just have to witness it."))
    story.append(Paragraph("<b>✓ 'How can I help today?'</b>", ST["body_bold"]))
    story.append(callout("Ask specific questions instead of vague offers. 'What's for dinner tonight?' is better than 'Let me know if you need anything.'"))
    story.append(Paragraph("<b>✓ 'I'm not going anywhere'</b>", ST["body_bold"]))
    story.append(callout("Consistency matters more than intensity. Daily presence beats occasional grand gestures."))
    story.append(Paragraph("<b>✓ 'Your feelings are valid'</b>", ST["body_bold"]))
    story.append(callout("Don't try to talk them out of their fear or sadness. Validate what they're feeling, even if you think they're being too negative."))
    story.append(Paragraph("<b>✓ Sit together in silence</b>", ST["body_bold"]))
    story.append(callout("Presence matters more than words. Sometimes just being in the same room while they rest is exactly what they need."))
    story.append(spacer(6))

    story.append(sub("What to Avoid"))
    story.append(body("<b>These phrases often cause harm, even with good intent:</b>"))
    story.append(bullet("<b>'Stay positive!'</b> — Dismisses real emotions. Implies their fear is weakness. Avoid."))
    story.append(bullet("<b>'Everything happens for a reason'</b> — Often offensive. Implies this suffering is somehow deserved or meaningful. Avoid."))
    story.append(bullet("<b>'I know how you feel'</b> — You don't. Unless you've had cancer, don't claim to understand."))
    story.append(bullet("<b>'At least it's not...'</b> — Minimizes their experience. Cancer is cancer."))
    story.append(bullet("<b>'You'll be fine'</b> — False reassurance when they're expressing fear. Invalidates their worry."))
    story.append(bullet("<b>'You're so strong'</b> — Actually exhausting. They don't always feel strong. They feel scared."))
    story.append(bullet("<b>'Have you tried...' (alternative medicine, diet, supplements)</b> — Implies conventional treatment is insufficient. Avoid unsolicited advice."))
    story.append(spacer(6))

    story.append(callout("<b>Remember:</b> You don't need to fix their feelings. <b>Being present, consistent, and honest is the most powerful form of support.</b> "
                         "Your loved one doesn't need you to have all the answers. They need you to show up."))

    # ── SECTION 6: COMMUNICATING WITH THE MEDICAL TEAM ────────
    story.append(section("Section 6: Communicating with the Medical Team"))
    story.append(body("You are an extra set of ears and advocate during treatment. Here's how to maximize that role:"))
    story.append(spacer(6))

    story.append(sub("Before Appointments"))
    story.append(bullet("<b>Write down questions</b> during the week. Patients under stress miss ~50% of what's discussed in appointments."))
    story.append(bullet("<b>Bring updated medication list</b> (including supplements and OTC drugs)."))
    story.append(bullet("<b>Clarify your role:</b> Will you be in the exam room? Clinic waiting room? Taking notes? Confirm with your loved one."))
    story.append(bullet("<b>HIPAA release:</b> Have your loved one sign a release form so you can access records and participate in discussions."))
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

    story.append(callout("<b>You are an advocate.</b> Don't be shy about asking questions or asking for clarification. Good doctors welcome engaged family members. "
                         "If a provider makes you feel like a burden for asking questions, that's a sign of a problem."))

    # ── SECTION 7: TAKING CARE OF YOURSELF ────────────────────
    story.append(section("Section 7: Taking Care of Yourself"))
    story.append(body("<b>About one-third of cancer caregivers report depression, and about one-third report anxiety.</b> "
                      "You cannot pour from an empty cup. Your health matters."))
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
    story.append(bullet("<b>Accept help & build a team:</b> Identify 3-5 people (family, friends, neighbors) and assign specific tasks. "
                        "Example: 'Maria brings meals Mondays,' 'Bob handles yard work.' Don't turn down offers."))
    story.append(bullet("<b>Exercise:</b> Even 20 minutes per day of walking, cycling, or yoga reduces caregiver depression and anxiety measurably. "
                        "This is not optional — this is medicine for you."))
    story.append(bullet("<b>Maintain YOUR medical appointments:</b> Your own health doesn't go on pause. Regular checkups, dentist, eye doctor — do them."))
    story.append(bullet("<b>Set boundaries:</b> It's okay to say no. It's okay to take a night off. It's okay to need alone time."))
    story.append(bullet("<b>Respite care — take breaks without guilt:</b> Arrange for someone to stay with your loved one while you take 2-4 hours "
                        "for yourself. This is not abandonment. This is self-preservation."))
    story.append(bullet("<b>Dyadic exercise:</b> Exercise together (walks, yoga, swimming). Improves BOTH of your physical health and relationship quality."))
    story.append(bullet("<b>Maintain social connections:</b> Don't isolate. Keep friendships active, even if briefly."))
    story.append(spacer(6))

    story.append(sub("Professional Support for You"))
    story.append(body("<b>Only 16% of cancer clinics routinely screen caregivers for distress.</b> The NCCN Distress Thermometer "
                      "(a simple 0\u201310 scale) was designed for cancer care distress screening and can be used as a quick "
                      "self-check, but caregiver-specific tools such as CancerSupportSource\u2013Caregiver may better identify "
                      "caregiver needs. A score of 4+ on the DT warrants professional support. If you're struggling, ask for a referral:"))
    story.append(bullet("<b>Oncology social worker:</b> Available at most cancer centers, usually free. They understand caregiver burden."))
    story.append(bullet("<b>CancerCare:</b> Free individual counseling for caregivers. Call 1-800-813-4673 or visit cancercare.org"))
    story.append(bullet("<b>Cancer Support Community:</b> Free support groups for caregivers. In-person and virtual options."))
    story.append(bullet("<b>Therapy or counseling:</b> Insurance usually covers mental health. Ask for a referral or use your insurance to find providers. "
                        "<b>Telehealth therapy is equally effective</b> \u2014 a 2024 RCT of 1,250 patients showed virtual palliative care achieved "
                        "identical outcomes to in-person visits for both patients and caregivers."))
    story.append(bullet("<b>Your own doctor:</b> Talk to your primary care physician about caregiver burnout. Screening for depression is standard."))
    story.append(spacer(6))

    story.append(callout("<b>Remember:</b> Taking care of yourself is not selfish. It's essential. Your loved one needs you healthy and present more than they need you to martyr yourself."))

    # ── SECTION 8: FINANCIAL & LOGISTICAL RESOURCES ──────────
    story.append(section("Section 8: Financial & Logistical Resources"))
    story.append(body("Cancer treatment is expensive. Many resources exist to help. Here are the most useful:"))
    story.append(spacer(6))

    story.append(sub("Transportation"))
    story.append(bullet("<b>American Cancer Society Road to Recovery:</b> Free volunteer-driven transportation to/from RT appointments. "
                        "Call 1-800-227-2345 or visit cancer.org/roadtorecovery"))
    story.append(bullet("<b>Hospital-based transport:</b> Many cancer centers have partnerships with Uber Health or other rideshare programs. Ask social work."))
    story.append(bullet("<b>Rideshare programs:</b> Some insurance plans cover Uber/Lyft for medical appointments. Check your plan."))
    story.append(spacer(6))

    story.append(sub("Financial Assistance & Grants"))
    story.append(bullet("<b>CancerCare:</b> Grants for treatment-related costs (copayments, deductibles, medicines). Up to $200-$5,000. "
                        "cancercare.org or call 1-800-813-4673"))
    story.append(bullet("<b>Family Reach:</b> Emergency financial assistance for families. Sliding scale based on income. familyreach.org"))
    story.append(bullet("<b>Triage Cancer:</b> Free legal and financial education for cancer patients. triagecancer.org"))
    story.append(bullet("<b>Hospital financial counselor:</b> Most cancer centers have financial aid counselors. <b>Ask to speak with them.</b> "
                        "They know about grants and programs you may qualify for."))
    story.append(spacer(6))

    story.append(sub("FMLA (Family Medical Leave Act)"))
    story.append(body("<b>What it is:</b> Up to 12 weeks of unpaid leave per year to care for a seriously ill family member."))
    story.append(body("<b>Who qualifies:</b> You must work for a company with 50+ employees, have worked there ≥1 year, and work in a state "
                      "that covers FMLA."))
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
    story.append(bullet("<b>Patient advocacy organizations:</b> Disease-specific groups (Leukemia & Lymphoma Society, Breast Cancer Network, etc.) "
                        "often have navigators who help with insurance."))

    # ── SECTION 9: WHEN TREATMENT ENDS ───────────────────────
    story.append(section("Section 9: When Treatment Ends"))
    story.append(body("<b>Treatment ending is both relief and surprisingly anxiety-provoking.</b> Many caregivers and patients feel lost when "
                      "the daily structure and professional support disappear."))
    story.append(spacer(6))

    story.append(sub("Your Role Shifts"))
    story.append(body("You transition from medical coordinator to <b>wellness partner.</b> Instead of managing daily RT logistics, you're now supporting:"))
    story.append(bullet("<b>Healing:</b> Most acute side effects resolve 2-6 weeks post-RT. Be patient with slower-than-expected recovery."))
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
    story.append(body("As a caregiver, you need to know when to act. Here is a three-tier guide:"))
    story.append(spacer(4))

    story.append(sub("Call the Radiation Team Today"))
    story.append(bullet("New or worsening skin breakdown at the treatment site"))
    story.append(bullet("Difficulty eating or drinking lasting >24 hours"))
    story.append(bullet("Persistent diarrhea (>4 loose stools/day) not responding to medication"))
    story.append(bullet("Fever 100.4\u00b0F or higher during treatment"))
    story.append(bullet("New or worsening pain not controlled by current medications"))
    story.append(bullet("Signs of dehydration (dark urine, dizziness, confusion)"))
    story.append(spacer(4))

    story.append(sub("Go to the ER Now"))
    story.append(bullet("Fever with chills/rigors (especially if on chemotherapy)"))
    story.append(bullet("Uncontrolled bleeding"))
    story.append(bullet("New weakness in legs, loss of bladder/bowel control (possible spinal cord compression)"))
    story.append(bullet("Severe chest pain or new shortness of breath"))
    story.append(bullet("Confusion, seizures, or sudden severe headache"))
    story.append(bullet("Unable to keep any fluids down for >12 hours"))
    story.append(spacer(4))

    story.append(sub("Call 911"))
    story.append(bullet("Loss of consciousness or unresponsiveness"))
    story.append(bullet("Severe difficulty breathing"))
    story.append(bullet("Active seizure lasting >5 minutes"))
    story.append(bullet("Signs of stroke (face drooping, arm weakness, speech difficulty)"))
    story.append(spacer(4))

    story.append(callout("<b>Tell any ER or urgent-care clinician</b> about your loved one's cancer diagnosis, current treatment, "
                         "and all medications \u2014 especially immunotherapy, chemotherapy, or steroids."))

    # ── PALLIATIVE CARE vs HOSPICE ────────────────────────────
    story.append(section("Understanding Palliative Care vs. Hospice"))
    story.append(body("These terms are often confused, but they are different:"))
    story.append(spacer(4))

    story.append(sub("Palliative Care"))
    story.append(body("Palliative care focuses on <b>symptom management, comfort, and quality of life</b> and can be used "
                      "<b>at any stage of illness, alongside curative treatment.</b> You do not need to stop cancer treatment "
                      "to receive palliative care. It includes pain management, nausea control, emotional support, and help "
                      "with goals-of-care conversations. Ask for a palliative care referral if symptoms are not well-controlled."))
    story.append(spacer(4))

    story.append(sub("Hospice"))
    story.append(body("Hospice is for patients with a prognosis of <b>6 months or less</b> who choose to focus on comfort "
                      "rather than curative treatment. It provides comprehensive support (medical, emotional, spiritual) for "
                      "both the patient and family. Hospice does not mean 'giving up' \u2014 it means choosing quality of life "
                      "as the primary goal."))

    # ── SECTION 10: RESOURCES & PRODUCTS ──────────────────────
    story.append(section("Section 10: Recommended Resources & Products"))
    story.append(body("Below are commonly helpful products and services with estimated costs. These are suggestions, not endorsements."))
    story.append(spacer(6))

    products = [
        ["Nutrition", "Boost VHC shakes (27-pack)",                  "~$55"],
        ["Nutrition", "Ensure Max Protein shakes",                   "~$30"],
        ["Nutrition", "Ginger tea (anti-nausea)",                    "~$8"],
        ["Skin Care", "CeraVe moisturizing cream",                   "~$16"],
        ["Skin Care", "Aquaphor healing ointment",                   "~$12"],
        ["Comfort", "Soft cotton clothing for treatment area",       "~$20–40"],
        ["Organization", "Weekly pill organizer",                    "~$8"],
        ["Organization", "Medical binder/folder system",             "~$10"],
        ["Caregiver Mental Health", "CancerCare counseling",         "Free"],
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
    story.append(callout("Most caregiver support services (counseling, financial assistance, transportation) are FREE through "
                         "cancer-focused nonprofits. Cost should never prevent you from seeking help."))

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
    story.append(spacer(6))

    story.append(sub("Caregiver Support Resources (All Free or Low-Cost)"))
    story.append(body("<b>CancerCare:</b> 1-800-813-4673 | Free counseling for caregivers"))
    story.append(body("<b>Cancer Support Community:</b> 1-888-793-9355 | Free support groups"))
    story.append(body("<b>American Cancer Society:</b> 1-800-227-2345 | Transportation, lodging, support programs"))
    story.append(body("<b>National Association of Social Workers:</b> Find a therapist near you"))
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

    story.append(spacer(12))
    story.append(Paragraph("<b>You are doing one of the hardest and most meaningful things a person can do. Take care of yourself "
                           "so you can take care of them.</b>",
                            ParagraphStyle("final", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=11, leading=15,
                                           textColor=TEAL, fontName="Helvetica-Bold")))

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
