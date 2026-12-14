from pathlib import Path
import sqlite3

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)


DB_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("output/company_reports")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_company_data(company_id):
    conn = sqlite3.connect(DB_PATH)

    company = pd.read_sql_query(
        """
        SELECT id AS company_id, company_name
        FROM companies
        WHERE id = ?
        """,
        conn,
        params=(company_id,),
    )

    pnl = pd.read_sql_query(
        """
        SELECT company_id, year, sales, operating_profit,
               net_profit, eps
        FROM profitandloss
        WHERE company_id = ?
        """,
        conn,
        params=(company_id,),
    )

    balance = pd.read_sql_query(
        """
        SELECT company_id, year, equity_capital, reserves,
               borrowings, fixed_assets, investments,
               cwip, total_assets
        FROM balancesheet
        WHERE company_id = ?
        """,
        conn,
        params=(company_id,),
    )

    cashflow = pd.read_sql_query(
        """
        SELECT company_id, year, operating_activity,
               investing_activity, financing_activity,
               net_cash_flow
        FROM cashflow
        WHERE company_id = ?
        """,
        conn,
        params=(company_id,),
    )

    ratios = pd.read_sql_query(
        """
        SELECT company_id, year,
               return_on_equity_pct,
               return_on_capital_employed_pct,
               net_profit_margin_pct,
               debt_to_equity,
               free_cash_flow_cr
        FROM derived_kpis
        WHERE company_id = ?
        """,
        conn,
        params=(company_id,),
    )

    conn.close()

    if company.empty:
        raise ValueError(f"Company not found: {company_id}")

    return company.iloc[0], pnl, balance, cashflow, ratios


def format_value(value, suffix=""):
    if pd.isna(value):
        return "N/A"

    try:
        return f"{float(value):,.2f}{suffix}"
    except (ValueError, TypeError):
        return str(value)


def create_table(data, widths=None):
    table = Table(data, colWidths=widths, repeatRows=1)

    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.white, colors.HexColor("#EAF2F8")]),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    return table


def generate_company_report(company_id):
    company, pnl, balance, cashflow, ratios = load_company_data(
        company_id
    )

    company_name = company["company_name"]

    safe_name = "".join(
        char if char.isalnum() else "_"
        for char in company_name
    )

    pdf_path = OUTPUT_DIR / f"{safe_name}_report.pdf"

    styles = getSampleStyleSheet()

    document = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )

    story = []

    story.append(
        Paragraph(
            f"<b>{company_name}</b>",
            styles["Title"],
        )
    )

    story.append(
        Paragraph(
            f"Financial Intelligence Report | {company_id}",
            styles["Normal"],
        )
    )

    story.append(Spacer(1, 15))

    # Latest financial data
    if not pnl.empty:
        pnl = pnl.sort_values("year")
        latest_pnl = pnl.iloc[-1]
    else:
        latest_pnl = None

    if not balance.empty:
        balance = balance.sort_values("year")
        latest_balance = balance.iloc[-1]
    else:
        latest_balance = None

    if not ratios.empty:
        ratios = ratios.sort_values("year")
        latest_ratios = ratios.iloc[-1]
    else:
        latest_ratios = None

    story.append(Paragraph("Financial Snapshot", styles["Heading2"]))

    snapshot = [
        ["Metric", "Latest Value"],
        [
            "Revenue",
            format_value(
                latest_pnl["sales"]
                if latest_pnl is not None else None
            ),
        ],
        [
            "Operating Profit",
            format_value(
                latest_pnl["operating_profit"]
                if latest_pnl is not None else None
            ),
        ],
        [
            "Net Profit",
            format_value(
                latest_pnl["net_profit"]
                if latest_pnl is not None else None
            ),
        ],
        [
            "ROE",
            format_value(
                latest_ratios["return_on_equity_pct"]
                if latest_ratios is not None else None,
                "%",
            ),
        ],
        [
            "ROCE",
            format_value(
                latest_ratios["return_on_capital_employed_pct"]
                if latest_ratios is not None else None,
                "%",
            ),
        ],
        [
            "Debt / Equity",
            format_value(
                latest_ratios["debt_to_equity"]
                if latest_ratios is not None else None
            ),
        ],
    ]

    story.append(create_table(snapshot))
    story.append(Spacer(1, 15))

    # Revenue and profit history
    story.append(
        Paragraph("Revenue and Profit Trends", styles["Heading2"])
    )

    trend = [["Year", "Revenue", "Operating Profit", "Net Profit"]]

    for _, row in pnl.tail(8).iterrows():
        trend.append(
            [
                str(row["year"]),
                format_value(row["sales"]),
                format_value(row["operating_profit"]),
                format_value(row["net_profit"]),
            ]
        )

    story.append(create_table(trend))
    story.append(Spacer(1, 15))

    # Balance sheet
    story.append(
        Paragraph("Balance Sheet Overview", styles["Heading2"])
    )

    balance_data = [
        ["Metric", "Value"],
        [
            "Equity Capital",
            format_value(
                latest_balance["equity_capital"]
                if latest_balance is not None else None
            ),
        ],
        [
            "Reserves",
            format_value(
                latest_balance["reserves"]
                if latest_balance is not None else None
            ),
        ],
        [
            "Borrowings",
            format_value(
                latest_balance["borrowings"]
                if latest_balance is not None else None
            ),
        ],
        [
            "Fixed Assets",
            format_value(
                latest_balance["fixed_assets"]
                if latest_balance is not None else None
            ),
        ],
        [
            "Total Assets",
            format_value(
                latest_balance["total_assets"]
                if latest_balance is not None else None
            ),
        ],
    ]

    story.append(create_table(balance_data))
    story.append(Spacer(1, 15))

    # Cashflow history
    story.append(Paragraph("Cashflow Analysis", styles["Heading2"]))

    cash_data = [
        [
            "Year",
            "Operating",
            "Investing",
            "Financing",
            "Net Cash",
        ]
    ]

    for _, row in cashflow.tail(5).iterrows():
        cash_data.append(
            [
                str(row["year"]),
                format_value(row["operating_activity"]),
                format_value(row["investing_activity"]),
                format_value(row["financing_activity"]),
                format_value(row["net_cash_flow"]),
            ]
        )

    story.append(create_table(cash_data))

    story.append(PageBreak())

    # KPI history
    story.append(Paragraph("KPI History", styles["Heading2"]))

    kpi_data = [
        ["Year", "ROE", "ROCE", "Net Margin", "FCF"]
    ]

    for _, row in ratios.tail(8).iterrows():
        kpi_data.append(
            [
                str(row["year"]),
                format_value(row["return_on_equity_pct"], "%"),
                format_value(
                    row["return_on_capital_employed_pct"], "%"
                ),
                format_value(row["net_profit_margin_pct"], "%"),
                format_value(row["free_cash_flow_cr"]),
            ]
        )

    story.append(create_table(kpi_data))
    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "Report generated from the available financial database. "
            "Figures and ratios should be reviewed before making "
            "investment decisions.",
            styles["Italic"],
        )
    )

    document.build(story)

    print("Report generated:", pdf_path.resolve())
    print("File size:", pdf_path.stat().st_size, "bytes")

    return pdf_path

def generate_all_reports():
    conn = sqlite3.connect(DB_PATH)

    companies = pd.read_sql_query(
        "SELECT id, company_name FROM companies",
        conn,
    )

    conn.close()

    success = 0
    failed = []

    for company_id in companies["id"]:
        try:
            generate_company_report(company_id)
            success += 1
        except Exception as error:
            failed.append((company_id, str(error)))

    print("\nBatch report generation completed")
    print("Successful:", success)
    print("Failed:", len(failed))

    if failed:
        print("\nFailed companies:")
        for company_id, error in failed:
            print(company_id, "->", error)
if __name__ == "__main__":
    generate_all_reports()