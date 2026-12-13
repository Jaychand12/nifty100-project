
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "nifty100.db"


@st.cache_data(ttl=600)
def load_companies():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            """
            SELECT id AS ticker, company_name
            FROM companies
            ORDER BY company_name
            """,
            conn,
        )


@st.cache_data(ttl=600)
def load_financial_history(ticker):
    with sqlite3.connect(DB_PATH) as conn:
        pnl = pd.read_sql_query(
            """
            SELECT year, sales, net_profit, eps
            FROM profitandloss
            WHERE company_id = ?
            """,
            conn,
            params=(ticker,),
        )

        kpis = pd.read_sql_query(
            """
            SELECT year,
                   return_on_equity_pct,
                   return_on_capital_employed_pct
            FROM derived_kpis
            WHERE company_id = ?
            """,
            conn,
            params=(ticker,),
        )

    return pnl, kpis


st.title("Historical Trend Analysis")
st.caption(
    "Analyze financial performance and profitability "
    "across available reporting periods."
)

companies = load_companies()

if companies.empty:
    st.warning("Company information is unavailable.")
    st.stop()

company_labels = {
    f"{row.company_name} ({row.ticker})": row.ticker
    for row in companies.itertuples()
}

selected_label = st.selectbox(
    "Select Company",
    list(company_labels.keys()),
)

ticker = company_labels[selected_label]

pnl, kpis = load_financial_history(ticker)

if pnl.empty:
    st.warning("No historical financial records found.")
    st.stop()

pnl["sales"] = pd.to_numeric(pnl["sales"], errors="coerce")
pnl["net_profit"] = pd.to_numeric(
    pnl["net_profit"], errors="coerce"
)
pnl["eps"] = pd.to_numeric(pnl["eps"], errors="coerce")

pnl = pnl.sort_values("year").drop_duplicates(
    "year", keep="last"
)

st.subheader(f"{selected_label} — Financial History")

chart_metric = st.selectbox(
    "Choose Financial Metric",
    ["Revenue", "Net Profit", "EPS"],
)

metric_columns = {
    "Revenue": "sales",
    "Net Profit": "net_profit",
    "EPS": "eps",
}

column = metric_columns[chart_metric]

chart_data = pnl.dropna(subset=[column])

if not chart_data.empty:
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=chart_data["year"],
            y=chart_data[column],
            mode="lines+markers",
            name=chart_metric,
        )
    )

    fig.update_layout(
        title=f"{chart_metric} Trend",
        xaxis_title="Financial Period",
        yaxis_title=(
            "₹ Crore"
            if chart_metric != "EPS"
            else "₹ per Share"
        ),
        height=450,
    )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info(f"No {chart_metric} history available.")

st.divider()

st.subheader("Profitability Trends")

if not kpis.empty:
    kpis = kpis.sort_values("year").drop_duplicates(
        "year", keep="last"
    )

    fig = go.Figure()

    for column, label in [
        ("return_on_equity_pct", "ROE"),
        ("return_on_capital_employed_pct", "ROCE"),
    ]:
        if column in kpis.columns:
            values = pd.to_numeric(
                kpis[column], errors="coerce"
            )

            fig.add_trace(
                go.Scatter(
                    x=kpis["year"],
                    y=values,
                    mode="lines+markers",
                    name=label,
                )
            )

    fig.update_layout(
        title="ROE and ROCE History",
        xaxis_title="Financial Period",
        yaxis_title="Percentage",
        height=450,
    )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Historical profitability data is unavailable.")

st.divider()

st.subheader("Annual Financial Data")

st.dataframe(
    pnl,
    use_container_width=True,
    hide_index=True,
)

csv_data = pnl.to_csv(index=False).encode("utf-8")

st.download_button(
    "Download Historical Data CSV",
    data=csv_data,
    file_name=f"{ticker}_financial_history.csv",
    mime="text/csv",
)
