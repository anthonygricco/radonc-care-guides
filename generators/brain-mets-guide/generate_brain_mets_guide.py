#!/usr/bin/env python3
"""
Brain Metastases (SRS/WBRT) Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF for stereotactic radiosurgery and whole-brain radiotherapy.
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
                        "Brain Metastases \u2014 Supportive Care Guide")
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
    story.append(Paragraph("Brain Metastases (SRS &amp; WBRT)", ST["cover_sub"]))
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
    story.append(Paragraph("Evidence-based protocols from NCCN, ASTRO, and recent clinical trials",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome"))
    opening = ("Brain metastases diagnosis is serious, but you have <b>two modern, effective "
               "treatment options</b>: stereotactic radiosurgery (SRS) for focused tumors, or "
               "whole-brain radiotherapy (WBRT) for multiple lesions.")
    story.append(body(opening))
    story.append(body("This guide explains what to expect, how to manage side effects, and why "
                      "following your care plan matters. <b>Read it. Keep it. Reference it throughout treatment.</b>"))
    story.append(spacer(6))

    # Timeline table
    story.append(sub("The Treatment Timeline"))
    timeline_data = [
        ["SRS",      "1\u20135 days",    "Highly focused. Usually 1\u20135 outpatient treatments. Minimal side effects."],
        ["WBRT",     "10\u201315 days",   "Treats entire brain over 2\u20133 weeks. More side effects, but effective for multiple tumors."],
        ["Side effects peak", "Weeks 2\u20134", "Steroids manage swelling. Cognitive and fatigue issues may develop."],
        ["Recovery",  "Months 1\u20126", "Slow improvement. Continue medications. Monitor with MRI."],
    ]
    story.append(table_simple(
        ["Treatment", "Duration", "What to Expect"],
        timeline_data,
        col_widths=[1.4*inch, 1.2*inch, 4.1*inch],
    ))
    story.append(spacer(10))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(section("The Golden Rules"))

    rules = [
        ("1. Take Your Steroids Exactly as Prescribed",
         "Dexamethasone controls brain swelling (edema) around the tumor and from radiation. "
         "<b>Do NOT stop suddenly.</b> Sudden withdrawal can cause adrenal crisis (a medical emergency). "
         "Taper only as your doctor directs."),
        ("2. Do NOT Drive Until Cleared",
         "Seizure risk is real. Your oncologist will tell you when driving is safe. "
         "This is about your safety and others\u2019 safety."),
        ("3. Report Neurologic Changes Immediately",
         "New headache, weakness, vision changes, confusion, or seizures = call NOW. "
         "Do not wait. These may signal tumor progression, bleeding, or dangerous swelling."),
        ("4. Be Patient with Cognitive Changes",
         "Memory and thinking may be slower, especially after WBRT. This is the disease and treatment, not you failing. "
         "Write things down. Use reminders. Be kind to yourself."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))


    # ── SECTION 1: STEROIDS ──────────────────────────────────
    story.append(section("Section 1 \u2014 Steroids (Dexamethasone): Your Most Important Medication"))
    story.append(callout("<b>WHY:</b> Reduces brain swelling (edema) around tumors and from radiation damage. "
                         "This is <i>the</i> core medication for brain metastases treatment."))

    story.append(sub("Your Steroid Prescription"))
    story.append(body("If brain swelling is causing symptoms, dexamethasone is often started at 4 to 8 mg per day. "
                      "Higher doses (such as 16 mg per day) may be used for severe headache, vomiting, weakness, or "
                      "other signs of high pressure in the brain. There is no single standard taper; your team will "
                      "lower it as quickly as your symptoms allow. After longer courses, it must not be stopped "
                      "suddenly because your natural cortisol system can be suppressed."))

    story.append(sub("Why Sudden Withdrawal is Dangerous"))
    story.append(body("Your body becomes dependent on steroids to regulate cortisol and other hormones. "
                      "Stopping suddenly can trigger <b>adrenal crisis</b> — a medical emergency with symptoms like "
                      "severe weakness, confusion, and dangerously low blood pressure."))

    story.append(sub("Common Steroid Side Effects (Expected and Manageable)"))
    side_effects = [
        ["Increased appetite &amp; weight gain",
         "Take with food, choose low-sodium and low-sugar options, monitor daily weight"],
        ["Insomnia",
         "Take your morning dose with breakfast. Avoid doses after 2 PM. Discuss sleep aids with your team."],
        ["Mood changes (irritability, anxiety, euphoria, or depression)",
         "Report changes to your nurse. We can adjust the dose. This is medication-related, not \u201cyou.\u201d"],
        ["Elevated blood sugar",
         "If diabetic or pre-diabetic: monitor glucose closely. May need insulin adjustment. Tell your team immediately if readings are high."],
        ["Stomach irritation",
         "Always take with food. Your doctor may prescribe a PPI (proton pump inhibitor) if you are at "
         "higher risk for stomach irritation (e.g., high-dose steroids, history of ulcers, or concurrent NSAIDs)."],
        ["Facial swelling (\u201cmoon face\u201d)",
         "Temporary. Resolves after taper. Low-sodium diet helps minimize swelling."],
        ["Muscle weakness (especially legs)",
         "Gentle physical activity helps. Report severe weakness — may need dose adjustment."],
        ["Increased infection risk",
         "Avoid crowds during severe immune suppression. Wash hands frequently. Report fever immediately."],
    ]
    for symptom, management in side_effects:
        story.append(sub(symptom))
        story.append(body(management))

    story.append(sub("Tips for Managing Steroid Side Effects"))
    story.append(numbered(1, "<b>Always take with food.</b> Never on an empty stomach."))
    story.append(numbered(2, "<b>Timing matters.</b> Take your first dose with breakfast, avoid doses after 2 PM if insomnia is an issue."))
    story.append(numbered(3, "<b>Monitor blood sugar</b> if you are diabetic. Keep a log."))
    story.append(numbered(4, "<b>Low-sodium, low-sugar diet</b> to minimize weight gain and facial swelling."))
    story.append(numbered(5, "<b>Report mood changes</b> to your team — we can adjust the dose or add anti-anxiety medication if needed."))
    story.append(numbered(6, "<b>Gentle exercise</b> (walking 20 minutes daily) helps prevent weight gain and improves mood."))

    # ── SECTION 2: SEIZURE PRECAUTIONS ──────────────────────
    story.append(section("Section 2 \u2014 Seizure Precautions"))
    story.append(body("Brain metastases can increase seizure risk. However, <b>anti-seizure medication is not "
                      "routinely started just because brain metastases are present.</b> It is usually prescribed "
                      "if you have had a seizure or in specific neurosurgical situations. Your neurologist and "
                      "oncologist will decide if you need it."))

    story.append(sub("Anti-Seizure Medication"))
    story.append(body("If prescribed anti-seizure medication (levetiracetam/Keppra, lacosamide, or others), "
                      "<b>take as directed. Do NOT skip doses.</b> Missing doses increases seizure risk. "
                      "If levetiracetam causes irritability, agitation, or mood changes, tell your team — "
                      "we can switch to lacosamide or another medication."))

    story.append(sub("Seizure Safety Rules"))
    story.append(bullet("<b>Do NOT drive</b> until your oncologist clears you. Seizures can occur without warning."))
    story.append(bullet("<b>Do NOT swim alone or take baths alone.</b> Shower with the door unlocked."))
    story.append(bullet("<b>Avoid heights and ladders</b> \u2014 a seizure at height is dangerous."))
    story.append(bullet("<b>Do NOT operate heavy machinery.</b>"))
    story.append(bullet("<b>Tell family and friends:</b> If you have a seizure, turn you on your side, protect your head, time the seizure, and call 911 if it lasts more than 5 minutes."))

    story.append(sub("If You Have a Seizure"))
    story.append(body("<b>It does not necessarily mean treatment failed.</b> Call your team immediately. "
                      "We will evaluate for swelling, medication adjustment, or other causes."))

    # ── SECTION 3: SRS ───────────────────────────────────────
    story.append(section("Section 3 \u2014 SRS: What to Expect"))
    story.append(body("Stereotactic radiosurgery is <b>highly focused radiation</b> targeting individual tumors. "
                      "It is precise, typically outpatient, and has fewer side effects than WBRT. SRS is often "
                      "preferred when the overall amount of brain disease is limited and performance status is good. "
                      "In selected patients, this may include more than 4 metastases; the decision depends on "
                      "total tumor volume, location, symptoms, and overall prognosis."))

    story.append(sub("During Treatment"))
    story.append(bullet("Typically <b>1\u20135 treatments</b> (often just 1 session)"))
    story.append(bullet("A rigid <b>mask or frame</b> holds your head still (can feel claustrophobic \u2014 tell your team)"))
    story.append(bullet("Each session: <b>30\u201360 minutes</b> on the table (most is planning; actual radiation is 10\u201320 min)"))
    story.append(bullet("No pain during treatment. You will not feel the radiation."))

    story.append(sub("After Each SRS Treatment"))
    story.append(bullet("<b>Mild headache</b> is common \u2014 Tylenol usually sufficient"))
    story.append(bullet("You can drive home (unless sedated). Return to normal activities the next day."))
    story.append(bullet("<b>No pain, nausea, or fatigue</b> in most cases"))

    story.append(sub("Radiation Effect Timeline"))
    story.append(body("<b>The tumor effect develops over weeks to months.</b> The tumor may initially <i>swell</i> "
                      "before shrinking (this is normal). This is called \u201cradiation necrosis phase\u201d — "
                      "swelling that peaks at 6\u201312 weeks, then gradually improves."))
    story.append(bullet("<b>Weeks 1\u20134:</b> Minimal symptoms. Tumor may appear slightly larger on MRI (swelling)."))
    story.append(bullet("<b>Weeks 6\u201312:</b> Peak swelling possible. Steroids manage symptoms."))
    story.append(bullet("<b>Months 3+:</b> Tumor shrinks. Swelling resolves."))

    story.append(sub("Follow-Up MRI"))
    story.append(body("You will have follow-up MRI typically <b>6\u20138 weeks after SRS</b> to assess tumor response. "
                      "More scans may follow every 2\u20133 months initially."))

    # ── SECTION 4: WBRT ───────────────────────────────────────
    story.append(section("Section 4 \u2014 WBRT: What to Expect"))
    story.append(body("Whole-brain radiotherapy treats the <b>entire brain</b> to address known tumors and "
                      "microscopic disease. It is more effective for multiple metastases but has more side effects."))

    story.append(sub("During Treatment"))
    story.append(bullet("Typically <b>10\u201315 daily treatments</b> (2\u20133 weeks of weekday radiation)"))
    story.append(bullet("Each session: <b>15\u201330 minutes</b> on the table"))
    story.append(bullet("Mild fatigue may develop after a few treatments"))

    story.append(sub("Acute Side Effects During WBRT"))
    story.append(bullet("<b>Fatigue</b> (builds over treatment, peaks after therapy ends, may persist weeks)"))
    story.append(bullet("<b>Hair loss</b> (begins weeks 2\u20133, may be patchy or complete)"))
    story.append(bullet("<b>Scalp irritation</b> (redness, tenderness)"))
    story.append(bullet("<b>Nausea</b> (especially first few treatments \u2014 take Zofran 30 min before if prescribed)"))
    story.append(bullet("<b>Ear congestion / hearing changes</b> (if ears in treatment field)"))
    story.append(bullet("<b>Headache</b> (usually mild, steroids help)"))

    story.append(sub("Delayed Side Effects: Cognitive Impact"))
    story.append(body("<b>These may develop weeks to months after WBRT.</b> They are dose-dependent. "
                      "Higher doses = higher risk. Ask your team about the dose and your personal risk."))
    story.append(bullet("<b>Short-term memory difficulty:</b> Trouble remembering recent conversations or events"))
    story.append(bullet("<b>Concentration problems:</b> Hard to focus on reading or complex tasks"))
    story.append(bullet("<b>Word-finding difficulty:</b> Knowing what you mean but struggling to say it"))
    story.append(bullet("<b>Slower processing:</b> Needing more time to think through problems"))

    story.append(sub("Hippocampal-Avoidant WBRT + Memantine"))
    story.append(body("When whole-brain radiation is needed, <b>hippocampal-avoidant WBRT (HA-WBRT) combined with "
                      "memantine</b> is now the preferred approach when feasible. In the NRG CC001 trial, this combination "
                      "reduced the risk of cognitive failure (HR 0.74, P=.016): at 4 months, executive function decline "
                      "was 23% vs 40%, and at 6 months, memory decline was 16% vs 33% compared to standard WBRT. "
                      "Memantine is typically started within 3 days of treatment and titrated to 10 mg twice daily "
                      "over 4 weeks, then continued for 24 weeks. <b>Ask your team if HA-WBRT applies to you.</b>"))

    # ── SECTION 5: HEADACHE & PAIN ────────────────────────────
    story.append(section("Section 5 \u2014 Headache &amp; Pain Management"))
    story.append(body("Headaches are <b>very common</b> in brain metastases. They come from edema, "
                      "tumor mass effect, or radiation inflammation."))

    story.append(sub("Headache Management"))
    story.append(numbered(1, "<b>Tylenol (acetaminophen):</b> First-line for mild to moderate headache. 500\u20131000 mg every 6 hours."))
    story.append(numbered(2, "<b>Steroids (Dexamethasone):</b> Your primary headache control. Works on edema-related pain."))
    story.append(numbered(3, "<b>Elevate your head of bed 30\u00b0</b> to reduce intracranial pressure, especially at night."))
    story.append(numbered(4, "<b>Avoid NSAIDs (ibuprofen)</b> unless approved \u2014 can interact with some medications and increase bleeding risk."))

    story.append(sub("Red Flag Headaches \u2014 Call Immediately"))
    story.append(bullet("<b>\u201cWorst headache of my life\u201d</b> — sudden, severe, different from usual"))
    story.append(bullet("<b>Headache with vomiting</b> — may indicate increased intracranial pressure"))
    story.append(bullet("<b>Headache with new neurologic symptoms</b> (weakness, vision changes, confusion)"))
    story.append(bullet("<b>Progressively worsening headache</b> despite steroids and pain medication"))

    # ── SECTION 6: FATIGUE & COGNITION ───────────────────────
    story.append(section("Section 6 \u2014 Fatigue &amp; Cognitive Support"))
    story.append(body("Fatigue is <b>very common</b>, especially after WBRT. It is not laziness — it is "
                      "a real side effect from radiation and steroids."))

    story.append(sub("Managing Fatigue"))
    story.append(numbered(1, "<b>Gentle physical activity:</b> Even 15\u201320 minutes of walking daily helps."))
    story.append(numbered(2, "<b>Rest strategically:</b> Naps are OK (limit to 30 min) but do not interfere with nighttime sleep."))
    story.append(numbered(3, "<b>Keep a routine:</b> Regular sleep/wake times improve overall energy."))
    story.append(numbered(4, "<b>Nutrition:</b> Adequate protein and hydration support energy."))

    story.append(sub("Cognitive Support Strategies"))
    story.append(body("<b>If you experience memory or concentration issues, these tools help:</b>"))
    story.append(bullet("<b>Write everything down:</b> Lists, calendars, phone reminders"))
    story.append(bullet("<b>Establish routines:</b> Keys always in same place, pill organizer, set phone alarms"))
    story.append(bullet("<b>Brain games &amp; puzzles:</b> Crosswords, Sudoku, reading may help maintain sharpness"))
    story.append(bullet("<b>Occupational therapy:</b> Ask your team for referral to cognitive rehabilitation"))
    story.append(bullet("<b>Memantine (Namenda):</b> Prescribed during/after WBRT to help delay cognitive decline. "
                        "In RTOG 0614, it delayed time to cognitive decline, though the primary memory endpoint "
                        "narrowly missed significance due to patient attrition"))

    # ── SECTION 7: HAIR LOSS (WBRT) ──────────────────────────
    story.append(section("Section 7 \u2014 Hair Loss (WBRT Patients)"))
    story.append(body("Hair loss is <b>expected with WBRT</b>, not a sign of problems. "
                      "Onset and extent depend on the dose."))

    story.append(sub("Timeline"))
    story.append(bullet("<b>Weeks 2\u20133:</b> Hair loss begins"))
    story.append(bullet("<b>Weeks 4\u20136:</b> May become patchy or complete depending on dose"))
    story.append(bullet("<b>Months 3\u20136 after WBRT:</b> Hair often begins regrowing"))
    story.append(bullet("<b>Higher doses:</b> Regrowth may be thinner or slower; some permanent thinning possible"))

    story.append(sub("Scalp Care"))
    story.append(bullet("<b>Gentle shampoo:</b> Use mild, sulfate-free options"))
    story.append(bullet("<b>Soft pillowcase:</b> Silk or satin reduces friction"))
    story.append(bullet("<b>Sunscreen or hat:</b> Scalp gets sunburned easily"))
    story.append(bullet("<b>Avoid heat styling:</b> No blow dryers, flat irons"))

    story.append(sub("Wigs, Scarves, Hats"))
    story.append(body("Many patients find these helpful for appearance and comfort."))
    story.append(bullet("<b>Wigs:</b> Insurance may cover under \u201ccranial prosthesis\u201d — use this term when filing claims"))
    story.append(bullet("<b>Scarves &amp; wraps:</b> Colorful options available online"))
    story.append(bullet("<b>Hats:</b> Especially wide-brimmed for sun protection"))

    # ── SECTION 8: NUTRITION & DAILY LIFE ────────────────────
    story.append(section("Section 8 \u2014 Nutrition &amp; Daily Life"))
    story.append(body("Steroids increase appetite and can increase blood sugar. Being intentional about "
                      "nutrition helps manage weight gain and supports healing."))

    story.append(sub("Eating Well on Steroids"))
    story.append(bullet("<b>Low-sodium diet:</b> Reduces steroid-related swelling (moon face, weight gain)"))
    story.append(bullet("<b>Low-sugar choices:</b> Especially important if diabetic"))
    story.append(bullet("<b>Protein:</b> Supports tissue healing and immune function"))
    story.append(bullet("<b>Hydration:</b> Drink water throughout the day"))

    story.append(sub("Fall Prevention"))
    story.append(body("Steroids can cause muscle weakness. Combined with potential dizziness or cognitive changes, "
                      "fall risk increases."))
    story.append(bullet("<b>Remove tripping hazards:</b> Cords, rugs, clutter"))
    story.append(bullet("<b>Nightlights:</b> In hallways and bathroom"))
    story.append(bullet("<b>Non-slip mats:</b> Bathroom"))
    story.append(bullet("<b>Grab bars:</b> Near toilet and shower"))
    story.append(bullet("<b>Sturdy shoes:</b> Not slippers"))

    story.append(sub("Avoiding Drug Interactions"))
    story.append(body("<b>If on anti-seizure medication:</b> Avoid grapefruit and grapefruit juice — "
                      "they interfere with medication levels."))

    # ── SECTION 9: EMOTIONAL SUPPORT ────────────────────────
    story.append(section("Section 9 \u2014 Emotional Support"))
    story.append(body("Brain metastases diagnosis is frightening. The threat to memory and independence "
                      "is emotionally heavy. <b>This is real, and you are not alone.</b>"))

    story.append(sub("For You"))
    story.append(bullet("<b>Talk to your team:</b> Nurse, social worker, chaplain are here for this."))
    story.append(bullet("<b>Support groups:</b> Join one for brain cancer or metastatic cancer patients."))
    story.append(bullet("<b>Mental health care:</b> Therapy or psychiatry if anxiety/depression develops."))
    story.append(bullet("<b>Cognitive changes:</b> Not \u201cyou failing.\u201d This is the disease and treatment."))
    story.append(bullet("<b>You are NOT radioactive.</b> Safe to be close to family, partners, children, pets."))

    story.append(sub("For Caregivers"))
    story.append(body("Caregiving for someone with brain metastases is emotionally and physically demanding."))
    story.append(bullet("<b>Take care of yourself:</b> Caregiver burnout is real. Ask about respite care."))
    story.append(bullet("<b>Help with medications:</b> Pill organizer, reminders, steroid taper tracking."))
    story.append(bullet("<b>Cognitive support:</b> Help with calendars, memory aids, complex decisions."))
    story.append(bullet("<b>Monitor for seizures:</b> Know what to do. Keep phone nearby."))

    story.append(sub("Advance Care Planning"))
    story.append(body("Brain metastases diagnosis is a good time to discuss goals of care with your family and team. "
                      "Consider advance directives, healthcare power of attorney, and your values for treatment intensity."))

    # ── SECTION 10: RED FLAGS ────────────────────────────────
    story.append(PageBreak())
    story.append(section("Section 10 \u2014 Red Flags: When to Call Us"))
    story.append(bold("Call us immediately if you experience any of the following:"))
    story.append(spacer(4))

    red_flags = [
        ["Sudden severe headache",           "Possible hemorrhage — EMERGENCY"],
        ["New seizure",                      "Call 911 if >5 min. Then call us."],
        ["New weakness/numbness (arm, leg, face)", "Possible tumor progression or stroke"],
        ["Sudden vision changes or double vision", "Needs urgent evaluation"],
        ["Confusion or personality change",  "Possible swelling or progression"],
        ["Persistent vomiting",              "May indicate increased intracranial pressure"],
        ["Fever over 100.4\u00b0F",            "Steroids mask infection signs"],
        ["Difficulty walking or balance problems", "Needs evaluation"],
        ["Uncontrolled pain",                "We can adjust medications"],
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

    # ── SECTION 11: LONG-TERM FOLLOW-UP ──────────────────────
    story.append(spacer(12))
    story.append(section("Section 11 \u2014 Long-Term Follow-Up"))
    story.append(callout("Treatment is not the end. These are lifelong monitoring priorities."))

    story.append(sub("MRI Surveillance"))
    story.append(body("You will need regular brain MRIs to assess tumor response and watch for recurrence. "
                      "Typical schedule: every 2\u20133 months initially, then every 3\u20136 months."))

    story.append(sub("Steroid Taper Management"))
    story.append(body("Your dexamethasone dose will be slowly tapered. <b>Never stop or reduce on your own.</b> "
                      "Work with your team on a tapering schedule. Sudden changes cause problems."))

    story.append(sub("Endocrine Monitoring (After WBRT)"))
    story.append(body("WBRT can damage the pituitary gland. Your doctor may check thyroid, cortisol, and "
                      "growth hormone function with blood tests."))

    story.append(sub("Cognitive Assessment"))
    story.append(body("If you received WBRT, your team may offer formal cognitive testing (neuropsychology) "
                      "to track memory and attention."))

    story.append(sub("Seizure Medication Management"))
    story.append(body("If on anti-seizure medication, continue as prescribed. Do not stop without your doctor's approval."))

    story.append(sub("Radiation Necrosis vs. Recurrence"))
    story.append(body("<b>MRI changes can be confusing.</b> Swelling after SRS or WBRT peaks at 6\u201312 weeks, "
                      "then slowly improves. Advanced imaging (PET, MR perfusion) helps distinguish tumor regrowth "
                      "from radiation necrosis. If swelling is caused by radiation necrosis rather than active tumor, "
                      "doctors may use steroids and sometimes bevacizumab (Avastin) to reduce edema. Ask your team."))
    story.append(spacer(4))

    story.append(sub("Immunotherapy + SRS"))
    story.append(body("If you are receiving immunotherapy (checkpoint inhibitors such as nivolumab or pembrolizumab), "
                      "SRS can generally be given safely alongside single-agent immunotherapy. However, <b>dual-checkpoint "
                      "therapy</b> (e.g., nivolumab + ipilimumab) appears to increase the risk of symptomatic radiation "
                      "necrosis, especially when given concurrently with SRS. Your team will coordinate timing carefully. "
                      "Report any new or worsening headaches, confusion, or neurologic changes promptly."))

    # ── PRODUCTS TABLE ──────────────────────────────────────
    story.append(section("Recommended Products"))
    story.append(body("Below are commonly recommended products. These are suggestions, not endorsements \u2014 "
                      "equivalent brands work fine."))
    story.append(spacer(4))

    products = [
        ["Steroids", "Pill Organizer (7-day)",            "~$8",
         "amazon.com/s?k=pill+organizer"],
        ["Blood Sugar", "Glucose Monitor (if diabetic)",   "~$20",
         "amazon.com/s?k=blood+glucose+monitor"],
        ["Scalp Care", "Gentle Shampoo (SLS-free)",        "~$10",
         "amazon.com/s?k=sulfate+free+shampoo"],
        ["Scalp Care", "Silk Pillowcase",                   "~$20",
         "amazon.com/s?k=Silk+Pillowcase"],
        ["Scalp Care", "Wide-Brim Hat (sun protection)",    "~$15",
         "amazon.com/s?k=wide+brim+hat"],
        ["Cognitive", "Whiteboard/Notebook &amp; markers",  "~$10",
         "amazon.com/s?k=whiteboard+eraser"],
        ["Cognitive", "Pill Reminder App",                  "Free",
         "search app store"],
        ["Nausea", "Ginger Chews",                          "~$8",
         "amazon.com/s?k=ginger+chews"],
        ["Fall Prevention", "Non-Slip Bath Mat",            "~$15",
         "amazon.com/s?k=non+slip+bath+mat"],
        ["Fall Prevention", "LED Nightlights",              "~$10",
         "amazon.com/s?k=led+nightlights"],
        ["Seizure Safety", "Medical Alert Bracelet",        "~$15",
         "medicalalert.org"],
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
        colWidths=[0.95*inch, 2.2*inch, 0.75*inch, 2.8*inch],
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
    story.append(callout("Prescriptions (dexamethasone, anti-seizure medications, Zofran, memantine) will be sent to your pharmacy by your care team."))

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
        title="Brain Metastases (SRS/WBRT) — Supportive Care Guide",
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
    parser = argparse.ArgumentParser(description="Generate Brain Metastases Supportive Care Guide PDF")
    parser.add_argument("-o", "--output", default="Brain_Mets_Supportive_Care_Guide.pdf")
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
