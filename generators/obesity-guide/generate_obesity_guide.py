#!/usr/bin/env python3
"""
Obesity Medicine Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF matching the standard supportive care
guide template (same visual family as H&N, prostate, lung, etc.).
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
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable, CondPageBreak,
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
    specialty     = "ABOM Board Certified Obesity Medicine | Radiation Oncology",
    institution   = "Bloom Health",
    tagline       = "Evidence-based obesity and survivorship care",
    locations     = "",
    phone         = "",
    address_1     = "",
    address_2     = "",
    version       = "2.4",
    version_date  = "December 2026",
    patient_name  = "",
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
        spaceBefore=2, spaceAfter=2, alignment=TA_LEFT,
    )
    s["numbered"] = ParagraphStyle(
        "numbered", parent=s["body"], leftIndent=22, bulletIndent=6,
        spaceBefore=2, spaceAfter=2, alignment=TA_LEFT,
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
    s["table_cell_center"] = ParagraphStyle(
        "tcc", fontName="Helvetica", fontSize=9.5, leading=13,
        textColor=GRAY_DARK, alignment=TA_CENTER,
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
    s["alert_box"] = ParagraphStyle(
        "alert_box", fontName="Helvetica-Bold", fontSize=10,
        leading=14, textColor=RED_ALERT, alignment=TA_LEFT,
        spaceBefore=6, spaceAfter=6, leftIndent=8, rightIndent=8,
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

def table_simple(header_row, data_rows, col_widths=None, col_alignments=None,
                 bold_first_col=True):
    """Build a styled table with navy header. Optional per-column alignment."""
    all_rows = [
        [Paragraph(c, ST["table_header"]) for c in header_row]
    ] + [
        [Paragraph(c,
                   ST["table_cell_bold"] if (bold_first_col and i == 0)
                   else (ST["table_cell_center"] if col_alignments and col_alignments[i] == "CENTER"
                         else ST["table_cell"]))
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
    # Apply per-column alignment overrides
    if col_alignments:
        for ci, align in enumerate(col_alignments):
            if align:
                style_cmds.append(("ALIGN", (ci, 1), (ci, -1), align))
    t.setStyle(TableStyle(style_cmds))
    return t


def alert_box(text):
    """Red-bordered callout box for critical safety information."""
    t = Table([[Paragraph(text, ST["alert_box"])]],
              colWidths=[6.5 * inch])
    t.setStyle(TableStyle([
        ("BOX",        (0, 0), (-1, -1), 1.5, RED_ALERT),
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#FDF2F2")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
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
                        "Obesity Medicine \u2014 Supportive Care Guide")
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
    user_cfg = cfg or {}
    cfg = {**DEFAULTS, **user_cfg}
    # Prevent Dr. Ricco's personal credentials from leaking onto another clinician's guide
    if cfg.get("doctor_name") != DEFAULTS["doctor_name"]:
        if "specialty" not in user_cfg:
            cfg["specialty"] = ""
        if "tagline" not in user_cfg:
            cfg["tagline"] = ""
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 1.4 * inch))
    story.append(Paragraph("YOUR HEALTH", ST["cover_title"]))
    story.append(Paragraph("TOOLKIT", ST["cover_title"]))
    story.append(spacer(10))
    story.append(Paragraph("Obesity Medicine", ST["cover_sub"]))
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
    loc_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("locations"):
        loc_parts.append(esc(cfg["locations"]))
    elif cfg.get("tagline"):
        loc_parts.append(esc(cfg["tagline"]))
    if loc_parts:
        story.append(Paragraph(" \u2014 ".join(loc_parts), ST["cover_author"]))
    story.append(spacer(40))
    story.append(Paragraph(f"Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}", ST["cover_author"]))
    story.append(Paragraph("Evidence-based guidance from VA/DoD 2025, current FDA labeling,<br/>"
                            "CDC, NHLBI, ASMBS/IFSO, and clinical obesity medicine materials",
                            ParagraphStyle("ev", parent=ST["cover_author"], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(KeepTogether([
        section("Welcome"),
        body("Obesity is a <b>chronic, relapsing, multifactorial disease</b> \u2014 not a character "
             "flaw, not a lack of willpower, and not something you should expect to fix "
             "with a short burst of dieting. In practice, treatment should look more like "
             "long-term management of hypertension or diabetes than a temporary restriction."),
        body("This guide contains the evidence-based strategies we use to help patients "
             "achieve lasting weight loss, improve metabolic health, and sustain results. "
             "<b>Use this guide with your care team. Choose a few steps, track what helps, "
             "and ask questions.</b>"),
    ]))
    story.append(spacer(6))

    # Oncology safety gate — must precede all calorie, protein, and medication advice.
    story.append(alert_box(
        "<b>During Cancer Treatment, Weight Loss Is Not Always the Right Goal</b><br/><br/>"
        "If you are losing weight without trying, eating much less, vomiting, dehydrated, or having "
        "trouble chewing or swallowing, contact your cancer team. Your first goal may be to maintain "
        "your weight, strength, and muscle.<br/><br/>"
        "Do not start a calorie-cutting plan or increase a weight-loss medicine during cancer treatment "
        "unless your oncology and weight-management teams agree that it is safe."))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("You Can Have Obesity and Still Be Malnourished"),
        body("A person can have a high body weight but still lose too much muscle or receive too little "
             "protein and energy. Tell your team about unplanned weight loss, weakness, falls, "
             "loose-fitting clothes, poor appetite, or difficulty eating. A dietitian can help decide "
             "whether the goal should be weight loss, weight maintenance, or nutrition recovery."),
        sub("Which Goal Applies to Me?"),
        bullet("<b>Active treatment with poor intake or unplanned loss:</b> usually protect weight, "
               "hydration, and strength"),
        bullet("<b>Active treatment with stable intake:</b> discuss the goal with the oncology team "
               "before cutting calories"),
        bullet("<b>Stable survivorship:</b> weight treatment may be appropriate when it improves health, "
               "function, or treatment-related complications"),
        bullet("<b>Advanced cancer or cachexia:</b> weight loss may be driven by the illness and may not "
               "respond to ordinary dieting advice; involve oncology and palliative or nutrition specialists"),
    ]))
    story.append(spacer(6))

    # Starting evaluation checklist
    story.append(KeepTogether([
        sub("What We Assess Up Front"),
        bullet("<b>BMI plus waist circumference</b> or waist-to-height ratio"),
        bullet("<b>Weight trajectory:</b> prior weight-loss attempts and pattern of regain"),
        bullet("<b>Complications:</b> diabetes/prediabetes, MASLD/MASH, OSA, hypertension, dyslipidemia, osteoarthritis, GERD, infertility, functional impairment"),
        bullet("<b>Sleep apnea screen:</b> snoring, witnessed apneas, morning headaches, daytime sleepiness"),
        bullet("<b>Disordered eating:</b> binge eating, night eating, emotional/reward-driven eating"),
        bullet("<b>Food insecurity and access:</b> ability to obtain and prepare recommended foods"),
        bullet("<b>Obesogenic medications:</b> beta-blockers, insulin, sulfonylureas, certain antidepressants, antipsychotics, corticosteroids"),
        bullet("<b>Secondary causes:</b> hypothyroidism, Cushing syndrome, hypothalamic injury (brain tumor, cranial irradiation, TBI)"),
        bullet("<b>Sleep, stress, mood:</b> depression, anxiety, trauma history"),
    ]))
    story.append(spacer(6))

    # Treatment frame table
    story.append(KeepTogether([
        sub("The Treatment Frame"),
        body("The most useful clinical approach is <b>complications-centric treatment</b>: "
             "identify what excess adiposity is doing to the body, estimate how much weight "
             "loss is needed to change that outcome, and choose the intervention most likely "
             "to get there."),
    ]))
    story.append(spacer(4))
    story.append(table_simple(
        ["Measure", "Useful Clinical Anchor"],
        [
            ["Waist circumference", "Common thresholds: 40 in (102 cm) or more for men, 35 in (88 cm) or more for women; lower Asian thresholds: 35 in or more for men, 31 in or more for women"],
            ["Waist-to-height ratio", "A ratio of 0.5 or higher is a practical marker of excess central adiposity"],
            ["About 5% weight loss", "Often improves glycemia, blood pressure, triglycerides, and HDL"],
            ["About 10% weight loss", "Often needed for larger OSA, liver, and functional benefits"],
            [">15% weight loss", "More likely to produce major metabolic benefit and sometimes diabetes remission"],
        ],
        col_widths=[1.7*inch, 5.0*inch],
    ))
    story.append(spacer(10))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(CondPageBreak(2.5 * inch))
    story.append(section("The Golden Rules"))

    rules = [
        ("1. Obesity Is a Chronic Disease \u2014 Treat It Like One.",
         "If effective therapy is withdrawn, regain is common. The target is better health, "
         "function, and durability \u2014 the number on the scale matters, but it is not the whole story."),
        ("2. Include a Protein Food at Most Meals.",
         "Your protein goal depends on your body size, age, kidney health, activity, and cancer "
         "treatment. Ask your clinician or dietitian for a daily gram goal. Spread protein across "
         "the day rather than saving most of it for dinner."),
        ("3. Protect Your Sleep and Check for Sleep Apnea.",
         "Poor sleep increases hunger, cravings, fatigue, and insulin resistance. Untreated "
         "obstructive sleep apnea makes long-term weight management harder. Ask about it."),
        ("4. Structure Is Treatment.",
         "A good obesity plan reduces decision fatigue. That may mean planned meals, meal-prep, "
         "protein shakes, logging, accountability visits, or all of the above. Shame is not "
         "treatment \u2014 curiosity, planning, accountability, and repetition work better."),
    ]
    for title, txt in rules:
        story.append(KeepTogether([
            Paragraph(title, ST["golden_rule"]),
            Paragraph(txt, ST["golden_body"]),
        ]))

    # ── SECTION 1: NUTRITION FOUNDATION ─────────────────────
    story.append(CondPageBreak(2.5 * inch))
    story.append(KeepTogether([
        section("Section 1 \u2014 Nutrition Foundation"),
        body("No single perfect diet works for everyone. The strongest long-term pattern "
             "for many patients is a <b>Mediterranean-style approach</b>: protein-forward "
             "meals, produce, fiber, legumes, olive oil, nuts, seeds, and whole-food "
             "carbohydrate choices in portions that fit the target calorie range."),
    ]))

    story.append(KeepTogether([
        sub("Practical Starting Targets"),
        table_simple(
            ["Target", "Practical Starting Point", "Why It Matters"],
            [
                ["Calories", "When weight loss is safe, your care team may suggest a modest deficit \u2014 often about "
                             "500\u2013750 calories a day", "Adjusted for your body size, age, activity, medical conditions, "
                             "and cancer treatment. During cancer treatment the goal may instead be weight maintenance. "
                             "Avoid very-low-calorie plans unless they are medically supervised"],
                ["Protein", "Your protein goal depends on your body size, age, kidney health, activity, and cancer "
                            "treatment. Ask your clinician or dietitian for a daily gram goal",
                            "Spread protein across the day when you can"],
                ["Fluids", "Drink enough to avoid dehydration unless your care team has given you a fluid limit",
                           "Ask for a personal daily goal if you have kidney, heart, or liver disease, or if cancer "
                           "treatment affects eating or drinking"],
            ],
            col_widths=[1.1*inch, 2.8*inch, 2.8*inch],
        ),
    ]))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("If You Can Only Change a Few Things"),
        bullet("Build meals around <b>protein first</b>, then add vegetables or fruit, then add carbs and fats intentionally"),
        bullet("Minimize liquid calories, routine alcohol calories, and unplanned grazing"),
    ]))
    story.append(bullet("Keep ultra-processed snack foods out of the default environment when possible"))
    story.append(bullet("Use a plate or bowl on purpose instead of eating from the package"))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Mediterranean Pattern in Plain English"),
        bullet("Protein each meal: fish, poultry, eggs, Greek yogurt, cottage cheese, tofu, tempeh, beans, lentils"),
        bullet("High-fiber plant foods most days: vegetables, fruit, legumes, and whole grains"),
    ]))
    story.append(bullet("Fats that help: olive oil, nuts, seeds, avocado"))
    story.append(bullet("Limit sugar-sweetened beverages, routine desserts, large restaurant portions, and heavily processed snack foods"))
    story.append(spacer(6))
    story.append(callout("<b>Practical protein note:</b> Many patients do better when they spread "
                          "protein across the day rather than saving most of it for dinner."))

    # ── SECTION 2: MEAL STRUCTURE ───────────────────────────
    story.append(CondPageBreak(2.5 * inch))
    story.append(KeepTogether([
        section("Section 2 \u2014 Meal Structure, Shakes &amp; Behavior Tools"),
        body("<b>Structure is treatment.</b> A good obesity plan reduces decision fatigue. "
             "That may mean planned meals, meal-prep, protein shakes, meal replacements, "
             "logging, accountability visits, or all of the above."),
    ]))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Protein Shakes &amp; Meal Replacements"),
        bullet("They are tools, not failures and not gimmicks"),
        bullet("Best use: replacing a meal or snack <b>intentionally</b>, not adding liquid calories on top of the same intake"),
    ]))
    story.append(bullet("Higher-protein products are usually more useful for satiety and lean-mass preservation"))
    story.append(bullet("Especially useful when mornings are chaotic, appetite is low, or patients need structure to stop repeated impulsive eating"))
    story.append(spacer(6))
    story.append(table_simple(
        ["Helpful Use", "Less Helpful Use"],
        [
            ["Breakfast replacement when mornings are rushed", "Using a shake and then still eating a full second breakfast"],
            ["Planned post-workout protein", "Using shakes as uncounted liquid calories"],
            ["Short-term structured meal-replacement phase with follow-up", "Very-low-calorie plans without supervision"],
        ],
        col_widths=[3.35*inch, 3.35*inch],
    ))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Stress, Mood &amp; Emotional Eating"),
        bullet("Stress, grief, depression, anxiety, trauma, and food insecurity all affect weight-management success"),
        bullet("Ask directly about binge eating, night eating, and reward-driven eating"),
    ]))
    story.append(bullet("SMART goals, self-monitoring, stimulus control, and relapse planning still matter"))
    story.append(bullet("Useful question: <i>What feeling is the food trying to solve right now?</i>"))
    story.append(spacer(6))
    story.append(callout("<b>Behavior-change pearl:</b> Shame is not treatment. Curiosity, planning, "
                          "accountability, and repetition work better."))

    # ── SECTION 3: SLEEP, STRESS, PHYSICAL ACTIVITY ─────────
    story.append(CondPageBreak(2.5 * inch))
    story.append(KeepTogether([
        section("Section 3 \u2014 Sleep, Stress &amp; Physical Activity"),
        body("Sleep, stress, and movement are not side topics. They directly affect "
             "appetite, insulin resistance, fatigue, body composition, blood pressure, "
             "and the durability of weight loss."),
    ]))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Sleep"),
        bullet("Most adults need <b>7 or more hours of sleep</b> per night"),
        bullet("Poor sleep increases hunger, cravings, fatigue, and insulin resistance"),
    ]))
    story.append(bullet("Ask about snoring, witnessed apneas, dry mouth, morning headaches, nocturia, and daytime sleepiness"))
    story.append(bullet("Untreated obstructive sleep apnea makes long-term weight management harder"))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Physical Activity"),
        table_simple(
            ["Type", "Starting Goal", "Practical Note"],
            [
                ["Aerobic activity", "Build toward 150+ min/week moderate activity", "Walking counts. Consistency matters more than intensity at the beginning."],
                ["Strength training", "2 or more sessions/week", "Essential for lean-mass preservation and body composition."],
                ["Daily movement", "Reduce long sedentary stretches", "Steps, stairs, short walks after meals, and standing breaks all help."],
                ["HIIT", "Optional", "Use only after a base is built and if joints, conditioning, and symptoms allow."],
            ],
            col_widths=[1.25*inch, 2.0*inch, 3.45*inch],
            col_alignments=[None, "CENTER", None],
        ),
    ]))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Stress Management"),
        bullet("Stress is a common driver of cravings, emotional eating, and poor sleep"),
        bullet("The goal is not to eliminate stress. The goal is to stop stress from repeatedly dictating food choices"),
    ]))
    story.append(bullet("Common tools: planned walks, therapy, mindfulness, journaling, support groups, resistance training, and tighter evening structure"))

    # ── SECTION 4: MEDICATIONS ──────────────────────────────
    story.append(CondPageBreak(2.5 * inch))
    story.append(KeepTogether([
        section("Section 4 \u2014 When Medication Should Enter the Plan"),
        body("Medication is not a shortcut and not a last resort. It is appropriate when "
             "biology keeps overpowering a solid plan or when the complication burden is "
             "high enough that lifestyle therapy alone is unlikely to reach the needed "
             "degree of weight loss."),
    ]))
    story.append(spacer(6))
    story.append(bullet("A common threshold is BMI 30 or higher, or 27 or higher with a weight-related complication"))
    story.append(bullet("If effective and tolerated, medication is usually continued long term"))
    story.append(bullet("FDA-approved obesity medications and indications are preferred when possible"))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Current Incretin Options"),
        table_simple(
            ["Medication", "How It\u2019s Taken", "Typical Result", "Most Important Cautions"],
            [
                ["Wegovy (semaglutide)",
                 "Weekly injection or daily tablet. A 7.2 mg weekly dose is available for selected adults",
                 "Varies by form and dose",
                 "Nausea, vomiting, constipation, diarrhea, gallbladder disease, pancreatitis, dehydration-related "
                 "kidney injury, low blood sugar with insulin or sulfonylureas, thyroid C-cell precautions, and rare "
                 "sudden painless vision loss (NAION). Tablet: take on an empty stomach with no more than 4 oz water, "
                 "then wait at least 30 minutes before food, drinks, or other pills; ask about monitoring thyroid "
                 "hormone (levothyroxine) or narrow-margin oral medicines"],
                ["Zepbound (tirzepatide)",
                 "Weekly injection",
                 "Varies by dose",
                 "Same class GI, gallbladder, pancreatitis, kidney, thyroid C-cell, and rare sudden vision-change "
                 "precautions; birth-control pill interaction for 4 weeks after starting and after each dose "
                 "increase; pregnancy planning required"],
                ["Foundayo (orforglipron)",
                 "Daily pill (no food or water timing restriction)",
                 "Varies by dose",
                 "Nausea, constipation, diarrhea, vomiting, reflux, pancreatitis, gallbladder problems, "
                 "dehydration-related kidney injury, low blood sugar with insulin or sulfonylureas, thyroid C-cell "
                 "precautions, rare sudden vision-change precautions, serious allergic reactions, and drug interactions. "
                 "Do not combine with another GLP-1 medicine"],
                ["Glemway (cagrilintide + semaglutide)",
                 "Weekly injection",
                 "Varies by dose",
                 "FDA-approved December 17, 2026 as the first dual GLP-1 and amylin receptor agonist combination for "
                 "weight reduction and long-term maintenance. Because it was newly approved, ask your care team about "
                 "availability and whether it fits your plan. Shares GLP-1 class GI, gallbladder, pancreatitis, kidney, "
                 "low blood sugar (with insulin/sulfonylureas), thyroid C-cell, and rare sudden vision-change "
                 "precautions; do not combine with another GLP-1 medicine"],
            ],
            col_widths=[1.35*inch, 1.05*inch, 1.2*inch, 3.1*inch],
            col_alignments=[None, "CENTER", "CENTER", None],
        ),
    ]))
    story.append(spacer(6))

    # Aspiration safety box
    story.append(alert_box(
        "<b>Before Surgery, Anesthesia, or Deep Sedation</b><br/><br/>"
        "Tell your surgical, anesthesia, or endoscopy team early:<br/>"
        "&bull; Which GLP-1 or dual-agonist medicine you take<br/>"
        "&bull; When you took your last dose and whether your dose recently increased<br/>"
        "&bull; Whether you have nausea, vomiting, bloating, severe fullness, or severe constipation<br/><br/>"
        "Do not stop the medicine on your own. Current multisociety guidance is individualized \u2014 not a single "
        "universal 1-week hold rule. Your procedure team will tell you whether to continue it, follow a clear-liquid "
        "prep, or temporarily hold a dose."
    ))
    story.append(spacer(6))

    story.append(alert_box(
        "Do not use a GLP-1 medicine if you or a close family member has had medullary thyroid cancer, "
        "or if you have multiple endocrine neoplasia type 2. Do not combine two GLP-1 medicines.<br/><br/>"
        "<b>Diabetes medicines:</b> if you use insulin or a sulfonylurea, your dose may need to be reduced "
        "to prevent low blood sugar."))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Weight Treatment and Your Cancer"),
        body("Weight treatment can improve metabolic health, function, and quality of life. It has "
             "<b>not</b> been proven that a GLP-1 medicine lowers cancer recurrence or improves the chance "
             "of cure. Do not change cancer treatment based on weight-loss claims."),
        body("Weight-loss medicines can worsen nausea, reflux, constipation, diarrhea, early fullness, and "
             "dehydration. These symptoms may overlap with cancer treatment side effects. Contact both teams "
             "before increasing the dose if you are having trouble eating or drinking, receiving abdominal or "
             "pelvic treatment, recovering from surgery, or taking medicines that can cause low blood sugar."),
    ]))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Other Options Still Matter"),
        table_simple(
            ["Medication", "Best Fit", "Main Avoid / Caution Points"],
            [
                ["Qsymia (phentermine/topiramate ER)", "When appetite and grazing are major issues and stimulant/teratogenicity concerns are low", "Contraindicated in pregnancy (can cause birth defects: negative pregnancy test required before starting and monthly, reliable birth control, dispensed only through a REMS safety program), glaucoma, hyperthyroidism, MAOI use within 14 days, or hypersensitivity. Use caution with kidney stones, heart disease, uncontrolled blood pressure, or insomnia"],
                ["Contrave (naltrexone/bupropion ER)", "When cravings or reward-driven eating are prominent and incretins are not a fit", "Contraindicated in seizure disorder, uncontrolled HTN, chronic opioid use, anorexia/bulimia, or abrupt alcohol/sedative withdrawal. Tell every cancer, pain, surgery, and emergency clinician you take it: naltrexone blocks opioid pain, cough, and anti-diarrhea medicines; trying to overcome the block can cause fatal overdose, and opioid sensitivity may rise after stopping"],
                ["Saxenda (liraglutide)", "When weekly GLP-1 products are not available or patient has prior liraglutide success", "Same class GI, gallbladder, pancreatitis, thyroid C-cell, and rare sudden vision-change precautions"],
                ["Orlistat", "Limited modern role", "Modest benefit; often causes oily stools, urgency, gas, and leakage, "
                                                     "and can reduce absorption of vitamins A, D, E, and K. FDA added a "
                                                     "warning in June 2026 about rare kidney stones and kidney injury — ask "
                                                     "your clinician first if you have kidney disease or a history of stones"],
                ["Setmelanotide (IMCIVREE)", "Bardet-Biedl syndrome, POMC/PCSK1/LEPR deficiency, or acquired hypothalamic obesity (ages 4 and older)", "Not a general obesity medication; reserved for specific genetic or acquired syndromes with confirmed diagnosis"],
            ],
            col_widths=[1.65*inch, 2.55*inch, 2.50*inch],
        ),
    ]))

    # ── SECTION 5: MEDICATION SAFETY ────────────────────────
    story.append(CondPageBreak(2.5 * inch))
    story.append(KeepTogether([
        section("Section 5 \u2014 Medication Safety &amp; Side Effects"),
        body("Nausea, early fullness, constipation, diarrhea, and reflux are <b>common</b> with GLP-1 "
             "and dual-agonist medicines and often improve with slower eating, smaller meals, hydration, "
             "and careful titration. <b>Rare serious risks</b> \u2014 including pancreatitis, gallbladder "
             "disease, dehydration-related kidney injury, severe allergic reactions, and sudden painless "
             "vision loss (NAION) \u2014 require urgent medical evaluation (see Section 8)."),
    ]))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Common Early Effects"),
        bullet("Nausea, early fullness, constipation, diarrhea, reflux, and reduced appetite"),
        bullet("Practical response: protein first, smaller portions, slow eating, hydration, and early constipation management"),
    ]))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Pregnancy &amp; Contraception"),
        bullet("Weight-loss medications are <b>not used during pregnancy</b>"),
        bullet("Semaglutide should be stopped at least <b>2 months</b> before a planned pregnancy"),
    ]))
    story.append(bullet("Tirzepatide and orforglipron can reduce oral contraceptive effectiveness \u2014 use backup contraception for <b>4 weeks</b> (tirzepatide) or <b>30 days</b> (orforglipron) after starting and after each dose escalation"))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Drug Interactions (Orforglipron/Foundayo)"),
        bullet("Foundayo may affect how some oral medicines are absorbed (including oral cancer therapies). "
               "<b>Ask your prescriber and pharmacist</b> to review all prescription medicines, over-the-counter "
               "medicines, and supplements before starting it and whenever your cancer medicines change"),
        bullet("<b>Simvastatin restriction:</b> do not exceed simvastatin 20 mg/day while on orforglipron"),
        bullet("<b>CYP3A4 interactions:</b> medicines that strongly affect CYP3A4 can alter Foundayo levels or "
               "interact with other oral medicines \u2014 ask your prescriber and pharmacist to check every medication"),
    ]))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Cancer-Relevant Note"),
        body("For patients with prior brain tumor, traumatic brain injury, or cranial "
             "irradiation, <b>hypothalamic obesity</b> should remain on the differential."),
    ]))

    # ── SECTION 6: SURGERY, INSURANCE, ACCESS ───────────────
    story.append(CondPageBreak(2.5 * inch))
    story.append(KeepTogether([
        section("Section 6 \u2014 Surgery, Insurance &amp; Access"),
        sub("When to Refer for Surgery or Endoscopy"),
        bullet("Bariatric surgery remains the most effective and durable treatment for obesity"),
    ]))
    story.append(bullet("Per 2022 ASMBS/IFSO guidelines: surgery is recommended for BMI 35 or higher regardless of comorbidity, and should be considered for BMI 30\u201334.9 with metabolic disease"))
    story.append(bullet("Surgery can also be considered starting at BMI 30 or higher when nonsurgical methods have not achieved substantial or durable benefit"))
    story.append(bullet("Endoscopic options can help selected patients who want something between medication and surgery"))
    story.append(bullet("A surgery referral is not a commitment to surgery. It opens an informed discussion."))
    story.append(spacer(6))

    story.append(KeepTogether([
        sub("Insurance &amp; Manufacturer Support"),
        table_simple(
            ["Program", "What to Expect Right Now"],
            [
                ["Manufacturer programs", "Novo Nordisk (NovoCare) and Lilly (LillyDirect) run savings and support programs that can help with benefits investigation, prior authorization, and appeals. Terms change often — check current eligibility before each new prescription or refill."],
                ["Medicare", "Coverage changed July 1, 2026. Some people with Medicare Part D may qualify for certain GLP-1 medicines through the temporary Medicare GLP-1 Bridge, which runs through December 31, 2027 and currently uses a $50 copay. Eligibility and prior authorization rules apply."],
            ],
            col_widths=[1.7*inch, 5.0*inch],
        ),
    ]))
    story.append(spacer(6))
    story.append(bullet("Ask your care team or pharmacy to check Medicare\u2019s live coverage rules before starting or refilling; the GLP-1 Bridge is temporary and its rules may change"))
    story.append(bullet("Prior authorization usually requires your care team to document BMI criteria, weight-related complications, prior lifestyle steps, and why lower-cost options are not appropriate"))
    story.append(bullet("Savings programs change often; every prescription still needs a real-time coverage check"))
    story.append(bullet("Use an FDA-approved medicine from a licensed pharmacy whenever possible. Compounded GLP-1 products "
                        "are not FDA-approved or reviewed for safety, effectiveness, or quality. Use one only when your "
                        "clinician identifies a patient-specific need an approved product cannot meet, and only from a "
                        "properly licensed pharmacy"))
    story.append(bullet("Do not buy products labeled \u201cfor research use,\u201d products from an unidentified pharmacy, or "
                        "compounded semaglutide made with semaglutide sodium or semaglutide acetate"))

    # ── SECTION 7: ACTION PLAN ──────────────────────────────
    story.append(CondPageBreak(2.5 * inch))
    story.append(KeepTogether([
        section("Section 7 \u2014 Your Practical Action Plan"),
        bold("Start with the smallest set of actions you can actually sustain."),
        spacer(6),
        numbered(1, "<b>Know your starting point.</b> Weight, waist, and the health target that matters most."),
        numbered(2, "<b>If weight loss is safe for you right now, create a calorie deficit you can live with</b> \u2014 not just tolerate briefly."),
        numbered(3, "<b>Hit the protein target your care team set for you</b>, spread across meals."),
    ]))
    story.append(numbered(4, "<b>Make sleep part of the treatment plan.</b> Aim for 7+ hours and ask about a sleep apnea evaluation if symptoms fit."))
    story.append(numbered(5, "<b>Move your body.</b> Build toward 150 min/week aerobic + 2 or more strength sessions. "
                             "Ask for an individualized plan if you have bone metastases, recent surgery, severe "
                             "anemia, low platelets, dizziness, neuropathy, heart or lung symptoms, or a high fall "
                             "risk \u2014 start below the general target and build gradually."))
    story.append(numbered(6, "<b>Use structure.</b> Shakes, meal replacements, logging, and accountability if they help."))
    story.append(numbered(7, "<b>Add medication or surgery referral</b> when needed weight loss exceeds what lifestyle alone is likely to achieve."))
    story.append(numbered(8, "<b>Follow up early</b> and adjust instead of waiting for regain."))
    story.append(spacer(6))
    story.append(callout("<b>Bottom line:</b> The best obesity plan is not the most intense one. "
                          "It is the one that matches your biology, your complication burden, "
                          "and what you can realistically sustain."))

    # ── RED FLAGS ──────────────────────────────────────────────
    story.append(CondPageBreak(3.0 * inch))
    story.append(KeepTogether([
        section("Section 8 \u2014 Red Flags: When to Call Us"),
        bold("Use this table to decide whether to call 911, go to the ER now, or call your care team the same day:"),
        spacer(4),
    ]))

    red_flags = [
        ["Chest pain, severe trouble breathing, fainting, or signs of a severe allergic reaction (face/throat swelling)",
         "Life-threatening heart, lung, or allergic emergency",
         "Call 911"],
        ["Severe weakness, confusion, or loss of consciousness from possible low blood sugar",
         "Severe hypoglycemia can be life-threatening",
         "Call 911"],
        ["Suicidal thoughts or immediate risk of self-harm",
         "Needs urgent help no matter which medicine you take",
         "Call 911 for immediate danger; call or text 988"],
        ["Sudden vision loss, blurred or missing vision, or faded colors, often in one eye (FDA GLP-1 warning, November 2026)",
         "Possible rare optic nerve injury (NAION); tell clinicians you take a GLP-1 medicine",
         "Go to ER / urgent eye care now"],
        ["Severe or persistent abdominal pain, especially with vomiting",
         "Possible pancreatitis or gallbladder emergency",
         "Go to ER now"],
        ["Persistent vomiting with inability to keep fluids down, or severe dehydration (very little urine, fainting, racing heartbeat)",
         "Risk of acute kidney injury and severe dehydration",
         "Go to ER now"],
        ["Swollen or distended abdomen with vomiting or inability to pass stool or gas",
         "Possible bowel obstruction",
         "Go to ER now"],
        ["Yellow skin or eyes, dark urine, or right-upper-abdominal pain (without severe distress)",
         "Possible gallbladder or liver problem (go to ER if severe pain or high fever)",
         "Call clinic same day"],
        ["Fever of 100.4\u00b0F (38.0\u00b0C) or higher",
         "Possible infection; if you are on chemotherapy with possible low white blood cells or shaking chills, go to the ER now",
         "Call clinic same day (ER if on chemo / chills)"],
        ["Pregnancy while taking a weight-loss medicine",
         "Weight-loss medicines are stopped during pregnancy",
         "Call clinic same day"],
        ["Unplanned weight loss, new weakness, dizziness, or continued loss when your team wants you to maintain weight",
         "Risk of malnutrition or muscle loss",
         "Call clinic same day"],
        ["Constipation, reflux, diarrhea, nausea, or difficulty reaching protein/fluid goals that does not improve",
         "May need dose hold, adjustment, or symptom support",
         "Call clinic within 1\u20132 days"],
    ]
    rf_table = Table(
        [[Paragraph("Symptom", ST["red_flag_header"]),
          Paragraph("Why It Matters", ST["red_flag_header"]),
          Paragraph("Action", ST["red_flag_header"])]] +
        [[Paragraph(s, ST["table_cell_bold"]),
          Paragraph(w, ST["table_cell"]),
          Paragraph(a, ST["table_cell_bold"])]
         for s, w, a in red_flags],
        colWidths=[2.35*inch, 2.65*inch, 1.70*inch],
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

    # ── RECOMMENDED PRODUCTS ───────────────────────────────────
    story.append(CondPageBreak(2.5 * inch))
    story.append(KeepTogether([
        section("Recommended Products"),
        body("Below are commonly recommended products for supporting your weight-management "
             "plan. These are suggestions, not endorsements \u2014 equivalent brands work fine. "
             "Dietary supplements are not weight-loss therapy (VA/DoD 2025 suggests against "
             "nutraceuticals for clinically meaningful weight management)."),
    ]))
    story.append(spacer(4))

    products = [
        ["Protein",    "Ready-to-drink protein shake",   "Look for about 20\u201330 g protein, modest added sugar, and a calorie amount that fits its intended use. More protein is not automatically better \u2014 ask first if you have kidney disease"],
        ["Protein",    "Plant-based protein shake",      "An option if you avoid dairy"],
        ["Calorie\nDensity", "High-calorie nutrition drink", "May be appropriate for unintentional weight loss, poor intake, swallowing problems, or recovery from surgery. Use with guidance from your oncology team or dietitian. Usually not part of an intentional weight-loss plan"],
        ["Kitchen",    "Food scale",                     "Optional. It can help some people learn portions, but it is not required. Stop detailed tracking and speak with your care team if it increases anxiety or disordered eating"],
        ["Kitchen",    "Meal prep containers (set)",     "Glass or BPA-free, portion-sized"],
        ["Exercise",   "Resistance bands (set)",         "Home strength training, portable"],
        ["Tracking",   "Food logging app (free tier)",   "Tracking is optional. Do not count calories, weigh food, or weigh yourself often if these trigger binge eating, restriction, purging, severe anxiety, or obsessive behavior"],
        ["GI Relief",  "Osmotic laxative (OTC)",         "Ask your care team which product and how often"],
        ["GI Relief",  "Ginger chews / ginger tea",      "May help mild nausea for some people, but evidence specific to GLP-1 side effects is limited. Contact your team if nausea interferes with eating or drinking"],
        ["Supplement", "Vitamins",                       "Do not start supplements solely for weight loss. Ask your care team based on your diet, labs, conditions, and prior surgery. After bariatric surgery, follow the procedure-specific lifelong vitamin and laboratory plan from your bariatric team"],
    ]
    prod_table = Table(
        [[Paragraph("Category", ST["table_header"]),
          Paragraph("Product Type", ST["table_header"]),
          Paragraph("Notes", ST["table_header"])]] +
        [[Paragraph(cat, ST["table_cell_bold"]),
          Paragraph(prod, ST["table_cell"]),
          Paragraph(note, ST["table_cell"])]
         for cat, prod, note in products],
        colWidths=[1.15*inch, 1.9*inch, 3.65*inch],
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
        ("ALIGN",       (2, 1), (2, -1), "CENTER"),
    ]))
    story.append(prod_table)
    story.append(spacer(6))
    story.append(callout("<b>Prescriptions</b> (GLP-1 medications, phentermine, etc.) will be provided by your care team. "
                          "<b>Savings programs</b> (NovoCare, Lilly) should be checked at every refill \u2014 terms change frequently."))

    # ── SELECTED SOURCES + CONTACT INFO + CLOSING ───────────
    _src_origin = (
        "local Bloom Health obesity materials"
        if cfg.get("institution") == DEFAULTS["institution"]
        else "clinical obesity medicine materials"
    )
    closing_block = [
        spacer(8),
        sub("Selected Source Families"),
        body(f"This guide was built from {_src_origin}, the 2025 VA/DoD "
             "obesity guideline, current FDA labeling for obesity medications including Wegovy, "
             "Zepbound, Foundayo, and Glemway (reviewed December 2026), 2022 ASMBS/IFSO bariatric "
             "surgery guidelines, CDC sleep and physical-activity guidance, and NHLBI calorie-deficit education."),
        section("Important Contact Information"),
        spacer(4),
    ]
    contact_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("locations"):
        contact_parts.append(esc(cfg["locations"]))
    if contact_parts:
        closing_block.append(sub(" \u2014 ".join(contact_parts)))
    if cfg.get("address_1"):
        closing_block.append(body(esc(cfg["address_1"])))
    if cfg.get("address_2"):
        closing_block.append(body(esc(cfg["address_2"])))
    if cfg.get("phone"):
        closing_block.append(bold(f"Phone: {esc(cfg['phone'])}"))
    else:
        closing_block.append(bold("Your care team phone: ___________________________"))
    closing_block.append(spacer(4))
    closing_block.append(bold("Life-threatening emergency: Call 911.  |  Mental health crisis: Call or text 988."))
    closing_block.append(spacer(10))
    closing_block.append(hr())
    sig_lines = []
    if cfg.get("doctor_name"):
        sig_lines.append(f"<b>{esc(cfg['doctor_name'])}</b>")
    if cfg.get("specialty"):
        sig_lines.append(esc(cfg["specialty"]))
    _loc_parts = [esc(cfg["institution"])] if cfg.get("institution") else []
    if cfg.get("locations"):
        _loc_parts.append(esc(cfg["locations"]))
    elif cfg.get("tagline"):
        _loc_parts.append(esc(cfg["tagline"]))
    if _loc_parts:
        sig_lines.append(" \u2014 ".join(_loc_parts))
    sig_lines.append(f"Document Version {esc(cfg['version'])}  |  {esc(cfg['version_date'])}")
    closing_block.append(Paragraph("<br/>".join(sig_lines),
                                   ParagraphStyle("closing", parent=ST["body"],
                                                  alignment=TA_CENTER, fontSize=9, leading=13,
                                                  textColor=GRAY_MED)))
    story.append(KeepTogether(closing_block))

    # Patient journal appendix
    story.append(PageBreak())
    story.extend(build_journal_story(journal_config_for_guide("obesity")))

    # ── BUILD ───────────────────────────────────────────────
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T + 16,   # room for header
        bottomMargin=MARGIN_B,
        title="Obesity Medicine \u2014 Supportive Care Guide",
        author=cfg["doctor_name"],
        subject="Patient Supportive Care Guide",
    )

    def on_first_page(c, doc):
        """Draw the cover page background."""
        c.saveState()
        c.setFillColor(NAVY)
        c.rect(0, PAGE_H * 0.35, PAGE_W, PAGE_H * 0.65, fill=True, stroke=False)
        c.setFillColor(TEAL)
        c.rect(0, 0, PAGE_W, PAGE_H * 0.35, fill=True, stroke=False)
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
    parser = argparse.ArgumentParser(description="Generate Obesity Medicine Supportive Care Guide PDF")
    parser.add_argument("-o", "--output", default="Obesity_Medicine_Supportive_Care_Guide.pdf")
    parser.add_argument("--patient", default="", help="Patient name (blank = generic)")
    parser.add_argument("--doctor", default=DEFAULTS["doctor_name"])
    parser.add_argument("--institution", default=DEFAULTS["institution"])
    parser.add_argument("--locations", default=DEFAULTS["locations"])
    parser.add_argument("--phone", default=DEFAULTS["phone"])
    parser.add_argument("--tagline", default=None)
    args = parser.parse_args()

    cfg = {
           "patient_name": args.patient,
           "doctor_name": args.doctor,
           "institution": args.institution,
           "locations": args.locations,
           "phone": args.phone}
    if args.tagline is not None:
        cfg["tagline"] = args.tagline

    path = build_guide(args.output, cfg)
    print(f"Generated: {path}")
