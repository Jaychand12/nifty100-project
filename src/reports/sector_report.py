
from pathlib import Path
import sqlite3

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

DB_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("output/sector_reports")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_sector_data():
    conn = sqlite3.connect(DB_PATH)

    query = """
        SELECT
            c.id AS company_id,
            c.company_name,
            s.broad_sector,
            p.year,
            p.sales,
            p.operating_profit,
            p.net_profit
        FROM companies c
        LEFT JOIN sectors s
            ON c.id = s.company_id
        LEFT JOIN profitandloss p
            ON c.id = p.company_id
    """

    df = pd.read_sql_query(query, conn)
    conn.close()

    return df


def style_table(table):
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#1F4E78")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.white, colors.HexColor("#EAF2F8")]),
            ]
        )
    )

    return table


def generate_sector_report(sector_name, sector_df):
    styles = getSampleStyleSheet()

    safe_name = "".join(
        char if char.isalnum() else "_"
        for char in sector_name
    )

    pdf_path = OUTPUT_DIR / f"{safe_name}_sector_report.pdf"

    document = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=40,
        bottomMargin=40,
    )

    story = []

    story.append(
        Paragraph(
            f"<b>{sector_name}</b>",
            styles["Title"],
        )
    )

    story.append(
        Paragraph("Sector Financial Intelligence Report",
                  styles["Normal"])
    )

    story.append(Spacer(1, 15))

    latest = (
        sector_df.sort_values("year")
        .groupby("company_id")
        .tail(1)
    )

    company_count = latest["company_id"].nunique()

    total_sales = latest["sales"].sum()
    total_profit = latest["net_profit"].sum()

    operating_margin = (
        latest["operating_profit"].sum() / total_sales * 100
        if total_sales else None
    )

    story.append(
        Paragraph("Sector Overview", styles["Heading2"])
    )

    overview = [
        ["Metric", "Value"],
        ["Companies", str(company_count)],
        ["Latest Revenue Total", f"{total_sales:,.2f}"],
        ["Latest Net Profit Total", f"{total_profit:,.2f}"],
        [
            "Aggregate Operating Margin",
            f"{operating_margin:.2f}%"
            if operating_margin is not None
            else "N/A",
        ],
    ]

    table = Table(overview, colWidths=[250, 200])
    story.append(style_table(table))
    story.append(Spacer(1, 15))

    story.append(
        Paragraph("Company Financial Comparison",
                  styles["Heading2"])
    )

    comparison = [
        [
            "Company",
            "Revenue",
            "Operating Profit",
            "Net Profit",
        ]
    ]

    latest = latest.sort_values("sales", ascending=False)

    for _, row in latest.iterrows():
        comparison.append(
            [
                str(row["company_name"])[:35],
                f"{row['sales']:,.2f}"
                if pd.notna(row["sales"]) else "N/A",
                f"{row['operating_profit']:,.2f}"
                if pd.notna(row["operating_profit"]) else "N/A",
                f"{row['net_profit']:,.2f}"
                if pd.notna(row["net_profit"]) else "N/A",
            ]
        )

    table = Table(
        comparison,
        colWidths=[180, 90, 100, 90],
        repeatRows=1,
    )

    story.append(style_table(table))

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "This report summarizes available company financial "
            "data within the sector. Aggregates may be affected "
            "by differences in reporting periods and company scale.",
            styles["Italic"],
        )
    )

    document.build(story)

    print("Sector report generated:", pdf_path.resolve())

    return pdf_path


def generate_utilities_report():
    df = load_sector_data()

    utilities_df = df[
        df["broad_sector"].eq("Energy")
        & df["company_id"].isin([
            "ADANIENSOL",
            "ADANIPOWER",
            "JSWENERGY",
            "NHPC",
            "NTPC",
            "TATAPOWER",
        ])
    ].copy()

    if utilities_df.empty:
        raise ValueError(
            "No Power & Utilities companies found."
        )

    generate_sector_report(
        "Utilities",
        utilities_df,
    )

    print(
        "Utilities report generated for",
        utilities_df["company_id"].nunique(),
        "companies.",
    )

def generate_all_sector_reports():
    df = load_sector_data()

    df = df.dropna(subset=["broad_sector"])

    success = 0
    failed = []

    for sector_name, sector_df in df.groupby("broad_sector"):
        try:
            generate_sector_report(sector_name, sector_df)
            success += 1
        except Exception as error:
            failed.append((sector_name, str(error)))

    print("\nSector report generation completed")
    print("Successful:", success)
    print("Failed:", len(failed))

    if failed:
        for sector_name, error in failed:
            print(sector_name, "->", error)


if __name__ == "__main__":
    generate_all_sector_reports()
    generate_utilities_report()
