import plotly.express as px

from src.analytics.health_score import (
    load_health_heatmap_data,
    create_health_band_matrix,
)


def create_sector_health_heatmap(data=None):
    if data is None:
        data = load_health_heatmap_data()

    matrix = create_health_band_matrix(data)

    fig = px.imshow(
        matrix,
        labels={
            "x": "Health Band",
            "y": "Sector",
            "color": "Company Count",
        },
        x=matrix.columns,
        y=matrix.index,
        text_auto=True,
        aspect="auto",
        color_continuous_scale="RdYlGn",
        title="Sector-wise Company Health Distribution",
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_title="Health Band",
        yaxis_title="Sector",
    )

    return fig
import pandas as pd
import plotly.graph_objects as go

from src.analytics.peer_engine import (
    load_peer_data,
    calculate_peer_comparisons,
)


RADAR_METRICS = {
    "ROE": "roe_pct_quality_percentile",
    "ROCE": "roce_pct_quality_percentile",
    "Net Profit Margin": "net_profit_margin_pct_quality_percentile",
    "Operating Margin": "operating_profit_margin_pct_quality_percentile",
    "Debt Quality": "debt_to_equity_quality_percentile",
    "Interest Coverage": "interest_coverage_quality_percentile",
    "Asset Turnover": "asset_turnover_quality_percentile",
    "Free Cash Flow": "free_cash_flow_cr_quality_percentile",
    "Sales Growth": "sales_cagr_5y_pct_quality_percentile",
    "Profit Growth": "pat_cagr_5y_pct_quality_percentile",
}


def create_company_radar_chart(company_id, data=None):
    if data is None:
        data = calculate_peer_comparisons(load_peer_data())

    company = data[data["company_id"] == company_id]

    if company.empty:
        raise ValueError(f"Company not found: {company_id}")

    row = company.iloc[0]

    labels = []
    values = []

    for label, column in RADAR_METRICS.items():
        if column in data.columns and pd.notna(row[column]):
            labels.append(label)
            values.append(float(row[column]))

    if not values:
        raise ValueError(f"No peer percentile metrics available for {company_id}")

    fig = go.Figure()

    fig.add_trace(
    go.Scatterpolar(
        r=values,
        theta=labels,
        fill="toself",
        name=company_id,
    )
)

    fig.add_trace(
    go.Scatterpolar(
        r=[50] * len(labels),
        theta=labels,
        mode="lines",
        name="Peer Median (50th Percentile)",
        line=dict(dash="dash"),
    )
)

    fig.update_layout(
        title=f"{company_id} — Peer Quality Radar",
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100],
            )
        ),
        showlegend=True,
        template="plotly_white",
    )

    return fig