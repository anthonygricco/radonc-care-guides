#!/usr/bin/env python3
"""
Life After Radiation Therapy — Survivorship Guide PDF Generator
Generates a polished, post-treatment survivorship guide for cancer patients who have completed RT.
Customizable: doctor name, institution, contact info, version date.
Focus: Recovery, follow-up, late effects, lifestyle, emotional and financial transition to long-term survivorship.
"""
from __future__ import annotations

import sys
import os
from xml.sax.saxutils import escape as xml_escape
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
        [Paragraph(c, ST["table_cell_bold"] if i in (0, len(row) - 1) else ST["table_cell"])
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
                        "Life After Radiation Therapy — Survivorship Guide")
        self.drawRightString(PAGE_W - MARGIN_R, PAGE_H - MARGIN_T + 18,
                             self.cfg["doctor_name"])
        # footer
        self.setFont("Helvetica", 8)
        self.setFillColor(GRAY_MED)
        self.drawCentredString(PAGE_W / 2, MARGIN_B - 20, f"Page {page_num - 1}")
        self.restoreState()


def esc(val) -> str:
    return xml_escape(str(val))


# ── Document builder ───────────────────────────────────────────
def build_guide(output_path: str, cfg: dict | None = None):
    cfg = {**DEFAULTS, **(cfg or {})}
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 1.0 * inch))
    story.append(Paragraph("Life After Radiation Therapy", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Your Guide to Recovery, Follow-Up &amp; Long-Term Wellness", ST["cover_sub"]))
    story.append(spacer(40))

    if cfg.get("patient_name"):
        story.append(Paragraph(f"Prepared for: <b>{esc(cfg['patient_name'])}</b>",
                                ST["cover_author"]))
        story.append(spacer(8))

    if cfg.get("doctor_name"):
        story.append(Paragraph(esc(cfg["doctor_name"]), ST["cover_author"]))
    if cfg.get("specialty"):
        story.append(Paragraph(esc(cfg["specialty"]), ST["cover_author"]))
    loc_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("locations"):
        loc_parts.append(esc(cfg["locations"]))
    if loc_parts:
        story.append(Paragraph(" \u2014 ".join(loc_parts), ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based guidance from NCCN, ASCO, ACS, ASTRO, and survivorship research",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── SECTION 1: CONGRATULATIONS — WHAT HAPPENS NOW ──────────
    story.append(section("Section 1: Congratulations — What Happens Now"))
    story.append(body("<b>Treatment is complete. This is a major milestone.</b> But for many patients, what comes next can feel surprisingly uncertain."))
    story.append(spacer(6))

    story.append(body("Many people feel worried, sad, angry, or lost when treatment ends. These feelings are real and deserve support. "
                      "Tell your care team if they affect sleep, work, relationships, or daily life. You do not have to wait until "
                      "symptoms become severe."))
    story.append(spacer(6))

    story.append(callout("<b>Core message:</b> Feeling anxious or lost after treatment ends is one of the most common experiences in cancer "
                         "survivorship. You are not alone, and this guide is your roadmap for what comes next."))

    # ── SECTION 2: YOUR SURVIVORSHIP CARE PLAN ──────────────────
    story.append(section("Section 2: Your Survivorship Care Plan"))
    story.append(body("Your survivorship care plan is a written document from your care team that serves as your roadmap for follow-up, "
                      "late effects monitoring, and lifestyle recommendations."))
    story.append(spacer(6))

    story.append(sub("What a Good Survivorship Care Plan Includes"))
    story.append(bullet("<b>Treatment summary:</b> What you received, doses, treatment dates, and areas treated"))
    story.append(bullet("<b>Follow-up surveillance schedule:</b> When to see your oncologist and what imaging/labs are recommended"))
    story.append(bullet("<b>Late effects to watch for:</b> Site-specific toxicities that may appear months to years after treatment"))
    story.append(bullet("<b>Screening for secondary cancers:</b> Cancer risk from RT and recommendations for preventive screening"))
    story.append(bullet("<b>Lifestyle recommendations:</b> Exercise, diet, smoking cessation, alcohol limits, sexual health"))
    story.append(bullet("<b>Mental health support:</b> Resources for anxiety, fear of recurrence, and emotional recovery"))
    story.append(bullet("<b>Financial hardship assessment:</b> Connection to resources if treatment caused financial strain"))
    story.append(spacer(6))

    story.append(body("Ask your care team for a written treatment summary and follow-up plan. It should list your treatments, who will "
                      "manage each part of your care, which symptoms to report, and which tests you need. If a formal survivorship plan "
                      "is not available, ask for this information in writing and share it with your primary care clinician."))

    # ── SECTION 3: YOUR FOLLOW-UP SCHEDULE ──────────────────────
    story.append(section("Section 3: Your Follow-Up Schedule"))
    story.append(body("Your follow-up plan is personal. It depends on your cancer, stage, treatment, symptoms, age, and overall health. "
                      "Before treatment ends, write down who will manage your cancer follow-up, when your next visit is, and which tests "
                      "you need. Scans and blood tests are not needed at every visit. Long-term checks depend on the organs that received "
                      "radiation, the dose, other cancer treatments, and your health risks. Ask your radiation team which organs need "
                      "monitoring and who will order each test. If your jaw received radiation, tell your dentist before an extraction or "
                      "implant and ask the dentist to contact your radiation team first."))
    story.append(spacer(6))

    story.append(sub("What Happens at Follow-Up Visits"))
    story.append(bullet("<b>Physical examination:</b> Your doctor checks the treatment area and performs a general physical exam"))
    story.append(bullet("<b>Symptom review:</b> Discussion of any new or persistent symptoms"))
    story.append(bullet("<b>Tests:</b> Blood tests and scans depend on your cancer, treatment, symptoms, and follow-up plan. A blood test "
                        "called circulating tumor DNA, or ctDNA, is not routine for every survivor. It may help in selected cancers when "
                        "the result could change care. It does not replace recommended visits, scans, or other tests. Ask your care team "
                        "before ordering a commercial test."))
    story.append(bullet("<b>Late effects screening:</b> Assessment for delayed side effects from radiation"))
    story.append(spacer(6))

    story.append(callout("Some radiation effects appear months or years later. Keep your scheduled visits, or call to reschedule if needed. "
                         "Report new or worsening symptoms. Many late effects can be treated or improved."))

    # ── SECTION 4: PHYSICAL RECOVERY ────────────────────────────
    story.append(section("Section 4: Physical Recovery"))

    story.append(sub("Understanding Cancer-Related Fatigue"))
    story.append(body("Cancer-related fatigue is different from ordinary tiredness. Exercise is one of the best-tested treatments, but it "
                      "is not the only one. Counseling skills, mindfulness, and gentle mind-body activity may also help. If fatigue is "
                      "severe, getting worse, or not improving, ask your care team to look for treatable causes such as anemia, pain, poor "
                      "sleep, infection, thyroid problems, medicine effects, poor nutrition, depression, or heart or lung problems. Start "
                      "with what you can safely do today and build slowly toward regular aerobic and strength activity. Ask for cancer "
                      "rehabilitation or physical therapy if you have falls, weakness, numb feet, bone disease, heart or lung symptoms, or "
                      "pain. A 2025 trial found better cancer outcomes from a coached three-year exercise program in people with colon "
                      "cancer who had finished chemotherapy. The same survival benefit has not been proven for every cancer. Ask your care "
                      "team which exercise settings are safe for you."))
    story.append(spacer(6))

    story.append(sub("Getting Started with Exercise"))
    story.append(body("<b>Getting started:</b> If you're deconditioned, begin with 10-minute walks and build gradually. Any activity is better "
                      "than none."))
    story.append(spacer(6))

    story.append(sub("Return to Work/School"))
    story.append(body("Timeline varies widely (weeks to months depending on treatment intensity and side effects). Many patients return to "
                      "work gradually — part-time at first, building back to full-time over weeks."))
    story.append(spacer(4))
    # ── SECTION 5: EMOTIONAL RECOVERY ──────────────────────────
    story.append(section("Section 5: Emotional Recovery"))
    story.append(body("<b>Fear of recurrence is the most common psychological challenge in survivorship.</b> Research "
                      "shows that roughly half of survivors experience at least moderate worry, while a smaller group "
                      "experiences severe fear that may benefit from structured therapy."))
    story.append(spacer(6))

    story.append(sub("Fear of Recurrence &amp; \"Scanxiety\""))
    story.append(body("Fear peaks around follow-up appointments, scan dates, and anniversary dates. "
                      "This is normal \u2014 you've survived something life-threatening."))
    story.append(spacer(4))
    story.append(body("Structured counseling can help when fear of cancer returning disrupts daily life. Ask about cognitive behavioral "
                      "therapy, acceptance-based therapy, a psycho-oncology clinician, or a therapist-guided online program. Access and "
                      "cost depend on the program."))
    story.append(spacer(6))

    story.append(sub("Identity Changes"))
    story.append(body("Cancer changes how you see yourself. Some patients integrate \"cancer survivor\" into their identity; others prefer "
                      "to leave it behind. <b>Both approaches are healthy.</b>"))
    story.append(spacer(4))
    story.append(body("Body image changes are common, especially after breast, head &amp; neck, or pelvic radiation. Relationship dynamics shift. "
                      "This takes time to readjust. Consider couples counseling if relationship strain emerges."))
    story.append(spacer(6))

    story.append(sub("When to Get Professional Help"))
    story.append(bullet("Anxiety interfering with daily functioning or sleep for >2 weeks"))
    story.append(bullet("Depression symptoms (hopelessness, loss of interest, appetite/sleep changes) lasting >2 weeks"))
    story.append(bullet("Avoiding medical appointments due to anxiety"))
    story.append(bullet("Social withdrawal or inability to enjoy things you used to love"))
    story.append(spacer(6))

    story.append(body("<b>Resources (all low-cost or free):</b> Oncology social worker at your cancer center (usually free), CancerCare "
                      "helpline (1-800-813-4673, free phone resource navigation; free individual counseling is for New York and New Jersey "
                      "residents), Cancer Support Community, local therapy (ask your doctor for referral or use your "
                      "insurance provider directory)."))

    # ── SECTION 6: NUTRITION & LIFESTYLE ────────────────────────
    story.append(section("Section 6: Nutrition &amp; Lifestyle"))
    story.append(body("Healthy habits can support recovery and long-term health, but no vitamin, herb, antioxidant, or supplement has been "
                      "proven to keep cancer from returning. Some products can cause harm or interfere with cancer medicines, blood "
                      "thinners, surgery, or recovery. Ask your care team or pharmacist before taking any supplement, CBD or cannabis "
                      "product, or unproven cancer treatment."))
    story.append(spacer(6))

    story.append(sub("Diet"))
    story.append(body("Choose a mix of vegetables, whole fruits, beans, whole grains, and healthy protein foods when you can. Limit "
                      "processed meat, red meat, sugary drinks, and highly processed foods. Protect your strength and muscle instead of "
                      "aiming for one body-mass-index number. Do not try to lose weight if you are losing weight without trying, feel weak, "
                      "or have trouble eating or swallowing. Ask for an oncology dietitian if your weight is changing or you want help with "
                      "nutrition or weight loss."))
    story.append(spacer(6))

    story.append(sub("Smoking Cessation"))
    story.append(body("<b>If you smoke, quitting is one of the most helpful changes you can make.</b> Smoking increases recurrence "
                      "risk and secondary cancer risk. Free help: 1-800-QUIT-NOW and SmokefreeTXT. Ask your care team about nicotine replacement or other quit medicines."))
    story.append(spacer(6))

    story.append(sub("Alcohol"))
    story.append(body("For cancer prevention, not drinking alcohol is best. Higher intake increases the risk of secondary cancers. "
                      "If you drink, ask your care team whether alcohol is safe with your cancer history, liver health, and medicines."))
    story.append(spacer(6))

    story.append(sub("Sleep"))
    story.append(body("Good sleep supports energy, mood, memory, and daily function. Aim for consistent sleep and wake times, limited "
                      "screens before bed, and a cool, dark room. Tell your care team if sleep trouble lasts more than a few weeks. "
                      "Cognitive behavioral therapy for insomnia (CBT-I) teaches sleep skills and often works better than sleeping pills over time."))

    # ── SECTION 7: SEXUAL HEALTH & FERTILITY ────────────────────
    story.append(section("Section 7: Sexual Health &amp; Fertility"))
    story.append(body("<b>Sexual health is an important part of recovery that is often overlooked in clinic.</b> These effects are real, "
                      "common, and treatable. Bring this up with your care team."))
    story.append(spacer(6))

    story.append(sub("For people with a vagina or uterus after pelvic radiation"))
    story.append(body("<b>Vaginal changes:</b> Dryness, stenosis (narrowing), reduced elasticity. These can make intercourse painful and "
                      "limit sexual function."))
    story.append(spacer(4))
    story.append(body("<b>Management:</b> After the tissue has healed, your care team may suggest a vaginal dilator or comfortable vaginal "
                      "activity. A common example is 2\u20133 times each week after healing, but the start time, size, schedule, and length of "
                      "use should be individualized. Never force the dilator. Stop and call your care team for severe or worsening pain, "
                      "heavy or repeated bleeding, fever, or bad-smelling discharge. Ask your care team which vaginal moisturizer or lubricant "
                      "is safe for you and how often to use it. Pelvic floor physical therapy may help; ask if a referral is right for you."))
    story.append(spacer(4))
    story.append(body("The chance of early menopause depends on your age, the area and dose of radiation, surgery, and other cancer "
                      "treatments. Ask about hot flashes, vaginal symptoms, fertility, heart and bone health, and whether hormone or "
                      "nonhormone treatment is safe for your cancer."))
    story.append(spacer(6))

    story.append(sub("For people with a penis or testes after pelvic radiation"))
    story.append(body("Erection problems may begin slowly after pelvic treatment and may persist or worsen. Treatment can help. Some "
                      "erection medicines can cause a dangerous blood-pressure drop with nitrate heart medicines. Ask your care team "
                      "which options are safe for you and whether a urology or sexual-health referral would help."))
    story.append(spacer(6))

    story.append(sub("Fertility"))
    story.append(body("Fertility after treatment depends on your age, other cancer treatments, and the radiation dose to the ovaries, "
                      "testes, uterus, or hormone-control areas of the brain. Fertility blood tests do not give a complete answer. Ask "
                      "your care team for a fertility specialist if you want children now or later, or if you are unsure. There is no "
                      "single rule to wait two years before pregnancy. Timing depends on your cancer, medicines, age, health, and the "
                      "organs that received radiation. Radiation involving the uterus can raise the risk of miscarriage, early birth, and "
                      "low birth weight. Ask your oncology team and a fertility or high-risk pregnancy specialist before trying to conceive "
                      "or father a child. Ask your care team about birth control until pregnancy is safe for you."))
    story.append(spacer(6))

    story.append(callout("<b>If your care team hasn't asked about sexual health, bring it up yourself.</b> These issues are treatable, "
                         "and your quality of life matters."))

    # ── SECTION 8: FINANCIAL RECOVERY ──────────────────────────
    story.append(section("Section 8: Financial Recovery"))
    story.append(body("<b>60% of working-age cancer survivors report financial hardship.</b> You are not alone. Common challenges: ongoing "
                      "follow-up costs, insurance gaps, lost wages during treatment, prescription costs."))
    story.append(spacer(6))

    story.append(body("Financial-help programs change often and may have limited funds. Ask an oncology social worker or financial navigator "
                      "to check current programs. An application does not guarantee help. You may qualify for workplace changes or medical "
                      "leave, but the rules depend on your job, employer, and work history. Ask human resources about the process. Triage "
                      "Cancer, the U.S. Department of Labor, and the Equal Employment Opportunity Commission offer free information about "
                      "workplace rights."))
    story.append(spacer(6))

    story.append(sub("Financial Resources"))
    story.append(bullet("<b>Family Reach:</b> Limited emergency help with non-medical costs; your care team applies for you"))
    story.append(bullet("<b>Triage Cancer:</b> Free legal and financial education for cancer patients"))
    story.append(bullet("<b>Hospital financial counselor:</b> Ask at your cancer center. They know about grants and programs you qualify for."))
    story.append(bullet("<b>Pharmaceutical patient assistance programs:</b> Free or discounted medications from drug manufacturers"))
    story.append(spacer(6))

    story.append(sub("Insurance &amp; Employment"))
    story.append(bullet("<b>State-specific programs:</b> Some states offer paid family/medical leave. Check your state labor board."))
    story.append(bullet("<b>If uninsured:</b> Healthcare marketplace, Medicaid, hospital charity care programs"))

    # ── SECTION 9: LATE EFFECTS — RED FLAGS ─────────────────────
    story.append(section("Section 9: Late Effects — What to Watch For"))
    story.append(body("<b>Some side effects appear months or even years after radiation is completed.</b> Knowing what to watch for helps "
                      "you catch problems early, when they're most treatable."))
    story.append(spacer(6))

    phone_text = esc(cfg["phone"]) if cfg.get("phone") else "___________________________"
    story.append(body("<b>Call 911 now</b> for new chest pressure, severe trouble breathing, signs of stroke, a first seizure, fainting, "
                      "uncontrolled bleeding, or immediate danger from suicidal thoughts. <b>Call or text 988</b> if you may hurt yourself or "
                      "cannot stay safe. <b>Go to the ER now</b> for a fever of 100.4\u00b0F (38.0\u00b0C) or higher if you are receiving "
                      "chemotherapy with possible low white blood cells or shaking chills, or for sudden leg weakness / loss of bladder or "
                      "bowel control. <b>Call your cancer team the same day</b> for a fever of 100.4\u00b0F (38.0\u00b0C) or higher (if not on "
                      "chemotherapy and stable), a new lump, new weakness or numbness, worsening swallowing, blood in urine or stool, sudden "
                      "swelling, severe new pain, or another symptom that is quickly getting worse. Discuss ongoing fatigue, sleep problems, "
                      "sexual changes, mild swelling, bowel or bladder changes, memory concerns, anxiety, or low mood at follow-up (call "
                      "sooner if they worsen). New symptoms usually do not mean cancer has returned. Your care team will decide which "
                      f"evaluation you need. <b>Radiation oncology phone:</b> {phone_text}."))
    story.append(spacer(6))

    rf_rows = [
        ["New chest pressure, severe trouble breathing, stroke signs, first seizure, fainting, or uncontrolled bleeding",
         "Life-threatening emergency",
         "Call 911"],
        ["Suicidal thoughts or immediate risk of self-harm",
         "Needs immediate crisis support",
         "Call 911 for immediate danger; call or text 988"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher while on chemotherapy (possible low white blood cells) or with shaking chills; or new leg weakness / loss of bladder or bowel control",
         "Possible serious infection (febrile neutropenia) or nerve compression",
         "Go to ER now"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher (not on chemotherapy and stable), new lump, blood in urine or stool, worsening swallowing, sudden swelling, or severe new pain",
         "Needs prompt evaluation to rule out infection, late effect, or recurrence",
         "Call clinic same day"],
        ["Ongoing fatigue, sleep trouble, sexual changes, mild swelling, memory concerns, anxiety, or low mood",
         "Common survivorship issues with effective treatments",
         "Discuss at follow-up (call sooner if worsening)"],
    ]
    story.append(table_red_flag(
        ["Symptom", "Why It Matters", "Action"],
        rf_rows,
        col_widths=[2.35*inch, 2.65*inch, 1.70*inch],
    ))
    story.append(spacer(6))

    # ── SECTION 10: RECOMMENDED RESOURCES & PRODUCTS ────────────
    story.append(section("Section 10: Recommended Resources &amp; Products"))
    story.append(spacer(6))

    resources_data = [
        ["Exercise", "Walking shoes (supportive)", "~$80-120"],
        ["Exercise", "Resistance bands set", "~$20"],
        ["Exercise", "Yoga mat", "~$20"],
        ["Nutrition", "Nutrition information from an oncology dietitian", "Prices and availability change"],
        ["Nutrition", "High-calorie nutrition drink, if your care team recommends one", "Prices and availability change"],
        ["Skin Care", "Broad-spectrum sunscreen", "Prices and availability change"],
        ["Mental Health", "CancerCare helpline and resource navigation", "Free"],
        ["Mental Health", "Cancer Support Community", "Free"],
        ["Sexual Health", "Vaginal dilator, if your care team recommends one", "Prices and availability change"],
        ["Sexual Health", "Nonhormonal vaginal moisturizer; ask your care team which product is safe for you", "Prices and availability change"],
        ["Organization", "Follow-up appointment tracker", "~$10"],
        ["Financial", "Hospital financial counselor", "Free"],
        ["Financial", "Triage Cancer resources", "Free"],
    ]
    story.append(table_simple(
        ["Category", "Resource/Product", "Cost"],
        resources_data,
        col_widths=[1.5*inch, 3.0*inch, 1.2*inch],
    ))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    header_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("specialty"):
        header_parts.append(esc(cfg["specialty"]))
    if header_parts:
        story.append(sub(" \u2014 ".join(header_parts)))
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
    story.append(spacer(4))
    story.append(bold("Life-threatening emergency: Call 911.  |  Mental health crisis: Call or text 988."))
    story.append(spacer(10))
    story.append(sub("Survivorship &amp; Support Resources (All Free or Low-Cost)"))
    story.append(body("<b>CancerCare:</b> 1-800-813-4673 | Free phone resource navigation, limited financial assistance"))
    story.append(body("<b>Cancer Support Community:</b> 1-888-793-9355 | Free support groups (virtual &amp; in-person)"))
    story.append(body("<b>American Cancer Society:</b> 1-800-227-2345 | Transportation, lodging, support programs"))
    story.append(body("<b>Oncology Social Worker:</b> Ask your cancer center for a referral to an oncology social worker or local therapist"))
    story.append(spacer(10))

    sig_lines = []
    if cfg.get("doctor_name"):
        sig_lines.append(f"<b>{esc(cfg['doctor_name'])}</b>")
    if cfg.get("specialty"):
        sig_lines.append(esc(cfg["specialty"]))
    _loc_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("locations"):
        _loc_parts.append(esc(cfg["locations"]))
    if _loc_parts:
        sig_lines.append(" \u2014 ".join(_loc_parts))
    sig_lines.append(f"Document Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}")
    story.append(KeepTogether([
        hr(),
        Paragraph("<br/>".join(sig_lines),
                  ParagraphStyle("closing", parent=ST["body"],
                                 alignment=TA_CENTER, fontSize=9, leading=13,
                                 textColor=GRAY_MED)),
        spacer(8),
        Paragraph("Radiation treatment is complete, but recovery and follow-up continue. Other cancer treatment may continue too. "
                  "Survivorship care includes people who are cancer-free and people living with stable, recurrent, or metastatic "
                  "cancer. Keep your treatment summary, report new or worsening symptoms, and stay connected with oncology and "
                  "primary care.",
                  ParagraphStyle("final", parent=ST["body"],
                                 alignment=TA_CENTER, fontSize=11, leading=15,
                                 textColor=TEAL, fontName="Helvetica-Bold")),
    ]))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("survivorship")))

    # ── BUILD ────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Life After Radiation Therapy — Survivorship Guide",
        author=cfg["doctor_name"],
        subject="Post-Treatment Survivorship Guide for Radiation Therapy Patients",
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
    parser = argparse.ArgumentParser(description="Generate Survivorship Guide PDF")
    parser.add_argument("-o", "--output", default="Survivorship_Guide.pdf")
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
