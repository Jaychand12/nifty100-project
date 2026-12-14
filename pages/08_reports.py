
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_DIR = ROOT / "output"

COMPANY_REPORT_DIR = OUTPUT_DIR / "company_reports"
SECTOR_REPORT_DIR = OUTPUT_DIR / "sector_reports"

PORTFOLIO_PDF = OUTPUT_DIR / "nifty100_portfolio_summary.pdf"
CASHFLOW_XLSX = OUTPUT_DIR / "cashflow_intelligence.xlsx"


st.title("Financial Reports")
st.caption("Explore annual reports and download generated financial intelligence reports.")


# --------------------------------------------------
# Generated Financial Intelligence Reports
# --------------------------------------------------

st.header("Financial Intelligence Reports")

st.subheader("Company Reports")

company_pdfs = sorted(COMPANY_REPORT_DIR.glob("*.pdf"))

if company_pdfs:
    selected_company_pdf = st.selectbox(
        "Select Company Report",
        company_pdfs,
        format_func=lambda p: p.stem.replace("_report", "").replace("_", " "),
    )

    st.download_button(
        label="Download Company PDF",
        data=selected_company_pdf.read_bytes(),
        file_name=selected_company_pdf.name,
        mime="application/pdf",
        key="company_pdf_download",
    )

    st.caption(f"Available company reports: {len(company_pdfs)}")
else:
    st.warning("No company PDF reports found.")


st.divider()

st.subheader("Sector Reports")

sector_pdfs = sorted(SECTOR_REPORT_DIR.glob("*.pdf"))

if sector_pdfs:
    selected_sector_pdf = st.selectbox(
        "Select Sector Report",
        sector_pdfs,
        format_func=lambda p: p.stem.replace("_sector_report", "").replace("_", " "),
    )

    st.download_button(
        label="Download Sector PDF",
        data=selected_sector_pdf.read_bytes(),
        file_name=selected_sector_pdf.name,
        mime="application/pdf",
        key="sector_pdf_download",
    )

    st.caption(f"Available sector reports: {len(sector_pdfs)}")
else:
    st.warning("No sector PDF reports found.")


st.divider()

st.subheader("Portfolio Summary")

if PORTFOLIO_PDF.exists():
    st.download_button(
        label="Download Nifty 100 Portfolio Summary",
        data=PORTFOLIO_PDF.read_bytes(),
        file_name=PORTFOLIO_PDF.name,
        mime="application/pdf",
        key="portfolio_pdf_download",
    )
else:
    st.warning("Portfolio summary PDF not found.")


st.subheader("Cashflow Intelligence")

if CASHFLOW_XLSX.exists():
    st.download_button(
        label="Download Cashflow Intelligence Excel",
        data=CASHFLOW_XLSX.read_bytes(),
        file_name=CASHFLOW_XLSX.name,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="cashflow_excel_download",
    )
else:
    st.warning("Cashflow intelligence workbook not found.")


# --------------------------------------------------
# Annual Reports Explorer
# --------------------------------------------------

st.divider()
st.header("Annual Reports")
st.caption("Explore available company annual report records.")


@st.cache_data(ttl=600)
def load_reports():
    with sqlite3.connect(DB_PATH) as conn:
        reports = pd.read_sql_query(
            """
            SELECT
                d.company_id AS ticker,
                c.company_name,
                d.year,
                d.annual_report
            FROM documents d
            LEFT JOIN companies c
                ON c.id = d.company_id
            ORDER BY d.company_id, d.year DESC
            """,
            conn,
        )

    return reports


reports = load_reports()

if reports.empty:
    st.warning("No annual report records found.")
else:
    tickers = sorted(reports["ticker"].dropna().unique())

    selected_ticker = st.selectbox(
        "Select Company",
        tickers,
        key="annual_report_company",
    )

    company_reports = reports[
        reports["ticker"] == selected_ticker
    ].copy()

    st.subheader(f"{selected_ticker} Annual Reports")

    st.dataframe(
        company_reports,
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Download Report Index CSV",
        data=company_reports.to_csv(index=False).encode("utf-8"),
        file_name=f"{selected_ticker}_annual_reports.csv",
        mime="text/csv",
        key="annual_report_csv",
    )

    st.subheader("Available Report References")

    for _, row in company_reports.iterrows():
        report = row["annual_report"]

        if pd.isna(report) or not str(report).strip():
            continue

        report = str(report).strip()

        if report.startswith(("https://", "http://")):
            st.markdown(
                f"- [{row['year']} Annual Report]({report})"
            )
        else:
            st.write(f"{row['year']}: {report}")
