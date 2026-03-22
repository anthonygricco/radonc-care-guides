#!/usr/bin/env python3
"""
Esophageal Cancer Radiotherapy Supportive Care Guide — PDF Generator
Generates a polished, patient-facing PDF for esophageal cancer chemoRT.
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
NAVY      = HexColor('#1B2A4A')
TEAL      = HexColor('#1A7A6D')
TEAL_LIGHT= HexColor('#E6F5F2')
GOLD      = HexColor('#D4A843')
GRAY_DARK = HexColor('#333333')
GRAY_MED  = HexColor('#666666')
GRAY_LIGHT= HexColor('#F5F5F5')
RED_ALERT = HexColor('#C0392B')
WHITE     = white

PAGE_W, PAGE_H = letter
MARGIN_L = 0.85 * inch
MARGIN_R = 0.85 * inch
MARGIN_T = 0.75 * inch
MARGIN_B = 0.85 * inch


# ── Defaults (overridable) ─────────────────────────────────────
DEFAULTS = dict(
    doctor_name   = 'Anthony Ricco, MD',
    specialty     = 'Radiation Oncology',
    institution   = 'Main Line Health',
    locations     = 'Lankenau Medical Center & Riddle Hospital',
    phone         = '1.866.CALL.MLH (1.866.225.5654)',
    address_1     = '100 East Lancaster Ave · Rosengarten Bldg, Basement · Wynnewood, PA 19096',
    address_2     = '1078 West Baltimore Pike · Health Center 1, Ground Floor · Media, PA 19063',
    version       = '1.1',
    version_date  = 'March 2026',
    patient_name  = '',          # blank = generic guide
)


# ── Styles ─────────────────────────────────────────────────────
def make_styles():
    s = {}
    s['cover_title'] = ParagraphStyle(
        'cover_title', fontName='Helvetica-Bold', fontSize=28,
        leading=34, textColor=WHITE, alignment=TA_CENTER,
        spaceAfter=6,
    )
    s['cover_sub'] = ParagraphStyle(
        'cover_sub', fontName='Helvetica', fontSize=15,
        leading=20, textColor=HexColor('#D0E8E4'), alignment=TA_CENTER,
        spaceAfter=4,
    )
    s['cover_author'] = ParagraphStyle(
        'cover_author', fontName='Helvetica', fontSize=12,
        leading=16, textColor=HexColor('#B0C8C4'), alignment=TA_CENTER,
    )
    s['section_title'] = ParagraphStyle(
        'section_title', fontName='Helvetica-Bold', fontSize=18,
        leading=24, textColor=NAVY, spaceBefore=18, spaceAfter=8,
    )
    s['subsection'] = ParagraphStyle(
        'subsection', fontName='Helvetica-Bold', fontSize=13,
        leading=17, textColor=TEAL, spaceBefore=14, spaceAfter=4,
    )
    s['body'] = ParagraphStyle(
        'body', fontName='Helvetica', fontSize=10.5,
        leading=15, textColor=GRAY_DARK, alignment=TA_JUSTIFY,
        spaceAfter=6,
    )
    s['body_bold'] = ParagraphStyle(
        'body_bold', parent=s['body'], fontName='Helvetica-Bold',
    )
    s['bullet'] = ParagraphStyle(
        'bullet', parent=s['body'], leftIndent=18, bulletIndent=6,
        spaceBefore=2, spaceAfter=2,
    )
    s['numbered'] = ParagraphStyle(
        'numbered', parent=s['body'], leftIndent=22, bulletIndent=6,
        spaceBefore=2, spaceAfter=2,
    )
    s['callout'] = ParagraphStyle(
        'callout', fontName='Helvetica-Oblique', fontSize=10,
        leading=14, textColor=GRAY_MED, leftIndent=14,
        spaceBefore=4, spaceAfter=8,
    )
    s['golden_rule'] = ParagraphStyle(
        'golden_rule', fontName='Helvetica-Bold', fontSize=11,
        leading=15, textColor=NAVY, spaceBefore=6, spaceAfter=2,
    )
    s['golden_body'] = ParagraphStyle(
        'golden_body', fontName='Helvetica', fontSize=10.5,
        leading=15, textColor=GRAY_DARK, leftIndent=6,
        spaceAfter=8,
    )
    s['table_header'] = ParagraphStyle(
        'th', fontName='Helvetica-Bold', fontSize=10, leading=13,
        textColor=WHITE, alignment=TA_CENTER,
    )
    s['table_cell'] = ParagraphStyle(
        'tc', fontName='Helvetica', fontSize=9.5, leading=13,
        textColor=GRAY_DARK,
    )
    s['table_cell_bold'] = ParagraphStyle(
        'tcb', fontName='Helvetica-Bold', fontSize=9.5, leading=13,
        textColor=GRAY_DARK,
    )
    s['footer'] = ParagraphStyle(
        'footer', fontName='Helvetica', fontSize=8, textColor=GRAY_MED,
        alignment=TA_CENTER,
    )
    s['red_flag_header'] = ParagraphStyle(
        'rfh', fontName='Helvetica-Bold', fontSize=10, leading=13,
        textColor=WHITE,
    )
    return s

ST = make_styles()

# ── Helper builders ────────────────────────────────────────────
def hr():
    return HRFlowable(width='100%', thickness=0.5, color=HexColor('#CCCCCC'),
                       spaceBefore=6, spaceAfter=10)

def section(title):
    return Paragraph(title, ST['section_title'])

def sub(title):
    return Paragraph(title, ST['subsection'])

def body(text):
    return Paragraph(text, ST['body'])

def bold(text):
    return Paragraph(text, ST['body_bold'])

def bullet(text):
    return Paragraph(f'<bullet>&bull;</bullet> {text}', ST['bullet'])

def numbered(n, text):
    return Paragraph(f'<bullet>{n}.</bullet> {text}', ST['numbered'])

def callout(text):
    return Paragraph(text, ST['callout'])

def spacer(h=6):
    return Spacer(1, h)

def table_simple(header_row, data_rows, col_widths=None):
    """Build a styled table with navy header."""
    all_rows = [
        [Paragraph(c, ST['table_header']) for c in header_row]
    ] + [
        [Paragraph(c, ST['table_cell_bold'] if i == 0 else ST['table_cell'])
         for i, c in enumerate(row)]
        for row in data_rows
    ]
    t = Table(all_rows, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ('BACKGROUND',  (0, 0), (-1, 0), NAVY),
        ('TEXTCOLOR',   (0, 0), (-1, 0), WHITE),
        ('ALIGN',       (0, 0), (-1, 0), 'CENTER'),
        ('VALIGN',      (0, 0), (-1, -1), 'TOP'),
        ('FONTNAME',    (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE',    (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING',(0, 0),(-1, 0), 8),
        ('TOPPADDING',  (0, 0), (-1, 0), 8),
        ('GRID',        (0, 0), (-1, -1), 0.5, HexColor('#CCCCCC')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, GRAY_LIGHT]),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING',(0, 0), (-1, -1), 8),
        ('TOPPADDING',  (0, 1), (-1, -1), 6),
        ('BOTTOMPADDING',(0, 1),(-1, -1), 6),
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
        self.setFont('Helvetica', 8)
        self.setFillColor(GRAY_MED)
        self.drawString(MARGIN_L, PAGE_H - MARGIN_T + 18,
                        'Esophageal Radiotherapy \u2014 Supportive Care Guide')
        self.drawRightString(PAGE_W - MARGIN_R, PAGE_H - MARGIN_T + 18,
                             self.cfg['doctor_name'])
        # footer
        self.setFont('Helvetica', 8)
        self.setFillColor(GRAY_MED)
        self.drawCentredString(PAGE_W / 2, MARGIN_B - 20, f'Page {page_num - 1}')
        self.restoreState()


# ── Document builder ───────────────────────────────────────────
def build_guide(output_path: str, cfg: dict | None = None):
    cfg = {**DEFAULTS, **(cfg or {})}
    story: list = []

    # ── COVER PAGE ──────────────────────────────────────────
    story.append(Spacer(1, 1.4 * inch))
    story.append(Paragraph('YOUR TREATMENT', ST['cover_title']))
    story.append(Paragraph('TOOLKIT', ST['cover_title']))
    story.append(spacer(10))
    story.append(Paragraph('Esophageal Cancer Radiotherapy', ST['cover_sub']))
    story.append(Paragraph('Supportive Care Guide', ST['cover_sub']))
    story.append(spacer(30))

    if cfg['patient_name']:
        patient = cfg['patient_name']
        story.append(Paragraph(f'Prepared for: <b>{patient}</b>',
                                ST['cover_author']))
        story.append(spacer(8))

    story.append(Paragraph(cfg['doctor_name'], ST['cover_author']))
    story.append(Paragraph(cfg['specialty'], ST['cover_author']))
    inst = cfg['institution']
    locs = cfg.get('locations', '')
    story.append(Paragraph(f'{inst}' + (f' \u2014 {locs}' if locs else ''), ST['cover_author']))
    story.append(spacer(40))
    version = cfg['version']
    version_date = cfg['version_date']
    story.append(Paragraph(f'Version {version}  |  {version_date}', ST['cover_author']))
    story.append(Paragraph('Evidence-based protocols from NCCN guidelines, ASTRO, '
                            'and esophageal cancer clinical trials',
                            ParagraphStyle('ev', parent=ST['cover_author'], fontSize=9, leading=13)))
    story.append(PageBreak())

    # ── WELCOME ─────────────────────────────────────────────
    story.append(section('Welcome to Your Treatment'))
    opening = ('You are about to start a challenging but survivable journey. '
               'Esophageal cancer radiotherapy lasts 5\u20136 weeks and combines <b>concurrent chemotherapy</b> '
               'with radiation. The most common side effect is <b>dysphagia</b> (difficulty swallowing) '
               'caused by radiation-induced swelling and pain in your esophagus.')
    story.append(body(opening))
    story.append(body('This guide contains evidence-based protocols we use to keep you eating, drinking, '
                      'and hydrated through treatment. <b>Read it. Follow it. Ask questions.</b>'))
    story.append(spacer(6))

    # Timeline table
    story.append(sub('The Treatment Timeline'))
    timeline_data = [
        ['The Setup',    '1\u20132',         'Minimal symptoms. Start all preventive routines NOW.'],
        ['The Ramp Up',  '3\u20134',         'Throat soreness begins. Swallowing becomes harder.'],
        ['The Peak',     '5\u20136',         'Pain and dysphagia are strongest. Tube feeding may be needed.'],
        ['The Recovery', '2\u20138 post-RT', 'Swallowing gradually improves. Can take weeks to months.'],
    ]
    story.append(table_simple(
        ['Phase', 'Weeks', 'What to Expect'],
        timeline_data,
        col_widths=[1.4*inch, 1.0*inch, 4.3*inch],
    ))
    story.append(spacer(10))

    # ── GOLDEN RULES ────────────────────────────────────────
    story.append(section('The Golden Rules'))

    rules = [
        ('1. Swallowing is Everything',
         'Food must get down. If it won\u2019t, modify the texture. If soft foods don\u2019t work, '
         'use liquid protein shakes. If you can\u2019t swallow shakes, use your feeding tube. '
         'The goal is <b>nutrition</b> \u2014 by whatever means necessary.'),
        ('2. Protein is Repair',
         'You need 1.2\u20131.5 grams of protein per kilogram of body weight daily to repair radiation damage. '
         'Protein shakes, eggs, Greek yogurt, and fish are your medicine right now.'),
        ('3. Hydrate or Be Hospitalized',
         'Dysphagia plus chemotherapy dehydration is the #1 reason esophageal cancer patients end up in the ER. '
         'Drink 8\u201312 cups of fluid minimum. If on cisplatin, aim for 3 liters daily.'),
        ('4. Report Weight Loss Early',
         'Weigh yourself weekly. <b>Losing 5+ pounds in one week</b> means call us immediately. '
         'Small interventions early prevent malnutrition and hospital stays.'),
    ]
    for title, txt in rules:
        story.append(Paragraph(title, ST['golden_rule']))
        story.append(Paragraph(txt, ST['golden_body']))

    # ── SECTION 1: SWALLOWING & DYSPHAGIA ────────────────────
    story.append(section('Section 1 \u2014 Swallowing & Esophagitis (THE KEY SECTION)'))
    story.append(callout('Dysphagia (difficulty swallowing) is the dominant side effect of esophageal '
                          'radiotherapy and peaks at weeks 4\u20136. Understanding progression and the '
                          'texture ladder is critical to staying nourished.'))

    story.append(sub('When Does Swallowing Get Difficult?'))
    story.append(body('<b>Timeline:</b> Most patients notice swallowing difficulties starting in weeks 2\u20133. '
                      'Pain and dysphagia peak in weeks 4\u20136, then gradually improve over 2\u20136 weeks post-RT. '
                      'Full return to normal eating can take months.'))

    story.append(sub('Dysphagia Progression: Know Your Level'))
    dysphagia_data = [
        ['Mild',      'Foods feel like they stick.\nMinor discomfort.',
         'Switch to soft/moist foods. Adequate oral intake.'],
        ['Moderate',  'Pain with swallowing.\nNeed pain meds to eat.',
         'Pain relief required. Liquid supplements. Oral intake + tube.'],
        ['Severe',    'Cannot swallow solids.\nPain even with liquids.',
         'Liquids only. Feeding tube for most nutrition.'],
    ]
    story.append(table_simple(
        ['Level', 'Symptoms', 'Response'],
        dysphagia_data,
        col_widths=[1.0*inch, 1.8*inch, 3.9*inch],
    ))
    story.append(spacer(6))

    story.append(sub('The Texture Ladder: Your Eating Guide'))
    story.append(body('As swallowing gets harder, move down this ladder. Your goal is to stay as high as possible, '
                      'but drop down when pain forces you to.'))
    texture_data = [
        ['Normal foods', 'Weeks 1\u20132',    'Most regular foods. Be careful with dry/crunchy items.'],
        ['Soft foods',   'Weeks 2\u20134',    'Mashed potatoes, scrambled eggs, yogurt, pudding, '
                                             'oatmeal, soft pasta, canned fruit.'],
        ['Puree/thick liquids', 'Weeks 4\u20136', 'Blended soups, smoothies, applesauce, '
                                                 'hummus, mashed banana, pudding.'],
        ['Liquids only', 'Peak RT',           'Protein shakes (Boost VHC), broth, juice, water. '
                                             'Often paired with feeding tube.'],
    ]
    story.append(table_simple(
        ['Texture Type', 'Typical Weeks', 'Examples'],
        texture_data,
        col_widths=[1.3*inch, 1.2*inch, 3.2*inch],
    ))
    story.append(spacer(6))

    story.append(sub('Foods to AVOID'))
    story.append(body('These are texture risks that worsen dysphagia:'))
    story.append(bullet('Dry: Bread, crackers, cereal, cookies'))
    story.append(bullet('Tough: Steak, chicken breast (unless shredded), nuts, seeds'))
    story.append(bullet('Crunchy: Chips, carrots, apples (uncooked)'))
    story.append(bullet('Very hot or very cold: Can increase pain'))
    story.append(bullet('Spicy: Irritates the esophagus'))
    story.append(bullet('Acidic: Citrus, tomatoes, vinegar'))
    story.append(spacer(4))

    story.append(sub('Swallowing Tricks (High-Yield)'))
    story.append(bullet('<b>Take small bites.</b> Dime-sized amounts. Chew thoroughly (20+ chews).'))
    story.append(bullet('<b>Sip water between bites.</b> Keeps the path slippery.'))
    story.append(bullet('<b>Use sauces and gravies.</b> Coat every bite. Dry proteins are enemies.'))
    story.append(bullet('<b>Eat sitting upright.</b> Gravity helps food go down.'))
    story.append(bullet('<b>Tilt your chin down while swallowing.</b> Protects your airway.'))
    story.append(bullet('<b>Eat during your best time of day.</b> Often the morning. Don\u2019t force evening meals '
                        'if pain is peak.'))
    story.append(bullet('<b>Pain medications should be timed.</b> Take them 15\u201330 minutes before meals.'))

    # ── SECTION 2: PAIN MANAGEMENT ──────────────────────────
    story.append(section('Section 2 \u2014 Pain Management for Swallowing'))
    story.append(callout('Pain is the gatekeeper of dysphagia. Uncontrolled pain means you skip meals, '
                          'lose weight, and get dehydrated. Pain control is an investment in your nutrition.'))

    story.append(sub('The Pain Ladder'))
    pain_data = [
        ['Mild\n(Weeks 1\u20132)',  'Throat soreness\nNo pain with swallowing yet',
         'Tylenol 500\u20131000 mg every 6 hours, scheduled (not as needed).'],
        ['Moderate\n(Weeks 3\u20135)', 'Pain with swallowing\nLimits food intake',
         'Magic Mouthwash (swish before meals). Gabapentin at bedtime. '
         'Consider topical pain patches.'],
        ['Severe\n(Weeks 5\u20137)',  'Cannot swallow solids\nPain even with liquids\nHigh aspiration risk',
         'Opioid pain meds (liquid forms available). Fentanyl patch for continuous control. '
         'Call us \u2014 do not suffer.'],
    ]
    story.append(table_simple(
        ['Level', 'Symptoms', 'Treatment'],
        pain_data,
        col_widths=[1.1*inch, 1.6*inch, 4.0*inch],
    ))
    story.append(spacer(4))

    story.append(bold('Key Pain Management Principles:'))
    story.append(bullet('<b>Stay ahead of pain.</b> Take medications on a schedule. Chasing pain is harder '
                        'than preventing it.'))
    story.append(bullet('<b>Time it around meals.</b> Take pain meds 15\u201330 minutes before eating so you '
                        'can actually get food down.'))
    story.append(bullet('<b>Report pain honestly.</b> We adjust your regimen at every visit.'))

    story.append(sub('The \u201cPoor Man\u2019s Magic Mouthwash\u201d for Esophageal Pain'))
    story.append(body('If you cannot get a compounded Magic Mouthwash, this simple recipe works:'))
    story.append(bold('Recipe (equal parts):'))
    story.append(bullet('<b>Viscous Lidocaine 2%</b> (prescription) \u2014 numbs throat and esophagus'))
    story.append(bullet('<b>Mylanta or Maalox</b> (over-the-counter) \u2014 coats and soothes'))
    story.append(spacer(2))
    story.append(body('<b>How to use:</b> Mix equal amounts (e.g., 5 mL each). Swish for 1\u20132 minutes '
                      'to coat the sore areas. <b>For esophageal patients, it is OK to swallow</b> (unlike H&N). '
                      'Use 15\u201330 minutes before meals, up to 4\u20136 times daily.'))

    story.append(sub('Acid Reflux Management (Esophagus-Specific)'))
    story.append(body('Radiation causes reflux in many patients. Acid on damaged tissue = severe pain.'))
    story.append(bullet('<b>PPI (Omeprazole or Pantoprazole):</b> Take daily, not just when symptomatic.'))
    story.append(bullet('<b>Eat upright, sit for 30+ minutes after meals.</b> Gravity helps.'))
    story.append(bullet('<b>No eating within 3 hours of bedtime.</b>'))
    story.append(bullet('<b>Elevate head of bed 30\u00b0.</b> Use a wedge pillow or bed risers.'))
    story.append(bullet('<b>Avoid trigger foods:</b> Chocolate, mint, caffeine, citrus, tomato, fried foods.'))

    story.append(sub('Constipation Warning'))
    story.append(body('If you take opioid pain medications, <b>you will become constipated.</b> '
                      'Start a stool softener (Colace) and gentle laxative (MiraLAX/Senna) the same day '
                      'you start opioids. Do not wait until you are already constipated.'))

    # ── SECTION 3: FEEDING TUBE CARE ────────────────────────
    story.append(section('Section 3 \u2014 Feeding Tube Care (If Applicable)'))
    story.append(body('Many esophageal cancer patients receive a <b>J-tube</b> (jejunostomy) '
                      'or <b>G-tube</b> (gastrostomy) before or during treatment. '
                      'This is <b>NOT a failure</b> \u2014 it\u2019s insurance.'))
    story.append(callout('<b>Critical:</b> A feeding tube is a <i>supplement</i>, not a replacement for swallowing. '
                          'You MUST continue to sip water and attempt soft foods, even with a tube, to prevent '
                          'permanent loss of swallowing function.'))

    story.append(sub('Daily Tube Care'))
    story.append(numbered(1, '<b>Clean the site:</b> Wash around the tube with warm water and mild soap. '
                             'Check for redness, pus, or swelling.'))
    story.append(numbered(2, '<b>Flush the tube:</b> Flush with 30\u201360 mL of water before and after every feed, '
                             'and after every medication.'))
    story.append(numbered(3, '<b>Rotate the bumper:</b> Gently rotate the external bumper 360\u00b0 once daily '
                             'to prevent the tube from embedding in skin.'))
    story.append(numbered(4, '<b>Secure the tube:</b> Tape it to your abdomen to prevent pulling.'))

    story.append(sub('Feeding Tips'))
    story.append(bullet('Sit upright (at least 30\u00b0) during feeding and for 30\u201360 minutes after.'))
    story.append(bullet('Infuse formula slowly. Rushing causes cramping, nausea, diarrhea.'))
    story.append(bullet('Use only commercial formulas (Jevity, Osmolite, etc.). No blended food through the tube.'))
    story.append(bullet('<b>Keep swallowing:</b> Sip water several times daily, try soft foods. Tube is a bridge.'))

    story.append(sub('When to Call (Tube Emergencies)'))
    story.append(bullet('Tube falls out \u2014 <b>COME IN IMMEDIATELY</b> (hole closes within hours)'))
    story.append(bullet('Redness, pus, or foul odor at the site'))
    story.append(bullet('Persistent nausea, vomiting, or abdominal pain after feeds'))
    story.append(bullet('Tube is clogged and will not flush'))

    # ── SECTION 4: NUTRITION & HYDRATION ────────────────────
    story.append(section('Section 4 \u2014 Nutrition & Hydration (Esophageal-Specific)'))
    story.append(body('Dysphagia makes nutrition a <b>survival issue</b>, not just a health issue. '
                      'You must eat (or drink, or tube-feed) to survive treatment.'))

    story.append(sub('Protein Targets (CRITICAL)'))
    story.append(body('Aim for <b>1.2\u20131.5 grams per kilogram of body weight daily.</b>'))
    story.append(bullet('Example: 70 kg (154 lbs) person needs 84\u2013105 grams of protein daily.'))
    story.append(bullet('This is higher than non-cancer patients because of severe dysphagia complications.'))
    story.append(bullet('If you can\u2019t eat, drink protein shakes. If you can\u2019t drink, use the tube.'))

    story.append(sub('Calorie Targets'))
    story.append(body('Aim for <b>30 kcal/kg/day</b> (per ASPEN 2026 cancer nutrition guidelines). For a 70 kg person, that\u2019s approximately '
                      '1750\u20132100 calories daily. This prevents rapid weight loss and muscle wasting.'))

    story.append(sub('Weight Tracking (Weekly)'))
    story.append(body('<b>Weigh yourself weekly, same day/time/scale.</b> Write it down. '
                      'Losing <b>5+ pounds in one week</b> signals malnutrition \u2014 call us immediately. '
                      'Small interventions (more shakes, tube feeds, IV fluids) prevent hospital admission. Ask for a dietitian referral at the start of treatment, not just when problems arise.'))

    story.append(sub('Best Nutritional Supplements'))
    story.append(bullet('<b>Boost Very High Calorie (VHC):</b> 530 calories and 22g protein per 8 oz. '
                        'Best for rapid weight loss prevention. (~$55/27pk)'))
    story.append(bullet('<b>Ensure Max Protein:</b> 30g protein, only 150 calories, 1g sugar. '
                        'Best if weight stable but need protein. (~$28/12pk)'))
    story.append(bullet('<b>Kate Farms (plant-based):</b> 25g protein, high fiber. Alternative if soy-free. '
                        '(~$45/12pk)'))
    story.append(bullet('Drink cold or over ice to soothe the throat.'))

    story.append(sub('Hydration Goals'))
    story.append(bullet('<b>Baseline:</b> 8\u201312 cups of water daily. This is your FLOOR.'))
    story.append(bullet('<b>If on Cisplatin:</b> Aim for 3 liters (100 oz) daily to protect your kidneys.'))
    story.append(bullet('<b>If dehydrated (dark urine, dizziness):</b> Pedialyte or Gatorade for electrolytes.'))

    story.append(sub('Meal Prep Strategy (Do This BEFORE Treatment)'))
    story.append(callout('<b>Pro tip:</b> Spend 1\u20132 days before treatment starts batch-cooking and freezing '
                          'soft, high-protein foods. You will not feel like cooking during weeks 5\u20137.'))
    story.append(bullet('Soups (blended or chunky): broccoli cheddar, butternut squash, potato leek'))
    story.append(bullet('Smoothie packs: frozen berries + yogurt + protein powder (portion into freezer bags)'))
    story.append(bullet('Soft starches: cooked pasta, mashed potatoes, rice cereal'))
    story.append(bullet('Proteins: ground turkey cooked and frozen in portions, eggs, Greek yogurt cups'))

    story.append(callout('<b>Important:</b> Do NOT take herbal supplements, high-dose vitamins, or '
                          'antioxidant supplements during treatment without asking your care team. '
                          'A standard daily multivitamin is OK.'))

    # ── SECTION 5: NAUSEA MANAGEMENT ────────────────────────
    story.append(section('Section 5 \u2014 Nausea Management'))
    story.append(body('Most esophageal cancer patients receive concurrent chemotherapy (cisplatin/5-FU, '
                      'carboplatin/paclitaxel, or FOLFOX). Nausea is common and makes eating even harder.'))

    story.append(sub('Anti-Nausea Medications'))
    story.append(body('<b>Take anti-nausea meds ON SCHEDULE, not just when you feel sick.</b> '
                      'Prevention is easier than rescue.'))
    story.append(bullet('Ondansetron (Zofran): Often given on chemo days and the day after.'))
    story.append(bullet('Dexamethasone (steroid): Helps prevent delayed nausea (days 2\u20135 after chemo).'))
    story.append(bullet('Aprepitant (Emend): For cisplatin, strong prevention of delayed nausea.'))

    story.append(sub('What Helps (Non-Drug)'))
    story.append(bullet('Eat cold or room-temperature foods. Smell can trigger nausea.'))
    story.append(bullet('Small, frequent meals instead of large ones.'))
    story.append(bullet('Ginger tea or ginger chews.'))
    story.append(bullet('Avoid strong smells, greasy foods, and foods you ate during chemo.'))

    # ── SECTION 6: SKIN CARE ────────────────────────────────
    story.append(section('Section 6 \u2014 Skin Care'))
    story.append(body('Chest/esophageal skin radiation is less severe than head/neck, '
                      'but you still need a daily routine.'))

    story.append(sub('Daily Skin Care'))
    story.append(bullet('<b>Wash:</b> Lukewarm water with mild, fragrance-free soap (Dove Sensitive, Cetaphil). '
                        'Pat dry.'))
    story.append(bullet('<b>Moisturize:</b> Apply liberally 2\u20133 times daily. Aquaphor, CeraVe, or Eucerin.'))
    story.append(bullet('<b>Clothing:</b> Soft, loose cotton. Avoid tight bras or restrictive shirts.'))
    story.append(bullet('<b>Shaving:</b> Use electric shaver only, not manual razors.'))

    story.append(sub('When Skin Breaks Down'))
    story.append(body('If skin becomes raw, blistered, or weepy (usually weeks 4\u20136): '
                      'Tell your nurse immediately. We may prescribe silver sulfadiazine cream or hydrogel dressings.'))

    story.append(sub('Long-Term Sun Protection'))
    story.append(body('Your treated skin will be <b>permanently sun-sensitive.</b> '
                      'Use SPF 45+ sunscreen on the treated area for life.'))

    # ── SECTION 7: FATIGUE & EXERCISE ──────────────────────
    story.append(section('Section 7 \u2014 Fatigue & Exercise'))
    story.append(body('More than 80% of patients experience fatigue during esophageal radiotherapy. '
                      '<b>This is NOT laziness.</b>'))

    story.append(sub('What Helps'))
    story.append(numbered(1, '<b>Light exercise:</b> Walking 10\u201315 minutes daily, even if slow. '
                             'Reduces fatigue and improves appetite.'))
    story.append(numbered(2, '<b>Pacing:</b> Alternate activity with rest. Don\u2019t push through exhaustion.'))
    story.append(numbered(3, '<b>Sleep:</b> 8+ hours nightly. Elevate head if reflux is bad.'))
    story.append(numbered(4, '<b>Accept help:</b> Let family help with meals, errands, household chores.'))

    # ── SECTION 8: EMOTIONAL SUPPORT ────────────────────────
    story.append(section('Section 8 \u2014 Emotional Support'))
    story.append(body('Esophageal cancer is frightening. You cannot eat \u2014 the most basic human act. '
                      'Not being able to eat is profoundly isolating. Feeling anxious, angry, or overwhelmed '
                      'is <b>completely normal</b>, not weakness.'))

    story.append(bullet('<b>Talk to your nurse, social worker, or chaplain.</b> They are trained for this.'))
    story.append(bullet('<b>Support groups:</b> Esophageal Cancer Action Network (ECAN), CancerCare.'))
    story.append(bullet('<b>Mental health:</b> If anxiety/depression interferes with daily life, we can prescribe medication.'))
    story.append(bullet('<b>You are not radioactive.</b> It is safe to be close to family, partners, children, and pets.'))

    story.append(sub('For Caregivers & Family'))
    story.append(bullet('<b>Batch-cook and freeze meals before treatment starts.</b>'))
    story.append(bullet('<b>Help with meal prep.</b> Do not pressure eating \u2014 just make food available.'))
    story.append(bullet('<b>Attend appointments when possible.</b> Medical decisions are stressful.'))
    story.append(bullet('<b>Take care of yourself too.</b> Caregiver burnout is real.'))

    # ── SECTION 9: SURGERY AFTER CHEMO-RT ───────────────────
    story.append(section('Section 9 \u2014 If Having Surgery After Chemo-RT (Neoadjuvant Setting)'))
    story.append(body('Many esophageal cancer patients have concurrent chemoRT followed by esophagectomy (surgery). '
                      'The nutrition optimization you do <i>right now</i> will be critical for your surgical recovery.'))

    story.append(sub('Why Nutrition Matters Before Surgery'))
    story.append(bullet('Post-operative complications (infections, poor healing) are much higher in malnourished patients.'))
    story.append(bullet('You want to go into surgery <b>as well-nourished as possible.</b>'))
    story.append(bullet('The feeding tube placed before chemoRT becomes your lifeline during post-op recovery.'))

    story.append(sub('Timeline & Feeding Tube Weaning'))
    story.append(bullet('During chemoRT: Tube provides nutrition when swallowing is too painful.'))
    story.append(bullet('After chemoRT: Continue tube feeds while recovering from surgery.'))
    story.append(bullet('Post-op (weeks 2\u20134): Gradually transition back to oral intake with swallowing therapy.'))
    story.append(bullet('Long-term: May take 2\u20136 months to fully wean off the tube.'))

    story.append(body('Work closely with your surgical and nutritional teams to plan the post-op feeding strategy.'))

    # ── IMMUNOTHERAPY NOTE
    story.append(sub("Immunotherapy After Treatment (Nivolumab)"))
    story.append(body("For some patients who have surgery after chemoRT, your oncologist may recommend "
                      "<b>nivolumab (Opdivo)</b> as adjuvant immunotherapy. The CheckMate 577 trial showed "
                      "this can significantly delay cancer recurrence (disease-free survival benefit). "
                      "If prescribed, your team will monitor for immune-related side effects."))

    # ── RED FLAGS ───────────────────────────────────────────
    story.append(PageBreak())
    story.append(section('Section 10 \u2014 Red Flags: When to Call Us'))
    story.append(bold('Call us immediately if you experience any of the following:'))
    story.append(spacer(4))

    red_flags = [
        ['Fever over 100.4\u00b0F',             'May indicate infection requiring antibiotics'],
        ['Cannot swallow ANY liquids',  'EMERGENCY \u2014 come in now. Severe dehydration risk.'],
        ['Severe chest/esophageal pain', 'Multiple causes, needs immediate evaluation'],
        ['Coughing up blood',           'Needs immediate evaluation'],
        ['No urination for 8+ hours',   'Severe dehydration \u2014 may need IV fluids'],
        ['Vomiting blood or black stools', 'GI bleeding \u2014 EMERGENCY'],
        ['Weight loss >5 lbs in one week', 'Need immediate nutritional intervention'],
        ['Feeding tube falls out',      'Come in immediately (hole closes in hours)'],
        ['New shortness of breath',     'Possible aspiration or radiation pneumonitis'],
        ['Uncontrolled pain',           'Stronger medications available \u2014 call us'],
    ]
    rf_table = Table(
        [[Paragraph('Symptom', ST['red_flag_header']),
          Paragraph('Why It Matters', ST['red_flag_header'])]] +
        [[Paragraph(s, ST['table_cell_bold']), Paragraph(w, ST['table_cell'])]
         for s, w in red_flags],
        colWidths=[2.8*inch, 3.9*inch],
        repeatRows=1,
    )
    rf_table.setStyle(TableStyle([
        ('BACKGROUND',  (0, 0), (-1, 0), RED_ALERT),
        ('TEXTCOLOR',   (0, 0), (-1, 0), WHITE),
        ('GRID',        (0, 0), (-1, -1), 0.5, HexColor('#CCCCCC')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [HexColor('#FDF2F2'), WHITE]),
        ('VALIGN',      (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING',(0, 0), (-1, -1), 8),
        ('TOPPADDING',  (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING',(0, 0),(-1, -1), 6),
    ]))
    story.append(rf_table)

    # ── LONG-TERM FOLLOW-UP ─────────────────────────────────
    story.append(spacer(12))
    story.append(section('Section 11 \u2014 Long-Term Follow-Up'))
    story.append(callout('Treatment ending is not the end of your care. These are lifelong considerations.'))

    story.append(sub('Esophageal Stricture (Narrowing from Scar Tissue)'))
    story.append(body('Radiation causes scarring of the esophagus in some patients. If food begins sticking again '
                      'months after treatment, you may develop a stricture.'))
    story.append(bullet('Signs: Increasing difficulty swallowing even soft foods, regurgitation, chest pain.'))
    story.append(bullet('Treatment: Endoscopic dilation (gentle stretching of the narrowed area). '
                        'May need multiple procedures.'))

    story.append(sub('Swallowing Rehabilitation'))
    story.append(body('A speech-language pathologist can guide swallowing therapy to restore full function. '
                      'Therapy is most effective when started early post-RT.'))

    story.append(sub('Nutritional Recovery'))
    story.append(body('It may take weeks to months to return to normal eating. Be patient with your recovery. '
                      'Gradual advancement from liquids \u2192 puree \u2192 soft \u2192 normal foods works best.'))

    story.append(sub('Feeding Tube Weaning Protocol'))
    story.append(body('If you have a feeding tube, weaning is a gradual, supervised process. '
                      'The goal is to increase oral intake while decreasing tube feeds, typically over '
                      '4\u20138 weeks post-RT.'))

    story.append(sub('Cardiac Monitoring (If Needed)'))
    story.append(body('If your treatment field included the heart, we monitor cardiac function with '
                      'echocardiograms and troponin levels.'))

    story.append(sub('CT Surveillance'))
    story.append(body('You will have CT imaging at regular intervals to monitor for recurrence. '
                      'Your care team will schedule these.'))

    # ── RECOMMENDED PRODUCTS ───────────────────────────────
    story.append(section('Recommended Products'))
    story.append(body('Below are commonly recommended products. These are suggestions, not endorsements '
                      '\u2014 equivalent brands work fine.'))
    story.append(spacer(4))

    products = [
        ['Nutrition', 'Boost VHC (530 cal/8 oz)',      '~$55/27pk',
         'Highest calories, best for rapid weight loss'],
        ['Nutrition', 'Ensure Max Protein (30g)',       '~$28/12pk',
         'High protein, lower calories, 1g sugar'],
        ['Nutrition', 'Kate Farms (plant-based)',       '~$45/12pk',
         'Alternative if soy-free, high fiber'],
        ['Pain/Reflux', 'Mylanta or Maalox',           '~$10',
         'For Magic Mouthwash recipe'],
        ['Pain/Reflux', 'Omeprazole (PPI, OTC)',        '~$15/42ct',
         'For acid reflux prevention'],
        ['Swallowing', 'Magic Bullet blender',          '~$25',
         'Easy puree preparation'],
        ['Skin Care', 'Aquaphor Healing Ointment',      '~$12',
         'Gentle moisturizer for chest/neck'],
        ['Hydration', 'Pedialyte or electrolyte powder', '~$8\u201315',
         'Replaces fluids + electrolytes'],
        ['Comfort', 'Wedge pillow',                     '~$30',
         'Elevate head for reflux and comfort'],
    ]
    prod_table = Table(
        [[Paragraph('Category', ST['table_header']),
          Paragraph('Product', ST['table_header']),
          Paragraph('Cost', ST['table_header']),
          Paragraph('Notes', ST['table_header'])]] +
        [[Paragraph(cat, ST['table_cell_bold']),
          Paragraph(prod, ST['table_cell']),
          Paragraph(cost, ST['table_cell']),
          Paragraph(notes, ST['table_cell'])]
         for cat, prod, cost, notes in products],
        colWidths=[0.95*inch, 1.8*inch, 0.85*inch, 2.8*inch],
        repeatRows=1,
    )
    prod_table.setStyle(TableStyle([
        ('BACKGROUND',  (0, 0), (-1, 0), TEAL),
        ('TEXTCOLOR',   (0, 0), (-1, 0), WHITE),
        ('GRID',        (0, 0), (-1, -1), 0.5, HexColor('#CCCCCC')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, TEAL_LIGHT]),
        ('VALIGN',      (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING',(0, 0), (-1, -1), 8),
        ('TOPPADDING',  (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING',(0, 0),(-1, -1), 5),
    ]))
    story.append(prod_table)
    story.append(spacer(6))
    story.append(callout('Prescriptions (Viscous Lidocaine, PPI, Magic Mouthwash, pain medications) '
                          'will be sent to your pharmacy by your care team.'))

    # ── CONTACT INFO ────────────────────────────────────────
    story.append(section("Important Contact Information"))
    story.append(spacer(6))

    story.append(sub(f"{cfg['institution']} \u2014 {cfg['specialty']}"))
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
    doc_name = cfg['doctor_name']
    doc_spec = cfg['specialty']
    doc_inst = cfg['institution']
    doc_locs = cfg['locations']
    doc_ver = cfg['version']
    doc_date = cfg['version_date']
    story.append(Paragraph(f'<b>{doc_name}</b><br/>'
                            f'{doc_spec}<br/>'
                            f"" + (f'{doc_inst} \u2014 {doc_locs}<br/>' if doc_locs else f'{doc_inst}<br/>') +
                            f'Document Version {doc_ver}  |  {doc_date}',
                            ParagraphStyle('closing', parent=ST['body'],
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
        title='Esophageal Cancer Radiotherapy — Supportive Care Guide',
        author=cfg['doctor_name'],
        subject='Patient Supportive Care Guide',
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
if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Generate Esophageal Cancer Supportive Care Guide PDF')
    parser.add_argument('-o', '--output', default='Esophageal_Supportive_Care_Guide.pdf')
    parser.add_argument('--patient', default='', help='Patient name (blank = generic)')
    parser.add_argument('--doctor', default=DEFAULTS['doctor_name'])
    parser.add_argument('--institution', default=DEFAULTS['institution'])
    parser.add_argument('--locations', default=DEFAULTS['locations'])
    parser.add_argument('--phone', default=DEFAULTS['phone'])
    args = parser.parse_args()

    cfg = {**DEFAULTS,
           'patient_name': args.patient,
           'doctor_name': args.doctor,
           'institution': args.institution,
           'locations': args.locations,
           'phone': args.phone}

    path = build_guide(args.output, cfg)
    print(f'PDF generated: {path}')
