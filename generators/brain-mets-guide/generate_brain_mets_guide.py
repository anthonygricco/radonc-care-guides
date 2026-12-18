#!/usr/bin/env python3
"""
Brain Metastases (SRS/WBRT) Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF for stereotactic radiosurgery and whole-brain radiotherapy.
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
    PageBreak, CondPageBreak, KeepTogether, HRFlowable, Frame, PageTemplate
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
    esc = lambda k: xml_escape(str(cfg.get(k) or ""))
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 1.4 * inch))
    story.append(Paragraph("YOUR TREATMENT", ST["cover_title"]))
    story.append(Paragraph("TOOLKIT", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Brain Metastases (SRS &amp; WBRT)", ST["cover_sub"]))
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
    story.append(Paragraph("Evidence-based protocols from NCCN, ASTRO, and recent clinical trials",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section("Welcome"))
    opening = ("Treatment is personal. Options may include focused radiation called SRS, surgery, "
               "whole-brain radiation, cancer medicines that work in the brain, close MRI follow-up, "
               "or care focused on comfort and symptoms. Some people receive more than one treatment. "
               "Your team will consider your symptoms, tumor size and location, total tumor amount, "
               "cancer type, overall health, and goals.")
    story.append(body(opening))
    story.append(body("This guide explains what to expect, how to manage side effects, and why "
                      "following your care plan matters. <b>Read it. Keep it. Reference it throughout treatment.</b>"))
    story.append(spacer(6))

    # Timeline table
    story.append(sub("The Treatment Timeline"))
    timeline_data = [
        ["SRS",      "1\u20135 days",    "Highly focused. Usually 1\u20135 outpatient treatments. Side effects are often mild."],
        ["WBRT",     "Varies",           "Treats the entire brain. Your team will tell you how many visits you need. More side effects than SRS."],
        ["Side effects peak", "Weeks 2\u20134", "Varies by treatment. Steroids may help swelling if needed. Fatigue or thinking changes may develop."],
        ["Recovery",  "Months 1\u20136", "Gradual improvement for many people, though timelines vary. Continue prescribed medications and follow-up MRIs."],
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
        ("1. If Prescribed Steroids, Take Them Exactly as Directed",
         "If your doctor prescribes dexamethasone to control brain swelling (edema) around the tumor or from radiation, "
         "<b>do NOT stop suddenly.</b> Sudden withdrawal after longer courses can cause adrenal crisis (a medical emergency). "
         "Taper only as your doctor directs."),
        ("2. Do NOT Drive Until Cleared",
         "Seizure risk is real. Your oncologist will tell you when driving is safe. "
         "This is about your safety and others\u2019 safety."),
        ("3. Report Neurologic Changes Immediately",
         "New headache, weakness, vision changes, confusion, or seizures = act now. "
         "Do not wait. Section 10 shows when to call 911 and when to call us today. These may signal tumor progression, bleeding, or dangerous swelling."),
        ("4. Be Patient with Cognitive Changes",
         "Memory and thinking may be slower, especially after WBRT. This is not your fault. New or "
         "fast-worsening confusion needs prompt medical review because seizures, medicines, infection, "
         "dehydration, poor sleep, mood problems, and other treatable causes may play a role. Write "
         "things down, use reminders, and ask for help with daily tasks."),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST["golden_rule"]))
        story.append(Paragraph(txt, ST["golden_body"]))


    # ── SECTION 1: STEROIDS ──────────────────────────────────
    story.append(section("Section 1 \u2014 Steroids (Dexamethasone)"))

    story.append(sub("Your Steroid Prescription"))
    story.append(body("Dexamethasone is a short-term medicine for symptoms caused by brain swelling. "
                      "It does not treat the cancer itself, and not everyone needs it. Ask your care team "
                      "how to take it and how to lower it safely. Do not change or stop it on your own. "
                      "Call if headaches, weakness, confusion, vomiting, or other symptoms return while "
                      "the medicine is being lowered."))

    story.append(sub("Why Sudden Withdrawal is Dangerous"))
    story.append(body("After longer courses, your body can become dependent on steroids to regulate cortisol and other hormones. "
                      "Stopping suddenly can trigger <b>adrenal crisis</b> \u2014 a medical emergency with symptoms like "
                      "severe weakness, confusion, and dangerously low blood pressure."))

    story.append(sub("Common Steroid Side Effects (Possible and Manageable)"))
    side_effects = [
        ["Increased appetite &amp; weight gain",
         "Take with food, choose low-sodium and low-sugar options, monitor daily weight"],
        ["Insomnia",
         "Take your morning dose with breakfast. Avoid doses after 2 PM if insomnia is an issue. Discuss sleep aids with your team."],
        ["Mood changes (irritability, anxiety, euphoria, or depression)",
         "Report changes to your nurse. We can adjust the dose. This is medication-related, not \u201cyou.\u201d"],
        ["Elevated blood sugar",
         "If diabetic or pre-diabetic: monitor glucose closely. May need insulin adjustment. Tell your team immediately if readings are high."],
        ["Stomach irritation",
         "Always take with food. Your doctor may prescribe a PPI (proton pump inhibitor) if you are at "
         "higher risk for stomach irritation (e.g., high-dose steroids, history of ulcers, or concurrent NSAIDs)."],
        ["Facial swelling (\u201cmoon face\u201d)",
         "Often improves as the dose is safely tapered under your doctor\u2019s guidance. A lower-sodium diet may help minimize swelling."],
        ["Muscle weakness (especially legs)",
         "Gentle physical activity helps. Report severe weakness \u2014 may need dose adjustment."],
        ["Increased infection risk",
         "Avoid crowds during severe immune suppression. Wash hands frequently. Report a fever of 100.4\u00b0F (38.0\u00b0C) or higher promptly."],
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
                      "if you have had a seizure. If you are having brain surgery, your neurosurgeon will decide "
                      "whether a short course may help."))

    story.append(sub("Anti-Seizure Medication"))
    story.append(body("If prescribed anti-seizure medication (levetiracetam/Keppra, lacosamide, or others), "
                      "<b>take as directed. Do NOT skip doses.</b> Missing doses increases seizure risk. "
                      "If levetiracetam causes irritability, agitation, or mood changes, tell your team — "
                      "we can switch to lacosamide or another medication."))

    story.append(sub("Seizure Safety Rules"))
    story.append(bullet("<b>Do not drive until your care team clears you.</b> Driving rules depend on your state "
                        "and situation. Ask us and PennDOT what applies to you."))
    story.append(bullet("<b>Do NOT swim alone or take baths alone.</b> Shower with the door unlocked."))
    story.append(bullet("<b>Avoid heights and ladders</b> \u2014 a seizure at height is dangerous."))
    story.append(bullet("<b>Do NOT operate heavy machinery.</b>"))
    story.append(bullet("<b>Tell family and friends:</b> Move hard or sharp objects away. Cushion your head, "
                        "turn you onto your side when safe, and time the seizure. Do not hold you down or put "
                        "anything in your mouth. Do not give food, water, or pills until you are fully awake. "
                        "Call 911 for a first seizure, a seizure lasting 5 minutes or longer, another seizure "
                        "before full recovery, trouble breathing or waking, an injury, or a seizure in water."))

    story.append(sub("If You Have a Seizure"))
    story.append(body("<b>It does not necessarily mean treatment failed.</b> Call 911 if it meets the emergency signs above. Otherwise, call your team right away. "
                      "We will evaluate for swelling, medication adjustment, or other causes."))

    # ── SECTION 3: SRS ───────────────────────────────────────
    story.append(section("Section 3 \u2014 SRS: What to Expect"))
    story.append(body("Stereotactic radiosurgery is <b>highly focused radiation</b> targeting individual tumors. "
                      "It is precise, typically outpatient, and has fewer side effects than WBRT. SRS is now an "
                      "option for many people who might previously have received WBRT, including some people with "
                      "many tumors. It is not best for everyone. The choice depends on total tumor amount, location, "
                      "symptoms, cancer type, MRI follow-up, overall health, and personal goals."))

    story.append(sub("During Treatment"))
    story.append(bullet("Typically <b>1\u20135 treatments</b> (often just 1 session)"))
    story.append(bullet("A rigid <b>mask or frame</b> holds your head still (can feel claustrophobic \u2014 tell your team)"))
    story.append(bullet("Each session: <b>30\u201360 minutes</b> on the table (most is planning; actual radiation is 10\u201320 min)"))
    story.append(bullet("No pain during treatment. You will not feel the radiation."))

    story.append(sub("After Each SRS Treatment"))
    story.append(bullet("<b>Mild headache</b> can happen \u2014 ask your care team which pain medicine is safe for you."))
    story.append(bullet("Ask your care team if it is safe for you to drive after treatment. Arrange a driver if "
                        "you receive medicine that makes you sleepy, have had a seizure, have new brain or nerve "
                        "symptoms, or have been told not to drive. Ask your care team when normal activities are "
                        "safe for you."))
    story.append(bullet("<b>Fatigue or nausea</b> is often mild after SRS, though symptoms vary."))

    story.append(sub("Radiation Effect Timeline"))
    story.append(body("<b>MRI changes after SRS:</b> A treated spot may look larger before it looks better. Early "
                      "swelling and other treatment changes can happen in the first weeks or months. These changes "
                      "do not happen to everyone, and they can look like tumor growth. Radiation necrosis is "
                      "different. It is delayed damage to healthy brain tissue and may appear months or years later. "
                      "New symptoms or a growing spot on MRI need review by your care team."))

    story.append(sub("Follow-Up MRI"))
    story.append(body("Your MRI schedule depends on your treatment, symptoms, and goals. After SRS, close MRI "
                      "follow-up is important because new spots can appear elsewhere in the brain. Your team may "
                      "scan sooner if you have new symptoms or if a result is unclear. Do not wait for the next "
                      "scan if you feel worse."))

    # ── SECTION 4: WBRT ───────────────────────────────────────
    story.append(section("Section 4 \u2014 WBRT: What to Expect"))
    story.append(body("Whole-brain radiation treats visible tumors and cancer cells throughout the brain. It may "
                      "help when focused treatment is not practical, cancer is spread widely in the brain, or the "
                      "risk of new brain tumors is high. Some people with many tumors can still have SRS. The choice "
                      "depends on total tumor amount, location, symptoms, cancer type, MRI follow-up, overall health, "
                      "and personal goals. WBRT schedules vary. Ask your care team how many visits your plan needs."))

    story.append(sub("During Treatment"))
    story.append(bullet("Each session: <b>15\u201330 minutes</b> on the table"))
    story.append(bullet("Mild fatigue may develop after a few treatments"))

    story.append(sub("Acute Side Effects During WBRT"))
    story.append(bullet("<b>Fatigue</b> (builds over treatment, peaks after therapy ends, may persist weeks)"))
    story.append(bullet("<b>Hair loss</b> (begins weeks 2\u20133, may be patchy or complete)"))
    story.append(bullet("<b>Scalp irritation</b> (redness, tenderness)"))
    story.append(bullet("<b>Nausea:</b> This is possible but does not happen to everyone. Ask your care team what "
                        "to do if nausea starts. Your plan may differ if you are also receiving other cancer "
                        "treatment or had severe nausea with past treatment."))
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
    story.append(body("When whole-brain radiation is needed, hippocampal avoidance and memantine can lower the "
                      "risk of memory and thinking problems, but they cannot prevent every problem. Hippocampal "
                      "avoidance may not be safe if cancer is in or near the brain's memory areas. Memantine can "
                      "cause side effects, and kidney problems may change how it is used. Ask your care team if "
                      "these choices are right for you and how to take any medicine they prescribe."))

    # ── SECTION 5: HEADACHE & PAIN ────────────────────────────
    story.append(section("Section 5 \u2014 Headache &amp; Pain Management"))
    story.append(body("Headaches are <b>very common</b> in brain metastases. They come from edema, "
                      "tumor mass effect, or radiation inflammation."))

    story.append(sub("Headache Management"))
    story.append(numbered(1, "<b>Tylenol (acetaminophen):</b> For a mild, familiar headache, ask your care team "
                               "which pain medicine and daily limit are safe for you. Check all medicine labels so "
                               "you do not take acetaminophen from more than one product. Do not treat a new, severe, "
                               "or worsening headache only with pain medicine. Follow the emergency section."))
    story.append(numbered(2, "<b>Steroids (Dexamethasone):</b> If prescribed for swelling, steroids help ease edema-related pain."))
    story.append(numbered(3, "A raised pillow may feel more comfortable, but it does not replace medical care for "
                               "rising brain pressure. Call 911 for a sudden severe headache, repeated vomiting, "
                               "confusion, a seizure, fainting, new weakness, or new speech or vision trouble. Ask "
                               "your care team what to do for other headaches."))
    story.append(numbered(4, "<b>Avoid NSAIDs (ibuprofen)</b> unless approved \u2014 can interact with some medications and increase bleeding risk."))

    story.append(sub("Red Flag Headaches \u2014 Call 911 or Call Same Day"))
    story.append(bullet("<b>\u201cWorst headache of my life\u201d</b> \u2014 sudden, severe, different from usual (<b>Call 911</b>)"))
    story.append(bullet("<b>Headache with new neurologic symptoms</b> (weakness, vision changes, trouble speaking, severe confusion, seizure) (<b>Call 911</b>)"))
    story.append(bullet("<b>Headache with persistent vomiting</b> \u2014 may indicate increased intracranial pressure (<b>Call clinic same day / ER if severe</b>)"))
    story.append(bullet("<b>Progressively worsening headache</b> despite steroids and pain medication (<b>Call clinic same day / ER if severe</b>)"))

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
    story.append(bullet("<b>Puzzles and reading:</b> Enjoy them if you like, but they are not proven to prevent "
                        "memory problems from treatment. Calendars, reminders, routines, good sleep, hearing and "
                        "vision aids, and safe activity may make daily life easier. Ask about rehabilitation if "
                        "memory or thinking problems affect daily tasks."))
    story.append(bullet("<b>Occupational therapy:</b> Ask your team for referral to cognitive rehabilitation"))
    story.append(bullet("<b>Memantine:</b> May be prescribed during/after WBRT to help delay cognitive decline. "
                        "In RTOG 0614, it delayed time to cognitive decline, though the primary memory endpoint "
                        "narrowly missed statistical significance, possibly due to patient attrition."))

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
    story.append(body("Food and drug interactions differ by seizure medicine. Ask your pharmacist or care team "
                      "to check your exact medicines before using grapefruit, supplements, cannabis products, "
                      "or new medicines."))

    # ── SECTION 9: EMOTIONAL SUPPORT ────────────────────────
    story.append(section("Section 9 \u2014 Emotional Support"))
    story.append(body("Brain metastases diagnosis is frightening. The threat to memory and independence "
                      "is emotionally heavy. <b>This is real, and you are not alone.</b>"))

    story.append(sub("For You"))
    story.append(bullet("<b>Talk to your team:</b> Nurse, social worker, chaplain are here for this."))
    story.append(bullet("<b>Support groups:</b> Join one for brain cancer or metastatic cancer patients."))
    story.append(bullet("<b>Mental health care:</b> Therapy or psychiatry if anxiety/depression develops."))
    story.append(bullet("<b>Cognitive changes:</b> This is not your fault. New or fast-worsening confusion needs prompt medical review."))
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
    story.append(CondPageBreak(2.5*inch))
    story.append(section("Section 10 \u2014 Red Flags: When to Call Us"))
    story.append(bold("<b>Call 911 now</b> for a first or new seizure; a seizure that lasts 5 minutes or longer; "
                      "another seizure before full recovery; trouble breathing or waking after a seizure; sudden "
                      "weakness, numbness, trouble speaking, loss of vision, severe double vision, a sudden severe "
                      "headache, collapse, or sudden severe confusion/unresponsiveness. Do not drive yourself. "
                      "<b>Call the radiation oncology team the same day</b> (or go to the ER if severe) for a slowly "
                      "worsening headache, new balance problems or falls, repeated nausea or vomiting without the "
                      "emergency signs above, a fever of 100.4\u00b0F (38.0\u00b0C) or higher (go to the ER now if on "
                      "chemotherapy with known or possible low white blood cell counts, chills, or feeling very ill), "
                      "medicine problems, or symptoms that are not getting better."))
    story.append(spacer(4))

    red_flags = [
        ["First or new seizure, seizure lasting 5 minutes or longer, repeated seizures, or trouble breathing/waking",
         "Medical emergency \u2014 needs immediate stabilization",
         "Call 911"],
        ["Sudden weakness or numbness (arm, leg, face) or trouble speaking",
         "Possible stroke, bleeding, or rapid swelling",
         "Call 911"],
        ["Sudden severe headache (\u201cworst headache of my life\u201d)",
         "Possible bleeding or acute pressure \u2014 emergency",
         "Call 911"],
        ["Sudden vision loss, severe double vision, collapse, or severe confusion/unresponsiveness",
         "Possible stroke, bleeding, or acute brain swelling",
         "Call 911"],
        ["Worsening headache, or persistent nausea/vomiting",
         "May indicate rising intracranial pressure or swelling",
         "Call clinic same day / ER if severe"],
        ["New focal symptoms, mild confusion, personality change, or trouble walking/balance",
         "Possible swelling, medication effect, or tumor change",
         "Call clinic same day / ER if severe"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "Steroids can mask infection; chemo increases infection risk",
         "Call clinic same day / ER now if on chemo with low counts, chills, or very ill"],
        ["Uncontrolled pain or medicine problems",
         "We can adjust medications safely",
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
        colWidths=[2.2*inch, 2.5*inch, 2.0*inch],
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
                      "Your team will set your MRI schedule based on your treatment, symptoms, and goals."))

    story.append(sub("Steroid Taper Management"))
    story.append(body("If you take dexamethasone, your team will lower the dose slowly. <b>Never stop or reduce on your own.</b> "
                      "Work with your team on a tapering schedule. Sudden changes cause problems."))

    story.append(sub("Endocrine Monitoring (After WBRT)"))
    story.append(body("Long-term hormone problems can occur if treatment gives enough radiation to the brain's "
                      "hormone-control area. Testing depends on your radiation plan, symptoms, expected follow-up, "
                      "and goals. Ask your care team if hormone testing is useful for you."))

    story.append(sub("Cognitive Assessment"))
    story.append(body("If you received WBRT, your team may offer formal cognitive testing (neuropsychology) "
                      "to track memory and attention."))

    story.append(sub("Seizure Medication Management"))
    story.append(body("If on anti-seizure medication, continue as prescribed. Do not stop without your doctor's approval."))

    story.append(sub("Radiation Necrosis vs. Recurrence"))
    story.append(body("<b>MRI changes can be hard to understand.</b> Tumor growth and treatment effects can look "
                      "alike on a routine MRI. Radiation necrosis is delayed damage to treated brain tissue and may "
                      "appear months or years after radiation. Your team may compare scans over time, use special "
                      "MRI or PET scans, or sometimes take a tissue sample. Care depends on your symptoms and may "
                      "include watching the area, medicines, surgery, or laser treatment. Ask your care team what "
                      "the scan means for you."))
    story.append(spacer(4))

    story.append(sub("Immunotherapy + SRS"))
    story.append(body("SRS and immunotherapy are often used during the same course of care. Studies do not agree on "
                      "how much some immunotherapy combinations change the risk of radiation necrosis. No single "
                      "timing rule is right for everyone. Do not stop or delay treatment on your own. Your medical "
                      "and radiation oncology teams should plan the timing together. Report new brain or nerve "
                      "symptoms quickly."))

    # ── SUPPLIES THAT MAY HELP ──────────────────────────────
    story.append(section("Supplies That May Help"))
    story.append(body("A pill organizer, written medicine list, thermometer, nonslip "
                      "bath mat, nightlights, and notebook or phone reminders may be useful. Use a blood sugar meter "
                      "or medical-alert bracelet only if your care team recommends one. Ask social work about wigs, "
                      "rides, home-safety equipment, caregiver support, and financial help."))
    story.append(spacer(6))
    story.append(callout("Any prescriptions your team orders (for example, dexamethasone, anti-seizure medications, anti-nausea medicine, or memantine) will be sent to your pharmacy."))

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
    if cfg.get("phone"):
        story.append(bold(f"Phone: {esc('phone')}"))
    else:
        story.append(bold("Your care team phone: ___________________________"))
    story.append(spacer(10))
    story.append(bold("If you are experiencing a life-threatening emergency, call 911."))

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
    story.extend(build_journal_story(journal_config_for_guide("brain-mets")))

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
