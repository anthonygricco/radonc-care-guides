#!/usr/bin/env python3
"""
Reusable patient journal pages for radiation oncology supportive care guides.

These pages are designed to be appended to the back of the existing ReportLab
PDF guides, while also working as a standalone preview artifact.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Flowable, HRFlowable, PageBreak, Paragraph, Spacer, Table, TableStyle


# Design tokens from the supportive care guide generators.
NAVY = HexColor("#1B2A4A")
TEAL = HexColor("#1A7A6D")
TEAL_LIGHT = HexColor("#E6F5F2")
GOLD = HexColor("#D4A843")
GRAY_DARK = HexColor("#333333")
GRAY_MED = HexColor("#666666")
GRAY_LIGHT = HexColor("#F5F5F5")
LINE_GRAY = HexColor("#CCCCCC")
WHITE = white

PAGE_W, PAGE_H = letter
MARGIN_L = 0.85 * inch
MARGIN_R = 0.85 * inch
MARGIN_T = 0.75 * inch
MARGIN_B = 0.85 * inch
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R


@dataclass
class JournalConfig:
    """Small amount of guide-specific text for the journal section."""

    title: str = "My Treatment Journal"
    subtitle: str = "A place to notice patterns, remember questions, and track what helps."
    focus_symptoms: list[str] = field(
        default_factory=lambda: [
            "Pain or discomfort",
            "Energy / fatigue",
            "Eating and drinking",
            "Sleep",
            "Mood / stress",
            "Skin or treatment area",
        ]
    )


def make_journal_styles() -> dict[str, ParagraphStyle]:
    """Return paragraph styles matching the guide visual language."""
    styles: dict[str, ParagraphStyle] = {}
    styles["section_title"] = ParagraphStyle(
        "journal_section_title",
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=24,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=8,
    )
    styles["subsection"] = ParagraphStyle(
        "journal_subsection",
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=TEAL,
        spaceBefore=12,
        spaceAfter=4,
    )
    styles["body"] = ParagraphStyle(
        "journal_body",
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        textColor=GRAY_DARK,
        alignment=TA_JUSTIFY,
        spaceAfter=6,
    )
    styles["body_left"] = ParagraphStyle(
        "journal_body_left",
        parent=styles["body"],
        alignment=TA_LEFT,
    )
    styles["callout"] = ParagraphStyle(
        "journal_callout",
        fontName="Helvetica-Oblique",
        fontSize=10,
        leading=14,
        textColor=GRAY_MED,
        leftIndent=8,
        rightIndent=8,
        spaceBefore=4,
        spaceAfter=4,
    )
    styles["table_header"] = ParagraphStyle(
        "journal_table_header",
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12,
        textColor=WHITE,
        alignment=TA_CENTER,
    )
    styles["table_cell"] = ParagraphStyle(
        "journal_table_cell",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=GRAY_DARK,
        alignment=TA_LEFT,
    )
    styles["small"] = ParagraphStyle(
        "journal_small",
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=GRAY_MED,
        alignment=TA_LEFT,
    )
    styles["small_center"] = ParagraphStyle(
        "journal_small_center",
        parent=styles["small"],
        alignment=TA_CENTER,
    )
    return styles


ST = make_journal_styles()


FOCUS_SYMPTOMS_BY_GUIDE: dict[str, list[str]] = {
    "bladder": [
        "Urinary frequency",
        "Burning / urgency",
        "Blood in urine",
        "Bowel changes",
        "Fatigue",
        "Hydration",
    ],
    "brain-mets": [
        "Headache",
        "Nausea",
        "Steroid effects",
        "Seizure concerns",
        "Fatigue",
        "Memory / concentration",
    ],
    "breast": [
        "Skin reaction",
        "Breast tenderness",
        "Swelling",
        "Arm / shoulder motion",
        "Fatigue",
        "Mood / body image",
    ],
    "caregiver": [
        "Patient symptoms",
        "Medications / refills",
        "Eating / drinking",
        "Transportation / logistics",
        "Caregiver stress",
        "Questions for team",
    ],
    "cns": [
        "Headache",
        "Nausea",
        "Steroid effects",
        "Seizure concerns",
        "Fatigue",
        "Memory / concentration",
    ],
    "esophagus": [
        "Swallowing pain",
        "Trouble swallowing",
        "Nausea / reflux",
        "Eating and weight",
        "Hydration",
        "Fatigue",
    ],
    "gi": [
        "Diarrhea / bowel frequency",
        "Rectal or pelvic pain",
        "Skin irritation",
        "Bladder symptoms",
        "Eating and hydration",
        "Fatigue",
    ],
    "gyn": [
        "Diarrhea / bowel symptoms",
        "Bladder symptoms",
        "Vaginal or pelvic irritation",
        "Skin irritation",
        "Fatigue",
        "Hot flashes / mood",
    ],
    "hn": [
        "Mouth or throat soreness",
        "Swallowing",
        "Skin reaction",
        "Dry mouth / thick saliva",
        "Taste changes",
        "Fatigue",
    ],
    "immunotherapy": [
        "Cough / breathing",
        "Diarrhea",
        "Rash / skin",
        "Fatigue",
        "Fever",
        "New or unusual symptoms",
    ],
    "lung": [
        "Cough or breathing",
        "Swallowing / esophagus",
        "Chest discomfort",
        "Skin reaction",
        "Fatigue",
        "Fever or pneumonitis concerns",
    ],
    "lymphoma": [
        "Fatigue",
        "Skin or site soreness",
        "Swallowing / cough",
        "Fever / infection concern",
        "Fertility / hormones",
        "Mood / anxiety",
    ],
    "nutrition": [
        "Appetite",
        "Weight",
        "Protein intake",
        "Fluids",
        "Nausea / diarrhea",
        "Taste / swallowing",
    ],
    "obesity": [
        "Hunger / cravings",
        "Fullness / nausea",
        "Protein / fluids",
        "Movement",
        "Sleep",
        "Mood / stress",
    ],
    "palliative": [
        "Pain level",
        "Pain medicine timing",
        "Walking / function",
        "Sleep",
        "Constipation / nausea",
        "New weakness / numbness",
    ],
    "prostate": [
        "Urinary frequency",
        "Urgency / burning",
        "Bowel changes",
        "Fatigue",
        "Sexual function",
        "Hot flashes / ADT effects",
    ],
    "skin": [
        "Skin redness",
        "Peeling / open skin",
        "Drainage / crusting",
        "Pain / tenderness",
        "Cosmetics / healing",
        "Fatigue",
    ],
    "smoking-cessation": [
        "Cravings",
        "Triggers",
        "Nicotine replacement",
        "Mood / irritability",
        "Cough / breathing",
        "Wins / smoke-free days",
    ],
    "survivorship": [
        "Energy",
        "Mood / fear of recurrence",
        "Exercise",
        "Sleep",
        "Late effects",
        "Questions / goals",
    ],
    "upper-gi": [
        "Nausea / vomiting",
        "Appetite & weight",
        "Belly or back pain",
        "Stool / enzymes",
        "Fatigue / energy",
        "Jaundice / belly swelling",
    ],
}


def journal_config_for_guide(guide_key: str) -> JournalConfig:
    """Build a JournalConfig with guide-specific symptom prompts."""
    return JournalConfig(focus_symptoms=FOCUS_SYMPTOMS_BY_GUIDE.get(guide_key, JournalConfig().focus_symptoms))


def spacer(height: float = 6) -> Spacer:
    return Spacer(1, height)


def section(title: str) -> Paragraph:
    return Paragraph(title, ST["section_title"])


def sub(title: str) -> Paragraph:
    return Paragraph(title, ST["subsection"])


def body(text: str) -> Paragraph:
    return Paragraph(text, ST["body"])


def body_left(text: str) -> Paragraph:
    return Paragraph(text, ST["body_left"])


def callout(text: str) -> Table:
    table = Table([[Paragraph(text, ST["callout"])]], colWidths=[CONTENT_W])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), TEAL_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#BFDCD7")),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def hr() -> HRFlowable:
    return HRFlowable(width="100%", thickness=0.5, color=LINE_GRAY, spaceBefore=6, spaceAfter=10)


class LinedBox(Flowable):
    """A ruled writing box sized for handwritten notes."""

    def __init__(
        self,
        width: float = CONTENT_W,
        height: float = 2.0 * inch,
        line_gap: float = 0.32 * inch,
        label: str | None = None,
    ):
        super().__init__()
        self.width = width
        self.height = height
        self.line_gap = line_gap
        self.label = label

    def wrap(self, avail_width: float, avail_height: float) -> tuple[float, float]:
        return self.width, self.height

    def draw(self) -> None:
        canvas = self.canv
        canvas.saveState()
        canvas.setStrokeColor(LINE_GRAY)
        canvas.setLineWidth(0.5)
        canvas.setFillColor(WHITE)
        canvas.roundRect(0, 0, self.width, self.height, 5, fill=1, stroke=1)

        if self.label:
            canvas.setFillColor(GRAY_MED)
            canvas.setFont("Helvetica", 8)
            canvas.drawString(10, self.height - 16, self.label)
            first_line = self.height - 28
        else:
            first_line = self.height - 16

        canvas.setStrokeColor(HexColor("#D8D8D8"))
        y = first_line
        while y > 12:
            canvas.line(10, y, self.width - 10, y)
            y -= self.line_gap
        canvas.restoreState()


class CheckboxGrid(Flowable):
    """Compact handwritten checklist with drawn checkboxes."""

    def __init__(
        self,
        items: list[str],
        columns: int = 3,
        width: float = CONTENT_W,
        row_height: float = 0.36 * inch,
    ):
        super().__init__()
        self.items = items
        self.columns = columns
        self.width = width
        self.row_height = row_height
        self.rows = (len(items) + columns - 1) // columns
        self.height = self.rows * row_height

    def wrap(self, avail_width: float, avail_height: float) -> tuple[float, float]:
        return self.width, self.height

    def _lines_for_text(self, text: str, max_width: float) -> list[str]:
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            proposed = f"{current} {word}".strip()
            if stringWidth(proposed, "Helvetica", 8.8) <= max_width:
                current = proposed
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines[:2]

    def draw(self) -> None:
        canvas = self.canv
        canvas.saveState()
        col_width = self.width / self.columns

        canvas.setFillColor(GRAY_LIGHT)
        canvas.setStrokeColor(LINE_GRAY)
        canvas.setLineWidth(0.5)
        canvas.rect(0, 0, self.width, self.height, fill=1, stroke=1)

        canvas.setStrokeColor(HexColor("#E0E0E0"))
        for col in range(1, self.columns):
            x = col * col_width
            canvas.line(x, 0, x, self.height)
        for row in range(1, self.rows):
            y = row * self.row_height
            canvas.line(0, y, self.width, y)

        box_size = 8
        for index, item in enumerate(self.items):
            row = index // self.columns
            col = index % self.columns
            x0 = col * col_width
            y0 = self.height - (row + 1) * self.row_height
            box_x = x0 + 10
            box_y = y0 + (self.row_height - box_size) / 2 + 1

            canvas.setStrokeColor(TEAL)
            canvas.setLineWidth(0.8)
            canvas.rect(box_x, box_y, box_size, box_size, fill=0, stroke=1)

            canvas.setFillColor(GRAY_DARK)
            canvas.setFont("Helvetica", 8.8)
            text_x = box_x + box_size + 7
            text_width = col_width - (text_x - x0) - 8
            lines = self._lines_for_text(item, text_width)
            if len(lines) == 1:
                canvas.drawString(text_x, y0 + self.row_height / 2 - 3, lines[0])
            else:
                canvas.drawString(text_x, y0 + self.row_height / 2 + 3, lines[0])
                canvas.drawString(text_x, y0 + self.row_height / 2 - 8, lines[1])

        canvas.restoreState()


def _paragraph_table(
    header: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    row_height: float | None = None,
) -> Table:
    table_rows = [[Paragraph(cell, ST["table_header"]) for cell in header]]
    for row in rows:
        table_rows.append([Paragraph(cell, ST["table_cell"]) for cell in row])

    row_heights = None
    if row_height is not None:
        row_heights = [0.46 * inch] + [row_height] * len(rows)

    table = Table(table_rows, colWidths=col_widths, rowHeights=row_heights, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, LINE_GRAY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, GRAY_LIGHT]),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return table


def _page_one(config: JournalConfig) -> list:
    symptoms = [*config.focus_symptoms, "Other: ____________________"]
    tracker_rows = [
        ["Mon", "", "", "", "", ""],
        ["Tue", "", "", "", "", ""],
        ["Wed", "", "", "", "", ""],
        ["Thu", "", "", "", "", ""],
        ["Fri", "", "", "", "", ""],
        ["Sat", "", "", "", "", ""],
        ["Sun", "", "", "", "", ""],
    ]
    return [
        section(config.title),
        body(config.subtitle),
        callout(
            "You do not need to fill this out perfectly. Even a few notes can help you see patterns, "
            "remember what worked, and tell your care team what is actually happening at home. "
            "Never wait for your next visit to report urgent or worsening symptoms—call your care team or 911."
        ),
        spacer(8),
        sub("This Week"),
        LinedBox(height=0.64 * inch, label="Week of / goals / anything I especially want help with"),
        spacer(8),
        sub("Daily Check-In"),
        _paragraph_table(
            ["Day / Date", "Energy<br/>(0-10)", "Pain<br/>(0-10)", "Eating / Drinking", "Sleep", "Main note"],
            tracker_rows,
            [0.72 * inch, 0.72 * inch, 0.68 * inch, 1.2 * inch, 0.9 * inch, 2.45 * inch],
            row_height=0.46 * inch,
        ),
        spacer(7),
        sub("Symptoms I Want to Watch"),
        CheckboxGrid(symptoms, columns=3),
    ]


def _page_two() -> list:
    rows = [["", "", "", ""] for _ in range(7)]
    return [
        section("What I Tried / What Helped"),
        body(
            "Use this page to test small changes and keep track of what helps, what does not, "
            "and what you want to ask about next."
        ),
        spacer(8),
        _paragraph_table(
            ["Problem or symptom", "What I tried", "Did it help?", "Next step / question"],
            rows,
            [1.45 * inch, 2.05 * inch, 1.0 * inch, 2.2 * inch],
            row_height=0.72 * inch,
        ),
        spacer(12),
        callout(
            "Examples: taking prescribed pain medicine before meals, adjusting skin care timing, drinking earlier "
            "in the day, using a humidifier, adjusting fiber as your team advised, walking after treatment, or asking for a refill."
        ),
    ]


def _page_three() -> list:
    return [
        section("Questions for My Care Team"),
        body(
            "Bring this page to visits. Small questions are worth writing down, especially when treatment "
            "days start to run together."
        ),
        spacer(8),
        LinedBox(height=1.25 * inch, label="Symptoms or side effects I want to mention"),
        spacer(10),
        LinedBox(height=1.05 * inch, label="Medication, refill, or product questions"),
        spacer(10),
        LinedBox(height=1.05 * inch, label="Eating, drinking, bowel, bladder, skin, sleep, or activity questions"),
        spacer(10),
        LinedBox(height=1.05 * inch, label="Logistics: appointments, transportation, work, family, forms"),
        spacer(10),
        LinedBox(height=0.85 * inch, label="One thing I keep forgetting to ask"),
    ]


def _page_four() -> list:
    return [
        section("Free Notes"),
        body_left("Use this space for anything else: patterns, reminders, caregiver notes, or visit takeaways."),
        spacer(8),
        LinedBox(height=1.0 * inch, label="Visit takeaways / things to remember"),
        spacer(10),
        LinedBox(height=5.35 * inch, label="More notes"),
    ]


def build_journal_story(config: JournalConfig | None = None, include_page_breaks: bool = True) -> list:
    """Build the journal pages as ReportLab flowables."""
    config = config or JournalConfig()
    pages = [_page_one(config), _page_two(), _page_three(), _page_four()]
    story: list = []
    for index, page in enumerate(pages):
        story.extend(page)
        if include_page_breaks and index < len(pages) - 1:
            story.append(PageBreak())
    return story
