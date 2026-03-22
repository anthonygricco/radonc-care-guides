#!/usr/bin/env python3
"""
Skin Cancer Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF for skin cancer radiation treatment.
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
                        "Skin Cancer Radiotherapy — Supportive Care Guide")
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
    story.append(Paragraph("Skin Cancer Radiotherapy", ST["cover_sub"]))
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
    story.append(Paragraph("Evidence-based protocols from NCCN, ASTRO, and clinical practice guidelines",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome"))
    opening = ("You have been diagnosed with skin cancer and your radiation oncology team has "
               "recommended radiotherapy. Skin cancer radiation is typically <b>short and highly effective</b>, "
               "with excellent cosmetic outcomes in most cases.")
    story.append(body(opening))
    story.append(body("This guide contains evidence-based protocols to protect your skin, manage side effects, "
                      "and optimize healing. <b>Read it. Follow it. Ask questions.</b>"))
    story.append(spacer(6))

    story.append(sub("About Your Treatment"))
    story.append(bullet("Skin cancer RT is often chosen when surgery is not ideal (location, size, "
                        "cosmesis, patient health status)"))
    story.append(bullet("Treatment is typically <b>SHORT</b>: 2\u20136 weeks depending on technique"))
    story.append(bullet("Common types treated: basal cell carcinoma (BCC), squamous cell carcinoma (SCC), "
                        "Merkel cell carcinoma"))
    story.append(bullet("Electron beam or superficial RT for most skin cancers"))
    story.append(bullet("Side effects are <b>LOCAL</b> (limited to treatment area) and temporary"))
    story.append(spacer(4))

    story.append(sub("Treatment Timeline"))
    timeline_data = [
        ["Setup",      "Week 1",          "Minimal redness. Start skin care routines."],
        ["Ramp Up",    "Weeks 2\u20134",   "Darkening, dryness, peeling, itching."],
        ["Peak",       "Weeks 4\u20136",   "Possible blistering, moist desquamation (raw skin), crusting."],
        ["Recovery",   "2\u20136 weeks post", "Continues to worsen 1\u20132 weeks, then heals over 2\u20136 weeks."],
    ]
    story.append(table_simple(
        ["Phase", "Timeline", "What to Expect"],
        timeline_data,
        col_widths=[1.2*inch, 1.3*inch, 4.2*inch],
    ))
    story.append(spacer(10))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(section("The Golden Rules"))

    rules = [
        ("1. The Treatment Area Will Get Worse Before It Gets Better",
         "Expect redness, peeling, and even blistering. This is the treatment working, not a problem. "
         "The area will look worst at the END of treatment and for 1\u20132 weeks after. This is normal."),
        ("2. Keep It Clean, Keep It Moist",
         "Gentle washing and moisturizing prevent infection and speed healing. Dry skin = slower healing."),
        ("3. Protect From Sun Permanently",
         "Treated skin is <b>permanently sun-sensitive</b>. SPF 50+ for life, or cover with clothing."),
        ("4. Patience During Healing",
         "Full cosmetic healing takes 2\u20136 months. Some treated areas heal beautifully; "
         "others may have subtle permanent color change or texture difference."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))


    # ── SECTION 1: SKIN CARE DURING TREATMENT ─────────────────
    story.append(section("Section 1 — Skin Care During Treatment (THE KEY SECTION)"))

    story.append(sub("What Your Skin Will Look Like"))
    story.append(bullet("<b>Weeks 1\u20132:</b> Mild redness (like sunburn). Mild warmth. No pain."))
    story.append(bullet("<b>Weeks 2\u20134:</b> Darkening, dryness, peeling, itching intensify."))
    story.append(bullet("<b>Weeks 4\u20136:</b> Possible blistering, moist desquamation (raw, weeping skin), "
                        "crusting. Looks like a severe burn."))
    story.append(bullet("<b>Post-treatment:</b> Continues to worsen for 1\u20132 weeks. Then heals over 2\u20136 weeks."))
    story.append(spacer(4))

    story.append(sub("Daily Skin Care Routine"))
    story.append(bold("Wash:"))
    story.append(bullet("Lukewarm water only, or very mild cleanser (Dove Sensitive, Cetaphil)"))
    story.append(bullet("Use hands only — <b>NO washcloths, sponges, or scrubbing</b>"))
    story.append(bullet("Pat dry gently. Do not rub."))
    story.append(spacer(2))

    story.append(bold("Moisturize:"))
    story.append(bullet("Apply 2\u20133 times daily. Recommended: <b>Aquaphor, Eucerin, CeraVe</b>, "
                        "or prescribed cream"))
    story.append(bullet("OK to apply before treatment (old \u201cnothing before RT\u201d rule is outdated)"))
    story.append(bullet("Petroleum-based products are BEST for healing"))
    story.append(spacer(2))

    story.append(bold("Avoid:"))
    story.append(bullet("Perfume, cologne, aftershave, alcohol-based products"))
    story.append(bullet("Makeup on treatment area"))
    story.append(bullet("Picking, peeling, or scratching. Do NOT pop blisters."))
    story.append(bullet("Adhesive bandages on treated skin"))
    story.append(spacer(2))

    story.append(bold("Shaving & Clothing:"))
    story.append(bullet("Shaving: Electric razor only near treatment area"))
    story.append(bullet("Clothing: Loose, soft fabrics over treated area. Avoid friction."))
    story.append(spacer(6))

    story.append(sub("When Skin Breaks Down (Moist Desquamation)"))
    story.append(body("This is common and expected, especially with longer courses or high-dose RT. "
                      "It is <b>not an infection</b> — it is radiation effect."))
    story.append(bullet("<b>What it looks like:</b> Raw, weeping, blistered skin (like a severe burn)"))
    story.append(bullet("<b>What to do:</b> Tell your nurse immediately. Keep the area <b>MOIST</b> "
                        "(dry = slower healing)"))
    story.append(spacer(2))

    story.append(bold("Prescribed wound care (if needed):"))
    story.append(bullet("Silver sulfadiazine cream: Apply thin layer 1\u20132x daily"))
    story.append(bullet("Xeroform gauze or non-adherent dressings for weeping areas"))
    story.append(bullet("Hydrogel dressings for comfort and moisture retention"))
    story.append(bullet("Mepilex foam for advanced wound care"))
    story.append(spacer(2))

    story.append(bold("Do NOT use:"))
    story.append(bullet("Hydrogen peroxide, alcohol, or iodine on the wound"))
    story.append(bullet("Adhesive bandages"))
    story.append(spacer(2))

    story.append(bold("When to call your nurse:"))
    story.append(bullet("Increasing pain with spreading redness/warmth (possible infection)"))
    story.append(bullet("Foul smell or purulent drainage"))
    story.append(bullet("Fever"))
    story.append(spacer(6))

    # ── SECTION 2: COSMETIC & HEALING TIMELINE ───────────────
    story.append(section("Section 2 — Cosmetic Outcomes & Healing Timeline"))
    story.append(body("Patients understandably worry about appearance. Here are realistic expectations."))
    story.append(spacer(2))

    story.append(sub("Timeline"))
    timeline_heal = [
        ["End of treatment",        "Often worst appearance: red, raw, swollen, crusted"],
        ["2\u20134 weeks post",      "Scabbing and crusting typically begin resolving"],
        ["1\u20133 months post",     "Pink new skin usually visible, sensitive, gradually normalizing"],
        ["3\u20136 months post",     "Color often blends with surrounding skin; scar is usually subtle"],
        ["12+ months post",         "Most areas achieve good cosmetic results, though healing varies by location and individual"],
    ]
    story.append(table_simple(
        ["Timepoint", "Appearance"],
        timeline_heal,
        col_widths=[1.8*inch, 4.9*inch],
    ))
    story.append(spacer(4))

    story.append(sub("Factors Affecting Cosmesis"))
    story.append(bullet("<b>Location:</b> Nose, ear, eyelid, and lip heal differently than flat areas"))
    story.append(bullet("<b>Skin tone:</b> Darker skin may have more hyperpigmentation post-RT"))
    story.append(bullet("<b>Treatment dose & technique:</b> Higher doses may leave more visible scars"))
    story.append(bullet("<b>Patient age & healing:</b> Younger patients typically heal faster"))
    story.append(spacer(4))

    story.append(sub("Long-Term Skin Changes"))
    story.append(body("Treated skin may be <b>permanently:</b>"))
    story.append(bullet("Thinner and more fragile"))
    story.append(bullet("Sun-sensitive (requires SPF 50+ forever)"))
    story.append(bullet("Slightly different color or texture (usually subtle, often acceptable)"))
    story.append(spacer(6))

    # ── SECTION 3: PAIN MANAGEMENT ─────────────────────────────
    story.append(section("Section 3 — Pain Management"))
    story.append(body("Pain from skin cancer RT is usually <b>MILD</b> — much less painful than other sites. "
                      "Most patients manage with over-the-counter medications."))
    story.append(spacer(2))

    story.append(sub("Pain Ladder"))
    pain_data = [
        ["Mild",       "Tylenol (acetaminophen) 500\u2013"
                       "1000 mg every 6 hours"],
        ["Moderate",   "Topical lidocaine cream if prescribed for sensitive areas (lip, nose, eyelid)"],
        ["Severe\n(rare)", "Call us. Stronger options available."],
    ]
    story.append(table_simple(
        ["Level", "Treatment"],
        pain_data,
        col_widths=[1.5*inch, 5.2*inch],
    ))
    story.append(spacer(4))

    story.append(bold("Important:"))
    story.append(bullet("<b>Avoid aspirin/ibuprofen</b> unless approved — can increase bleeding in healing tissue"))
    story.append(bullet("Pain meds OK to take before treatment if you anticipate discomfort"))
    story.append(spacer(6))

    # ── SECTION 4: SUN PROTECTION ──────────────────────────────
    story.append(section("Section 4 — Sun Protection (CRITICAL — Lifelong)"))
    story.append(body("Treated skin is <b>PERMANENTLY more sensitive to UV damage</b>. This is non-negotiable."))
    story.append(spacer(2))

    story.append(bold("Daily sun protection:"))
    story.append(bullet("<b>SPF 50+ sunscreen</b> on treated area every day, even in winter, even on cloudy days"))
    story.append(bullet("Reapply every 2 hours if outdoors"))
    story.append(bullet("Wide-brim hat if face/scalp treated"))
    story.append(bullet("UV-protective clothing for body sites"))
    story.append(bullet("<b>NO tanning beds</b> — ever"))
    story.append(spacer(2))

    story.append(bold("Your recurrence risk:"))
    story.append(body("You have already had skin cancer once. <b>Your risk of a SECOND skin cancer is high.</b> "
                      "Annual full-body skin exams for life. For patients with advanced squamous cell carcinoma (cSCC), newer immunotherapy options such as cemiplimab may be available. Ask your oncologist if this applies to you. Watch for new growths, non-healing sores, "
                      "or changes in existing moles."))
    story.append(spacer(6))

    # ── SECTION 5: SPECIAL CONSIDERATIONS BY LOCATION ──────────
    story.append(section("Section 5 — Special Considerations by Location"))

    locations = [
        ("Face",
         "Eye protection shields during treatment. Tear duct irritation possible. Nasolabial fold "
         "reactions common. Keep area very moist. May need extra padding."),
        ("Ear",
         "Cartilage can be sensitive. Avoid sleeping on treated ear. Custom bolus material may help. "
         "Healing typically very good cosmetically."),
        ("Scalp",
         "Hair loss in treatment field is common (usually regrows). Gentle shampoo. Use mild soap only. "
         "Avoid harsh products or heat styling."),
        ("Nose",
         "Inside of nostril may be irritated. Saline nasal spray helps. Crusting is normal. "
         "Do not pick or blow hard."),
        ("Lip",
         "Avoid spicy, acidic foods, and very hot foods. Use lip balm (Aquaphor). Swelling is temporary "
         "and usually resolves."),
        ("Hands/Feet",
         "May affect grip or walking temporarily. Loose gloves/socks help. Skin is thinner here so "
         "extra care needed."),
        ("Eyelid",
         "Ophthalmology involvement. Eye drops for dryness. Shield during treatment mandatory. "
         "Eyelid healing can take longer. Your team may use a special protective shield during treatment to help protect the eye."),
    ]
    for loc, txt in locations:
        story.append(Paragraph(f"<b>{loc}:</b> {txt}", ST["body"]))
        story.append(spacer(2))
    story.append(spacer(4))

    # ── SECTION 6: DAILY LIFE & FATIGUE ────────────────────────
    story.append(section("Section 6 — Daily Life & Fatigue"))
    story.append(body("Fatigue from skin cancer RT is usually <b>MINIMAL</b> — much less than other radiation sites. "
                      "Most patients continue normal daily activities during treatment."))
    story.append(spacer(2))

    story.append(sub("What to Expect"))
    story.append(bullet("<b>Energy:</b> Most patients report no significant fatigue. Some tire easily after "
                        "longer appointments."))
    story.append(bullet("<b>Driving:</b> Usually safe unless face/eye treatment causes vision issues"))
    story.append(bullet("<b>Exercise:</b> Generally fine. Protect treated area from sweat irritation."))
    story.append(bullet("<b>Work:</b> Most patients continue working during treatment"))
    story.append(bullet("<b>Rest:</b> Especially if elderly or treating large areas, allow extra rest time"))
    story.append(spacer(6))

    # ── SECTION 7: EMOTIONAL SUPPORT ────────────────────────────
    story.append(section("Section 7 — Emotional Support"))
    story.append(body("Skin cancer on visible areas (face, ears, nose) can affect self-image. "
                      "<b>This is normal and temporary.</b>"))
    story.append(spacer(2))

    story.append(sub("If Anxious About Appearance"))
    story.append(bullet("Ask to see photos of other patients' healing process"))
    story.append(bullet("Cosmetic outcome is usually very good — the area looks worst at the END of treatment"))
    story.append(bullet("Healing continues for months — patience pays off"))
    story.append(spacer(2))

    story.append(sub("Support Resources"))
    story.append(bullet("Skin Cancer Foundation: skincancer.org"))
    story.append(bullet("American Academy of Dermatology: aad.org"))
    story.append(bullet("Ask your team about support groups or counseling"))
    story.append(spacer(2))

    story.append(bold("You are NOT radioactive. It is safe to be close to family, partners, children, "
                       "and pets throughout your treatment."))
    story.append(spacer(6))

    # ── RED FLAGS (PageBreak before) ─────────────────────────────
    story.append(PageBreak())
    story.append(section("Red Flags: When to Call Us"))
    story.append(bold("Call us immediately if you experience any of the following:"))
    story.append(spacer(4))

    red_flags = [
        ["Increasing pain with spreading redness/warmth", "Possible infection"],
        ["Fever over 100.4\u00b0F",                         "Infection"],
        ["Foul-smelling drainage from treatment area",   "Infection"],
        ["Bleeding that doesn\u2019t stop with gentle pressure", "Needs evaluation"],
        ["Eye pain or vision changes (if face treated)", "URGENT — ophthalmology needed"],
        ["Rapid swelling of treated area",               "Possible reaction or infection"],
        ["New lump near treatment area",                 "Needs evaluation"],
        ["Black or necrotic tissue",                     "Needs wound care evaluation"],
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

    # ── SECTION 8: LONG-TERM FOLLOW-UP ─────────────────────────
    story.append(spacer(12))
    story.append(section("Long-Term Follow-Up"))
    story.append(callout("Treatment ending is not the end of your care. These are lifelong considerations."))

    story.append(sub("Skin Surveillance"))
    story.append(body("<b>Annual full-body skin exams for life.</b> Follow-up frequency depends on your cancer type. For BCC: every 6-12 months for 5 years, then at least annually for life. For SCC: every 3-12 months for 2 years, every 6-12 months for the next 3 years, then annually. You are at higher risk for second "
                      "skin cancers. Watch treated area for:"))
    story.append(bullet("Any new growth or thickening"))
    story.append(bullet("Non-healing sore or ulcer"))
    story.append(bullet("New lump or nodule near the treatment area"))
    story.append(bullet("Changes in color, texture, or size"))
    story.append(spacer(2))

    story.append(sub("Permanent Sun Protection"))
    story.append(body("High-SPF sunscreen (SPF 50+) on treated area for life. This is one of the most important things you can do for your skin."))
    story.append(spacer(2))

    story.append(sub("Rare Late Effects"))
    story.append(bullet("<b>Skin thinning:</b> Treated area may remain thinner, more fragile"))
    story.append(bullet("<b>Telangiectasia:</b> Visible blood vessels may develop (usually subtle)"))
    story.append(bullet("<b>Soft tissue fibrosis:</b> Rare; treated area may become firmer over time"))
    story.append(spacer(6))

    # ── RECOMMENDED PRODUCTS ───────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Below are commonly recommended products. These are suggestions, not endorsements — "
                      "equivalent brands work fine."))
    story.append(spacer(4))

    products = [
        ["Skin Care", "Aquaphor Healing Ointment",       "~$12",
         "amazon.com/s?k=Aquaphor+Healing+Ointment"],
        ["Skin Care", "Eucerin Original (lighter option)", "~$10",
         "amazon.com/s?k=Eucerin+Original+Healing+Cream"],
        ["Skin Care", "CeraVe Moisturizing Cream",       "~$12",
         "amazon.com/s?k=CeraVe+Moisturizing+Cream"],
        ["Wound Care", "Silver sulfadiazine (Rx)",       "Rx",
         "prescribed by doctor"],
        ["Wound Care", "Xeroform gauze pads",            "~$15",
         "amazon.com"],
        ["Wound Care", "Non-adherent pads",              "~$8",
         "amazon.com"],
        ["Sun Protection", "SPF 50+ facial sunscreen",   "~$15",
         "amazon.com"],
        ["Sun Protection", "Wide-brim hat",              "~$20",
         "amazon.com"],
        ["Sun Protection", "UV-protective clothing",     "~$30\u2013100",
         "REI, Amazon, specialty outdoor"],
        ["Pain", "Tylenol Extra Strength",               "~$8",
         "amazon.com"],
        ["Lip Care", "Aquaphor Lip Repair",              "~$5",
         "amazon.com"],
        ["Scalp", "Baby shampoo (gentle)",               "~$5",
         "amazon.com"],
        ["Scalp", "Silk pillowcase",                     "~$20",
         "amazon.com"],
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
        colWidths=[0.9*inch, 2.1*inch, 0.7*inch, 2.8*inch],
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
    story.append(callout("Prescription items (Silver sulfadiazine, topical lidocaine) will be sent to your "
                          "pharmacy by your care team."))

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
        title="Skin Cancer Radiotherapy — Supportive Care Guide",
        author=cfg["doctor_name"],
        subject="Patient Supportive Care Guide",
    )

    def on_first_page(c, doc):
        """Draw the cover page background."""
        c.saveState()
        # Full-bleed background: navy top 65%, teal bottom 35%
        c.setFillColor(NAVY)
        c.rect(0, PAGE_H * 0.35, PAGE_W, PAGE_H * 0.65, fill=True, stroke=False)
        c.setFillColor(TEAL)
        c.rect(0, 0, PAGE_W, PAGE_H * 0.35, fill=True, stroke=False)
        # Decorative gold line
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
    parser = argparse.ArgumentParser(description="Generate Skin Cancer Supportive Care Guide PDF")
    parser.add_argument("-o", "--output", default="Skin_Cancer_Supportive_Care_Guide.pdf")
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
