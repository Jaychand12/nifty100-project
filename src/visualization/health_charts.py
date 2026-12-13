
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.analytics.health_score import (
    load_health_heatmap_data,
    create_health_band_matrix,
)
from src.analytics.peer_engine import (
    load_peer_data,
    calculate_peer_comparisons,
)


ROOT = Path(__file__).resolve().parents[2]
RADAR_OUTPUT = ROOT / "reports" / "radar_charts"


RADAR_METRICS = {
    "ROE": "roe_pct_quality_percentile",
    "ROCE": "roce_pct_quality_percentile",
    "Net Profit Margin": "net_profit_margin_pct_quality_percentile",
    "Operating Margin": "operating_profit_margin_pct_quality_percentile",
    "Debt Quality": "debt_to_equity_quality_percentile",
    "Interest Coverage": "interest_coverage_quality_percentile",
    "Asset Turnover": "asset_turnover_quality_percentile",
    "Free Cash Flow": "free_cash_flow_cr_quality_percentile",
}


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


def create_company_radar_chart(company_id, data=None):
    """Create company-vs-peer-average radar chart using 8 quality metrics."""
    if data is None:
        data = calculate_peer_comparisons(load_peer_data())

    company = data[data["company_id"] == company_id]

    if company.empty:
        raise ValueError(f"Company not found: {company_id}")

    row = company.iloc[0]

    # Use actual peer group when available; otherwise supplied data is
    # treated as the comparison group for backward compatibility.
    if "peer_group_name" in data.columns:
        peer_group = row["peer_group_name"]
        peer_data = data[data["peer_group_name"] == peer_group]
    else:
        peer_data = data

    labels = []
    company_values = []
    peer_values = []

    for label, column in RADAR_METRICS.items():
        if column not in data.columns:
            continue

        company_value = row[column]

        if pd.isna(company_value):
            continue

        peer_average = pd.to_numeric(
            peer_data[column], errors="coerce"
        ).mean()

        if pd.isna(peer_average):
            continue

        labels.append(label)
        company_values.append(float(company_value))
        peer_values.append(float(peer_average))

    if len(labels) < 3:
        raise ValueError(
            f"Insufficient radar metrics available for {company_id}"
        )

    fig = go.Figure()

    fig.add_trace(
        go.Scatterpolar(
            r=company_values,
            theta=labels,
            fill="toself",
            name=company_id,
            line=dict(width=3),
        )
    )

    fig.add_trace(
        go.Scatterpolar(
            r=peer_values,
            theta=labels,
            mode="lines",
            name="Peer Group Average",
            line=dict(dash="dash", width=2),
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

def export_company_radar_chart(company_id, data=None, output_dir=None):
    """Export an individual company radar chart as PNG."""
    if data is None:
        data = calculate_peer_comparisons(load_peer_data())

    output_dir = Path(output_dir) if output_dir else RADAR_OUTPUT
    output_dir.mkdir(parents=True, exist_ok=True)

    fig = create_company_radar_chart(company_id, data)

    output_path = output_dir / f"{company_id}_radar.png"

    fig.write_image(str(output_path), width=1200, height=900)

    return output_path


def export_all_radar_charts(data=None, output_dir=None):
    """Export radar charts for all companies with sufficient peer metrics."""
    if data is None:
        data = calculate_peer_comparisons(load_peer_data())

    output_dir = Path(output_dir) if output_dir else RADAR_OUTPUT
    output_dir.mkdir(parents=True, exist_ok=True)

    exported = []
    skipped = []

    for company_id in sorted(data["company_id"].dropna().unique()):
        try:
            path = export_company_radar_chart(
                company_id,
                data=data,
                output_dir=output_dir,
            )
            exported.append(path)
        except ValueError:
            skipped.append(company_id)

    return exported, skipped
