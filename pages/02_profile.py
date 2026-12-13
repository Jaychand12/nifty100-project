
from pathlib import Path
import sqlite3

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
            SELECT c.id AS ticker,
                   c.company_name,
                   c.about_company,
                   c.roe_percentage,
                   c.roce_percentage,
                   s.broad_sector,
                   s.sub_sector
            FROM companies c
            LEFT JOIN sectors s ON s.company_id = c.id
            ORDER BY c.company_name
            """,
            conn,
        )


def load_table(table, ticker):
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            f"SELECT * FROM {table} WHERE company_id = ?",
            conn,
            params=(ticker,),
        )


def latest_value(df, column):
    if df.empty or column not in df.columns:
        return None

    values = pd.to_numeric(df[column], errors="coerce").dropna()

    if values.empty:
        return None

    return values.iloc[-1]


def display_metric(label, value, suffix=""):
    if value is None or pd.isna(value):
        st.metric(label, "N/A")
    else:
        st.metric(label, f"{value:,.2f}{suffix}")


st.title("Company Profile")
st.caption("Explore company fundamentals, profitability, growth, and financial history.")

companies = load_companies()

if companies.empty:
    st.error("No company records were found in the database.")
    st.stop()

company_options = {
    f"{row.company_name} ({row.ticker})": row.ticker
    for row in companies.itertuples()
}

selected_label = st.selectbox(
    "Search and select a company",
    options=list(company_options.keys()),
)

ticker = company_options[selected_label]

company = companies[companies["ticker"] == ticker].iloc[0]

ratios = load_table("financial_ratios", ticker)
pl = load_table("profitandloss", ticker)
kpis = load_table("derived_kpis", ticker)
cagr = load_table("cagr_kpis", ticker)
pros_cons = load_table("prosandcons", ticker)

st.divider()

st.subheader(company["company_name"])

col1, col2, col3 = st.columns(3)

with col1:
    st.write("**Ticker**")
    st.write(ticker)

with col2:
    st.write("**Sector**")
    st.write(company["broad_sector"] or "Not available")

with col3:
    st.write("**Sub-sector**")
    st.write(company["sub_sector"] or "Not available")

about = company["about_company"]

if pd.notna(about) and str(about).strip():
    st.write(about)
else:
    st.info("Company description is not available.")

st.divider()
st.subheader("Latest Financial KPIs")

latest_kpi = (
    kpis.sort_values("year").iloc[-1]
    if not kpis.empty
    else None
)

latest_ratio = (
    ratios.sort_values("year").iloc[-1]
    if not ratios.empty
    else None
)

cagr_row = cagr.iloc[-1] if not cagr.empty else None

def get_row_value(row, column):
    if row is None or column not in row.index:
        return None

    value = pd.to_numeric(
        pd.Series([row[column]]),
        errors="coerce"
    ).iloc[0]

    return None if pd.isna(value) else float(value)


roe = get_row_value(latest_kpi, "return_on_equity_pct")
roce = get_row_value(latest_kpi, "return_on_capital_employed_pct")
npm = get_row_value(latest_kpi, "net_profit_margin_pct")
de = get_row_value(latest_kpi, "debt_to_equity")
fcf = get_row_value(latest_kpi, "free_cash_flow_cr")
sales_cagr = get_row_value(cagr_row, "sales_cagr_5y_pct")

if roe is None and latest_ratio is not None:
    roe = get_row_value(latest_ratio, "return_on_equity_pct")

k1, k2, k3, k4, k5, k6 = st.columns(6)

with k1:
    display_metric("ROE", roe, "%")

with k2:
    display_metric("ROCE", roce, "%")

with k3:
    display_metric("Net Profit Margin", npm, "%")

with k4:
    display_metric("Debt / Equity", de)

with k5:
    display_metric("5Y Sales CAGR", sales_cagr, "%")

with k6:
    display_metric("Free Cash Flow (₹ Cr)", fcf)

st.divider()
st.subheader("Revenue and Net Profit — Historical")

if not pl.empty:
    pl["sales"] = pd.to_numeric(pl["sales"], errors="coerce")
    pl["net_profit"] = pd.to_numeric(pl["net_profit"], errors="coerce")

    pl = pl.dropna(subset=["sales", "net_profit"])
    pl = pl.sort_values("year").tail(10)

    if not pl.empty:
        fig = go.Figure()

        fig.add_trace(
            go.Bar(
                x=pl["year"],
                y=pl["sales"],
                name="Revenue",
            )
        )

        fig.add_trace(
            go.Bar(
                x=pl["year"],
                y=pl["net_profit"],
                name="Net Profit",
            )
        )

        fig.update_layout(
            barmode="group",
            xaxis_title="Financial Period",
            yaxis_title="₹ Crore",
            height=450,
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Revenue and profit history is unavailable.")
else:
    st.info("No profit and loss records were found.")

st.divider()
st.subheader("ROE and ROCE Trend")

if not kpis.empty:
    trend = kpis.sort_values("year").tail(10).copy()

    trend["return_on_equity_pct"] = pd.to_numeric(
        trend["return_on_equity_pct"], errors="coerce"
    )

    trend["return_on_capital_employed_pct"] = pd.to_numeric(
        trend["return_on_capital_employed_pct"], errors="coerce"
    )

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=trend["year"],
            y=trend["return_on_equity_pct"],
            name="ROE",
            mode="lines+markers",
        )
    )

    fig.add_trace(
        go.Scatter(
            x=trend["year"],
            y=trend["return_on_capital_employed_pct"],
            name="ROCE",
            mode="lines+markers",
        )
    )

    fig.update_layout(
        xaxis_title="Financial Period",
        yaxis_title="Percentage",
        height=450,
    )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Historical ROE and ROCE data is unavailable.")

st.divider()
st.subheader("Company Pros and Cons")

if not pros_cons.empty:
    for _, row in pros_cons.iterrows():
        pros = row.get("pros")
        cons = row.get("cons")

        left, right = st.columns(2)

        with left:
            st.markdown("### 🟢 Pros")
            if pd.notna(pros) and str(pros).strip():
                st.write(pros)
            else:
                st.write("No pros information available.")

        with right:
            st.markdown("### 🔴 Cons")
            if pd.notna(cons) and str(cons).strip():
                st.write(cons)
            else:
                st.write("No cons information available.")
else:
    st.info("Pros and cons data is not available for this company.")
