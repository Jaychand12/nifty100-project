
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "nifty100.db"


@st.cache_data(ttl=600)
def load_sector_data():
    with sqlite3.connect(DB_PATH) as conn:
        companies = pd.read_sql_query(
            """
            SELECT c.id AS ticker,
                   c.company_name,
                   s.broad_sector,
                   s.sub_sector
            FROM companies c
            LEFT JOIN sectors s ON s.company_id = c.id
            """,
            conn,
        )

        health = pd.read_sql_query(
            """
            SELECT company_id,
                   health_score,
                   health_band
            FROM company_health_scores
            """,
            conn,
        )

        kpis = pd.read_sql_query(
            """
            SELECT company_id,
                   return_on_equity_pct,
                   return_on_capital_employed_pct
            FROM derived_kpis
            """,
            conn,
        )

    health = health.drop_duplicates("company_id", keep="last")
    kpis = kpis.drop_duplicates("company_id", keep="last")

    data = companies.merge(
        health,
        left_on="ticker",
        right_on="company_id",
        how="left",
    )

    data = data.merge(
        kpis,
        left_on="ticker",
        right_on="company_id",
        how="left",
        suffixes=("", "_kpi"),
    )

    return data


st.title("Sector Analysis")
st.caption(
    "Explore sector-level financial performance and company health."
)

data = load_sector_data()

if data.empty:
    st.warning("Sector data is unavailable.")
    st.stop()

data = data.dropna(subset=["broad_sector"])

sectors = sorted(data["broad_sector"].unique())

selected_sector = st.selectbox(
    "Select Sector",
    sectors,
)

sector_data = data[
    data["broad_sector"] == selected_sector
].copy()

sector_data["health_score"] = pd.to_numeric(
    sector_data["health_score"], errors="coerce"
)

sector_data["return_on_equity_pct"] = pd.to_numeric(
    sector_data["return_on_equity_pct"], errors="coerce"
)

sector_data["return_on_capital_employed_pct"] = pd.to_numeric(
    sector_data["return_on_capital_employed_pct"],
    errors="coerce",
)

company_count = sector_data["ticker"].nunique()

average_health = sector_data["health_score"].mean()
average_roe = sector_data["return_on_equity_pct"].mean()
average_roce = sector_data[
    "return_on_capital_employed_pct"
].mean()

c1, c2, c3, c4 = st.columns(4)

c1.metric("Companies", company_count)

c2.metric(
    "Average Health Score",
    f"{average_health:.1f}" if pd.notna(average_health) else "N/A",
)

c3.metric(
    "Average ROE",
    f"{average_roe:.2f}%" if pd.notna(average_roe) else "N/A",
)

c4.metric(
    "Average ROCE",
    f"{average_roce:.2f}%" if pd.notna(average_roce) else "N/A",
)

st.divider()

st.subheader("Company Health Scores")

health_data = sector_data.dropna(
    subset=["health_score"]
).sort_values("health_score", ascending=False)

if not health_data.empty:
    fig = px.bar(
        health_data,
        x="company_name",
        y="health_score",
        color="health_band",
        title=f"{selected_sector} — Company Health Scores",
        hover_data=["ticker"],
    )

    fig.update_layout(
        xaxis_title="Company",
        yaxis_title="Health Score",
        height=450,
    )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Health scores are unavailable for this sector.")

st.divider()

st.subheader("Sector Health Distribution")

distribution = (
    data.dropna(subset=["health_band"])
    .groupby(["broad_sector", "health_band"])
    .size()
    .reset_index(name="company_count")
)

if not distribution.empty:
    fig = px.bar(
        distribution,
        x="broad_sector",
        y="company_count",
        color="health_band",
        barmode="stack",
        title="Company Health Bands Across Sectors",
    )

    fig.update_layout(height=500)

    st.plotly_chart(fig, use_container_width=True)

st.divider()

st.subheader("Sector Company Data")

display_columns = [
    "ticker",
    "company_name",
    "sub_sector",
    "health_score",
    "health_band",
    "return_on_equity_pct",
    "return_on_capital_employed_pct",
]

display_columns = [
    column
    for column in display_columns
    if column in sector_data.columns
]

st.dataframe(
    sector_data[display_columns],
    use_container_width=True,
    hide_index=True,
)

csv_data = sector_data[display_columns].to_csv(
    index=False
).encode("utf-8")

st.download_button(
    "Download Sector Data CSV",
    data=csv_data,
    file_name="sector_analysis.csv",
    mime="text/csv",
)
