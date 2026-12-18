#!/usr/bin/env python3
"""
Palliative Radiotherapy (Bone Metastases) Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF for palliative radiation oncology.
Customizable: doctor name, institution, contact info, version date.
"""
from __future__ import annotations

import sys
import os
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
from xml.sax.saxutils import escape as xml_escape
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
                        "Palliative Radiotherapy \u2014 Supportive Care Guide")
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
    esc = lambda k: xml_escape(str(cfg.get(k) or ""))
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 1.4 * inch))
    story.append(Paragraph("YOUR TREATMENT", ST["cover_title"]))
    story.append(Paragraph("TOOLKIT", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Palliative Radiotherapy", ST["cover_sub"]))
    story.append(Paragraph("(Bone Metastases)", ST["cover_sub"]))
    story.append(Paragraph("Supportive Care Guide", ST["cover_sub"]))
    story.append(spacer(30))

    if cfg.get("patient_name"):
        story.append(Paragraph(f"Prepared for: <b>{esc('patient_name')}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    if cfg.get("doctor_name"):
        story.append(Paragraph(esc("doctor_name"), ST["cover_author"]))
    if cfg.get("specialty"):
        story.append(Paragraph(esc("specialty"), ST["cover_author"]))
    _cover_loc = " \u2014 ".join(p for p in [esc("institution"), esc("locations")] if p)
    if _cover_loc:
        story.append(Paragraph(_cover_loc, ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {esc('version')}  |  {esc('version_date')}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based protocols from ASCO, ASTRO, NCCN guidelines<br/>"
                            "and bone metastases management literature",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome"))
    opening = ("Palliative radiation therapy is <b>different from curative radiation</b>. "
               "Our goal is to relieve your pain and improve your quality of life, not to cure the cancer. "
               "The good news: this treatment is <b>short</b> (usually 1–10 fractions, not 30+), and side effects "
               "are typically <b>milder and shorter</b> than long courses of radiation.")
    story.append(body(opening))
    story.append(body("This guide explains what to expect, how to manage pain and bone safety, "
                      "and when to contact us. <b>Read it. Keep it handy. Ask questions.</b>"))
    story.append(spacer(6))

    # Timeline table
    story.append(sub("Your Treatment Timeline"))
    timeline_data = [
        ["Single Fraction",   "1 day",        "One visit. Convenient, and pain relief is similar to longer courses."],
        ["Short Course",      "1–2 weeks",    "Several visits. Pain relief is similar and on a similar timeline."],
        ["Recovery Phase",    "2–4 weeks",    "Side effects are mild. Most patients manage at home."],
        ["Pain Assessment",   "4+ weeks",     "We reassess pain relief. Retreatment possible if needed."],
    ]
    story.append(table_simple(
        ["Treatment Type", "Duration", "What to Expect"],
        timeline_data,
        col_widths=[1.6*inch, 1.2*inch, 4.0*inch],
    ))
    story.append(spacer(4))
    story.append(body("Radiation may be given in one visit or over several visits. For many uncomplicated "
                      "painful bone spots, these choices give similar pain relief and work on a similar "
                      "timeline. One visit is more convenient, but another treatment may be needed more "
                      "often later. SBRT is a more focused option for selected people, but it is not "
                      "better for everyone. Your care team will consider the bone involved, fracture or "
                      "nerve risk, past radiation, overall health, travel, and your goals."))
    story.append(spacer(10))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(section("The Golden Rules"))

    rules = [
        ("1. Pain Relief is the Goal",
         "We are treating your pain, not trying to cure the cancer with this radiation. "
         "If your pain does not improve after 2–4 weeks, tell us. We have more options."),
        ("2. Pain Flare is Real (and Temporary)",
         "Some patients experience a temporary <b>increase</b> in pain for a few days after treatment, "
         "before it gets better. This is not a sign that treatment failed. Take your pain medications as prescribed. "
         "We sometimes prescribe a short steroid course to help prevent pain flare \u2014 ask us."),
        ("3. Protect Your Bones",
         "Your activity plan should match the bone that is affected and how strong it is. Ask your care team for "
         "written instructions about walking, stairs, lifting, exercise, work, and driving. Until then, avoid "
         "movements that cause sharp pain or put heavy force, impact, or twisting through the affected bone. "
         "Ask whether you need a spine or orthopedic review, physical therapy, a brace, or a fitted cane or walker. "
         "Use log-rolling only if your care team recommends it for you."),
        ("4. Keep Taking Your Other Medications",
         "Palliative radiation works <b>alongside</b> chemotherapy, immunotherapy, and other cancer treatments. "
         "Do not stop anything unless your team tells you to."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))


    # ── SECTION 1: PAIN FLARE ────────────────────────────────
    story.append(section("Section 1 \u2014 Pain Flare: What to Expect"))
    story.append(callout("A temporary increase in pain called a pain flare can happen within the first few days "
                         "after treatment. We sometimes prescribe a short steroid course to help prevent pain flare "
                         "\u2014 ask us."))

    story.append(sub("Why Does Pain Flare Happen?"))
    story.append(body("A pain flare is a temporary increase in pain during the first few days after radiation. "
                      "The exact cause is not fully known; short-term swelling or inflammation may play a part. "
                      "A flare does not prove that treatment is working or failing. Call sooner for sudden or "
                      "severe pain, pain that keeps you from standing or walking, or pain with new weakness or numbness."))

    story.append(sub("What You Should Do"))
    story.append(numbered(1, "<b>Follow your prescribed pain plan safely.</b> Do not change your scheduled pain "
                           "medicines on your own\u2014but if you feel overly drowsy, confused, or have slow/trouble "
                           "breathing, get emergency help right away and call us before taking another dose."))
    story.append(numbered(2, "We sometimes prescribe a short steroid course to help prevent pain flare \u2014 ask us."))
    story.append(numbered(3, "Ask your care team before using heat, ice, tight wraps, or compression near the treated "
                           "area. These may be unsafe over numb or fragile skin, a weak bone, poor blood flow, new "
                           "swelling, or a fentanyl patch. New one-sided swelling, warmth, redness, or pain needs a "
                           "same-day call. Ask how much fluid is right for you, especially if you have heart or kidney "
                           "disease, swelling, or trouble drinking."))
    story.append(numbered(4, "<b>Be patient with pain relief.</b> Radiation pain relief takes <b>1–4 weeks</b> to fully develop. "
                           "You may not feel relief immediately. This is normal."))

    story.append(sub("Red Flag: When to Call"))
    story.append(body("<b>If pain is worse than before treatment and not improving after 5 days:</b> Call us. "
                      "We can adjust your medications or investigate further."))

    # ── SECTION 2: PAIN MANAGEMENT ───────────────────────────
    story.append(section("Section 2 \u2014 Pain Management"))
    story.append(body("Pain is a symptom. Pain medications are <b>your friend</b> during this time. "
                      "Taking them as prescribed does NOT mean you are weak or drug-seeking."))

    story.append(sub("Your Pain Plan"))
    story.append(body("Use only the pain plan written for you. Some medicines are taken only when needed, while others "
                      "are taken on a schedule. Ask your care team before adding acetaminophen, ibuprofen, naproxen, "
                      "sleep medicine, alcohol, or any other medicine. Long-acting opioids and fentanyl patches are not "
                      "for sudden pain or first-time opioid use. Opioids can cause constipation and dangerous sleepiness, "
                      "so ask your care team for a bowel plan and whether you should keep naloxone at home. Call 911 if "
                      "someone is hard to wake or is breathing very slowly."))
    story.append(spacer(4))

    story.append(sub("Key Principles"))
    story.append(bullet("<b>Breakthrough pain:</b> Quick-acting medication for sudden pain spikes between scheduled doses."))
    story.append(bullet("<b>Report pain honestly.</b> We adjust regimens at every visit."))
    story.append(bullet("<b>Nausea from opioids:</b> Often improves after 3\u20135 days. Prescribed anti-nausea medicine or ginger (check with your team first if on blood thinners) can help."))
    story.append(bullet("<b>Drowsiness:</b> Avoid driving/machinery initially. Usually improves after a few days."))
    story.append(bullet("<b>Never stop opioids abruptly</b> after regular use. Taper with your team to avoid withdrawal."))

    # ── SECTION 3: BONE SAFETY ───────────────────────────────
    story.append(section("Section 3 \u2014 Bone Safety & Fracture Prevention"))
    story.append(body("Cancer can weaken a bone and raise the chance that it may break. The risk is different for each "
                      "bone spot. Your scans and symptoms help your care team decide whether you need activity limits, "
                      "a brace, surgery, or another treatment."))

    story.append(sub("Prevention Strategies"))
    story.append(numbered(1, "<b>Use assistive devices.</b> If spine, hip, or leg bones are affected: walker, cane, or brace. "
                           "Your physical therapist will help."))
    story.append(numbered(2, "<b>Move carefully.</b> Get up slowly from lying down. Avoid sudden twists or jerking motions."))
    story.append(numbered(3, "<b>Fall prevention.</b> Remove tripping hazards at home (rugs, cords). Use grab bars in bathroom. "
                           "Non-slip mats in shower."))

    story.append(sub("Bone-Strengthening Medications"))
    story.append(body("Your oncologist may recommend a bone-modifying medicine to lower the chance of some bone problems, "
                      "but it does not make every weak bone safe. Before treatment, tell your team about kidney problems, "
                      "low calcium, dental disease, loose teeth, or planned dental work. Take calcium or vitamin D only if "
                      "your care team tells you to. Call for jaw pain, a mouth sore that does not heal, tingling around the "
                      "mouth, muscle cramps, or spasms."))

    story.append(sub("Red Flags: Possible Fracture"))
    story.append(bullet("<b>Sudden severe pain in a bone area</b> (worse than baseline)"))
    story.append(bullet("<b>Inability to bear weight</b> on an affected limb"))
    story.append(bullet("<b>New deformity</b> (visible swelling or bend in limb)"))
    story.append(bullet("<b>Snap or pop felt at time of injury</b>"))
    story.append(body("<b>If you experience any of these: GO TO THE ER.</b> X-rays can confirm or rule out fracture. "
                      "Fractures may need bracing, surgery, or additional radiation."))

    # ── SECTION 4: SPINAL CORD COMPRESSION (EMERGENCY) ────────
    story.append(section("Section 4 \u2014 Spinal Cord Compression: EMERGENCY"))
    story.append(callout("<b>Spinal cord compression is a TRUE MEDICAL EMERGENCY.</b> Symptoms can progress to permanent paralysis "
                         "within 24–48 hours. If you have severe pain at night, weakness, numbness, trouble walking, or a new bladder or bowel change, go to the ER immediately."))

    story.append(sub("Symptoms to Watch For"))
    story.append(bullet("<b>New or rapidly worsening back pain:</b> Call your oncology team the same day. Go to the ER "
                        "now for severe pain at night, weakness, numbness, trouble walking, or a new bladder or bowel change."))
    story.append(bullet("<b>Weakness or numbness in legs</b> (or arms if neck is affected)"))
    story.append(bullet("<b>Difficulty walking, unsteady gait, or foot drag</b>"))
    story.append(bullet("<b>Loss of bladder control</b> (inability to urinate or sudden incontinence)"))
    story.append(bullet("<b>Loss of bowel control</b> (new incontinence or inability to pass stool)"))
    story.append(bullet("<b>Saddle numbness</b> (numbness in buttocks and inner thighs)"))

    story.append(body("Call 911 or go to the emergency department now for new weakness, new numbness around the "
                      "buttocks or inner thighs, new trouble walking, loss of bladder or bowel control, or inability "
                      "to urinate. Do not drive yourself if you are weak, numb, or unsteady. The hospital team may "
                      "arrange an urgent MRI and start a steroid if it is safe for you. Some people benefit from surgery "
                      "followed by radiation; others are treated with radiation alone."))

    # ── SECTION 5: SIDE EFFECTS BY LOCATION ──────────────────
    story.append(section("Section 5 \u2014 Side Effects (by Treatment Location)"))
    story.append(body("Many people have few side effects, but the type and severity depend on the area treated, the "
                      "treatment plan, other cancer medicines, and your health. Side effects may build for several days "
                      "after treatment ends. Your care team will explain what to expect for your treatment area and when "
                      "to call."))

    story.append(sub("Spine &amp; Pelvis"))
    story.append(bullet("<b>Nausea:</b> Often mild. Prescribed anti-nausea medicine or ginger (check with your team first if on blood thinners) may help. Eat small, frequent meals."))
    story.append(bullet("<b>Diarrhea:</b> Often mild, typically 1\u20132 weeks. Ask your team before taking loperamide (Imodium), especially if you have fever, bloody stool, or severe belly pain. Limit high-fiber foods if diarrhea develops."))
    story.append(bullet("<b>Swallowing discomfort (esophagitis):</b> Radiation to the mid-back (thoracic spine) can cause temporary soreness when swallowing; tell your team if swallowing becomes painful or difficult."))
    story.append(bullet("<b>Fatigue:</b> Often mild. Rest when needed, stay active when possible."))

    story.append(sub("Ribs &amp; Chest Wall"))
    story.append(bullet("<b>Skin irritation:</b> Mild redness that resolves in 1\u20132 weeks."))
    story.append(bullet("<b>Swallowing discomfort (esophagitis):</b> Radiation to the mid-back (thoracic spine) or ribs near the center of the chest can cause temporary swallowing discomfort; call us if swallowing worsens."))
    story.append(bullet("<b>Cough:</b> Possible if lungs are in the field. Usually resolves within 2\u20134 weeks."))
    story.append(bullet("<b>Shortness of breath:</b> If it develops or worsens, call us."))

    story.append(sub("Arms & Legs (Extremity Metastases)"))
    story.append(bullet("<b>Minimal side effects.</b> Skin may be slightly red at the treatment area."))

    story.append(sub("Shoulder & Hip"))
    story.append(bullet("<b>Stiffness:</b> Gentle range-of-motion exercises help."))
    story.append(bullet("<b>Skin changes:</b> Mild redness or darkening. Resolves over weeks."))

    story.append(sub("General"))
    story.append(bullet("<b>Skin:</b> Mild redness at treatment site, resolves in 1–2 weeks. Use gentle moisturizer (Aquaphor, Eucerin)."))

    # ── SECTION 6: RETREATMENT ───────────────────────────────
    story.append(section("Section 6 \u2014 Retreatment"))
    story.append(body("If your pain returns months or years later in the same bone area, "
                      "<b>we can often re-treat that area</b>. Retreatment is safe in many situations, and "
                      "many patients (roughly 6 in 10 in published studies) report improved pain and quality of life."))
    story.append(body("<b>If pain returns: Tell us. Do not assume nothing more can be done.</b> "
                      "We have many tools to help manage your pain."))
    story.append(spacer(4))

    story.append(sub("SBRT (Stereotactic Body Radiation)"))
    story.append(body("SBRT is a more focused option for selected people, but it is not better for everyone. Your care "
                      "team will consider the bone involved, fracture or nerve risk, past radiation, overall health, "
                      "travel, and your goals."))
    story.append(spacer(4))

    story.append(sub("Cement Augmentation"))
    story.append(body("For selected vertebral compression fractures or mechanical instability, procedures such as "
                      "kyphoplasty or vertebroplasty may be used alongside radiation to stabilize the bone and "
                      "relieve pain. These do not replace radiation for localized bone metastases."))

    # ── SECTION 7: FATIGUE & DAILY LIFE ──────────────────────
    story.append(section("Section 7 \u2014 Fatigue & Daily Life"))
    story.append(body("Fatigue from short-course palliative radiation is often <b>mild</b>, "
                      "typically milder than long curative courses. Most patients can continue daily activities during treatment."))
    story.append(bullet("<b>Rest when needed.</b> Your body is healing."))
    story.append(bullet("<b>Stay active when possible.</b> Light walking encourages blood flow and mood."))
    story.append(bullet("<b>Accept help.</b> Let family and friends assist with meals, errands, chores."))

    # ── SECTION 8: NUTRITION & HYDRATION ─────────────────────
    story.append(section("Section 8 \u2014 Nutrition & Hydration"))
    story.append(body("Good nutrition supports healing and maintains strength. Hydration is essential for all treatments."))

    story.append(sub("General Guidelines"))
    story.append(numbered(1, "<b>Protein intake:</b> Aim for adequate protein (discuss target with dietitian)."))
    story.append(numbered(2, "<b>Avoid irritants</b> if nausea occurs: spicy, greasy, very hot foods."))
    story.append(numbered(3, "<b>Eat frequent small meals</b> rather than 3 large ones if appetite is reduced."))

    story.append(sub("If Nauseous"))
    story.append(bullet("<b>Small, frequent meals</b> with bland foods (crackers, toast, plain chicken)."))
    story.append(bullet("<b>Ginger tea</b> or candied ginger can ease nausea (check with your team first if on blood thinners)."))
    story.append(bullet("<b>Zofran (ondansetron)</b> may be prescribed to prevent nausea."))
    story.append(bullet("<b>Nutritional supplements:</b> Ensure, Boost shakes if appetite is very poor."))

    story.append(sub("If Appetite is Poor"))
    story.append(bullet("<b>Ensure Max Protein</b> or <b>Boost Very High Calorie:</b> Drink these cold, like ice cream."))
    story.append(bullet("<b>Small frequent sips</b> rather than trying to drink full cans at once."))

    # ── SECTION 9: EMOTIONAL SUPPORT ─────────────────────────
    story.append(section("Section 9 \u2014 Emotional Support & Goals of Care"))
    story.append(body("A cancer diagnosis with bone metastases is <b>genuinely difficult</b>. "
                      "Feeling anxious, sad, angry, or overwhelmed is <b>normal</b>, not weakness."))

    story.append(sub("Support Resources"))
    story.append(bullet("<b>Palliative care team:</b> Specialists in symptom management and quality of life."))
    story.append(bullet("<b>Social worker:</b> Helps with practical needs (financial, legal, family support)."))
    story.append(bullet("<b>Chaplain or spiritual counselor:</b> Available regardless of faith."))
    story.append(bullet("<b>Support groups:</b> Connect with others having similar experiences."))
    story.append(bullet("<b>Mental health counselor:</b> If anxiety or depression is interfering with daily life, we can help."))

    story.append(sub("Goals of Care Conversations"))
    story.append(body("Discussing what matters most to you \u2014 priorities, values, fears \u2014 is important. "
                      "These conversations help us provide care that aligns with <b>your</b> values, not just medical defaults."))
    story.append(bullet("<b>Advance directives:</b> Document your wishes if you become unable to make decisions."))
    story.append(bullet("<b>Healthcare proxy:</b> Designate someone you trust to make medical decisions for you."))
    story.append(bullet("Palliative care helps with symptoms, stress, and quality of life at any stage of serious cancer. "
                        "It can be given while cancer treatment continues. Hospice is comfort-focused care for people "
                        "whose doctors believe they may have about six months or less if the illness follows its usual "
                        "course. Hospice can continue longer when a person still qualifies. Ask for either service when "
                        "you want more support."))

    story.append(sub("For Caregivers"))
    story.append(bullet("<b>You matter too.</b> Caregiver burnout is real. Ask about respite care."))
    story.append(bullet("<b>Help with practical needs:</b> Meal prep, transportation, medication management."))
    story.append(bullet("<b>Attend appointments</b> if the patient wants support."))
    story.append(bullet("<b>Listen without trying to fix.</b> Sometimes people just need to be heard."))

    # ── RED FLAGS (PageBreak before) ─────────────────────────
    story.append(PageBreak())
    story.append(section("Red Flags: When to Call or Go to the ER"))
    story.append(bold("Some of these need 911 or the emergency room, and some need a same-day call to us. "
                      "The Action column tells you which. When in doubt, call 911 for trouble breathing, chest pain, "
                      "fainting, new weakness or numbness, loss of bladder or bowel control, or someone who is hard "
                      "to wake or breathing very slowly."))
    story.append(spacer(4))

    red_flags = [
        ["New or worsening leg or arm weakness, or sudden inability to walk",
         "Possible spinal cord compression \u2014 time-sensitive emergency",
         "Call 911 / Go to ER now"],
        ["Numbness or tingling in groin or saddle area (buttocks/inner thighs)",
         "Possible spinal cord compression \u2014 time-sensitive emergency",
         "Call 911 / Go to ER now"],
        ["New loss of bladder or bowel control, or inability to urinate",
         "Possible spinal cord compression \u2014 time-sensitive emergency",
         "Call 911 / Go to ER now"],
        ["Sudden severe bone pain, inability to bear weight, or fall with new pain/deformity",
         "Possible pathologic bone fracture \u2014 needs urgent imaging",
         "Call 911 / Go to ER now"],
        ["Chest pain/pressure, severe trouble breathing, or hard to wake / very slow breathing",
         "Possible cardiac, lung, blood clot, or opioid emergency",
         "Call 911"],
        ["Confusion or sudden change in alertness",
         "Urgent evaluation needed (metabolic, medication, or neurologic cause)",
         "Go to ER now / Call 911 if severe"],
        ["New or worsening back or bone pain WITHOUT weakness, numbness, or bladder/bowel changes",
         "Needs prompt evaluation (go to ER now if severe night pain or nerve signs develop)",
         "Call clinic same day"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "Possible infection (urgent if on chemotherapy)",
         "Go to ER now if on chemo with low counts, chills, or very ill; otherwise call clinic same day"],
        ["New or worsening shortness of breath (mild/moderate) or worsening trouble swallowing",
         "Possible treatment irritation, lung, or heart issue",
         "Call clinic same day / Call 911 if severe"],
        ["Pain significantly worse and not improving after 5\u20137 days, or uncontrolled vomiting",
         "May need medication adjustment or dehydration care",
         "Call clinic same day / Go to ER if unable to keep fluids down"],
    ]
    rf_table = Table(
        [[Paragraph("Symptom", ST["red_flag_header"]),
          Paragraph("Why It Matters", ST["red_flag_header"]),
          Paragraph("Action", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]),
          Paragraph(w, ST["table_cell"]),
          Paragraph(a, ST["table_cell_bold"])]
         for s, w, a in red_flags],
        colWidths=[2.2*inch, 2.4*inch, 2.1*inch],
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

    # ── LONG-TERM CONSIDERATIONS ────────────────────────────
    story.append(spacer(12))
    story.append(section("Long-Term Considerations"))
    story.append(callout("Palliative care is ongoing. These are important for your continued quality of life."))

    story.append(sub("Pain Reassessment"))
    story.append(body("We will reassess your pain at follow-up visits (typically 2–4 weeks after treatment). "
                      "If pain is not improving, we can check the cause and discuss another medicine, more radiation, "
                      "a procedure, rehabilitation, or surgery."))

    story.append(sub("Retreatment Options"))
    story.append(body("If pain returns months or years later, we can often re-treat the same area. "
                      "<b>Do not hesitate to contact us if pain recurs.</b>"))

    story.append(sub("Bone-Strengthening Agents"))
    story.append(body("Your oncologist may continue bisphosphonates or denosumab long-term to reduce fracture risk. "
                      "Do not skip or stop denosumab without talking to your oncologist. Stopping it can raise the "
                      "risk of spine fractures."))

    story.append(sub("Orthopedic Evaluation"))
    story.append(body("If bones are very weak or fractures occur, orthopedic surgery may be an option. "
                      "We can discuss with orthopedics if appropriate."))

    story.append(sub("Ongoing Palliative Care Coordination"))
    story.append(body("Your oncology team, palliative care team, and primary care doctor should communicate. "
                      "This ensures you get coordinated, comprehensive care."))

    # ── RECOMMENDED PRODUCTS ───────────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Below are products commonly recommended for bone metastases management. "
                      "These are suggestions, not endorsements \u2014 equivalent brands work fine."))
    story.append(spacer(4))

    products = [
        ["Pain Management",   "Pill organizer (7-day)",        "~$8",    ""],
        ["Pain Management",   "Ice/heat packs (ask team first)", "~$10", "Ask your care team before using ice or heat on treated skin"],
        ["Bone Safety",       "Non-slip bath mat",              "~$15",   ""],
        ["Bone Safety",       "Grab bars (bathroom)",           "~$25",   ""],
        ["Bone Safety",       "Reacher/grabber tool",           "~$12",   ""],
        ["Mobility",          "Walking cane",                   "~$20",   ""],
        ["Mobility",          "Shower chair",                   "~$35",   ""],
        ["Mobility",          "Walker (if needed)",             "~$40",   ""],
        ["Constipation",      "Senna (stimulant laxative)",      "~$8",  ""],
        ["Constipation",      "MiraLAX/polyethylene glycol",    "~$15",   ""],
        ["Nutrition",         "Ensure Max Protein shakes",      "~$28/12pk", ""],
        ["Nutrition",         "Boost Very High Calorie",        "~$30/12pk", ""],
        ["Nutrition",         "Ginger chews",                   "~$8",    ""],
        ["Comfort",           "Memory foam mattress topper",    "~$50",   ""],
        ["Comfort",           "Body pillow",                    "~$25",   ""],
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
        colWidths=[1.15*inch, 2.05*inch, 0.95*inch, 2.55*inch],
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
    story.append(callout("<b>Pain medications</b> (opioids, anti-nausea, anti-inflammatory) will be prescribed by your care team."))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    _org_sub = " \u2014 ".join(p for p in [esc("institution"), esc("specialty")] if p)
    if _org_sub:
        story.append(sub(_org_sub))
    if cfg.get("address_1"):
        story.append(body(esc("address_1")))
        story.append(spacer(4))
    if cfg.get("address_2"):
        story.append(body(esc("address_2")))
        story.append(spacer(4))

    story.append(sub("Phone"))
    _phone_inline = esc("phone") if cfg.get("phone") else "___________________________"
    story.append(body(f"Your care team phone: {_phone_inline}. Call the oncology team "
                      "the same day for new or quickly worsening pain, a fever of 100.4\u00b0F (38.0\u00b0C) or higher "
                      "(go to the ER now if on chemotherapy with known or possible low white blood cell counts, chills, "
                      "or feeling very ill), repeated vomiting, new swelling, worsening trouble swallowing, or symptoms "
                      "your care plan does not control. Call 911 for new weakness or numbness, new trouble walking, loss "
                      "of bladder or bowel control, severe trouble breathing, chest pressure, heavy bleeding, or a person "
                      "who is hard to wake or breathing very slowly."))

    story.append(spacer(30))
    story.append(hr())
    _loc = " \u2014 ".join(p for p in [esc("institution"), esc("locations")] if p)
    _closing_lines = [p for p in [
        f"<b>{esc('doctor_name')}</b>" if cfg.get("doctor_name") else "",
        esc("specialty"),
        _loc,
        f"Document Version {esc('version')}  |  {esc('version_date')}",
    ] if p]
    story.append(Paragraph("<br/>".join(_closing_lines),
                            ParagraphStyle("closing", parent=ST["body"],
                                           alignment=TA_CENTER, fontSize=9, leading=13,
                                           textColor=GRAY_MED)))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("palliative")))

    # ── BUILD ───────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Palliative Radiotherapy — Supportive Care Guide",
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
    parser = argparse.ArgumentParser(description="Generate Palliative Radiotherapy Supportive Care Guide PDF")
    parser.add_argument("-o", "--output", default="Palliative_Supportive_Care_Guide.pdf")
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
