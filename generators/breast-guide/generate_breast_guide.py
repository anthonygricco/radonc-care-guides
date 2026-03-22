#!/usr/bin/env python3
"""
Breast Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF from breast cancer RT protocols.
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
                        "Breast Radiotherapy — Supportive Care Guide")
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
    story.append(Paragraph("Breast Radiotherapy", ST["cover_sub"]))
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
    story.append(Paragraph("Evidence-based protocols from ASTRO, NCCN guidelines,<br/>"
                            "and recent clinical trials on breast cancer radiotherapy",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Your Breast Radiation Journey"))
    opening = ("You are about to start a challenging but manageable treatment. "
               "Breast radiation is usually <b>3\u20136 weeks</b> of daily treatments, and most patients "
               "tolerate it better than H&amp;N or pelvic radiation. However, <b>skin care</b> is critical — "
               "your breast skin WILL react, and prevention is far easier than treatment.")
    story.append(body(opening))
    story.append(body("This guide contains evidence-based protocols to protect your skin, prevent arm complications, "
                      "and optimize your long-term recovery. <b>Read it. Follow it. Ask questions.</b>"))
    story.append(spacer(6))

    # Timeline table
    story.append(sub("The Treatment Timeline"))
    timeline_data = [
        ["Setup Phase",      "1\u20132 weeks",    "Minimal symptoms. Start skin care NOW. Setup imaging."],
        ["Ramp-Up Phase",    "2\u20133 weeks",    "Breast skin turns pink. Mild fatigue begins."],
        ["Peak Phase",       "Last 1\u20132 weeks", "Skin reaction strongest. May feel warm, tender."],
        ["Recovery Phase",   "2\u20134 weeks post", "Skin begins healing. Fatigue improves. Firmness may persist."],
    ]
    story.append(table_simple(
        ["Phase", "Timeline", "What to Expect"],
        timeline_data,
        col_widths=[1.4*inch, 1.2*inch, 4.1*inch],
    ))
    story.append(spacer(10))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(section("The Golden Rules"))

    rules = [
        ("1. Skin Care is Everything",
         "Your breast skin will react to radiation. <b>Moisturize early and often.</b> "
         "Prevention is far easier than treating skin breakdown. The inframammary fold (under the breast) is "
         "the most sensitive area — keep it dry and protected."),
        ("2. Wear the Right Bra",
         "Soft, wireless, cotton bras only. No underwire. Consider sports bras or going braless at home. "
         "Tight bras trap moisture and friction against irritated skin. Let your breast breathe."),
        ("3. Keep Moving Your Arm",
         "If you had axillary (armpit) surgery or nodes treated, do your arm exercises every day. "
         "This prevents frozen shoulder and lymphedema. <b>Use it or lose it.</b>"),
        ("4. Ask About Your Heart",
         "If treating the <b>left breast</b>, ask your oncology team how they protect your heart. "
         "Modern techniques (deep breath-hold, prone positioning, IMRT) minimize heart exposure, but it's worth discussing."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))


    # ── SECTION 1: SKIN CARE ────────────────────────────────
    story.append(section("Section 1 — Skin Care (The Key Section)"))
    story.append(callout('Skin reaction is the <b>most common</b> side effect of breast radiation. '
                          'Start prevention on Day 1. Waiting until skin breaks down is much harder to manage.'))

    story.append(sub("When Skin Reaction Occurs"))
    story.append(body("Radiation dermatitis typically appears in <b>weeks 2\u20133</b> of treatment and peaks "
                      "at the end of treatment or 1\u20132 weeks after. The inframammary fold (skin under the breast) "
                      "and any skin folds are hit hardest due to moisture, friction, and heat."))

    story.append(sub("Daily Skin Maintenance Routine"))
    story.append(numbered(1, "<b>Wash gently:</b> Lukewarm water with mild, fragrance-free soap (Dove Sensitive, Cetaphil). "
                             "Use hands only — no washcloths or exfoliants. Pat dry completely."))
    story.append(numbered(2, '<b>Moisturize 2\u20133 times daily:</b> Aquaphor, Eucerin, CeraVe, or Calendula cream. '
                             'Apply liberally. <i>The old rule of \u201cnothing before RT\u201d is outdated.</i> '
                             'Apply even on treatment days.'))
    story.append(numbered(3, "<b>Inframammary fold protection:</b> After drying, apply a thin layer of cornstarch "
                             "(NOT talcum powder) to reduce friction and absorb moisture. Or place a soft cotton cloth/pad "
                             "between your breast and chest to keep the area dry."))
    story.append(numbered(4, "<b>Air circulation:</b> Consider going braless at home when possible to let skin breathe."))
    story.append(numbered(5, "<b>Avoid irritants:</b> No perfume, no tape, no bandages on treated skin. No hot water or "
                             "vigorous rubbing. <b>Deodorant/antiperspirant:</b> Older guidelines banned all deodorant, "
                             "but recent studies (including a randomized trial by Theberge et al.) show that "
                             "non-metallic deodorants do not worsen skin reactions. Ask your team for their policy\u2014"
                             "many centers now allow non-aluminum, fragrance-free deodorants."))

    story.append(sub("Skin Fold Strategy"))
    story.append(body("<b>The inframammary fold is ground zero.</b> Skin-on-skin contact, moisture, and friction combine "
                      "to create a perfect storm for breakdown. Prioritize this area."))
    story.append(bullet("<b>Keep it DRY:</b> Pat completely dry after bathing. Use cornstarch or absorbent pads."))
    story.append(bullet("<b>Reduce friction:</b> Soft bras only. Consider a thin cotton cloth between breast and chest."))
    story.append(bullet("<b>Moisturize the edges but not the fold itself:</b> If the fold is weepy, keep it dry; "
                        "moisturize the surrounding skin."))

    story.append(callout("<b>Important timing note:</b> Skin reactions typically continue to worsen for "
                          "10\u201314 days AFTER radiation ends before they begin to improve. This is normal\u2014"
                          "do not be alarmed. Continue your skin care routine throughout this period."))
    story.append(spacer(4))
    story.append(sub("Moist Desquamation (Skin Breakdown)"))
    story.append(body("If your skin becomes raw, blistered, or weepy (usually weeks 4\u20136): "
                      "<b>Tell your nurse immediately.</b> This is common and manageable."))
    story.append(bullet("<b>Silver sulfadiazine cream:</b> Antibiotic + moisturizer, applied daily."))
    story.append(bullet("<b>Hydrogel dressings:</b> Cool, soothing, non-stick. Change daily or as directed."))
    story.append(bullet("<b>Mepilex foam dressing:</b> Absorbs fluid, allows skin to breathe. Used for treatment of existing breakdown."))
    story.append(callout("<b>Prophylactic Mepitel Film:</b> Some centers apply Mepitel Film (a thin silicone dressing) "
                          "to the skin <b>before radiation begins</b> to reduce moist desquamation. The RAdricc trial "
                          "(Herst et al., 2014) found moist desquamation rates of 8% with Mepitel Film vs. 19.2% with "
                          "standard care\u2014a significant reduction, but not complete prevention. Ask your team if "
                          "prophylactic Mepitel Film is used at your center."))
    story.append(bullet("<b>Xeroform gauze:</b> For weeping areas. Non-adherent and protects from friction."))
    story.append(callout("<b>Important:</b> Do NOT pop blisters. Do NOT pick at skin. Let your team manage breakdown "
                          "with prescribed topicals."))

    story.append(sub("Topical Steroid Cream (Mometasone Furoate 0.1%)"))
    story.append(body("Randomized trials in breast and other cancers show that applying mometasone furoate 0.1% cream "
                      "once daily to the treatment area significantly reduces skin reaction severity, pain, and itch."))
    story.append(bullet("Apply a thin layer to the treatment area <b>once daily</b>, starting on Day 1 of radiation."))
    story.append(bullet("Continue until 2 weeks after treatment ends."))
    story.append(bullet("Do NOT apply to open wounds or broken skin."))
    story.append(callout("Your radiation oncologist will prescribe this if appropriate. Not all patients need it — "
                          "we assess individual risk."))

    story.append(sub("Sunscreen & Long-Term Sun Protection"))
    story.append(body("Your treated breast skin will remain <b>permanently sun-sensitive.</b> Use SPF 45+ sunscreen "
                      "on the treated area for life, or cover with clothing (tank tops, rash guards). Avoid direct sun exposure "
                      "during the hottest part of the day."))

    # ── SECTION 2: FATIGUE ──────────────────────────────────
    story.append(section("Section 2 — Fatigue"))
    story.append(body("Breast radiation fatigue is usually <b>mild to moderate</b> (milder than pelvic or H&amp;N radiation). "
                      "Fatigue often worsens toward the end of treatment, then improves over 2\u20134 weeks."))
    story.append(sub("What Helps"))
    story.append(numbered(1, "<b>Light exercise:</b> Walking 20\u201330 minutes daily reduces fatigue significantly."))
    story.append(numbered(2, "<b>Pacing:</b> Alternate activity with rest. Don't push through exhaustion."))
    story.append(numbered(3, "<b>Sleep hygiene:</b> Aim for 8 hours. Keep a regular schedule. Avoid screens before bed."))
    story.append(numbered(4, "<b>Accept help:</b> Let family and friends assist with meals, errands, and chores."))

    # ── SECTION 3: ARM & SHOULDER CARE ──────────────────────
    story.append(section("Section 3 — Arm &amp; Shoulder Care (If You Had Axillary Surgery or Node Treatment)"))
    story.append(body("If you had sentinel node biopsy or axillary node dissection, <b>start arm exercises within days of surgery</b> "
                      "and continue throughout radiation. Proper exercises prevent frozen shoulder and lymphedema."))

    story.append(sub("Daily Range-of-Motion Exercises"))
    story.append(numbered(1, "<b>Wall Climbing:</b> Face a wall, place hands at chest height, walk fingers up as high as you can. "
                             "Reach higher each day. Hold at the top for 10 seconds. Do 10 reps, 3 times daily."))
    story.append(numbered(2, "<b>Pendulum Swings:</b> Lean forward at the waist, let your affected arm hang freely. "
                             "Gently swing in slow circles (forward/back, side to side). 1 minute each direction, 3 times daily."))
    story.append(numbered(3, "<b>Towel Stretch (Cross-Body):</b> Hold a towel behind your back with both hands. "
                             "Use your good arm to gently pull the affected arm up and back. Hold 20\u201330 seconds, 10 reps, 3 times daily."))

    story.append(sub("Lymphedema Prevention"))
    story.append(bullet("<b>Blood draws, IVs, and blood pressure cuffs on the affected arm:</b> Traditional guidance is to "
                        "avoid these entirely. The ACS and recent evidence suggest the risk is lower than previously thought "
                        "for sentinel node biopsy-only patients, but avoidance remains standard practice for those who had "
                        "full axillary dissection. Tell all healthcare providers about your surgery."))
    story.append(bullet("<b>Compression sleeve for air travel:</b> Wear during flights (pressure changes can trigger swelling)."))
    story.append(bullet("<b>No heavy lifting</b> with the affected arm initially. Follow your surgeon's restrictions."))
    story.append(bullet("<b>Report any new swelling, heaviness, tightness, or numbness immediately.</b>"))

    story.append(sub("Cording (Axillary Web Syndrome)"))
    story.append(body("Some patients develop tight, rope-like bands in the armpit extending down the inner arm (cording). "
                      "This is temporary but uncomfortable. Physical therapy with myofascial release can help significantly."))

    # ── SECTION 4: BREAST & CHEST CHANGES ───────────────────
    story.append(section("Section 4 — Breast &amp; Chest Changes"))

    story.append(sub("Swelling (Edema)"))
    story.append(body("The treated breast may swell during radiation. Usually temporary and resolves over weeks to months. "
                      "Wear a soft, supportive bra. Elevation helps (sleep on the other side)."))

    story.append(sub("Firmness & Fibrosis"))
    story.append(body("Breast tissue may feel firmer or thicker after RT due to fibrosis (scar tissue). This is normal. "
                      "Improves gradually over months to years, but some firmness may be permanent."))

    story.append(sub("Size and Shape Changes"))
    story.append(body("The treated breast may shrink or change shape over time. This is usually mild. Discuss reconstruction "
                      "or cosmetic options with your plastic surgeon if desired."))

    story.append(sub("Skin Texture"))
    story.append(body("Skin may feel thicker, look different, or show permanent changes in color (hyperpigmentation, especially "
                      "in darker skin tones). Usually improves but may not return to baseline."))

    story.append(sub("Implant & Reconstruction Considerations"))
    story.append(body("If you have a breast implant or reconstruction:"))
    story.append(bullet("Discuss with your plastic surgeon before radiation. Radiation increases capsular contracture risk (implant tightening)."))
    story.append(bullet("Tight implants may need revision surgery months/years after radiation."))
    story.append(bullet("Plan reconstruction timing carefully with your surgical team."))

    story.append(sub("Phantom Sensations (After Mastectomy)"))
    story.append(body("After mastectomy + radiation, some patients feel tingling, pain, or itching in the area where the breast was. "
                      "This is normal nerve healing. Usually improves with time. Report persistent pain to your oncologist."))

    # ── SECTION 5: PAIN MANAGEMENT ──────────────────────────
    story.append(section("Section 5 — Pain Management"))

    story.append(sub("Breast &amp; Chest Wall Pain"))
    story.append(body("Mild to moderate pain (soreness, tenderness) is common. Usually managed with over-the-counter pain relief."))
    story.append(bullet("<b>Tylenol (acetaminophen):</b> 500\u20131000 mg every 6 hours, as needed."))
    story.append(bullet("<b>Ibuprofen:</b> 400\u2013600 mg every 6\u20138 hours, as needed (do NOT use if aspirin-allergic)."))

    story.append(sub("Nerve Pain (Neuropathy)"))
    story.append(body("Some patients experience sharp, shooting, or burning pain (especially along ribs or collarbone). "
                      "This responds to gabapentin or other nerve medications."))
    story.append(bullet("<b>Gabapentin:</b> 300\u2013900 mg at bedtime, titrated as needed. Takes 1\u20132 weeks to work."))
    story.append(callout("Tell your oncologist if pain is limiting daily activities. Stronger medications are available."))

    story.append(sub("Costochondritis (Rib/Chest Wall Inflammation)"))
    story.append(body("Rare but possible: inflammation where ribs attach to the breastbone. "
                      "Responds to anti-inflammatories (ibuprofen, naproxen) and rest."))

    # ── SECTION 6: HEART PROTECTION (LEFT BREAST) ───────────
    story.append(section("Section 6 — Heart Protection (If Treating Left Breast)"))
    story.append(callout("<b>If you are receiving left-sided breast radiation, your heart is in a nearby anatomy.</b> "
                          "Modern techniques minimize this. Discuss with your team."))

    story.append(sub("How We Protect Your Heart"))
    story.append(bullet("<b>Deep Inspiration Breath Hold (DIBH):</b> You take a deep breath and hold it during treatment. "
                        "When your lungs are full, your heart moves further from the chest wall (about 2\u20133 cm), "
                        "reducing the radiation dose your heart receives by up to 50\u201370%. This is the most effective "
                        "and widely available heart-sparing technique. Treatment only fires while you hold your breath."))
    story.append(bullet("<b>Prone Positioning:</b> You lie face-down so gravity pulls your breast away from your chest wall. "
                        "Reduces heart and lung dose."))
    story.append(bullet("<b>IMRT/VMAT:</b> Computer-optimized beam shapes that minimize dose to nearby organs."))
    story.append(bullet("<b>Intensity-Modulated Proton Therapy (IMPT):</b> If available, protons deposit dose in the breast "
                        "and stop, sparing the heart. Proton therapy for breast cancer is currently used in selected cases "
                        "(e.g., unfavorable anatomy, need for regional nodal irradiation, or re-irradiation) and is not "
                        "routinely needed when DIBH achieves adequate heart sparing. Insurance coverage varies. "
                        "Ask your team if this applies to you."))

    story.append(sub("Practice Breath-Holding"))
    story.append(body("If using DIBH, practice at home before simulation:"))
    story.append(numbered(1, "Take a deep breath in through your nose."))
    story.append(numbered(2, "Hold for 20\u201330 seconds."))
    story.append(numbered(3, "Exhale slowly through your mouth."))
    story.append(numbered(4, "Repeat 5 times. Do this 2\u20133 times daily."))
    story.append(body("Breathing coach will assist during actual treatment."))

    story.append(sub("Long-Term Cardiac Monitoring"))
    story.append(body("Discuss with your oncologist:"))
    story.append(bullet("Baseline EKG or echocardiogram before radiation (if left-sided)."))
    story.append(bullet("Follow-up imaging in 5\u201310 years to screen for cardiac changes."))
    story.append(bullet("Risk is low with modern techniques, but important for long-term peace of mind."))

    # ── SECTION 7: NUTRITION & WEIGHT ──────────────────────
    story.append(section("Section 7 — Nutrition &amp; Weight"))

    story.append(sub("Maintain Healthy Weight"))
    story.append(body("Obesity increases breast cancer recurrence risk. Maintaining a healthy BMI is one of the most "
                      "powerful things you can do for long-term survival."))

    story.append(sub("Anti-Inflammatory Diet"))
    story.append(bullet("<b>Fruits &amp; vegetables:</b> 5+ servings daily. Colorful = more antioxidants."))
    story.append(bullet("<b>Whole grains:</b> Brown rice, oats, whole wheat bread. Avoid refined carbs."))
    story.append(bullet("<b>Lean protein:</b> Fish (especially fatty fish — salmon, mackerel), chicken, beans, legumes."))
    story.append(bullet("<b>Healthy fats:</b> Olive oil, avocados, nuts, seeds. Omega-3 fatty acids reduce inflammation."))
    story.append(bullet("<b>Limit processed foods:</b> Ultra-processed foods increase inflammation and cancer risk."))

    story.append(sub("Alcohol Limits"))
    story.append(body("<b>Limit or avoid alcohol.</b> Even moderate alcohol (1 drink/day) increases breast cancer risk. "
                      "Choose zero if possible."))

    story.append(sub("Calcium &amp; Vitamin D"))
    story.append(body("Especially important if on aromatase inhibitors (which increase bone loss risk)."))
    story.append(bullet("<b>Calcium:</b> 1,200 mg daily (dairy, leafy greens, fortified foods, supplements)."))
    story.append(bullet("<b>Vitamin D:</b> 1,000\u20132,000 IU daily (sunlight, fatty fish, supplements). "
                        "Get levels checked — many patients are deficient."))

    # ── SECTION 8: HORMONAL THERAPY SIDE EFFECTS ────────────
    story.append(section("Section 8 — Hormonal Therapy Side Effects (If Applicable)"))
    story.append(callout("Many breast cancer patients take hormonal therapy (Tamoxifen or aromatase inhibitors) for 5\u201310 years. "
                          "These cause side effects that overlap with radiation."))

    story.append(sub("Tamoxifen Side Effects"))
    story.append(bullet("<b>Hot flashes:</b> Night sweats, sudden heat. Dress in layers. Avoid triggers (caffeine, heat)."))
    story.append(bullet("<b>Joint pain:</b> May feel arthritic. Exercise and warm baths help."))
    story.append(bullet("<b>Vaginal dryness:</b> Moisturizers (Replens) or lubricants help. Discuss vaginal estrogen safety."))
    story.append(bullet("<b>Blood clots:</b> Rare but serious. Report calf swelling, redness, or leg pain immediately."))
    story.append(bullet("<b>Mood changes:</b> Anxiety, depression. Talk to your oncologist or mental health provider."))

    story.append(sub("Aromatase Inhibitor (AI) Side Effects"))
    story.append(body("<b>Very common:</b> Joint pain and stiffness, especially in hands, knees, hips."))
    story.append(bullet("<b>Joint pain management:</b> Exercise (yoga, swimming), OTC NSAIDs, vitamin D, massage."))
    story.append(bullet("<b>Bone loss:</b> AIs increase osteoporosis risk. Get DEXA scan. Take calcium + D. Weight-bearing exercise."))
    story.append(bullet("<b>Hot flashes:</b> Similar to Tamoxifen."))
    story.append(bullet("<b>Vaginal dryness:</b> Similar to Tamoxifen."))
    story.append(callout("If AI side effects are intolerable, discuss switching to a different agent. Different AIs cause different side effect profiles."))

    # ── SECTION 9: EMOTIONAL SUPPORT & BODY IMAGE ──────────
    story.append(section("Section 9 — Emotional Support &amp; Body Image"))

    story.append(sub("Breast Cancer &amp; Femininity"))
    story.append(body("Breast cancer treatment profoundly affects femininity, body image, sexuality, and self-esteem. "
                      "These feelings are <b>completely valid</b> and deserve attention."))

    story.append(sub("Scars, Skin Changes, Size Changes"))
    story.append(body("Radiation scars, hyperpigmentation, firmness, and size/shape changes are emotionally significant. "
                      "Some changes fade over time; others are permanent. Both reactions (grief and adaptation) are normal."))

    story.append(sub("Resources for Support"))
    story.append(bullet("<b>Support groups:</b> <i>Breastcancer.org</i>, <i>Living Beyond Breast Cancer</i>, "
                        "<i>Young Survival Coalition</i> (if under 40)."))
    story.append(bullet("<b>Counseling:</b> Therapists specializing in cancer, body image, sexuality."))
    story.append(bullet("<b>Prosthetics &amp; reconstruction:</b> Discuss options with plastic surgery team if desired."))
    story.append(bullet("<b>Partner communication:</b> Couples counseling can help with intimacy concerns."))

    story.append(sub("Sexuality &amp; Intimacy"))
    story.append(body("Physical intimacy is safe during and after radiation. Fatigue, pain, and emotional factors may affect desire. "
                      "Open communication with your partner is essential. Sexual health counseling is available."))

    story.append(sub("You Are Not Radioactive"))
    story.append(body("It is 100% safe to be close to family, partners, children, and pets throughout your treatment. "
                      "No special precautions needed."))

    # ── SECTION 10: DAILY LIFE & ACTIVITIES ─────────────────
    story.append(section("Section 10 — Swimming, Exercise &amp; Daily Life"))

    story.append(sub("Swimming &amp; Water Activities"))
    story.append(body("Swimming in chlorinated pools is <b>OK</b> if you have no open skin wounds. Rinse immediately after. "
                      "Swimming is excellent gentle exercise."))

    story.append(sub("Exercise During &amp; After Radiation"))
    story.append(bullet("<b>Highly encouraged:</b> Walking, yoga, light weights, swimming, tai chi."))
    story.append(bullet("<b>Avoid heavy lifting</b> with affected arm (follow surgeon's restrictions)."))
    story.append(bullet("<b>Listen to your body:</b> Fatigue is real. Rest when needed."))

    story.append(sub("Return to Work"))
    story.append(body("Most breast cancer patients continue working during radiation. "
                      "Discuss flexible hours or time off if needed. Fatigue and pain are valid reasons to adjust your schedule."))

    story.append(sub("Driving"))
    story.append(body("Safe to drive unless pain medications impair you (drowsiness, dizziness). If taking opioids, arrange alternative transportation."))

    # ── RED FLAGS (PageBreak before) ────────────────────────
    story.append(PageBreak())
    story.append(section("Red Flags: When to Call Us"))
    story.append(bold("Call us immediately if you experience any of the following:"))
    story.append(spacer(4))

    red_flags = [
        ["Fever over 100.4\u00b0F",                "May indicate infection or immune issue"],
        ["Severe skin breakdown (large open areas)", "Needs wound care evaluation"],
        ["New arm/hand swelling",                   "Possible lymphedema"],
        ["Sudden shortness of breath",              "Multiple causes — URGENT"],
        ["Chest pain or palpitations",              "Possible cardiac — call immediately"],
        ["Red, hot, swollen breast",                "Possible infection or inflammatory process"],
        ["New lump or mass in treated breast",      "Report to your team"],
        ["Uncontrolled pain",                       "Stronger medications available"],
        ["Blood clot signs (leg swelling/warmth)",  "Possible DVT (especially on Tamoxifen)"],
        ["Severe allergic reaction to skin products", "Stop use, notify nurse"],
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

    # ── SECTION 11: LONG-TERM FOLLOW-UP ─────────────────────
    story.append(spacer(12))
    story.append(section("Long-Term Follow-Up"))
    story.append(callout("Treatment ending is not the end of your care. These are lifelong considerations."))

    story.append(sub("Mammography Schedule"))
    story.append(body("Mammograms usually start 6\u201312 months after radiation. Discuss schedule with your oncologist. "
                      "Radiation makes breasts denser on imaging — tell your radiologist about your RT history."))

    story.append(sub("Skin Surveillance"))
    story.append(body("Watch for new changes in the treated breast: discoloration, dimpling, texture changes, new lumps. "
                      "Report any concerning changes to your oncologist."))

    story.append(sub("Lymphedema Monitoring"))
    story.append(body("Lymphedema can develop months to years after treatment. Lifelong vigilance is needed. "
                      "Report new swelling, heaviness, or tightness immediately. Early detection allows effective treatment."))

    story.append(sub("Cardiac Monitoring (Left-Sided Breast)"))
    story.append(body("Discuss baseline and follow-up cardiac imaging with your oncologist, especially if you have risk factors "
                      "(hypertension, family history, smoking). Modern radiation minimizes risk, but screening provides peace of mind."))

    story.append(sub("Bone Density (If on Aromatase Inhibitors)"))
    story.append(body("DEXA (bone density) scan every 1\u20132 years. Continue calcium + vitamin D. Weight-bearing exercise. "
                      "Discuss bone-protective medications (bisphosphonates) if needed."))

    story.append(sub("Hormonal Therapy Adherence"))
    story.append(body("Take your Tamoxifen or aromatase inhibitor as prescribed for 5\u201310 years. Adherence significantly "
                      "improves recurrence-free survival. Side effects are manageable — ask if they become intolerable."))

    story.append(sub("Second Cancer Screening"))
    story.append(body("Avoid tobacco and alcohol permanently. Report any new lumps, non-healing sores, voice changes, "
                      "or other concerning symptoms. Your risk of a second cancer is higher than the general population."))

    # ── RECOMMENDED PRODUCTS ───────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Below are commonly recommended products. These are suggestions, not endorsements — "
                      "equivalent brands work fine. Prices are approximate."))
    story.append(spacer(4))

    products = [
        ["Skin Care",       "Aquaphor Healing Ointment",     "~$12"],
        ["Skin Care",       "Eucerin Original (lighter)",    "~$10"],
        ["Skin Care",       "Calendula Cream",               "~$12"],
        ["Skin Fold",       "Cornstarch Baby Powder",        "~$5"],
        ["Skin Fold",       "ABD Pads (absorbent)",          "~$8"],
        ["Bras",            "Wireless Cotton Sports Bra",    "~$20"],
        ["Bras",            "Post-Surgical Soft Bra",        "~$25"],
        ["Lymphedema",      "Compression Sleeve",            "~$40"],
        ["Lymphedema",      "Kinesio Tape",                  "~$12"],
        ["Pain Relief",     "Tylenol (acetaminophen)",       "~$8"],
        ["Pain Relief",     "Ibuprofen (generic)",           "~$6"],
        ["Bone Health",     "Calcium + Vitamin D3",          "~$10"],
        ["Joint Support",   "Yoga Mat",                      "~$20"],
        ["Joint Support",   "Resistance Bands Set",          "~$15"],
        ["Sunscreen",       "SPF 45+ Sunscreen (broad spec)", "~$14"],
    ]
    prod_table = Table(
        [[Paragraph("Category", ST["table_header"]),
          Paragraph("Product", ST["table_header"]),
          Paragraph("Cost", ST["table_header"])]] +
        [[Paragraph(cat, ST["table_cell_bold"]),
          Paragraph(prod, ST["table_cell"]),
          Paragraph(cost, ST["table_cell"])]
         for cat, prod, cost in products],
        colWidths=[1.2*inch, 2.8*inch, 0.95*inch],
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
    story.append(callout("Prescriptions (creams, pain meds, bone medications) will be sent to your pharmacy by your care team."))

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

    # ── BUILD ───────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Breast Radiotherapy — Supportive Care Guide",
        author=cfg["doctor_name"],
        subject="Patient Supportive Care Guide",
    )

    def on_first_page(c, doc):
        """Draw the cover page background."""
        c.saveState()
        # Full-bleed navy/teal cover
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
    parser = argparse.ArgumentParser(description="Generate Breast Supportive Care Guide PDF")
    parser.add_argument("-o", "--output", default="Breast_Supportive_Care_Guide.pdf")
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
