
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
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PDF_PATH = OUTPUT_DIR / "nifty100_portfolio_summary.pdf"


def load_data():
    conn = sqlite3.connect(DB_PATH)

    companies = pd.read_sql_query(
        """
        SELECT
            c.id AS company_id,
            c.company_name,
            s.broad_sector
        FROM companies c
        LEFT JOIN sectors s
            ON c.id = s.company_id
        """,
        conn,
    )

    pnl = pd.read_sql_query(
        """
        SELECT company_id, year, sales, operating_profit, net_profit
        FROM profitandloss
        """,
        conn,
    )

    conn.close()

    return companies, pnl


def build_latest_company_data(companies, pnl):
    pnl = pnl.sort_values("year")

    latest = (
        pnl.groupby("company_id", as_index=False)
        .tail(1)
        .copy()
    )

    data = companies.merge(
        latest,
        on="company_id",
        how="left",
    )

    return data


def create_table(data, widths=None):
    table = Table(
        data,
        colWidths=widths,
        repeatRows=1,
    )

    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#1F4E78")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.white, colors.HexColor("#EAF2F8")]),
            ]
        )
    )

    return table


def safe_number(value):
    if pd.isna(value):
        return 0.0
    return float(value)


def generate_portfolio_report():
    companies, pnl = load_data()

    data = build_latest_company_data(companies, pnl)

    styles = getSampleStyleSheet()

    document = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=40,
        bottomMargin=40,
    )

    story = []

    story.append(
        Paragraph(
            "NIFTY 100 FINANCIAL INTELLIGENCE",
            styles["Title"],
        )
    )

    story.append(
        Paragraph(
            "Portfolio Summary Report",
            styles["Heading2"],
        )
    )

    story.append(Spacer(1, 15))

    total_companies = companies["company_id"].nunique()
    sectors_count = companies["broad_sector"].nunique()

    total_sales = data["sales"].sum(min_count=1)
    total_profit = data["net_profit"].sum(min_count=1)

    overview = [
        ["Portfolio Metric", "Value"],
        ["Companies", str(total_companies)],
        ["Sectors", str(sectors_count)],
        [
            "Latest Available Revenue Total",
            f"{total_sales:,.2f}"
            if pd.notna(total_sales) else "N/A",
        ],
        [
            "Latest Available Net Profit Total",
            f"{total_profit:,.2f}"
            if pd.notna(total_profit) else "N/A",
        ],
    ]

    story.append(
        Paragraph("Portfolio Overview", styles["Heading2"])
    )

    story.append(create_table(overview, [260, 220]))
    story.append(Spacer(1, 18))

    # Sector company counts
    story.append(
        Paragraph("Sector Distribution", styles["Heading2"])
    )

    sector_counts = (
        companies.groupby("broad_sector")["company_id"]
        .nunique()
        .sort_values(ascending=False)
    )

    sector_table = [["Sector", "Companies"]]

    for sector, count in sector_counts.items():
        sector_table.append([str(sector), str(count)])

    story.append(create_table(sector_table, [350, 100]))
    story.append(Spacer(1, 18))

    # Top companies by revenue
    story.append(
        Paragraph("Top 10 Companies by Revenue",
                  styles["Heading2"])
    )

    top_revenue = data.sort_values(
        "sales",
        ascending=False,
        na_position="last",
    ).head(10)

    revenue_table = [
        ["Company", "Sector", "Revenue", "Net Profit"]
    ]

    for _, row in top_revenue.iterrows():
        revenue_table.append(
            [
                str(row["company_name"])[:30],
                str(row["broad_sector"])[:22],
                f"{row['sales']:,.2f}"
                if pd.notna(row["sales"]) else "N/A",
                f"{row['net_profit']:,.2f}"
                if pd.notna(row["net_profit"]) else "N/A",
            ]
        )

    story.append(
        create_table(
            revenue_table,
            [160, 120, 100, 100],
        )
    )

    story.append(Spacer(1, 18))

    # Top net profit companies
    story.append(
        Paragraph("Top 10 Companies by Net Profit",
                  styles["Heading2"])
    )

    top_profit = data.sort_values(
        "net_profit",
        ascending=False,
        na_position="last",
    ).head(10)

    profit_table = [
        ["Company", "Sector", "Net Profit"]
    ]

    for _, row in top_profit.iterrows():
        profit_table.append(
            [
                str(row["company_name"])[:35],
                str(row["broad_sector"])[:22],
                f"{row['net_profit']:,.2f}"
                if pd.notna(row["net_profit"]) else "N/A",
            ]
        )

    story.append(
        create_table(
            profit_table,
            [200, 150, 120],
        )
    )

    story.append(Spacer(1, 18))

    story.append(
        Paragraph(
            "Disclaimer: Aggregated company values may reflect "
            "different reporting periods. This report is for "
            "financial analysis and educational purposes and "
            "is not investment advice.",
            styles["Italic"],
        )
    )

    document.build(story)

    print("Portfolio report generated:", PDF_PATH.resolve())
    print("File size:", PDF_PATH.stat().st_size, "bytes")
    print("Companies:", total_companies)
    print("Sectors:", sectors_count)

    return PDF_PATH


if __name__ == "__main__":
    generate_portfolio_report()
