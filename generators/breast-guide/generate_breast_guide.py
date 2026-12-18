#!/usr/bin/env python3
"""
Breast Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF from breast cancer RT protocols.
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
        leading=24, textColor=NAVY, spaceBefore=14, spaceAfter=6,
        keepWithNext=True,
    )
    s["subsection"] = ParagraphStyle(
        "subsection", fontName="Helvetica-Bold", fontSize=13,
        leading=17, textColor=TEAL, spaceBefore=12, spaceAfter=4,
        keepWithNext=True,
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
    story.append(Paragraph("Patient guidance informed by ASTRO and NCCN guidelines<br/>"
                            "and published breast cancer radiotherapy trials",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Your Breast Radiation Journey"))
    opening = ("You are about to start a challenging but manageable treatment. "
               "Breast radiation may be as short as five treatments over one week (ultra-hypofractionated, "
               "such as FAST-Forward schedules for selected patients). Many courses take about three weeks "
               "(moderately hypofractionated), and some take 5 to 6 weeks when regional lymph nodes or a "
               "boost are included. Your schedule depends on the area treated, lymph-node treatment, your "
               "surgery, reconstruction, and other details of your plan. Ask your radiation doctor how many "
               "treatments you will have and why.")
    story.append(body(opening))
    story.append(body("This guide contains guidance informed by oncology guidelines to protect your skin, support arm "
                      "mobility, and optimize your long-term recovery. <b>Read it. Follow it. Ask questions.</b>"))
    story.append(spacer(6))

    # Timeline table
    story.append(sub("The Treatment Timeline (Timing Varies by Your Schedule)"))
    timeline_data = [
        ["Setup Phase",      "Early\ntreatments",      "Minimal symptoms. Start skin care NOW. Setup imaging."],
        ["Ramp-Up Phase",    "Mid-to-late\ntreatments", "Breast skin turns pink or darker. Mild fatigue begins."],
        ["Peak Phase",       "End of RT to\n1\u20132 wks after", "Skin reaction strongest. May feel warm, tender, or peel."],
        ["Recovery Phase",   "2\u20134+ weeks\nafter RT", "Skin begins healing. Fatigue improves. Firmness may persist."],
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
         "Skin changes are common, but they are different for each person. Your skin may become darker, pink, "
         "red, warm, itchy, sore, dry, or peel. The skin fold under the breast may become more sore because "
         "moisture and rubbing collect there. Starting gentle skin care early may reduce discomfort, but a "
         "reaction can happen even when you do everything correctly."),
        ("2. Wear the Right Bra",
         "Soft, wireless, cotton bras only. No underwire. Consider sports bras or going braless at home. "
         "Tight bras trap moisture and friction against irritated skin. Let your breast breathe."),
        ("3. Keep Moving Your Arm",
         "If you had axillary (armpit) surgery or nodes treated, gentle daily arm exercises (once cleared by "
         "your surgeon or physical therapist) help protect shoulder motion and prevent stiffness."),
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
    story.append(body("Radiation dermatitis often appears partway through a multi-week course (or shortly after "
                      "a 1-week course) and peaks at the end of treatment or 1\u20132 weeks after. The inframammary "
                      "fold (skin under the breast) and any skin folds are hit hardest due to moisture, friction, "
                      "and heat."))

    story.append(sub("Daily Skin Maintenance Routine"))
    story.append(numbered(1, "<b>Wash gently:</b> Lukewarm water with mild, fragrance-free soap (Dove Sensitive, Cetaphil). "
                             "Use hands only — no washcloths or exfoliants. Pat dry completely."))
    story.append(numbered(2, '<b>Moisturize 2\u20133 times daily:</b> Aquaphor, Eucerin, CeraVe, or Calendula cream. '
                             'Apply liberally. <i>The old rule of \u201cnothing before RT\u201d is outdated.</i> '
                             'Apply even on treatment days.'))
    story.append(numbered(3, "After bathing, gently pat the skin fold under the breast dry. A clean, soft, absorbent "
                             "pad or piece of cotton fabric may reduce rubbing. Change it when it becomes damp. Do not "
                             "use cornstarch, talc, or baby powder unless your radiation team tells you to."))
    story.append(numbered(4, "<b>Air circulation:</b> Consider going braless at home when possible to let skin breathe."))
    story.append(numbered(5, "<b>Avoid irritants:</b> No perfume, no tape, no bandages on treated skin. No hot water or "
                             "vigorous rubbing. <b>Deodorant/antiperspirant:</b> Older guidelines banned all deodorant, "
                             "but a randomized trial by Theberge et al. (2009) found that deodorant use did not worsen "
                             "skin reactions. Ask your team for their policy\u2014"
                             "many centers now allow non-aluminum, fragrance-free deodorants."))

    story.append(sub("Skin Fold Strategy"))
    story.append(bullet("<b>Reduce friction:</b> Soft bras only. Consider a thin cotton cloth between breast and chest."))
    story.append(bullet("<b>Moisturize the edges but not the fold itself:</b> If the fold is weepy, keep it dry; "
                        "moisturize the surrounding skin."))
    story.append(callout("Some radiation clinics place a thin protective film, such as Mepitel Film or Hydrofilm, "
                          "on healthy skin before treatment starts. These films can lower the chance or severity of "
                          "peeling and wet, open skin, but they do not prevent every reaction. Trained staff should "
                          "apply and check the film. Ask whether a film is right for your treatment plan."))

    story.append(callout("<b>Important timing note:</b> Skin reactions typically continue to worsen for "
                          "10\u201314 days AFTER radiation ends before they begin to improve. This is normal\u2014"
                          "do not be alarmed. Continue your skin care routine throughout this period."))
    story.append(spacer(4))
    story.append(sub("Moist Desquamation (Skin Breakdown)"))
    story.append(body("If your skin becomes raw, blistered, or weepy (often near the end of treatment or in the 1\u20132 weeks after): "
                      "<b>Tell your nurse the same day.</b> This is common and manageable."))
    story.append(bullet("<b>Hydrogel dressings:</b> Cool, soothing, non-stick. Change daily or as directed."))
    story.append(bullet("<b>Mepilex foam dressing:</b> Absorbs fluid, allows skin to breathe. Used for treatment of existing breakdown."))
    story.append(bullet("<b>Xeroform gauze:</b> For weeping areas. Non-adherent and protects from friction."))
    story.append(callout("<b>Important:</b> Do NOT pop blisters. Do NOT pick at skin. Let your team manage breakdown "
                          "with prescribed topicals."))

    story.append(sub("Prescription Skin Care"))
    story.append(body("If your team recommends a prescription steroid cream, use it only as directed and only on skin "
                      "that is not open, blistered, or weeping. If your skin opens or drains, contact the radiation team "
                      "the same day. Your team will choose any cream or dressing you need and tell you when to start and "
                      "stop it."))

    story.append(sub("Sunscreen &amp; Long-Term Sun Protection"))
    story.append(body("Your treated breast skin will remain <b>permanently sun-sensitive.</b> Use broad-spectrum SPF 30 or higher sunscreen "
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
    story.append(body("If you had sentinel node biopsy or axillary node dissection, follow your surgeon's or physical "
                      "therapist's timing for starting gentle arm exercises and continue throughout radiation. "
                      "Regular range-of-motion exercises help protect shoulder movement and reduce stiffness."))

    story.append(sub("Daily Range-of-Motion Exercises"))
    story.append(numbered(1, "<b>Wall Climbing:</b> Face a wall, place hands at chest height, walk fingers up as high as you can. "
                             "Reach higher each day. Hold at the top for 10 seconds. Do 10 reps, 3 times daily."))
    story.append(numbered(2, "<b>Pendulum Swings:</b> Lean forward at the waist, let your affected arm hang freely. "
                             "Gently swing in slow circles (forward/back, side to side). 1 minute each direction, 3 times daily."))
    story.append(numbered(3, "<b>Towel Stretch (Behind the Back):</b> Hold a towel behind your back with both hands. "
                             "Use your good arm to gently pull the affected arm up and back. Hold 20\u201330 seconds, 10 reps, 3 times daily."))

    story.append(sub("Lymphedema Prevention"))
    story.append(bullet("Lymph-node surgery and lymph-node radiation can raise the risk of swelling in the arm, breast, "
                        "or chest wall. Use the other arm for blood pressure, blood draws, or an IV when that is easy, "
                        "especially if you already have swelling, but do not delay needed care. Flying has not been shown "
                        "to cause lymphedema. Do not buy a sleeve just for travel; ask a lymphedema specialist whether you "
                        "need one and have it properly fitted. Follow your surgeon's short-term lifting limits, then return "
                        "to activity slowly after you are cleared. Call for new swelling, heaviness, tightness, redness, or pain."))
    story.append(bullet("<b>Report any new swelling, heaviness, tightness, or numbness the same day.</b>"))

    story.append(sub("Cording (Axillary Web Syndrome)"))
    story.append(body("Some patients develop tight, rope-like bands in the armpit extending down the inner arm (cording). "
                      "This is temporary but uncomfortable. Physical therapy with myofascial release can help significantly."))

    # ── SECTION 4: BREAST & CHEST CHANGES ───────────────────
    story.append(section("Section 4 — Breast &amp; Chest Changes"))

    story.append(sub("Swelling (Edema)"))
    story.append(body("The treated breast may swell during radiation. Usually temporary and resolves over weeks to months. "
                      "Wear a soft, supportive bra. Elevation helps (sleep on the other side)."))

    story.append(sub("Firmness &amp; Fibrosis"))
    story.append(body("Breast tissue may feel firmer or thicker after RT due to fibrosis (scar tissue). This is normal. "
                      "Improves gradually over months to years, but some firmness may be permanent."))

    story.append(sub("Size and Shape Changes"))
    story.append(body("The treated breast may shrink or change shape over time. This is usually mild. Discuss reconstruction "
                      "or cosmetic options with your plastic surgeon if desired."))

    story.append(sub("Skin Texture"))
    story.append(body("Skin may feel thicker, look different, or show permanent changes in color (hyperpigmentation, especially "
                      "in darker skin tones). Usually improves but may not return to baseline."))

    story.append(sub("Implant &amp; Reconstruction Considerations"))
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
    story.append(bullet("Ask your care team which pain medicine and dose are safe for you. Check every label because many "
                        "cold, sleep, and prescription pain medicines also contain acetaminophen. Ask before using ibuprofen "
                        "or naproxen if you have kidney or liver disease, ulcers or bleeding, take a blood thinner, drink "
                        "alcohol often, are pregnant, recently had surgery, or were told to avoid these medicines. Do not "
                        "start a nerve-pain medicine on your own; it can cause sleepiness, dizziness, and falls."))

    story.append(sub("Nerve Pain (Neuropathy)"))
    story.append(body("Some patients experience sharp, shooting, or burning pain (especially along ribs or collarbone). "
                      "This responds to gabapentin or other nerve medications."))
    story.append(callout("Tell your oncologist if pain is limiting daily activities. Stronger medications are available."))

    story.append(sub("Costochondritis (Rib/Chest Wall Inflammation)"))
    story.append(body("Rare but possible: inflammation where ribs attach to the breastbone. "
                      "Often responds to rest and anti-inflammatories (such as ibuprofen or naproxen) if approved by your care team."))

    # ── SECTION 6: HEART PROTECTION (LEFT BREAST) ───────────
    story.append(section("Section 6 — Heart Protection (If Treating Left Breast)"))
    story.append(callout("<b>If you are receiving left-sided breast radiation, your heart is close to the treatment area.</b> "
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
    story.append(body("Not everyone needs a heart test before or after left-sided radiation. Your follow-up plan should "
                      "be based on your symptoms, heart history, blood pressure, cholesterol, diabetes, tobacco use, the "
                      "amount of radiation reaching the heart, and any chemotherapy or HER2-targeted medicines you received. "
                      "Ask your care team what follow-up is right for you. Report new chest pressure, shortness of breath, "
                      "fainting, or ongoing heart racing or fluttering."))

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
    story.append(body("Some hormone-blocking medicines can weaken bones. Ask your care team whether you need a "
                      "bone-density test and whether food gives you enough calcium and vitamin D. Do not start supplements "
                      "on your own. Your care team can recommend what is safe based on your diet, blood tests, kidney health, "
                      "medicines, and fracture risk."))

    # ── SECTION 8: HORMONAL THERAPY SIDE EFFECTS ────────────
    story.append(section("Section 8 — Hormonal Therapy Side Effects (If Applicable)"))
    story.append(callout("Many breast cancer patients take hormonal therapy (Tamoxifen or aromatase inhibitors) for 5\u201310 years. "
                          "These cause side effects that overlap with radiation."))

    story.append(sub("Tamoxifen Side Effects"))
    story.append(bullet("<b>Hot flashes:</b> Night sweats, sudden heat. Dress in layers. Avoid triggers (caffeine, heat)."))
    story.append(bullet("<b>Joint pain:</b> May feel arthritic. Exercise and warm baths help."))
    story.append(bullet("<b>Vaginal dryness:</b> Moisturizers (Replens) or lubricants help. Discuss vaginal estrogen safety."))
    story.append(bullet("<b>Blood clots:</b> Rare but serious. Seek urgent evaluation for sudden calf or leg swelling, redness, warmth, or pain (call 911 if also short of breath or having chest pain)."))
    story.append(bullet("<b>Mood changes:</b> Anxiety, depression. Talk to your oncologist or mental health provider."))

    story.append(sub("Aromatase Inhibitor (AI) Side Effects"))
    story.append(body("<b>Very common:</b> Joint pain and stiffness, especially in hands, knees, hips."))
    story.append(bullet("<b>Joint pain management:</b> Exercise (yoga, swimming), massage, and pain medicines approved by your care team."))
    story.append(bullet("<b>Bone loss:</b> AIs increase osteoporosis risk. Ask your care team about a bone-density (DEXA) scan. Weight-bearing exercise helps."))
    story.append(bullet("<b>Hot flashes:</b> Similar to Tamoxifen."))
    story.append(bullet("<b>Vaginal dryness:</b> Similar to Tamoxifen."))
    story.append(callout("If AI side effects are intolerable, discuss switching to a different agent. Different AIs cause different side effect profiles."))

    # ── SECTION 9: EMOTIONAL SUPPORT & BODY IMAGE ──────────
    story.append(section("Section 9 — Emotional Support &amp; Body Image"))

    story.append(sub("Body Image, Identity, and Intimacy"))
    story.append(body("Breast and chest treatment can affect body image, identity, confidence, sexuality, and relationships. "
                      "These concerns can affect people of any gender, and they deserve care and support."))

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
    story.append(body("External-beam breast radiation does not make you radioactive. It is safe to be close to other "
                      "people, including children and pregnant people, and to pets."))

    # ── SECTION 10: DAILY LIFE & ACTIVITIES ─────────────────
    story.append(section("Section 10 — Swimming, Exercise &amp; Daily Life"))

    story.append(sub("Swimming &amp; Water Activities"))
    story.append(body("Swimming in chlorinated pools is <b>OK</b> if you have no open skin wounds. Rinse immediately after. "
                      "Swimming is excellent gentle exercise."))

    story.append(sub("Exercise During &amp; After Radiation"))
    story.append(bullet("<b>Highly encouraged:</b> Walking, yoga, light weights, swimming, tai chi."))
    story.append(bullet("<b>Lifting:</b> Follow your surgeon's short-term lifting limits, then return to activity slowly after you are cleared."))
    story.append(bullet("<b>Listen to your body:</b> Fatigue is real. Rest when needed."))

    story.append(sub("Return to Work"))
    story.append(body("Most breast cancer patients continue working during radiation. "
                      "Discuss flexible hours or time off if needed. Fatigue and pain are valid reasons to adjust your schedule."))

    story.append(sub("Driving"))
    story.append(body("Safe to drive unless pain medications impair you (drowsiness, dizziness). If taking opioids, arrange alternative transportation."))

    # ── RED FLAGS (PageBreak before) ────────────────────────
    story.append(PageBreak())
    story.append(section("Red Flags: When to Call Us"))
    _rf_phone = esc(cfg["phone"]) if cfg.get("phone") else "___________________________"
    story.append(bold("Call 911 now for severe trouble breathing, chest pressure or severe chest pain, fainting, "
                      "stroke signs, or swelling of the lips or tongue with trouble breathing. Go to the ER now "
                      "for sudden one-sided leg or arm swelling with warmth/redness/pain (possible blood clot), "
                      "or if you are on chemotherapy with known or possible low white blood cells (neutropenia) "
                      "and have a fever of 100.4\u00b0F (38.0\u00b0C) or higher, shaking chills, or feel very ill "
                      "\u2014 tell them you are on chemotherapy. Call our clinic the same day for the remaining "
                      f"symptoms below. The Action column tells you which. Radiation oncology phone: {_rf_phone}."))
    story.append(spacer(4))

    red_flags = [
        ["Severe trouble breathing, chest pressure/severe chest pain, fainting, or stroke signs",
         "Possible heart, lung, blood clot, or neurologic emergency",
         "Call 911"],
        ["Swelling of the lips or tongue with trouble breathing",
         "Possible severe allergic reaction (anaphylaxis)",
         "Call 911"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "May indicate infection or chemo-related neutropenia",
         "Go to ER now if on chemo with possible neutropenia or chills; otherwise call clinic same day"],
        ["Sudden one-sided leg or arm swelling, warmth, redness, or calf pain",
         "Possible blood clot (DVT), especially on tamoxifen",
         "Go to ER now (Call 911 if also short of breath or chest pain)"],
        ["Mild or brief heart fluttering / palpitations (no chest pain or fainting)",
         "Needs prompt cardiac review",
         "Call clinic same day (Call 911 if chest pain, fainting, or severe breathing trouble)"],
        ["Red, hot, rapidly swelling breast, pus, or bad-smelling drainage",
         "Possible skin or breast infection (cellulitis/mastitis)",
         "Call clinic same day"],
        ["Severe skin breakdown (large open or weeping areas)",
         "Needs prompt wound-care evaluation",
         "Call clinic same day"],
        ["New arm, hand, or breast swelling, heaviness, or tightness",
         "Possible lymphedema \u2014 early treatment works best",
         "Call clinic same day"],
        ["Uncontrolled or worsening pain",
         "Stronger or targeted options are available",
         "Call clinic same day"],
        ["New lump or mass in treated breast",
         "Needs clinical evaluation",
         "Call clinic promptly"],
        ["Skin rash/hives from skin products (no lip/tongue swelling or breathing trouble)",
         "Stop product and notify your nurse",
         "Call clinic same day"],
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

    # ── SECTION 11: LONG-TERM FOLLOW-UP ─────────────────────
    story.append(spacer(12))
    story.append(section("Long-Term Follow-Up"))
    story.append(callout("Treatment ending is not the end of your care. These are lifelong considerations."))

    story.append(sub("Mammography Schedule"))
    story.append(body("If breast tissue remains, mammograms are the main routine imaging test. The first is often at least "
                      "six months after radiation and then about once a year, but your schedule depends on your surgery, age, "
                      "prior images, inherited risk, and chance of recurrence. Tell the imaging team about your radiation "
                      "treatment. Routine CT, PET, bone scans, or tumor-marker blood tests are not needed for most people "
                      "without symptoms after early-stage breast cancer."))

    story.append(sub("Skin Surveillance"))
    story.append(body("Watch for new changes in the treated breast: discoloration, dimpling, texture changes, new lumps. "
                      "Report any concerning changes to your oncologist."))

    story.append(sub("Lymphedema Monitoring"))
    story.append(body("Lymphedema can develop months to years after treatment. Lifelong vigilance is needed. "
                      "Report new swelling, heaviness, or tightness the same day. Early detection allows effective treatment."))

    story.append(sub("Hormonal Therapy Adherence"))
    story.append(body("Take your Tamoxifen or aromatase inhibitor as prescribed for 5\u201310 years. Adherence significantly "
                      "improves recurrence-free survival. Side effects are manageable — ask if they become intolerable."))

    story.append(sub("Second Cancer Screening"))
    story.append(body("Avoid tobacco and limit or avoid alcohol. Report any new lumps, skin changes, non-healing sores, "
                      "or persistent new symptoms. Your care team will guide your long-term follow-up and screening."))

    # ── RECOMMENDED PRODUCTS ───────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Below are commonly recommended products. These are suggestions, not endorsements — "
                      "equivalent brands work fine. Prices are approximate."))
    story.append(spacer(4))

    products = [
        ["Skin Care",       "Aquaphor Healing Ointment",     "~$12"],
        ["Skin Care",       "Eucerin Original (lighter)",    "~$10"],
        ["Skin Care",       "Calendula Cream",               "~$12"],
        ["Skin Fold",       "ABD Pads (absorbent)",          "~$8"],
        ["Bras",            "Wireless Cotton Sports Bra",    "~$20"],
        ["Bras",            "Post-Surgical Soft Bra",        "~$25"],
        ["Lymphedema",      "Kinesio Tape (only if therapist-directed)", "~$12"],
        ["Pain Relief",     "Acetaminophen / Ibuprofen (ask team first)", "~$6\u20138"],
        ["Joint Support",   "Yoga Mat",                      "~$20"],
        ["Joint Support",   "Resistance Bands Set",          "~$15"],
        ["Sunscreen",       "Broad-Spectrum SPF 30+ Sunscreen", "~$14"],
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
        ("TOPPADDING",  (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",(0, 0),(-1, -1), 4),
    ]))
    story.append(prod_table)
    story.append(spacer(4))
    story.append(callout("If your care team prescribes creams, pain medicines, or bone medications, they will be sent to your pharmacy."))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(2))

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
    story.append(spacer(6))
    story.append(bold("If you are experiencing a life-threatening emergency, call 911."))

    story.append(spacer(6))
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
    story.extend(build_journal_story(journal_config_for_guide("breast")))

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
