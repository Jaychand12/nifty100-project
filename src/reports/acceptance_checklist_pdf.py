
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
)

INPUT_PATH = Path("docs/acceptance_checklist.md")
OUTPUT_PATH = Path("docs/acceptance_checklist.pdf")


def clean_text(text):
    text = text.strip()
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")
    text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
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
            name="ChecklistTitle",
            parent=styles["Title"],
            fontSize=19,
            leading=24,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#1F4E78"),
            spaceAfter=12,
        )
    )

    styles.add(
        ParagraphStyle(
            name="ChecklistHeading",
            parent=styles["Heading2"],
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#1F4E78"),
            spaceBefore=12,
            spaceAfter=6,
        )
    )

    styles.add(
        ParagraphStyle(
            name="ChecklistBody",
            parent=styles["BodyText"],
            fontSize=9,
            leading=13,
            spaceAfter=5,
    )
    )

    story = []

    lines = INPUT_PATH.read_text(
        encoding="utf-8"
    ).splitlines()

    for line in lines:
        text = line.strip()

        if not text or text == "---":
            story.append(Spacer(1, 5))
            continue

        if text.startswith("# "):
            story.append(
                Paragraph(
                    clean_text(text[2:]),
                    styles["ChecklistTitle"],
                )
            )

        elif text.startswith("## "):
            story.append(
                Paragraph(
                    clean_text(text[3:]),
                    styles["ChecklistHeading"],
                )
            )

        elif text.startswith("- [ ]"):
            item = text[5:].strip()
            story.append(
                Paragraph(
                    "&#9744; " + clean_text(item),
                    styles["ChecklistBody"],
                )
            )

        else:
            story.append(
                Paragraph(
                    clean_text(text),
                    styles["ChecklistBody"],
                )
            )

    document = SimpleDocTemplate(
        str(OUTPUT_PATH),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title="N100 Project Acceptance Checklist",
        author="N100 Financial Intelligence Platform",
    )

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    print("ACCEPTANCE CHECKLIST PDF GENERATED")
    print("File:", OUTPUT_PATH.resolve())
    print("Size:", OUTPUT_PATH.stat().st_size, "bytes")


if __name__ == "__main__":
    generate_pdf()
