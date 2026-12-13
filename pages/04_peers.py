
import pandas as pd
import plotly.express as px
import streamlit as st

from src.analytics.peer_engine import (
    PEER_METRICS,
    load_peer_data,
    calculate_peer_comparisons,
)


st.title("Peer Comparison")
st.caption(
    "Compare company fundamentals against its peer group "
    "and benchmark company."
)

try:
    raw_data = load_peer_data()
    peer_data = calculate_peer_comparisons(raw_data)
except Exception as exc:
    st.error(f"Unable to load peer analytics: {exc}")
    st.stop()

if peer_data.empty:
    st.warning("Peer comparison data is unavailable.")
    st.stop()

peer_groups = sorted(
    peer_data["peer_group_name"].dropna().unique()
)

selected_group = st.selectbox(
    "Select Peer Group",
    peer_groups,
)

group_data = peer_data[
    peer_data["peer_group_name"] == selected_group
].copy()

if group_data.empty:
    st.info("No companies found in this peer group.")
    st.stop()

benchmark_rows = group_data[
    group_data["is_benchmark"].eq(1)
]

benchmark_ticker = (
    benchmark_rows.iloc[0]["company_id"]
    if not benchmark_rows.empty
    else None
)

company_options = sorted(
    group_data["company_id"].dropna().unique()
)

selected_company = st.selectbox(
    "Select Company",
    company_options,
    index=(
        company_options.index(benchmark_ticker)
        if benchmark_ticker in company_options
        else 0
    ),
)

company_row = group_data[
    group_data["company_id"] == selected_company
].iloc[0]

st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Peer Group", selected_group)

with col2:
    st.metric("Companies in Group", len(group_data))

with col3:
    st.metric(
        "Benchmark Company",
        benchmark_ticker or "Not available",
    )

st.subheader(f"{selected_company} — Peer Metrics")

metric_labels = {
    "roe_pct": "ROE (%)",
    "roce_pct": "ROCE (%)",
    "net_profit_margin_pct": "Net Profit Margin (%)",
    "operating_profit_margin_pct": "Operating Profit Margin (%)",
    "debt_to_equity": "Debt / Equity",
    "interest_coverage": "Interest Coverage",
    "asset_turnover": "Asset Turnover",
    "free_cash_flow_cr": "Free Cash Flow (₹ Cr)",
    "sales_cagr_5y_pct": "Sales CAGR 5Y (%)",
    "pat_cagr_5y_pct": "PAT CAGR 5Y (%)",
}

selected_metrics = [
    metric
    for metric in PEER_METRICS
    if metric in group_data.columns
]

metric_choice = st.selectbox(
    "Metric for Peer Chart",
    selected_metrics,
    format_func=lambda metric: metric_labels.get(
        metric, metric
    ),
)

chart_data = group_data[
    ["company_id", metric_choice]
].copy()

chart_data[metric_choice] = pd.to_numeric(
    chart_data[metric_choice],
    errors="coerce",
)

chart_data = chart_data.dropna(
    subset=[metric_choice]
).sort_values(
    metric_choice,
    ascending=False,
)

if not chart_data.empty:
    fig = px.bar(
        chart_data,
        x="company_id",
        y=metric_choice,
        title=metric_labels.get(metric_choice, metric_choice),
        labels={
            "company_id": "Company",
            metric_choice: metric_labels.get(
                metric_choice, metric_choice
            ),
        },
    )

    if benchmark_ticker:
        benchmark_value = chart_data.loc[
        chart_data["company_id"] == benchmark_ticker,
        metric_choice,
    ]

    if not benchmark_value.empty:
        fig.add_hline(
            y=benchmark_value.iloc[0],
            line_dash="dash",
            annotation_text=f"Benchmark: {benchmark_ticker}",
        )

    fig.update_layout(height=450)

    st.plotly_chart(
        fig,
        use_container_width=True,
    )
else:
    st.info("No values are available for this metric.")

st.divider()

st.subheader("Company vs Peer Median vs Benchmark")

comparison_rows = []

for metric in selected_metrics:
    value = company_row.get(metric)
    median = company_row.get(f"{metric}_peer_median")
    benchmark = company_row.get(f"{metric}_benchmark")
    percentile = company_row.get(f"{metric}_percentile")
    quality = company_row.get(
        f"{metric}_quality_percentile"
    )

    comparison_rows.append({
        "Metric": metric_labels.get(metric, metric),
        "Company Value": value,
        "Peer Median": median,
        "Benchmark Value": benchmark,
        "Percentile": percentile,
        "Quality Percentile": quality,
    })

comparison_df = pd.DataFrame(comparison_rows)

st.dataframe(
    comparison_df,
    use_container_width=True,
    hide_index=True,
)

st.divider()

st.subheader("Peer Group Percentile Rankings")

ranking_columns = [
    "company_id",
    "is_benchmark",
]

for metric in selected_metrics:
    ranking_columns.extend([
        f"{metric}_percentile",
        f"{metric}_quality_percentile",
    ])

ranking_columns = [
    column
    for column in ranking_columns
    if column in group_data.columns
]

ranking = group_data[ranking_columns].copy()

ranking = ranking.rename(
    columns={
        "company_id": "Ticker",
        "is_benchmark": "Benchmark",
    }
)

st.dataframe(
    ranking,
    use_container_width=True,
    hide_index=True,
)

csv_data = ranking.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    "Download Peer Rankings CSV",
    data=csv_data,
    file_name="peer_comparison.csv",
    mime="text/csv",
)

st.caption(
    "Percentiles show relative standing within the selected peer group. "
    "Quality percentiles account for whether higher or lower metric "
    "values are considered better."
)
