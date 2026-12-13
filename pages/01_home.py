
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "nifty100.db"

st.title("🏠 Nifty 100 Financial Intelligence")
st.caption("Market-wide financial health and quality overview")


@st.cache_data(ttl=600)
def load_home_data(year):
    with sqlite3.connect(DB_PATH) as conn:
        companies = pd.read_sql_query("""
            SELECT c.id AS company_id, c.company_name,
                   s.broad_sector, s.sub_sector
            FROM companies c
            LEFT JOIN sectors s ON s.company_id = c.id
        """, conn)

        ratios = pd.read_sql_query("""
            SELECT company_id, year, return_on_equity_pct AS roe,
                   debt_to_equity, free_cash_flow_cr
            FROM financial_ratios
        """, conn)

        pl = pd.read_sql_query("""
            SELECT company_id, year, sales
            FROM profitandloss
        """, conn)

        market = pd.read_sql_query("""
            SELECT company_id, year, pe_ratio
            FROM market_cap
        """, conn)

        health = pd.read_sql_query("""
            SELECT company_id, health_score, health_band
            FROM company_health_scores
        """, conn)

    return companies, ratios, pl, market, health


def year_matches(series, year):
    return series.astype(str).str.contains(str(year), na=False)


year = st.sidebar.selectbox("Financial year", list(range(2024, 2018, -1)))

companies, ratios, pl, market, health = load_home_data(year)

ratios_year = ratios[year_matches(ratios["year"], year)]
pl_year = pl[year_matches(pl["year"], year)]
market_year = market[year_matches(market["year"], year)]

# Latest available year fallback when selected year is absent
if ratios_year.empty:
    ratios_year = ratios.sort_values("year").groupby("company_id").tail(1)
if pl_year.empty:
    pl_year = pl.sort_values("year").groupby("company_id").tail(1)
if market_year.empty:
    market_year = market.sort_values("year").groupby("company_id").tail(1)

roe = pd.to_numeric(ratios_year["roe"], errors="coerce")
pe = pd.to_numeric(market_year["pe_ratio"], errors="coerce")
de = pd.to_numeric(ratios_year["debt_to_equity"], errors="coerce")

# Revenue CAGR approximated using available sales history
pl["sales"] = pd.to_numeric(pl["sales"], errors="coerce")
pl["year_num"] = pl["year"].astype(str).str.extract(r"(\d{4})").astype(float)
cagr_values = []

for ticker, frame in pl.dropna(subset=["sales", "year_num"]).groupby("company_id"):
    frame = frame.sort_values("year_num")
    first = frame.iloc[0]
    last = frame.iloc[-1]
    duration = last["year_num"] - first["year_num"]

    if duration >= 4 and first["sales"] > 0 and last["sales"] > 0:
        cagr = ((last["sales"] / first["sales"]) ** (1 / duration) - 1) * 100
        cagr_values.append({"company_id": ticker, "revenue_cagr": cagr})

cagr_df = pd.DataFrame(cagr_values)

debt_free = (de == 0).sum()

st.subheader(f"Market Overview — {year}")

k1, k2, k3, k4, k5, k6 = st.columns(6)

k1.metric("Average ROE", f"{roe.mean():.1f}%" if roe.notna().any() else "N/A")
k2.metric("Median P/E", f"{pe.median():.1f}" if pe.notna().any() else "N/A")
k3.metric("Median D/E", f"{de.median():.2f}" if de.notna().any() else "N/A")
k4.metric("Companies", companies["company_id"].nunique())
k5.metric(
    "Median Revenue CAGR",
    f"{cagr_df['revenue_cagr'].median():.1f}%"
    if not cagr_df.empty else "N/A",
)
k6.metric("Debt-Free Companies", int(debt_free))

st.divider()

left, right = st.columns(2)

with left:
    st.subheader("Sector Composition")
    sector_counts = companies["broad_sector"].fillna("Unclassified").value_counts()
    fig = px.pie(
        names=sector_counts.index,
        values=sector_counts.values,
        hole=0.45,
        title="Company Count by Sector",
    )
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Top 5 Quality Companies")
    top = health.merge(companies, on="company_id", how="left")
    top = top.sort_values("health_score", ascending=False).head(5)
    top = top.rename(columns={
        "company_id": "Ticker",
        "company_name": "Company",
        "broad_sector": "Sector",
        "health_score": "Quality Score",
        "health_band": "Health Band",
    })
    display_cols = [
        c for c in ["Ticker", "Company", "Sector", "Quality Score", "Health Band"]
        if c in top.columns
    ]
    st.dataframe(top[display_cols], use_container_width=True, hide_index=True)

st.caption("Financial metrics use available records for the selected year; "
           "fallback values are used where the requested year is absent.")
