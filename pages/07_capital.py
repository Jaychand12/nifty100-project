
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "nifty100.db"


@st.cache_data(ttl=600)
def load_capital_data():
    with sqlite3.connect(DB_PATH) as conn:
        companies = pd.read_sql_query(
            """
            SELECT id AS ticker, company_name
            FROM companies
            """,
            conn,
        )

        cashflow = pd.read_sql_query(
            """
            SELECT company_id, year,
                   operating_activity,
                   investing_activity,
                   financing_activity,
                   net_cash_flow
            FROM cashflow
            """,
            conn,
        )

        pnl = pd.read_sql_query(
            """
            SELECT company_id, year,
                   dividend_payout, net_profit
            FROM profitandloss
            """,
            conn,
        )

        balance = pd.read_sql_query(
            """
            SELECT company_id, year,
                   borrowings, reserves,
                   equity_capital
            FROM balancesheet
            """,
            conn,
        )

    return companies, cashflow, pnl, balance


st.title("Capital Allocation")
st.caption(
    "Explore operating cash flow, investing activity, "
    "financing activity, dividends, and balance-sheet trends."
)

companies, cashflow, pnl, balance = load_capital_data()

if cashflow.empty:
    st.warning("Cash flow data is unavailable.")
    st.stop()

tickers = sorted(cashflow["company_id"].dropna().unique())

ticker = st.selectbox("Select Company", tickers)

company_name = companies.loc[
    companies["ticker"] == ticker, "company_name"
]

if not company_name.empty:
    st.subheader(f"{ticker} — {company_name.iloc[0]}")

company_cf = cashflow[
    cashflow["company_id"] == ticker
].copy()

company_cf = company_cf.sort_values("year")

for column in [
    "operating_activity",
    "investing_activity",
    "financing_activity",
    "net_cash_flow",
]:
    company_cf[column] = pd.to_numeric(
        company_cf[column], errors="coerce"
    )

st.subheader("Cash Flow Trends")

fig = px.bar(
    company_cf,
    x="year",
    y=[
        "operating_activity",
        "investing_activity",
        "financing_activity",
    ],
    barmode="group",
    title="Operating, Investing and Financing Cash Flow",
)

st.plotly_chart(fig, use_container_width=True)

st.subheader("Net Cash Flow")

fig = px.line(
    company_cf,
    x="year",
    y="net_cash_flow",
    markers=True,
)

st.plotly_chart(fig, use_container_width=True)

company_pnl = pnl[
    pnl["company_id"] == ticker
].copy().sort_values("year")

company_balance = balance[
    balance["company_id"] == ticker
].copy().sort_values("year")

if not company_pnl.empty:
    st.subheader("Dividend and Profit History")

    company_pnl["dividend_payout"] = pd.to_numeric(
        company_pnl["dividend_payout"], errors="coerce"
    )

    company_pnl["net_profit"] = pd.to_numeric(
        company_pnl["net_profit"], errors="coerce"
    )

    fig = px.bar(
        company_pnl,
        x="year",
        y=["net_profit", "dividend_payout"],
        barmode="group",
    )

    st.plotly_chart(fig, use_container_width=True)

if not company_balance.empty:
    st.subheader("Balance Sheet Capital Structure")

    for column in [
        "borrowings",
        "reserves",
        "equity_capital",
    ]:
        company_balance[column] = pd.to_numeric(
            company_balance[column], errors="coerce"
        )

    fig = px.line(
        company_balance,
        x="year",
        y=["borrowings", "reserves", "equity_capital"],
        markers=True,
    )

    st.plotly_chart(fig, use_container_width=True)

st.subheader("Cash Flow Data")

st.dataframe(
    company_cf,
    use_container_width=True,
    hide_index=True,
)

st.download_button(
    "Download Cash Flow CSV",
    data=company_cf.to_csv(index=False).encode("utf-8"),
    file_name=f"{ticker}_cashflow.csv",
    mime="text/csv",
)
