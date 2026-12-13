
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "nifty100.db"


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


st.title("Annual Reports")
st.caption("Explore available company annual report records.")

reports = load_reports()

if reports.empty:
    st.warning("No annual report records found.")
    st.stop()

tickers = sorted(reports["ticker"].dropna().unique())

selected_ticker = st.selectbox(
    "Select Company",
    tickers,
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
