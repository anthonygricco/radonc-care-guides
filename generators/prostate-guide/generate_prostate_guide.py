#!/usr/bin/env python3
"""
Prostate Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF guide.
Customizable: doctor name, institution, contact info, version date.
"""
from __future__ import annotations

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from xml.sax.saxutils import escape as xml_escape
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

def esc(val) -> str:
    return xml_escape(str(val))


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
        story.append(Paragraph(f"Prepared for: <b>{esc(cfg['patient_name'])}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    if cfg.get("doctor_name"):
        story.append(Paragraph(esc(cfg["doctor_name"]), ST["cover_author"]))
    if cfg.get("specialty"):
        story.append(Paragraph(esc(cfg["specialty"]), ST["cover_author"]))
    _cov_loc = " \u2014 ".join(p for p in [esc(cfg["institution"]), esc(cfg["locations"])] if p)
    if _cov_loc:
        story.append(Paragraph(_cov_loc, ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based protocols from ASTRO 2026, NCCN, and clinical trials",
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
    story.append(body("Under the 2026 ASTRO prostate radiation guideline, moderate hypofractionation (typically "
                      "20 or 28 external-beam treatments) is recommended across risk groups, and 5-treatment "
                      "stereotactic body radiation therapy (SBRT) is a standard option for many patients with "
                      "localized prostate cancer. Some plans \u2014 such as postoperative or pelvic lymph-node "
                      "courses \u2014 use a longer schedule. Your cancer risk, urinary health, prostate size, "
                      "anatomy, prior surgery, lymph-node treatment, and your center\u2019s experience help "
                      "determine the safest schedule."))
    story.append(spacer(10))

    story.append(body("The timing of symptoms depends on the type of radiation and the area treated. "
                      "Symptoms may build during treatment or start after the last visit. Many improve "
                      "over weeks to months, but some can last or return later. Tell your care team about "
                      "new or worsening symptoms at any time."))
    story.append(spacer(6))
    story.append(body("This guide covers several types of prostate treatment. External-beam radiation, "
                      "five-treatment radiation, postoperative radiation, pelvic-node radiation, temporary HDR "
                      "treatment, permanent seeds, and hormone therapy do not use the same preparation, "
                      "side-effect, or safety instructions. Ask your care team to write down the exact "
                      "treatment you are receiving. Your own treatment plan comes first."))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(section("The Golden Rules"))

    rules = [
        ("1. Bladder and Bowel Prep Matter",
         "Follow your full/empty bladder instructions precisely before each treatment. "
         "Consistency = better treatment accuracy and fewer side effects."),
        ("2. Urinary Symptoms Are Expected",
         "Frequency, urgency, weak stream, and burning are common. Many improve over weeks to months "
         "after treatment. Medications help. Tell your team if symptoms worsen unexpectedly."),
        ("3. Bowel Changes Are Manageable",
         "Loose stools and urgency can happen. Tell your care team about any new blood in your stool."),
        ("4. Sexual Function Changes Gradually",
         "Erection problems can develop over months or years. Tell your care team if sexual function "
         "matters to you."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))


    # ── SECTION 1: BLADDER & URINARY SYMPTOMS ──────────────────────
    story.append(section("Section 1 \u2014 Bladder &amp; Urinary Symptoms"))
    story.append(callout("Urinary symptoms can happen during or after treatment. Tell your care team "
                         "about new or worsening symptoms."))

    story.append(sub("What to Expect"))
    story.append(body("Urinary symptoms can happen during treatment or after the last visit. Many improve over "
                      "weeks to months, but some can last or return later."))
    story.append(bullet("<b>Frequency:</b> Needing to urinate more often (every 1\u20132 hours)"))
    story.append(bullet("<b>Urgency:</b> Sudden, strong need to urinate"))
    story.append(bullet("<b>Nocturia:</b> Waking multiple times at night to urinate (most annoying)"))
    story.append(bullet("<b>Weak stream:</b> Reduced force of urination"))
    story.append(bullet("<b>Burning:</b> Discomfort or pain during urination"))
    story.append(spacer(4))

    story.append(sub("Alpha-Blockers (First-Line Medication)"))
    story.append(body('<b>Tamsulosin (Flomax)</b> is often used for radiation-related urinary symptoms. '
                      'It relaxes the muscles around the bladder neck, which may improve urine flow. It is '
                      'usually started when symptoms develop, rather than for everyone before symptoms. Ask '
                      'your care team whether it is appropriate for you. Do not start, stop, or change it on '
                      'your own.'))
    story.append(body("Medicines for urinary symptoms, diarrhea, erection problems, or hot flashes are not "
                      "safe for everyone. Ask your care team before starting, stopping, or changing one. "
                      "Tamsulosin can cause dizziness or fainting and can affect cataract or glaucoma surgery. "
                      "Loperamide may be unsafe with bloody or black stool, fever, worsening pain, belly "
                      "swelling, or possible infection. Sildenafil and tadalafil can be dangerous with nitrate "
                      "medicines or riociguat and can lower blood pressure with tamsulosin. Oxybutynin can "
                      "worsen constipation, confusion, certain eye problems, and trouble emptying the bladder. "
                      "Ask your care team to review your health history and full medicine list. Get emergency "
                      "help for chest pain, fainting, sudden vision or hearing loss, or an erection lasting more "
                      "than four hours."))
    story.append(bullet("<b>Timing:</b> Take 30 minutes after the same meal each day"))
    story.append(bullet("<b>Side effects:</b> Dizziness, fainting (especially when rising from sitting). "
                        "Rise slowly from bed or chairs."))
    story.append(spacer(4))

    story.append(sub("Hydration Strategy"))
    story.append(body("How and when you drink matters as much as how much you drink."))
    story.append(bullet("<b>During the day:</b> Drink normally, spread throughout morning and afternoon"))
    story.append(bullet("<b>Evening:</b> Reduce evening drinks only if nighttime urination is a problem."))
    story.append(bullet("<b>Before bed:</b> Urinate before sleeping."))
    story.append(bullet("<b>Bladder protocol:</b> Follow your radiation team\u2019s instructions about "
                        "filling your bladder before treatment \u2014 this is critical for treatment accuracy."))
    story.append(spacer(4))

    story.append(sub("Bladder Irritants to Avoid"))
    story.append(body("These may worsen urgency and frequency in some people:"))
    story.append(bullet("<b>Possible triggers:</b> Food and drink triggers differ from person to person."))
    story.append(bullet("<b>Alcohol:</b> Beer, wine, liquor"))
    story.append(bullet("<b>Acidic foods/drinks:</b> Orange juice, tomatoes, spicy foods"))
    story.append(bullet("<b>Artificial sweeteners:</b> Aspartame, sucralose (in diet sodas, sugar-free candies)"))
    story.append(bullet("<b>Carbonated drinks:</b> Soda, sparkling water"))
    story.append(spacer(4))

    story.append(sub("Kegel Exercises (Pelvic Floor Strengthening)"))
    story.append(body("Pelvic-floor exercises may help leakage or urgency, but the right exercise depends on "
                      "your symptoms. Use a comfortable squeeze, relax fully, and stop if pain or urgency gets "
                      "worse. Ask about pelvic-floor physical therapy if you have leakage, straining, pelvic "
                      "pain, or trouble finding the right muscles. Drink enough to keep your urine pale yellow "
                      "unless another clinician has limited your fluids."))
    story.append(spacer(4))

    story.append(sub("When to Call: Urinary Retention"))
    story.append(body("Call your radiation team now if you suddenly cannot pass urine or your lower belly feels "
                      "full, painful, or swollen. Do not wait a set number of hours. If you cannot reach the team "
                      "promptly, go to the emergency department. Burning and frequent urination can come from "
                      "radiation, but fever, chills, cloudy or foul-smelling urine, new back pain, or a sudden "
                      "change may be an infection. Call your care team the same day so they can decide whether "
                      "you need a urine test or other care."))

    # ── SECTION 2: BOWEL & RECTAL SYMPTOMS ──────────────────
    story.append(section("Section 2 \u2014 Bowel &amp; Rectal Symptoms"))
    story.append(callout("Bowel symptoms are usually mild to moderate and respond well to diet and medication."))

    story.append(sub("What to Expect"))
    story.append(body("Bowel symptoms can happen during treatment or after the last visit. Tell your care team "
                      "about new or worsening symptoms."))
    story.append(bullet("<b>Loose stools / diarrhea:</b> Most common"))
    story.append(bullet("<b>Increased frequency:</b> More frequent bowel movements"))
    story.append(bullet("<b>Urgency:</b> Sudden need to go (can be unpredictable)"))
    story.append(bullet("<b>Mucus or blood:</b> Tell your care team about any new blood in your stool."))
    story.append(bullet("<b>Hemorrhoids/anal itching:</b> From straining or diarrhea"))
    story.append(spacer(4))

    story.append(sub("Symptom-Guided Nutrition"))
    story.append(body("Keep eating enough food and protein when you feel well. If loose stools, gas, or urgency "
                      "begin, reduce foods that clearly worsen your symptoms and ask whether a temporary fiber "
                      "change may help. A lower-fiber diet is not the best routine plan for everyone. Some "
                      "probiotics may help in certain settings, but products are not interchangeable and may be "
                      "unsafe for people with a weak immune system. Ask your care team or dietitian before "
                      "starting one."))
    story.append(bold("<u>If loose stools develop, foods often easier to tolerate:</u>"))
    story.append(bullet("White rice, pasta, white bread (soft only)"))
    story.append(bullet("Eggs, plain chicken, turkey, fish (well-cooked, not spicy)"))
    story.append(bullet("White potatoes (peeled), sweet potatoes (in moderation)"))
    story.append(bullet("Bananas, applesauce, canned peaches (no skin)"))
    story.append(bullet("Cottage cheese, yogurt (plain, dairy only)"))
    story.append(bullet("Smooth peanut butter (1 tbsp)"))
    story.append(spacer(4))

    story.append(bold("<u>Foods that may worsen loose stools for some people:</u>"))
    story.append(bullet("Whole grains, high-fiber cereals, bran"))
    story.append(bullet("Raw vegetables, salads, corn"))
    story.append(bullet("Beans, lentils, legumes"))
    story.append(bullet("Spicy foods, hot sauce"))
    story.append(bullet("Fried foods, high-fat meats"))
    story.append(bullet("Dairy (if you\u2019re lactose intolerant)"))
    story.append(bullet("High-sugar foods, candy (can worsen diarrhea)"))
    story.append(spacer(4))

    story.append(sub("Medications"))
    story.append(bullet("<b>Loperamide (Imodium):</b> Ask your care team before starting loperamide, and do not use "
                        "it if you have fever or blood in your stool."))
    story.append(bullet("<b>Diphenoxylate (Lomotil):</b> Prescription alternative if loperamide does not work."))
    story.append(spacer(4))

    story.append(sub("Hemorrhoid &amp; Anal Comfort Management"))
    story.append(bullet("<b>Sitz baths:</b> Sit in warm water (not hot) for 10\u201315 minutes after bowel movements. "
                        "Reduces pain and itching."))
    story.append(bullet("<b>Witch hazel pads (Tucks):</b> Soothing, astringent. Use after each bowel movement."))
    story.append(bullet("<b>Avoid straining:</b> Use stool softeners (Colace) if needed."))
    story.append(bullet("<b>Keep the area clean and dry:</b> Use soft toilet paper or a bidet. "
                        "Pat dry with soft cloth."))
    story.append(spacer(4))

    story.append(sub("Rectal Bleeding"))
    story.append(body("Tell your care team about any new blood in your stool. Radiation irritation is one "
                      "possible cause, but it is not the only cause. Call urgently for heavy or ongoing bleeding, "
                      "blood clots, black or tarry stool, severe belly pain, dizziness, fainting, marked weakness, "
                      "or shortness of breath. Do not stop a blood thinner unless the clinician who manages it "
                      "tells you to."))
    story.append(spacer(4))
    story.append(body("Before a colonoscopy or rectal procedure, tell the gastroenterologist that you have had "
                      "prostate radiation. A biopsy of the front wall of the rectum can rarely cause an abnormal "
                      "opening between the rectum and urinary tract, especially after permanent seed treatment. "
                      "The biopsy should be done only when clearly needed and coordinated with your radiation team."))

    # ── SECTION 3: SEXUAL HEALTH & ERECTILE FUNCTION ──────────
    story.append(section("Section 3 \u2014 Sexual Health &amp; Erectile Function"))
    story.append(callout("<b>The reality:</b> Erectile dysfunction (ED) is the most common long-term side effect "
                         "of prostate RT. It is also the most treatable. Talk about it early."))

    story.append(sub("Timeline"))
    story.append(body("Erection problems can develop over months or years. Blood flow is important, but nerves, "
                      "age, erections before treatment, diabetes, heart health, medicines, stress, and hormone "
                      "therapy may also play a part. One percentage cannot predict what will happen to you. Tell "
                      "your care team if sexual function matters to you. Treatment can help symptoms, but taking "
                      "tadalafil every day during radiation has not been shown to prevent later erection problems. "
                      "Ask your care team about options that fit your goals, medicines, and heart health."))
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
    story.append(bullet("<b>Sildenafil (Viagra), tadalafil (Cialis), and vardenafil (Levitra):</b> "
                        "Prescription options. Your care team can review which, if any, is safe for you."))
    story.append(spacer(4))

    story.append(sub("Other Treatment Options"))
    story.append(bullet("<b>Vacuum erection devices (penis pumps):</b> ~$100\u2013300. Effective and "
                        "safe."))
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
    story.append(section("Section 4 \u2014 Hormone Therapy (ADT) Side Effects"))
    story.append(callout("Many prostate cancer patients receive hormone therapy (ADT) in addition to radiation. "
                         "If you\u2019re on ADT, these side effects are separate from radiation effects."))

    story.append(sub("Common ADT Medications"))
    story.append(body("Hormone-treatment medicines work in different ways and have different side effects and "
                      "monitoring needs. Most hormone therapy is given as injections or oral pills, and "
                      "transdermal estradiol (estrogen) skin patches have been added as a guideline-listed ADT "
                      "option for selected men \u2014 ask your oncologist whether this applies to your plan. Ask "
                      "your team to write down the name and purpose of each medicine you receive. Sex drive often "
                      "falls and may become very low, but the amount of change differs. Recovery after the last "
                      "treatment may take months or longer and depends on age, treatment length, and the medicine used."))
    story.append(spacer(4))

    story.append(sub("Major ADT Side Effects"))
    story.append(bullet("<b>Hot flashes:</b> Sudden sweating, flushing. Affects 70\u201380% of men. Most bothersome."))
    story.append(bullet("<b>Fatigue:</b> Profound, sometimes debilitating"))
    story.append(bullet("<b>Weight gain:</b> Average 5\u201310 lbs in first year (metabolic change)"))
    story.append(bullet("<b>Mood changes:</b> Irritability, depression, anxiety. Tell your care team right away about "
                        "any thoughts of harming yourself. In a crisis, call or text 988 (or call 911 for immediate danger)."))
    story.append(bullet("<b>Osteoporosis:</b> Bone loss accelerated"))
    story.append(bullet("<b>Higher blood sugar, cholesterol, blood pressure, and body fat:</b> Hormone therapy "
                        "can affect these."))
    story.append(bullet("<b>Muscle loss:</b> Reduced muscle mass and strength"))
    story.append(spacer(4))

    story.append(sub("Hot Flash Management"))
    story.append(bullet("<b>Lifestyle measures:</b> Keep environment cool, avoid caffeine/spicy foods, "
                        "wear breathable clothing, moisture-wicking fabrics."))
    story.append(bullet("<b>Cooling products:</b> Cooling towels (~$10\u201315), cotton sheets, cooling pillows."))
    story.append(spacer(4))

    story.append(sub("Bone Health on ADT"))
    story.append(body("Hormone therapy can weaken bones. Ask whether you need a fracture-risk review and a "
                      "bone-density scan. The timing depends on your treatment length, age, first scan, prior "
                      "fractures, falls, and other health risks. Food, safe weight-bearing activity, strength "
                      "exercise, and avoiding tobacco support bone health, but they may not be enough for everyone. "
                      "Ask your care team whether you need calcium, vitamin D, a blood test, dental care, or a "
                      "bone-strengthening medicine."))
    story.append(numbered(1, "<b>Weight-bearing exercise:</b> Walking, resistance training, step-ups"))
    story.append(numbered(2, "<b>Bone-strengthening medicines:</b> If bone loss or fracture risk is high, "
                             "medications such as zoledronic acid or denosumab may be prescribed"))
    story.append(spacer(4))

    story.append(sub("Exercise During Hormone Therapy (ADT)"))
    story.append(body("Exercise is one of the most important interventions for ADT-related side effects. "
                      "Randomized trials show that combined aerobic + resistance "
                      "training significantly reduces fatigue, preserves muscle, and improves quality of life on ADT."))
    story.append(bullet("<b>Aerobic exercise:</b> 150 minutes/week moderate intensity (brisk walking, cycling, swimming). "
                        "Aim for 30 minutes most days. Reduces fatigue, improves cardiovascular health and mood."))
    story.append(bullet("<b>Resistance training:</b> 2\u20133 sessions/week targeting major muscle groups "
                        "(legs, chest, back, arms). 8\u201312 reps \u00d7 2\u20133 sets. Preserves muscle mass, "
                        "improves bone density, counters metabolic effects of ADT."))
    story.append(bullet("<b>Flexibility:</b> Stretching, yoga. Helps with stiffness."))
    story.append(spacer(4))

    story.append(sub("Metabolic Monitoring"))
    story.append(body("Hormone therapy can affect blood pressure, cholesterol, blood sugar, weight, and heart "
                      "health. The PRONOUNCE study ended early and did not prove that the two hormone-therapy "
                      "drug types have the same heart risk. The best medicine depends on your cancer, heart "
                      "history, other medicines, and practical needs. Heart-risk review and follow-up remain "
                      "important with every type of hormone therapy."))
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
                      "This is less relevant if SBRT used (minimal skin exposure)."))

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
    story.append(numbered(1, "<b>Protein for muscle preservation:</b> About 1.0\u20131.2 g/kg body weight daily "
                             "(for example, 82\u201398 g/day for a 180-lb person). Your dietitian sets your exact target. "
                             "This requires deliberate planning on ADT."))
    story.append(numbered(2, "<b>Bone health:</b> Ask your care team which foods and supplements are right for you."))
    story.append(numbered(3, "<b>Heart-healthy diet:</b> Mediterranean-style diet recommended on ADT. "
                             "Olive oil, fish, vegetables, whole grains, nuts."))
    story.append(numbered(4, "<b>Avoid excessive calorie intake:</b> Despite increased hunger (hormonal), "
                             "weight gain should be minimized."))
    story.append(spacer(4))

    story.append(sub("Alcohol"))
    story.append(body("<b>Limit or avoid.</b> Alcohol is a bladder irritant and increases metabolic risk on ADT."))

    story.append(sub("Supplements"))
    story.append(body("Ask your care team whether you need calcium, vitamin D, or other supplements."))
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
    story.append(bullet("<b>Us TOO Support Groups (now part of ZERO):</b> ustoo.org \u2014 Prostate cancer support groups, online resources"))
    story.append(bullet("<b>ZERO Prostate Cancer:</b> zerocancer.org \u2014 Research, advocacy, support (ZERO360 helpline: 1-844-937-6360)"))
    story.append(bullet("<b>American Cancer Society Cancer Survivors Network:</b> csn.cancer.org \u2014 Peer support"))
    story.append(bullet("<b>Your hospital social worker:</b> Free counseling and support navigation"))
    story.append(bullet("<b>Sex therapist:</b> Specialized therapist for sexual health and relationship support"))
    story.append(bullet("<b>Couples counseling:</b> Address relationship/sexual impact with professional help"))
    story.append(spacer(4))

    story.append(sub("Depression &amp; Anxiety Screening"))
    story.append(body("Ask your team about depression/anxiety screening. <b>These conditions are treatable.</b> "
                      "Medications (SSRIs, others) are safe and effective."))

    story.append(sub("Radiation Safety"))
    story.append(body("External-beam radiation does not make you radioactive. After temporary HDR brachytherapy, "
                      "no radiation stays in your body once the source is removed. Permanent radioactive seeds "
                      "give off a small amount of radiation for a time. Follow the written safety steps from your "
                      "brachytherapy team, especially around pregnant people and young children."))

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
    story.append(bullet("<b>If frequent diarrhea:</b> Ask your care team before using an antidiarrheal (such as loperamide) or adjusting meal timing"))
    story.append(spacer(4))

    story.append(sub("Clothing &amp; Comfort"))
    story.append(bullet("<b>Wear comfortable, easy-to-remove pants</b> (no belts, zippers, or tight waistbands)"))
    story.append(bullet("<b>Treatment time:</b> 10\u201320 minutes total (imaging + treatment)"))
    story.append(bullet("<b>Positioning:</b> You\u2019ll lie still on the treatment table. Pillows/supports provided."))

    # ── RED FLAGS ──────────────────────────────────────────────
    story.append(PageBreak())
    story.append(section("Section 10 \u2014 Red Flags: When to Call Us"))
    _rf_phone = (f"Radiation oncology phone: <b>{esc(cfg['phone'])}</b>."
                 if cfg.get("phone") else
                 "Your care team phone: ___________________________.")
    story.append(body("<b>Call 911 immediately</b> for new chest pain, severe or sudden trouble breathing, fainting "
                      "(passing out), coughing blood, heavy bleeding, or new leg weakness with loss of bladder or "
                      "bowel control."))
    story.append(body("<b>Go to the emergency department now</b> if you cannot pass urine (urinary retention), have "
                      "heavy rectal or urinary bleeding with large clots, or have severe abdominal or pelvic pain."))
    story.append(body("<b>Call our clinic the same day</b> for a <b>fever of 100.4\u00b0F (38.0\u00b0C) or higher</b> "
                      "(go to the ER if you have shaking chills or feel very ill), new one-sided leg swelling, mild "
                      "blood in the urine or stool, mild lightheadedness when standing, repeated vomiting, worsening "
                      f"diarrhea, or rapidly worsening pain. {_rf_phone}"))
    story.append(spacer(4))

    red_flags = [
        ["Chest pain, severe trouble breathing, fainting (passing out), or coughing blood",
         "Possible heart, lung, blood-clot, or severe blood-pressure emergency",
         "Call 911"],
        ["New leg weakness with loss of bladder or bowel control",
         "Possible spinal cord emergency; needs immediate evaluation",
         "Call 911"],
        ["Heavy rectal bleeding or heavy urinary bleeding with large clots",
         "Risk of significant blood loss or clot blockage; needs emergency evaluation",
         "Call 911 / Go to ER now"],
        ["Unable to urinate (urinary retention)",
         "Bladder blockage emergency \u2014 do not wait; may need catheter",
         "Go to ER now"],
        ["Severe abdominal or pelvic pain",
         "Multiple possible urgent causes; needs prompt assessment",
         "Go to ER now"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "Possible urinary tract or systemic infection",
         "Call clinic same day (Go to ER if shaking chills or feeling very ill)"],
        ["Mild lightheadedness when standing (without fainting)",
         "May be a tamsulosin (Flomax) side effect; rise slowly and review dose",
         "Call clinic same day"],
        ["New mild blood in urine or stool, or new one-sided leg swelling",
         "Needs same-day evaluation for irritation, infection, or blood clot (DVT)",
         "Call clinic same day"],
        ["Uncontrolled pain, repeated vomiting, worsening diarrhea, or no bowel movement 3+ days",
         "Medication adjustment or evaluation available",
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
        colWidths=[1.95*inch, 2.85*inch, 1.9*inch],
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
    story.append(body("PSA usually falls slowly after radiation because the prostate is still in the body. It may "
                      "briefly rise and then fall again; this is called a PSA bounce and does not always mean the "
                      "cancer is back. Hormone-treatment recovery can also change PSA. Your care team will look at "
                      "the pattern over time and choose a follow-up schedule based on your cancer risk, treatment, "
                      "health, and results. One higher PSA is usually not enough to diagnose a return of cancer."))

    story.append(sub("Urinary Function"))
    story.append(body("Some urinary symptoms improve over weeks to months, while others can last or return later. "
                      "Tell your care team about ongoing or worsening symptoms. Physical therapy may help."))

    story.append(sub("Erectile Function"))
    story.append(body("Continue PDE5 inhibitors as needed for ED symptoms. "
                      "Work with urology if medications don\u2019t work."))

    story.append(sub("Bowel Function"))
    story.append(body("Tell your care team about new or ongoing rectal bleeding so they can decide what evaluation "
                      "you need."))

    story.append(sub("Bone Health (if on ADT)"))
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
    story.append(body("Options to discuss with your care team. Ask which medicines, devices, skin products, "
                      "nutrition products, or supplements are safe for you. Over-the-counter does not mean "
                      "proven or risk-free. Prices and insurance coverage change, and this guide does not "
                      "recommend a brand or tell you to start a prescription medicine on your own."))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    _hdr = " \u2014 ".join(p for p in [esc(cfg["institution"]), esc(cfg["specialty"])] if p)
    if _hdr:
        story.append(sub(_hdr))
    if cfg.get("address_1"):
        story.append(body(esc(cfg["address_1"])))
        story.append(spacer(4))
    if cfg.get("address_2"):
        story.append(body(esc(cfg["address_2"])))
        story.append(spacer(4))

    story.append(sub("Phone &amp; Emergency"))
    if cfg.get("phone"):
        story.append(bold(f"Phone: {esc(cfg['phone'])}"))
    else:
        story.append(bold("Your care team phone: ___________________________"))
    story.append(spacer(6))
    story.append(bold("If you are experiencing a life-threatening emergency, call 911."))
    story.append(body("For thoughts of self-harm or a mental health crisis, call or text <b>988</b> (Suicide &amp; Crisis Lifeline), or call <b>911</b> if in immediate danger."))

    story.append(spacer(30))
    story.append(hr())
    _loc = " \u2014 ".join(p for p in [esc(cfg["institution"]), esc(cfg["locations"])] if p)
    _close_lines = [p for p in [
        f"<b>{esc(cfg['doctor_name'])}</b>" if cfg.get("doctor_name") else "",
        esc(cfg["specialty"]) if cfg.get("specialty") else "",
        _loc,
        f"Document Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}",
    ] if p]
    story.append(Paragraph("<br/>".join(_close_lines),
                            ParagraphStyle("closing", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=9, leading=13,
                                           textColor=GRAY_MED)))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("prostate")))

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
