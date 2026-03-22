#!/usr/bin/env python3
"""
Prostate Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF from the v1.0 guide content.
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
                        "Prostate Radiotherapy \u2014 Supportive Care Guide")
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
    story.append(Paragraph("Prostate Radiotherapy", ST["cover_sub"]))
    story.append(Paragraph("Supportive Care Guide", ST["cover_sub"]))
    story.append(spacer(30))

    if cfg["patient_name"]:
        story.append(Paragraph(f"Prepared for: <b>{cfg['patient_name']}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    story.append(Paragraph(cfg["doctor_name"], ST["cover_author"]))
    story.append(Paragraph(cfg["specialty"], ST["cover_author"]))
    story.append(Paragraph(f"{cfg['institution']}" + (f" \u2014 {cfg['locations']}" if cfg.get('locations') else ""), ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {cfg['version']}  |  {cfg['version_date']}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based protocols from NCCN, ASTRO, and clinical trials",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome to Your Treatment"))
    opening = ("Prostate cancer radiotherapy is a proven, effective treatment. "
               "This guide contains evidence-based strategies to manage the side effects "
               "and protect your quality of life during and after treatment.")
    story.append(body(opening))
    story.append(spacer(6))

    story.append(sub("Treatment Timeline"))
    timeline_data = [
        ["Conventional RT",           "39\u201345 fractions",   "Over 8\u20139 weeks"],
        ["Moderate Hypofractionation", "20\u201328 fractions",   "Over 4\u20136 weeks (less frequent)"],
        ["SBRT (Stereotactic)",        "5 fractions",           "Over 1\u20132 weeks (highly targeted)"],
    ]
    story.append(table_simple(
        ["Treatment Type", "Number of Sessions", "Duration"],
        timeline_data,
        col_widths=[2.2*inch, 2.0*inch, 2.5*inch],
    ))
    story.append(spacer(10))

    story.append(body("Side effects typically <b>begin in weeks 2\u20133</b>, peak during treatment "
                      "and 1\u20132 weeks after, then gradually improve over 4\u201312 weeks. "
                      "This guide helps you manage them."))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(section("The Golden Rules"))

    rules = [
        ("1. Bladder and Bowel Prep Matter",
         "Follow your full/empty bladder instructions precisely before each treatment. "
         "Consistency = better treatment accuracy and fewer side effects."),
        ("2. Urinary Symptoms Are Expected",
         "Frequency, urgency, weak stream, and burning are common. They peak during treatment "
         "and improve after. Medications help. Tell your team if symptoms worsen unexpectedly."),
        ("3. Bowel Changes Are Manageable",
         "Loose stools, urgency, and occasional rectal bleeding are expected. A low-residue diet "
         "and medications control most symptoms. Most resolve completely within weeks of finishing."),
        ("4. Sexual Function Changes Gradually",
         "Erectile dysfunction develops slowly over months to years, not overnight. Early intervention "
         "with medications (\u201cuse it or lose it\u201d principle) improves outcomes significantly."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))


    # ── SECTION 1: BLADDER & URINARY SYMPTOMS ──────────────────────
    story.append(section("Section 1 \u2014 Bladder &amp; Urinary Symptoms"))
    story.append(callout("Urinary side effects are the <b>most common</b> complaint with prostate RT. "
                         "They are manageable and usually resolve completely."))

    story.append(sub("What to Expect"))
    story.append(body("Symptoms typically begin in <b>weeks 2\u20133</b> and peak around weeks 5\u20136, "
                      "then improve over 4\u20138 weeks after treatment."))
    story.append(bullet("<b>Frequency:</b> Needing to urinate more often (every 1\u20132 hours)"))
    story.append(bullet("<b>Urgency:</b> Sudden, strong need to urinate"))
    story.append(bullet("<b>Nocturia:</b> Waking multiple times at night to urinate (most annoying)"))
    story.append(bullet("<b>Weak stream:</b> Reduced force of urination"))
    story.append(bullet("<b>Burning:</b> Discomfort or pain during urination"))
    story.append(spacer(4))

    story.append(sub("Alpha-Blockers (First-Line Medication)"))
    story.append(body('<b>Tamsulosin (Flomax)</b> is the most commonly used alpha-blocker for radiation-related '
                      'urinary symptoms. It relaxes the muscles around the bladder neck, reducing urgency and '
                      'improving flow. <b>Note:</b> Tamsulosin is typically started when symptoms develop, not '
                      'prophylactically. Your team will prescribe it if you develop bothersome urinary symptoms.'))
    story.append(bullet("<b>Dosing:</b> 0.4\u20130.8 mg once daily, typically at bedtime"))
    story.append(bullet("<b>Timing:</b> Take 30 minutes after the same meal each day"))
    story.append(bullet("<b>Side effects:</b> Dizziness, fainting (especially when rising from sitting). "
                        "Rise slowly from bed or chairs."))
    story.append(bullet("<b>Effectiveness:</b> 60\u201370% of patients see significant improvement in "
                        "urinary symptoms"))
    story.append(spacer(4))

    story.append(sub("Hydration Strategy"))
    story.append(body("How and when you drink matters as much as how much you drink."))
    story.append(bullet("<b>During the day:</b> Drink normally, spread throughout morning and afternoon"))
    story.append(bullet("<b>After 6 PM:</b> Taper fluid intake to reduce nighttime voiding. "
                        "Small sips of water only."))
    story.append(bullet("<b>Before bed:</b> Minimize fluids. Urinate before sleeping."))
    story.append(bullet("<b>Bladder protocol:</b> Follow your radiation team\u2019s instructions about "
                        "filling your bladder before treatment \u2014 this is critical for treatment accuracy."))
    story.append(spacer(4))

    story.append(sub("Bladder Irritants to Avoid"))
    story.append(body("These worsen urgency and frequency:"))
    story.append(bullet("<b>Caffeine:</b> Coffee, tea, energy drinks, chocolate \u2014 BIGGEST trigger"))
    story.append(bullet("<b>Alcohol:</b> Beer, wine, liquor"))
    story.append(bullet("<b>Acidic foods/drinks:</b> Orange juice, tomatoes, spicy foods"))
    story.append(bullet("<b>Artificial sweeteners:</b> Aspartame, sucralose (in diet sodas, sugar-free candies)"))
    story.append(bullet("<b>Carbonated drinks:</b> Soda, sparkling water"))
    story.append(spacer(4))

    story.append(sub("Kegel Exercises (Pelvic Floor Strengthening)"))
    story.append(body("Strengthening the pelvic floor can reduce urgency and improve continence."))
    story.append(numbered(1, "<b>Identify the muscles:</b> Stop your urine mid-stream (do this ONCE to identify "
                             "the muscles, then stop)."))
    story.append(numbered(2, "<b>Contract:</b> Squeeze those muscles as hard as you can for 5 seconds."))
    story.append(numbered(3, "<b>Release:</b> Relax for 5 seconds."))
    story.append(numbered(4, "<b>Repeat:</b> 10 contractions, 3 times daily (morning, afternoon, evening)."))
    story.append(callout("<b>Tip:</b> Do Kegels while sitting, standing, or lying down. They are most effective "
                         "if done consistently for 8\u201312 weeks."))
    story.append(spacer(4))

    story.append(sub("When to Call: Urinary Retention"))
    story.append(body("<b>If you cannot urinate for 8+ hours or your bladder is painfully full</b>, "
                      "this is a medical emergency. Call immediately. Your doctor may need to place a catheter."))

    # ── SECTION 2: BOWEL & RECTAL SYMPTOMS ──────────────────
    story.append(section("Section 2 \u2014 Bowel &amp; Rectal Symptoms"))
    story.append(callout("Bowel symptoms are usually mild to moderate and respond well to diet and medication."))

    story.append(sub("What to Expect"))
    story.append(body("Symptoms typically begin in <b>weeks 3\u20134</b> and resolve within weeks of finishing treatment."))
    story.append(bullet("<b>Loose stools / diarrhea:</b> Most common"))
    story.append(bullet("<b>Increased frequency:</b> More frequent bowel movements"))
    story.append(bullet("<b>Urgency:</b> Sudden need to go (can be unpredictable)"))
    story.append(bullet("<b>Mucus/blood:</b> Small amounts in stool are normal. Report heavy bleeding."))
    story.append(bullet("<b>Hemorrhoids/anal itching:</b> From straining or diarrhea"))
    story.append(spacer(4))

    story.append(sub("Low-Residue Diet (Primary Strategy)"))
    story.append(body("Low-residue foods are easier to digest and produce less stool, reducing frequency and urgency."))
    story.append(bold("<u>Encouraged Foods:</u>"))
    story.append(bullet("White rice, pasta, white bread (soft only)"))
    story.append(bullet("Eggs, plain chicken, turkey, fish (well-cooked, not spicy)"))
    story.append(bullet("White potatoes (peeled), sweet potatoes (in moderation)"))
    story.append(bullet("Bananas, applesauce, canned peaches (no skin)"))
    story.append(bullet("Cottage cheese, yogurt (plain, dairy only)"))
    story.append(bullet("Smooth peanut butter (1 tbsp)"))
    story.append(spacer(4))

    story.append(bold("<u>Foods to Avoid:</u>"))
    story.append(bullet("Whole grains, high-fiber cereals, bran"))
    story.append(bullet("Raw vegetables, salads, corn"))
    story.append(bullet("Beans, lentils, legumes"))
    story.append(bullet("Spicy foods, hot sauce"))
    story.append(bullet("Fried foods, high-fat meats"))
    story.append(bullet("Dairy (if you\u2019re lactose intolerant)"))
    story.append(bullet("High-sugar foods, candy (can worsen diarrhea)"))
    story.append(spacer(4))

    story.append(sub("Medications"))
    story.append(bullet("<b>Loperamide (Imodium):</b> Over-the-counter, reduces loose stools. "
                        "Dosing: 2\u20134 mg as needed (max 8 mg/day). Safe, well-tolerated."))
    story.append(bullet("<b>Diphenoxylate (Lomotil):</b> Prescription alternative if Imodium doesn\u2019t work."))
    story.append(spacer(4))

    story.append(sub("Hemorrhoid &amp; Anal Comfort Management"))
    story.append(bullet("<b>Sitz baths:</b> Sit in warm water (not hot) for 10\u201315 minutes after bowel movements. "
                        "Reduces pain and itching."))
    story.append(bullet("<b>Witch hazel pads (Tucks):</b> Soothing, astringent. Use after each bowel movement."))
    story.append(bullet("<b>Avoid straining:</b> Use stool softeners (Colace) if needed."))
    story.append(bullet("<b>Keep the area clean and dry:</b> Use soft toilet paper or a bidet. "
                        "Pat dry with soft cloth."))
    story.append(spacer(4))

    story.append(sub("Probiotics"))
    story.append(body("Lactobacillus-based probiotics have <b>moderate evidence</b> for reducing diarrhea severity "
                      "in pelvic RT. They are safe and may help."))
    story.append(bullet("<b>Example:</b> Culturelle, Align, VSL#3"))
    story.append(bullet("<b>Dosing:</b> Take as directed on package, daily"))
    story.append(spacer(4))

    story.append(sub("Rectal Bleeding"))
    story.append(body("Small amounts of blood in stool are <b>normal and usually self-limited</b> during pelvic RT. "
                      "Report <b>heavy bleeding</b> (soaking pads) immediately."))
    story.append(callout("<b>Important:</b> Long-term radiation proctitis (chronic rectal bleeding) is rare (<5%) "
                         "with modern IMRT. When it occurs, it can develop years after treatment and may require "
                         "endoscopic intervention. Monitor for any ongoing bleeding beyond 3 months post-RT."))

    # ── SECTION 3: SEXUAL HEALTH & ERECTILE FUNCTION ──────────
    story.append(section("Section 3 \u2014 Sexual Health &amp; Erectile Function"))
    story.append(callout("<b>The reality:</b> Erectile dysfunction (ED) is the most common long-term side effect "
                         "of prostate RT. It is also the most treatable. Talk about it early."))

    story.append(sub("Timeline"))
    story.append(body("Unlike surgery, ED from radiation develops <b>GRADUALLY</b> over months to years, not immediately."))
    story.append(bullet("Immediate post-RT (0\u20136 months): Most men maintain baseline function"))
    story.append(bullet("6\u201312 months: Some difficulty with erections may begin"))
    story.append(bullet("1\u20132 years: ED becomes more apparent in 30\u201350% of men"))
    story.append(bullet("2\u20135 years: Up to 60\u201380% experience some degree of ED (depends on age, comorbidities)"))
    story.append(spacer(4))

    story.append(sub("Mechanism"))
    story.append(body("Radiation damages the small blood vessels supplying the penis, reducing blood flow needed "
                      "for erections. It is a vascular problem, not a neurological or hormonal one."))
    story.append(spacer(4))

    story.append(sub("Risk Factors"))
    story.append(bullet("<b>Age:</b> Older men experience higher rates of ED from RT"))
    story.append(bullet("<b>Baseline sexual function:</b> Men with ED before RT have worse outcomes"))
    story.append(bullet("<b>Diabetes:</b> Significantly worsens ED risk"))
    story.append(bullet("<b>Cardiovascular disease:</b> Increases ED risk"))
    story.append(bullet("<b>Smoking:</b> Major contributor to ED"))
    story.append(bullet("<b>Androgen deprivation therapy (ADT):</b> Dramatically worsens ED if given concurrently"))
    story.append(spacer(4))

    story.append(sub("First-Line Treatment: PDE5 Inhibitors"))
    story.append(body("These medications improve blood flow to the penis and are effective in 60\u201370% of men "
                      "with radiation-induced ED."))
    story.append(bullet("<b>Sildenafil (Viagra):</b> 50\u2013100 mg, taken 30\u201360 minutes before sexual activity. "
                        "Cost: ~$15\u201350 per pill (GoodRx pricing with generic)."))
    story.append(bullet("<b>Tadalafil (Cialis):</b> 10\u201320 mg, taken 30\u201360 minutes before activity. "
                        "Also available as daily low-dose (5 mg daily). Cost: ~$20\u201360 per pill."))
    story.append(bullet("<b>Vardenafil (Levitra):</b> Alternative option"))
    story.append(spacer(4))

    story.append(bold("<u>Early Treatment Matters:</u>"))
    story.append(body("Consider starting PDE5 inhibitors <b>early</b> if ED develops. While the concept of "
                      "\u201cpenile rehabilitation\u201d (daily PDE5 inhibitors to prevent ED) was widely promoted, "
                      "randomized trials (e.g., REACTT) have not shown that daily tadalafil prevents long-term "
                      "ED after prostate cancer treatment. However, <b>treating ED symptoms early</b> when they "
                      "occur is reasonable and may preserve sexual confidence and relationship quality. "
                      "Discuss timing and approach with your team."))
    story.append(spacer(4))

    story.append(sub("Other Treatment Options"))
    story.append(bullet("<b>Vacuum erection devices (penis pumps):</b> ~$100\u2013300. FDA-approved, effective, "
                        "safe. No drug interactions."))
    story.append(bullet("<b>Penile injections (alprostadil):</b> Self-injected into the penis. Works in 70\u201380% "
                        "of men who don\u2019t respond to pills. More invasive but highly effective."))
    story.append(bullet("<b>Penile implants:</b> Surgical option for severe ED not responding to other treatments. "
                        "Discuss with urology if other options fail."))
    story.append(spacer(4))

    story.append(sub("Ejaculation &amp; Orgasm"))
    story.append(body("ED is separate from orgasm sensation. You may have difficulty with erections but maintain "
                      "the ability to orgasm."))
    story.append(bullet("Ejaculatory volume may decrease (dry orgasm possible)"))
    story.append(bullet("Orgasm sensation is usually preserved"))
    story.append(spacer(4))

    story.append(sub("Fertility &amp; Sperm Banking"))
    story.append(body("Radiation can reduce sperm count and motility. <b>If you plan to have children after treatment, "
                      "consider sperm banking BEFORE starting radiation.</b>"))
    story.append(callout("Talk to your oncologist about fertility preservation options. Sperm banking is time-sensitive "
                         "and should be done pre-treatment."))
    story.append(spacer(4))

    story.append(sub("Communication &amp; Partner Support"))
    story.append(body("Sexual side effects are deeply personal. Open communication with your partner is essential."))
    story.append(bullet("Discuss expectations before treatment starts"))
    story.append(bullet("Reassure your partner that ED is a treatment side effect, not loss of attraction"))
    story.append(bullet("Explore non-penetrative intimacy options"))
    story.append(bullet("Consider sex therapy or couples counseling if needed"))
    story.append(bullet("Urology referral available for specialized sexual medicine consultation"))

    # ── SECTION 4: HORMONE THERAPY (ADT) SIDE EFFECTS ──────────
    story.append(section("Section 4 \u2014 Androgen Deprivation Therapy (ADT) Side Effects"))
    story.append(callout("Many prostate cancer patients receive hormone therapy (ADT) in addition to radiation. "
                         "If you\u2019re on ADT, these side effects are separate from radiation effects."))

    story.append(sub("Common ADT Medications"))
    story.append(bullet("<b>GnRH agonists:</b> Lupron, Goserelin (Zoladex), Eligard"))
    story.append(bullet("<b>GnRH antagonists:</b> Degarelix (Firmagon)"))
    story.append(bullet("<b>Androgen receptor inhibitors:</b> Enzalutamide (Xtandi), Bicalutamide (Casodex)"))
    story.append(spacer(4))

    story.append(sub("Major ADT Side Effects"))
    story.append(bullet("<b>Hot flashes:</b> Sudden sweating, flushing. Affects 70\u201380% of men. Most bothersome."))
    story.append(bullet("<b>Fatigue:</b> Profound, sometimes debilitating"))
    story.append(bullet("<b>Weight gain:</b> Average 5\u201310 lbs in first year (metabolic change)"))
    story.append(bullet("<b>Loss of libido / ED:</b> Complete loss of sexual desire (hormonal, not vascular)"))
    story.append(bullet("<b>Mood changes:</b> Irritability, depression, anxiety"))
    story.append(bullet("<b>Osteoporosis:</b> Bone loss accelerated"))
    story.append(bullet("<b>Metabolic syndrome:</b> Increased blood sugar, cholesterol, blood pressure"))
    story.append(bullet("<b>Muscle loss:</b> Reduced muscle mass and strength"))
    story.append(spacer(4))

    story.append(sub("Hot Flash Management"))
    story.append(bullet("<b>Venlafaxine (Effexor):</b> Antidepressant, effective for hot flashes. "
                        "Dosing: 37.5\u2013150 mg daily. 60\u201370% respond well."))
    story.append(bullet("<b>Gabapentin (Neurontin):</b> 300\u20131800 mg daily in divided doses. Alternative option."))
    story.append(bullet("<b>Oxybutynin:</b> 5\u201315 mg daily. Originally an overactive bladder medication, "
                        "but shown in randomized trials to reduce hot flash frequency by ~80%. "
                        "Ask your team if this is appropriate for you."))
    story.append(bullet("<b>Lifestyle measures:</b> Keep environment cool, avoid caffeine/spicy foods, "
                        "wear breathable clothing, moisture-wicking fabrics."))
    story.append(bullet("<b>Cooling products:</b> Cooling towels (~$10\u201315), cotton sheets, cooling pillows."))
    story.append(spacer(4))

    story.append(sub("Bone Health on ADT"))
    story.append(body("ADT accelerates bone loss. Monitoring and prevention are critical."))
    story.append(numbered(1, "<b>Baseline DEXA scan:</b> Within 3 months of starting ADT. Repeat every 2 years (or annually if osteopenia detected)."))
    story.append(numbered(2, "<b>Calcium + Vitamin D supplementation:</b> 1000\u20131200 mg calcium, "
                             "800\u20131000 IU vitamin D daily"))
    story.append(numbered(3, "<b>Weight-bearing exercise:</b> Walking, resistance training, step-ups"))
    story.append(numbered(4, "<b>Repeat DEXA:</b> Every 1\u20132 years to monitor bone density"))
    story.append(numbered(5, "<b>Bisphosphonates:</b> If DEXA shows significant loss, medications like "
                             "Zoledronic acid or Risedronate may be prescribed"))
    story.append(spacer(4))

    story.append(sub("Exercise is CRITICAL on ADT"))
    story.append(body("Exercise is the single best intervention for ADT-related side effects. "
                      "The IRONMAN and Exercise Medicine trials confirm that combined aerobic + resistance "
                      "training significantly reduces fatigue, preserves muscle, and improves quality of life on ADT."))
    story.append(bullet("<b>Aerobic exercise:</b> 150 minutes/week moderate intensity (brisk walking, cycling, swimming). "
                        "Aim for 30 minutes most days. Reduces fatigue, improves cardiovascular health and mood."))
    story.append(bullet("<b>Resistance training:</b> 2\u20133 sessions/week targeting major muscle groups "
                        "(legs, chest, back, arms). 8\u201312 reps \u00d7 2\u20133 sets. Preserves muscle mass, "
                        "improves bone density, counters metabolic effects of ADT."))
    story.append(bullet("<b>Flexibility:</b> Stretching, yoga. Helps with stiffness."))
    story.append(spacer(4))

    story.append(sub("Metabolic Monitoring"))
    story.append(body("ADT increases cardiovascular and metabolic risks (the PRONOUNCE trial confirmed "
                      "comparable CV event rates between GnRH agonists and antagonists, so the choice of ADT "
                      "agent matters less than proactive CV risk management). Regular monitoring is essential:"))
    story.append(bullet("<b>Baseline labs:</b> Fasting glucose, HbA1c, lipid panel before ADT starts."))
    story.append(bullet("<b>Cardiology referral:</b> Consider if pre-existing CV disease or multiple risk factors."))
    story.append(bullet("<b>Statin therapy:</b> Discuss with your PCP if lipids worsen on ADT."))
    story.append(bullet("<b>Blood pressure:</b> Check monthly if on ADT"))
    story.append(bullet("<b>Fasting glucose / lipid panel:</b> Baseline and annually"))
    story.append(bullet("<b>Weight:</b> Monitor weekly. Report gains >5 lbs/month."))
    story.append(bullet("<b>Cardiovascular screening:</b> Discuss with your primary care doctor about CV risk assessment."))

    # ── SECTION 5: FATIGUE & EXERCISE ──────────────────────────
    story.append(section("Section 5 \u2014 Fatigue &amp; Exercise"))
    story.append(body("Fatigue from prostate RT is generally <b>milder than other cancer sites</b> but still real. "
                      "On ADT, fatigue can be profound."))

    story.append(sub("Causes"))
    story.append(bullet("<b>Radiation:</b> Cellular damage, reduced energy production"))
    story.append(bullet("<b>ADT:</b> Hormonal changes, loss of anabolic effects of testosterone"))
    story.append(bullet("<b>Psychological:</b> Stress, anxiety, sleep disruption"))
    story.append(spacer(4))

    story.append(sub("Evidence-Based Strategies"))
    story.append(numbered(1, "<b>Regular aerobic exercise:</b> 30 minutes daily, most days. Strongest evidence for "
                             "fatigue reduction."))
    story.append(numbered(2, "<b>Resistance training:</b> 2\u20133 times/week. Improves strength, mood, self-efficacy."))
    story.append(numbered(3, "<b>Sleep hygiene:</b> Regular bedtime, no screens 1 hour before bed, keep bedroom cool "
                             "and dark."))
    story.append(numbered(4, "<b>Pacing:</b> Alternate activity with planned rest. Don\u2019t push through exhaustion."))
    story.append(numbered(5, "<b>Nutrition:</b> Adequate protein (see Section 7), regular meal timing."))
    story.append(numbered(6, "<b>Social support:</b> Stay connected. Isolation worsens fatigue."))
    story.append(spacer(4))

    story.append(sub("When to Seek Help"))
    story.append(body("If fatigue interferes with daily activities, talk to your team. "
                      "<b>Depression is common and treatable.</b> Ask about screening."))

    # ── SECTION 6: SKIN CARE ────────────────────────────────────
    story.append(section("Section 6 \u2014 Skin Care"))
    story.append(body("Skin irritation is <b>minimal for prostate RT</b> because the treatment field is mostly internal. "
                      "However, the perineal area (groin, scrotum) may have mild irritation."))

    story.append(sub("Perineal &amp; Groin Skin Care"))
    story.append(bullet("<b>Clothing:</b> Loose, soft cotton underwear. Avoid tight athletic wear."))
    story.append(bullet("<b>Washing:</b> Gentle wash with mild soap and lukewarm water. Pat dry completely."))
    story.append(bullet("<b>Moisturizing:</b> If skin is dry/irritated, use Aquaphor or CeraVe cream."))
    story.append(bullet("<b>Avoid:</b> Tight jeans, rough fabrics, strong deodorants, perfumed products."))
    story.append(spacer(4))

    story.append(sub("Sun Protection"))
    story.append(body("If external beam fields exposed skin, use SPF 45+ sunscreen daily on those areas. "
                      "This is more relevant if SBRT used (minimal skin exposure)."))

    # ── SECTION 7: NUTRITION & WEIGHT ──────────────────────────
    story.append(section("Section 7 \u2014 Nutrition &amp; Weight Management"))
    story.append(body("Nutrition is especially important if you\u2019re on ADT, which promotes weight gain and "
                      "metabolic changes."))

    story.append(sub("Weight Tracking"))
    story.append(bullet("<b>Weigh yourself weekly:</b> Same day, same time, same clothing"))
    story.append(bullet("<b>Write it down</b> (use a spreadsheet or app)"))
    story.append(bullet("<b>Report significant gain:</b> >5 lbs/month suggests metabolic changes needing intervention"))
    story.append(spacer(4))

    story.append(sub("Nutritional Goals"))
    story.append(numbered(1, "<b>Protein for muscle preservation:</b> 1.0\u20131.2 g/kg body weight daily. "
                             "Examples: 180-lb man = 80\u201398g protein/day. This requires deliberate planning on ADT."))
    story.append(numbered(2, "<b>Bone health:</b> Calcium-rich foods (dairy, leafy greens, fortified foods). "
                             "Supplement if needed (1000\u20131200 mg/day)."))
    story.append(numbered(3, "<b>Heart-healthy diet:</b> Mediterranean-style diet recommended on ADT. "
                             "Olive oil, fish, vegetables, whole grains, nuts."))
    story.append(numbered(4, "<b>Avoid excessive calorie intake:</b> Despite increased hunger (hormonal), "
                             "weight gain should be minimized."))
    story.append(spacer(4))

    story.append(sub("Alcohol"))
    story.append(body("<b>Limit or avoid.</b> Alcohol is a bladder irritant and increases metabolic risk on ADT."))

    story.append(sub("Supplements"))
    story.append(body("<b>Calcium + Vitamin D:</b> Essential on ADT. Supplement if diet insufficient."))
    story.append(callout("<b>Do NOT take:</b> Herbal supplements, high-dose antioxidants, or supplements "
                         "claiming to \u201cblock testosterone\u201d without discussing with your oncologist first."))

    # ── SECTION 8: EMOTIONAL SUPPORT ────────────────────────────
    story.append(section("Section 8 \u2014 Emotional Support &amp; Quality of Life"))
    story.append(body("Prostate cancer and its treatment address deeply personal aspects of masculinity and identity. "
                      "Emotional side effects are real and treatable."))

    story.append(sub("Common Emotional Responses"))
    story.append(bullet("Fear of recurrence"))
    story.append(bullet("Identity and masculinity concerns (especially related to ED)"))
    story.append(bullet("Anxiety and depression (higher on ADT)"))
    story.append(bullet("Relationship strain (sexual changes impact partners)"))
    story.append(spacer(4))

    story.append(sub("Support Resources"))
    story.append(bullet("<b>Us TOO International:</b> ustoo.org — Prostate cancer support groups, online resources"))
    story.append(bullet("<b>ZERO — The End of Prostate Cancer:</b> zerocancer.org — Research, advocacy, support"))
    story.append(bullet("<b>American Cancer Society \u201cMan to Man\u201d:</b> Peer support groups"))
    story.append(bullet("<b>Your hospital social worker:</b> Free counseling and support navigation"))
    story.append(bullet("<b>Sex therapist:</b> Specialized therapist for sexual health and relationship support"))
    story.append(bullet("<b>Couples counseling:</b> Address relationship/sexual impact with professional help"))
    story.append(spacer(4))

    story.append(sub("Depression &amp; Anxiety Screening"))
    story.append(body("Ask your team about depression/anxiety screening. <b>These conditions are treatable.</b> "
                      "Medications (SSRIs, others) are safe and effective."))

    story.append(sub("Radiation Safety"))
    story.append(body("<b>You are NOT radioactive.</b> It is safe to be close to family, partners, children, and pets "
                      "throughout your treatment."))

    # ── SECTION 9: TREATMENT-DAY TIPS ────────────────────────────
    story.append(section("Section 9 \u2014 Treatment-Day Tips"))

    story.append(sub("Bladder Protocol"))
    story.append(body("Your bladder position affects radiation accuracy. Follow the full/empty bladder instructions "
                      "provided by your radiation team <b>exactly.</b>"))
    story.append(bullet("<b>Typical full-bladder protocol:</b> Drink 16\u201320 oz water ~45 minutes before treatment, "
                        "hold until after treatment"))
    story.append(bullet("<b>Consistency matters:</b> Same amount of fluid, same timing each day. This improves accuracy."))
    story.append(spacer(4))

    story.append(sub("Bowel Preparation"))
    story.append(body("An empty rectum improves treatment accuracy and reduces side effects."))
    story.append(bullet("<b>Try to have a bowel movement</b> before arriving for treatment"))
    story.append(bullet("<b>If frequent diarrhea:</b> Use an antidiarrheal (Imodium) or adjust timing"))
    story.append(spacer(4))

    story.append(sub("Clothing &amp; Comfort"))
    story.append(bullet("<b>Wear comfortable, easy-to-remove pants</b> (no belts, zippers, or tight waistbands)"))
    story.append(bullet("<b>Treatment time:</b> 10\u201320 minutes total (imaging + treatment)"))
    story.append(bullet("<b>Positioning:</b> You\u2019ll lie still on the treatment table. Pillows/supports provided."))

    # ── RED FLAGS ──────────────────────────────────────────────
    story.append(PageBreak())
    story.append(section("Section 10 — Red Flags: When to Call Us"))
    story.append(bold("Call us immediately if you experience any of the following:"))
    story.append(spacer(4))

    red_flags = [
        ["Unable to urinate (8+ hours)",    "Urinary retention — URGENT. May need catheter."],
        ["Fever over 100.4\u00b0F",          "Possible UTI or infection requiring antibiotics"],
        ["Heavy rectal bleeding",           "Soaking pads. Needs evaluation."],
        ["Blood clots in urine",            "Hematuria. May require intervention."],
        ["Severe abdominal pain",           "Multiple possible causes. Needs assessment."],
        ["Chest pain / shortness of breath", "Possible cardiac event (especially on ADT)"],
        ["Severe leg swelling (one side)",  "Possible deep vein thrombosis (DVT)"],
        ["Uncontrolled pain",               "Stronger medications available"],
        ["No bowel movement 3+ days",       "Constipation may need intervention"],
        ["Dizziness / fainting",            "May be Flomax side effect — medication adjustment needed"],
    ]
    rf_table = Table(
        [[Paragraph("Symptom", ST["red_flag_header"]),
          Paragraph("Why It Matters", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]), Paragraph(w, ST["table_cell"])]
         for s, w in red_flags],
        colWidths=[2.5*inch, 4.2*inch],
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

    # ── LONG-TERM FOLLOW-UP ─────────────────────────────────────
    story.append(spacer(12))
    story.append(section("Section 11 — Long-Term Follow-Up"))
    story.append(callout("Treatment is not the end of your care. Ongoing monitoring and prevention are critical."))

    story.append(sub("PSA Monitoring"))
    story.append(body("PSA blood tests track treatment success. Your oncologist will determine the monitoring schedule "
                      "(typically every 3\u20136 months for first 2 years, then annually)."))

    story.append(sub("Urinary Function"))
    story.append(body("<b>Most men return to baseline urinary function within 3\u201312 months.</b> "
                      "If chronic urinary symptoms persist (rare), talk to your team. Physical therapy may help."))

    story.append(sub("Erectile Function"))
    story.append(body("Continue PDE5 inhibitors as needed for ED symptoms. "
                      "Work with urology if medications don\u2019t work. Earlier intervention = better outcomes."))

    story.append(sub("Bowel Function"))
    story.append(body("Chronic radiation proctitis is rare (<5% with modern IMRT). If rectal bleeding persists "
                      "beyond 3 months post-RT, report it for evaluation (may need endoscopy)."))

    story.append(sub("Bone Health (if on ADT)"))
    story.append(bullet("<b>DEXA scans:</b> Every 1\u20132 years"))
    story.append(bullet("<b>Continue calcium + vitamin D supplementation</b>"))
    story.append(bullet("<b>Weight-bearing and resistance exercise:</b> Lifelong"))
    story.append(spacer(4))

    story.append(sub("Cardiovascular Screening (if on ADT)"))
    story.append(body("ADT increases cardiovascular risk. Work with your primary care doctor on CV risk reduction "
                      "and preventive measures."))

    story.append(sub("Second Cancer Screening"))
    story.append(body("Radiation slightly increases lifetime risk of secondary malignancies. "
                      "Avoid tobacco and alcohol. Report any new concerning symptoms to your doctor."))

    # ── RECOMMENDED PRODUCTS ───────────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Below are commonly recommended products for managing side effects. "
                      "These are suggestions, not endorsements — equivalent brands work fine."))
    story.append(spacer(4))

    products = [
        ["Urinary", "Flomax (Tamsulosin)",           "Rx",    "Prescribed by oncologist"],
        ["Urinary", "AZO Bladder Control",           "~$15",  "OTC, reduce urgency"],
        ["Urinary", "Depends / Pads",                "~$12",  "OTC, containment"],
        ["Bowel", "Imodium (Loperamide)",            "~$10",  "OTC, reduces diarrhea"],
        ["Bowel", "Tucks Pads (witch hazel)",        "~$8",   "OTC, hemorrhoid relief"],
        ["Sexual Health", "Sildenafil (generic)",    "~$15\u201350",  "GoodRx pricing, per pill"],
        ["Sexual Health", "Tadalafil (generic)",     "~$20\u201360",  "GoodRx pricing, per pill"],
        ["Sexual Health", "Vacuum device",           "~$100\u2013300", "FDA-approved, no drug interactions"],
        ["ADT Support", "Cooling towels",            "~$10\u201315",  "For hot flashes"],
        ["ADT Support", "Resistance bands",          "~$15",  "For home exercise"],
        ["Nutrition", "Ensure Max Protein",          "~$28/12pk", "30g protein, 150 cal"],
        ["Nutrition", "Calcium + Vitamin D",         "~$10",  "Daily supplement on ADT"],
        ["Skin", "Aquaphor",                         "~$12",  "Gentle moisturizer"],
    ]
    prod_table = Table(
        [[Paragraph("Category", ST["table_header"]),
          Paragraph("Product", ST["table_header"]),
          Paragraph("Cost", ST["table_header"]),
          Paragraph("Notes", ST["table_header"])]] +
        [[Paragraph(cat, ST["table_cell_bold"]),
          Paragraph(prod, ST["table_cell"]),
          Paragraph(cost, ST["table_cell"]),
          Paragraph(note, ST["table_cell"])]
         for cat, prod, cost, note in products],
        colWidths=[0.9*inch, 2.1*inch, 1.1*inch, 2.6*inch],
        repeatRows=1,
    )
    prod_table.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR",   (0, 0), (-1, 0), WHITE),
        ("GRID",        (0, 0), (-1, -1), 0.5, HexColor("#CCCCCC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, TEAL_LIGHT]),
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",(0, 0), (-1, -1), 8),
        ("TOPPADDING",  (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",(0, 0),(-1, -1), 5),
    ]))
    story.append(prod_table)
    story.append(spacer(6))
    story.append(callout("<b>Prescriptions</b> (Flomax, antidiarrheal, pain medications) will be provided by your care team. "
                         "<b>Sexual health medications</b> (sildenafil, tadalafil) can be obtained via GoodRx or insurance."))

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
        title="Prostate Radiotherapy — Supportive Care Guide",
        author=cfg["doctor_name"],
        subject="Patient Supportive Care Guide",
    )

    def on_first_page(c, doc):
        """Draw the cover page background."""
        c.saveState()
        # Full-bleed gradient-like background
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
    parser = argparse.ArgumentParser(description="Generate Prostate Supportive Care Guide PDF")
    parser.add_argument("-o", "--output", default="Prostate_Supportive_Care_Guide.pdf")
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
