
from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

INPUT_PATH = Path("docs/ANALYST_GUIDE.md")
OUTPUT_PATH = Path("docs/analyst_guide.pdf")


def clean_text(text):
    """Convert common Markdown formatting into PDF-friendly text."""
    text = text.strip()
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")
    text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.*?)\*", r"<i>\1</i>", text)
    text = re.sub(r"`(.*?)`", r"<font name='Courier'>\1</font>", text)
    return text


def add_page_number(canvas, document):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawCentredString(
        A4[0] / 2,
        12 * mm,
        f"Page {document.page}",
    )
    canvas.restoreState()


def generate_pdf():
    if not INPUT_PATH.exists():
        raise FileNotFoundError(INPUT_PATH)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="GuideTitle",
            parent=styles["Title"],
            fontSize=20,
            leading=26,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#1F4E78"),
            spaceAfter=12,
        )
    )

    styles.add(
        ParagraphStyle(
            name="GuideHeading",
            parent=styles["Heading2"],
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#1F4E78"),
            spaceBefore=12,
            spaceAfter=7,
        )
    )

    styles.add(
        ParagraphStyle(
            name="GuideBody",
            parent=styles["BodyText"],
            fontSize=9,
            leading=13,
            spaceAfter=5,
        )
    )

    styles.add(
        ParagraphStyle(
            name="GuideSmall",
            parent=styles["BodyText"],
            fontSize=8,
            leading=11,
        )
    )

    lines = INPUT_PATH.read_text(encoding="utf-8").splitlines()

    story = []
    table_rows = []
    in_code = False
    code_lines = []

    def flush_table():
        nonlocal table_rows

        if not table_rows:
            return

        cleaned_rows = []

        for row in table_rows:
            cells = [
                cell.strip()
                for cell in row.strip().strip("|").split("|")
            ]

            if all(
                re.fullmatch(r":?-+:?", cell)
                for cell in cells
            ):
                continue

            cleaned_rows.append(
                [
                    Paragraph(clean_text(cell), styles["GuideSmall"])
                    for cell in cells
                ]
            )

        if cleaned_rows:
            table = Table(
                cleaned_rows,
                repeatRows=1,
                hAlign="LEFT",
            )

            table.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0),
                     colors.HexColor("#1F4E78")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                     [colors.white, colors.HexColor("#EAF2F8")]),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ])
            )

            story.append(table)
            story.append(Spacer(1, 8))

        table_rows = []

    for line in lines:
        stripped = line.strip()

        if stripped.startswith("```"):
            flush_table()

            if in_code:
                code_text = "<br/>".join(
                    clean_text(item) for item in code_lines
                )
                story.append(
                    Paragraph(
                        code_text,
                        styles["Code"],
                    )
                )
                story.append(Spacer(1, 7))
                code_lines = []
                in_code = False
            else:
                in_code = True

            continue

        if in_code:
            code_lines.append(line)
            continue

        if stripped.startswith("|"):
            table_rows.append(stripped)
            continue

        flush_table()

        if not stripped:
            story.append(Spacer(1, 4))
            continue

        if stripped == "---":
            story.append(Spacer(1, 8))
            continue

        if stripped.startswith("# "):
            story.append(
                Paragraph(clean_text(stripped[2:]), styles["GuideTitle"])
            )

        elif stripped.startswith("## "):
            story.append(
                Paragraph(clean_text(stripped[3:]), styles["GuideHeading"])
            )

        elif stripped.startswith("### "):
            story.append(
                Paragraph(clean_text(stripped[4:]), styles["Heading3"])
            )

        elif stripped.startswith("- "):
            story.append(
                Paragraph(
                    "&#8226; " + clean_text(stripped[2:]),
                    styles["GuideBody"],
                )
            )

        elif re.match(r"^\d+\.\s", stripped):
            story.append(
                Paragraph(clean_text(stripped), styles["GuideBody"])
            )

        else:
            story.append(
                Paragraph(clean_text(stripped), styles["GuideBody"])
            )

    flush_table()

    if in_code and code_lines:
        story.append(
            Paragraph(
                "<br/>".join(clean_text(item) for item in code_lines),
                styles["Code"],
            )
        )

    document = SimpleDocTemplate(
        str(OUTPUT_PATH),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title="N100 Financial Intelligence - Analyst Guide",
        author="N100 Financial Intelligence Platform",
    )

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    print("ANALYST GUIDE PDF GENERATED")
    print("File:", OUTPUT_PATH.resolve())
    print("Size:", OUTPUT_PATH.stat().st_size, "bytes")


if __name__ == "__main__":
    generate_pdf()
