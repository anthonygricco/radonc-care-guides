#!/usr/bin/env python3
"""
Skin Cancer Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF for skin cancer radiation treatment.
Customizable: doctor name, institution, contact info, version date.
"""
from __future__ import annotations

import sys
import os
from xml.sax.saxutils import escape as xml_escape
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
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


def esc(val) -> str:
    return xml_escape(str(val or ""))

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

    if cfg.get("patient_name"):
        story.append(Paragraph(f"Prepared for: <b>{esc(cfg['patient_name'])}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    if cfg.get("doctor_name"):
        story.append(Paragraph(esc(cfg["doctor_name"]), ST["cover_author"]))
    if cfg.get("specialty"):
        story.append(Paragraph(esc(cfg["specialty"]), ST["cover_author"]))
    _cover_inst = esc(cfg.get("institution", ""))
    _cover_locs = esc(cfg.get("locations", ""))
    if _cover_inst or _cover_locs:
        _inst_line = f"{_cover_inst} \u2014 {_cover_locs}" if (_cover_inst and _cover_locs) else (_cover_inst or _cover_locs)
        story.append(Paragraph(_inst_line, ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}", ST["cover_author"]))
    story.append(Paragraph("Patient guidance informed by current skin-cancer and radiation-dermatitis "
                           "recommendations. Evidence reviewed December 2026. Radiation-dermatitis sources "
                           "include MASCC and ONS.",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome"))
    opening = ("You have been diagnosed with skin cancer and your radiation oncology team has "
               "recommended radiotherapy. Skin cancer radiation is <b>often effective</b>, though "
               "course length, side effects, and cosmetic results depend on your cancer type, size, and location.")
    story.append(body(opening))
    story.append(body("This guide contains protocols informed by guidelines to protect your skin, manage side effects, "
                      "and support healing. <b>Read it. Follow it. Ask questions.</b>"))
    story.append(spacer(6))

    story.append(sub("About Your Treatment"))
    story.append(bullet("Skin cancer RT is often chosen when surgery is not ideal (location, size, "
                        "cosmesis, patient health status)"))
    story.append(bullet("Your radiation course may be a few treatments or several weeks. The schedule and "
                        "side effects depend on the cancer type, body area, nearby organs, and whether lymph "
                        "nodes are treated. Most short-term effects improve after treatment, but color, texture, "
                        "small blood vessels, firmness, thinning, swelling, or hair loss can last. Hair may grow "
                        "back, grow back thinner, or not grow back. Healing and appearance may keep changing "
                        "for a year or longer."))
    story.append(bullet("Common types treated: basal cell carcinoma (BCC), squamous cell carcinoma (SCC), "
                        "Merkel cell carcinoma"))
    story.append(bullet("Electron beam or superficial RT for most skin cancers"))
    story.append(spacer(4))

    story.append(sub("Treatment Timeline (Typical Multi-Week Course \u2014 Shorter Plans Peak Earlier)"))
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
         "Skin changes are common during treatment and may peak near the end or in the first weeks afterward. "
         "A stronger reaction does not mean the treatment is working better. Tell your care team about blisters, "
         "open or wet skin, bleeding, drainage, bad smell, spreading warmth, or worsening pain."),
        ("2. Keep Closed Skin Clean and Moisturized",
         "Gentle washing and moisturizing closed skin as your team directs helps comfort and healing. "
         "Ask your team before putting anything on open or wet skin."),
        ("3. Protect From Sun Permanently",
         "Protect exposed skin from ultraviolet light after it heals. Use shade, clothing, and broad-spectrum "
         "sunscreen with SPF 30 or higher."),
        ("4. Patience During Healing",
         "Healing and appearance may keep changing for a year or longer. Some changes may last."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))


    # ── SECTION 1: SKIN CARE DURING TREATMENT ─────────────────
    story.append(section("Section 1 — Skin Care During Treatment (THE KEY SECTION)"))

    story.append(sub("What Your Skin Will Look Like"))
    story.append(bullet("Skin reactions do not always look red. The area may look pink, red, purple, gray, "
                        "lighter, or darker than your usual skin tone. Also watch for warmth, tenderness, "
                        "swelling, tightness, itching, dryness, peeling, or a change in texture. Open, wet, "
                        "or weeping skin is sometimes called moist desquamation."))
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
    story.append(bullet("For closed skin, use a plain, fragrance-free cream or ointment recommended by your "
                        "team. No single brand "
                        "is best for everyone. A thin layer is usually fine before treatment, but ask your care "
                        "team about thick ointment or a dressing. Your team may prescribe a steroid cream while "
                        "the skin is closed. Do not put regular moisturizer or steroid cream on open or wet skin "
                        "unless your care team tells you to."))
    story.append(spacer(2))

    story.append(bold("Avoid:"))
    story.append(bullet("Perfume, cologne, aftershave, alcohol-based products"))
    story.append(bullet("Makeup on treatment area"))
    story.append(bullet("Picking, peeling, or scratching. Do NOT pop blisters."))
    story.append(bullet("Adhesive bandages on treated skin"))
    story.append(spacer(2))

    story.append(bold("Shaving &amp; Clothing:"))
    story.append(bullet("Shaving: Electric razor only near treatment area"))
    story.append(bullet("Clothing: Loose, soft fabrics over treated area. Avoid friction."))
    story.append(spacer(6))

    story.append(sub("When Skin Breaks Down (Moist Desquamation)"))
    story.append(body("Skin changes are common side effects of radiation, but a stronger reaction does not mean "
                      "the treatment is working better. Open or wet skin can become infected. Show your care team "
                      "any blister, open or wet area, bleeding, bad smell, drainage, spreading warmth, or worsening "
                      "pain. Ask your care team how to clean and cover the area."))
    story.append(spacer(2))

    story.append(body("If the skin opens or weeps, call your radiation team. Gently clean it as directed and use "
                      "only the dressing or cream your care team chooses for you. Do not start silver cream, "
                      "antibiotic cream, a numbing cream, or a dressing on your own. Ask your care team. Silver "
                      "sulfadiazine is a clinician-chosen option for a specific reason; it is not routine for "
                      "everyone."))
    story.append(spacer(2))

    story.append(bold("Do NOT use:"))
    story.append(bullet("Hydrogen peroxide, alcohol, or iodine on the wound"))
    story.append(spacer(2))

    story.append(bold("When to call your nurse:"))
    story.append(bullet("Increasing pain with spreading redness/warmth (possible infection)"))
    story.append(bullet("Foul smell or purulent drainage"))
    story.append(bullet("Fever"))
    story.append(spacer(6))

    # ── SECTION 2: COSMETIC & HEALING TIMELINE ───────────────
    story.append(section("Section 2 — Cosmetic Outcomes &amp; Healing Timeline"))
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
    story.append(bullet("<b>Treatment dose &amp; technique:</b> Higher doses may leave more visible scars"))
    story.append(bullet("<b>Patient age &amp; healing:</b> Younger patients typically heal faster"))
    story.append(spacer(4))

    story.append(sub("Long-Term Skin Changes"))
    story.append(body("Treated skin may be <b>permanently:</b>"))
    story.append(bullet("Thinner and more fragile"))
    story.append(bullet("Sun-sensitive (needs sun protection for life; see Section 4)"))
    story.append(bullet("Slightly different color or texture (usually subtle, often acceptable)"))
    story.append(spacer(6))

    # ── SECTION 3: PAIN MANAGEMENT ─────────────────────────────
    story.append(section("Section 3 — Pain Management"))
    story.append(body("Pain from skin cancer RT is usually <b>MILD</b> — much less painful than other sites. "
                      "Many patients manage with gentle skin care or medicines approved by their care team."))
    story.append(spacer(2))

    story.append(sub("Pain Medicine Safety"))
    story.append(body("Ask your care team which pain medicine is safe with your health conditions and other "
                      "medicines. Do not stop prescribed aspirin or a blood thinner unless the prescriber tells "
                      "you to. If your team recommends acetaminophen, check every medicine label for acetaminophen "
                      "or APAP and ask your care team how to take it. Use lidocaine only when prescribed and only "
                      "on the exact area your team approved. Keep it away from the eye and do not spread it over "
                      "a large open or weeping area."))
    story.append(spacer(6))

    # ── SECTION 4: SUN PROTECTION ──────────────────────────────
    story.append(section("Section 4 — Sun Protection (CRITICAL — Lifelong)"))
    story.append(body("Protect all exposed skin from ultraviolet light with shade, clothing, and broad-spectrum "
                      "sunscreen with SPF 30 or higher after the skin has healed. SPF 50 is also reasonable. Do "
                      "not rub sunscreen on open or weeping skin; cover the area and ask your care team how to "
                      "protect it until it heals."))
    story.append(spacer(2))

    story.append(bold("Daily sun protection:"))
    story.append(bullet("Reapply every 2 hours if outdoors"))
    story.append(bullet("Wide-brim hat if face/scalp treated"))
    story.append(bullet("UV-protective clothing for body sites"))
    story.append(bullet("<b>NO tanning beds</b> — ever"))
    story.append(spacer(2))

    story.append(bold("Your recurrence risk:"))
    story.append(body("You have already had skin cancer once. <b>Your risk of a SECOND skin cancer is high.</b> "
                      "For a narrow high-risk group of patients with <b>cutaneous squamous cell carcinoma (cSCC)</b>, "
                      "adjuvant cemiplimab (Libtayo) may be an option after surgery and radiation \u2014 ask your "
                      "oncology team if this applies to you. If you receive cemiplimab, immune reactions can rarely "
                      "affect the heart, muscles, or nerves at the same time (myocarditis-myositis-myasthenia overlap): "
                      "<b>call 911 or seek emergency care right away</b> for chest pain, trouble breathing, sudden "
                      "severe muscle weakness, drooping eyelids, or double vision. Watch for new growths, non-healing "
                      "sores, or changes in existing moles."))
    story.append(spacer(6))

    # ── SECTION 5: SPECIAL CONSIDERATIONS BY LOCATION ──────────
    story.append(section("Section 5 — Special Considerations by Location"))

    locations = [
        ("Face",
         "Eye shields may be used during treatment. Tear duct irritation possible. Nasolabial fold "
         "reactions common. Ask your team how to care for and moisturize the area. May need extra padding."),
        ("Ear",
         "Cartilage can be sensitive. Avoid sleeping on treated ear. Custom bolus material may help. "
         "Healing typically very good cosmetically."),
        ("Scalp",
         "Hair loss in the treatment field is common. Hair may grow back, grow back thinner, or not grow back. "
         "Gentle shampoo. Use mild soap only. Avoid harsh products or heat styling."),
        ("Nose",
         "Inside of nostril may be irritated. Saline nasal spray helps. Crusting is normal. "
         "Do not pick or blow hard."),
        ("Lip",
         "Avoid spicy, acidic foods, and very hot foods. Use lip balm (Aquaphor). Swelling is temporary "
         "and usually resolves."),
        ("Hands/Feet",
         "For hands or feet, pressure, rubbing, gripping, and walking can make a reaction more painful or limit "
         "daily tasks. Tell your team early if this happens."),
        ("Eyelid",
         "Treatment near the eye may require an eye specialist and special shielding, but the exact plan depends "
         "on the tumor and treatment method. Call the same day for mild eye pain, new light sensitivity, or any change "
         "in vision (go to the ER now for sudden vision loss or severe eye pain)."),
    ]
    for loc, txt in locations:
        story.append(Paragraph(f"<b>{loc}:</b> {txt}", ST["body"]))
        story.append(spacer(2))
    story.append(spacer(4))

    # ── SECTION 6: DAILY LIFE & FATIGUE ────────────────────────
    story.append(section("Section 6 — Daily Life &amp; Fatigue"))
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
    story.append(bullet("Cosmetic outcome is often good — the area typically looks worst near the end of treatment or in the 1\u20132 weeks afterward"))
    story.append(bullet("Healing continues for months — patience pays off"))
    story.append(spacer(2))

    story.append(sub("Support Resources"))
    story.append(bullet("Skin Cancer Foundation: skincancer.org"))
    story.append(bullet("American Academy of Dermatology: aad.org"))
    story.append(bullet("Ask your team about support groups or counseling"))
    story.append(spacer(2))

    story.append(sub("You Are Not Radioactive"))
    story.append(body("External-beam, electron, and superficial radiation do not make you radioactive. You may "
                       "safely be around other people and pets after treatment. If your treatment uses a radioactive "
                       "source placed on or near the skin, your team will give you separate safety instructions."))
    story.append(spacer(6))

    # ── RED FLAGS (PageBreak before) ─────────────────────────────
    story.append(PageBreak())
    story.append(section("Red Flags: When to Call Us"))
    _rf_phone = esc(cfg["phone"]) if cfg.get("phone") else "___________________________"
    story.append(bold("Call 911 or seek emergency care now for trouble breathing, chest pain, rapidly increasing "
                      "swelling of the face or mouth, fainting, confusion, heavy bleeding that does not stop, "
                      "sudden loss of vision, severe eye pain, or (if on immunotherapy such as cemiplimab) "
                      "sudden severe muscle weakness, drooping eyelids, or double vision. Call our clinic the "
                      "same day for a fever of 100.4\u00b0F (38.0\u00b0C) or higher, signs of infection, or "
                      "worsening skin breakdown. The Action column tells you which. "
                      f"Radiation oncology phone: {_rf_phone}."))
    story.append(spacer(4))

    red_flags = [
        ["Trouble breathing, chest pain, fainting, confusion, or rapidly swelling face/mouth",
         "Life-threatening airway, heart, or allergic emergency",
         "Call 911"],
        ["Sudden severe muscle weakness, drooping eyelids, or double vision (if on cemiplimab)",
         "Possible immune myocarditis-myositis-myasthenia overlap",
         "Call 911 / Go to ER now"],
        ["Sudden vision loss or severe eye pain",
         "Urgent risk to eyesight",
         "Go to ER now"],
        ["Heavy bleeding that does not stop with gentle firm pressure",
         "Risk of significant blood loss",
         "Call 911 / Go to ER now"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "May indicate skin or systemic infection (go to ER if on systemic therapy with possible neutropenia or chills)",
         "Call clinic same day (Go to ER if chills or very ill)"],
        ["Spreading warmth/redness, pus-like drainage, bad smell, or black/dead-looking tissue",
         "Possible wound infection or tissue breakdown",
         "Call clinic same day"],
        ["Quickly worsening pain, or an open area getting larger",
         "Needs prompt wound-care and pain evaluation",
         "Call clinic same day"],
        ["Mild eye pain, new light sensitivity, or vision change (near-eye treatment)",
         "Needs prompt eye and radiation oncology review",
         "Call clinic same day"],
        ["New lump, growth, thickening, or sore that does not heal",
         "Needs prompt clinical evaluation",
         "Call clinic for prompt visit"],
    ]
    rf_table = Table(
        [[Paragraph("Symptom", ST["red_flag_header"]),
          Paragraph("Why It Matters", ST["red_flag_header"]),
          Paragraph("Action", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]),
          Paragraph(w, ST["table_cell"]),
          Paragraph(a, ST["table_cell_bold"])]
         for s, w, a in red_flags],
        colWidths=[1.85*inch, 2.85*inch, 2.0*inch],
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
    story.append(body("<b>Annual full-body skin exams for life.</b> Follow-up frequency depends on your cancer type "
                      "and risk level. For BCC: every 6\u201312 months for 5 years, then at least annually for life. "
                      "For SCC: lower-risk SCC is typically seen every 3\u201312 months for 2 years, every 6\u201312 months "
                      "for the next 3 years, then annually; high-risk SCC (common in patients needing radiation) "
                      "typically requires closer follow-up (often every 3\u20136 months for the first 2 years, or more "
                      "often if lymph nodes were involved) \u2014 your dermatology and oncology team will set your exact "
                      "visit schedule. For Merkel cell carcinoma (MCC): skin and lymph-node exams every 3\u20136 months "
                      "for 3 years, then every 6\u201312 months. You are at higher risk for second skin cancers. "
                      "Watch the treated area for:"))
    story.append(bullet("Any new growth or thickening"))
    story.append(bullet("Non-healing sore or ulcer"))
    story.append(bullet("New lump or nodule near the treatment area"))
    story.append(bullet("Changes in color, texture, or size"))
    story.append(spacer(2))

    story.append(sub("Permanent Sun Protection"))
    story.append(body("Keep using the sun-protection steps in Section 4 after the area heals."))
    story.append(spacer(2))

    story.append(sub("Rare Late Effects"))
    story.append(bullet("<b>Skin thinning:</b> Treated area may remain thinner, more fragile"))
    story.append(bullet("<b>Telangiectasia:</b> Visible blood vessels may develop (usually subtle)"))
    story.append(bullet("<b>Soft tissue fibrosis:</b> Rare; treated area may become firmer over time"))
    story.append(spacer(6))

    # ── RECOMMENDED PRODUCTS ───────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Supplies to ask about: a mild fragrance-free cleanser; a plain fragrance-free cream or "
                      "ointment for closed skin; a nonstick or soft silicone dressing only when recommended; "
                      "prescribed nasal or lip care when needed; and broad-spectrum sunscreen for healed skin. "
                      "Products and prices change. No brand, store, or prescription product is required unless "
                      "your care team chooses it for you."))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    _hdr_inst = esc(cfg.get("institution", ""))
    _hdr_spec = esc(cfg.get("specialty", ""))
    if _hdr_inst or _hdr_spec:
        _hdr = f"{_hdr_inst} — {_hdr_spec}" if (_hdr_inst and _hdr_spec) else (_hdr_inst or _hdr_spec)
        story.append(sub(_hdr))
    if cfg.get("address_1"):
        story.append(body(esc(cfg["address_1"])))
        story.append(spacer(4))
    if cfg.get("address_2"):
        story.append(body(esc(cfg["address_2"])))
        story.append(spacer(4))

    story.append(sub("Phone"))
    if cfg.get("phone"):
        story.append(bold(f"Phone: {esc(cfg['phone'])}"))
    else:
        story.append(bold("Your care team phone: ___________________________"))
    story.append(spacer(10))
    story.append(bold("If you are experiencing a life-threatening emergency, call 911."))

    story.append(spacer(30))
    story.append(hr())
    _c_inst = esc(cfg.get("institution", ""))
    _c_locs = esc(cfg.get("locations", ""))
    _loc = f"{_c_inst} \u2014 {_c_locs}" if (_c_inst and _c_locs) else (_c_inst or _c_locs)
    _closing_lines = []
    if cfg.get("doctor_name"):
        _closing_lines.append(f"<b>{esc(cfg['doctor_name'])}</b>")
    if cfg.get("specialty"):
        _closing_lines.append(esc(cfg["specialty"]))
    if _loc:
        _closing_lines.append(_loc)
    _closing_lines.append(f"Document Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}")
    story.append(Paragraph("<br/>".join(_closing_lines),
                            ParagraphStyle("closing", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=9, leading=13,
                                           textColor=GRAY_MED)))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("skin")))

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
