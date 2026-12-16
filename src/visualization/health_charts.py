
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


def load_sector_radar_data(db_path=None):
    """Load the latest KPI values and sector classifications for all companies."""
    import sqlite3

    database = Path(db_path) if db_path else ROOT / "db" / "nifty100.db"

    with sqlite3.connect(database) as conn:
        sectors = pd.read_sql_query(
            """
            SELECT company_id, broad_sector
            FROM sectors
            """,
            conn,
        )

        derived = pd.read_sql_query(
            """
            SELECT
                company_id,
                year,
                return_on_capital_employed_pct,
                net_profit_margin_pct,
                operating_profit_margin_pct,
                debt_to_equity,
                interest_coverage,
                asset_turnover,
                free_cash_flow_cr
            FROM derived_kpis
            """,
            conn,
        )

        ratios = pd.read_sql_query(
            """
            SELECT company_id, year, return_on_equity_pct
            FROM financial_ratios
            """,
            conn,
        )

    if derived.empty:
        raise ValueError("No derived KPI data available")

    # Normalize company IDs before merging.
    for frame in (sectors, derived, ratios):
        frame["company_id"] = (
            frame["company_id"].astype(str).str.strip().str.upper()
        )

    # Convert year values into sortable year numbers.
    for frame in (derived, ratios):
        year_text = frame["year"].astype(str)

        numeric_year = pd.to_numeric(
            year_text, errors="coerce"
        )

        parsed_year = pd.to_datetime(
            year_text, errors="coerce"
        ).dt.year

        frame["_year_sort"] = numeric_year.fillna(parsed_year)

        frame.dropna(subset=["_year_sort"], inplace=True)
        frame.sort_values("_year_sort", inplace=True)
        frame.drop_duplicates("company_id", keep="last", inplace=True)

    # Rename ROE so it does not conflict with derived KPI columns.
    ratios = ratios.rename(
        columns={"return_on_equity_pct": "roe_pct"}
    )

    # Merge sector information with the latest derived KPIs.
    data = sectors.merge(
        derived.drop(columns=["year", "_year_sort"]),
        on="company_id",
        how="left",
    )

    # Add ROE from the financial_ratios table.
    data = data.merge(
        ratios[["company_id", "roe_pct"]],
        on="company_id",
        how="left",
    )

    return data


def create_sector_radar_chart(company_id, data=None):
    """Create a company-vs-sector quality percentile radar chart."""

    if data is None:
        data = load_sector_radar_data()

    company_id = str(company_id).strip().upper()

    data = data.copy()
    data["company_id"] = (
        data["company_id"].astype(str).str.strip().str.upper()
    )

    company = data[data["company_id"] == company_id]

    if company.empty:
        raise ValueError(f"Company not found: {company_id}")

    row = company.iloc[0]
    sector = row["broad_sector"]

    metric_columns = {
        "ROE": "roe_pct",
        "ROCE": "return_on_capital_employed_pct",
        "Net Profit Margin": "net_profit_margin_pct",
        "Operating Margin": "operating_profit_margin_pct",
        "Debt Quality": "debt_to_equity",
        "Interest Coverage": "interest_coverage",
        "Asset Turnover": "asset_turnover",
        "Free Cash Flow": "free_cash_flow_cr",
    }

    lower_is_better = {"debt_to_equity"}

    sector_data = data[data["broad_sector"] == sector]

    labels = []
    company_values = []
    sector_values = []

    for label, column in metric_columns.items():
        if column not in data.columns:
            continue

        values = pd.to_numeric(
            sector_data[column], errors="coerce"
        ).dropna()

        company_value = pd.to_numeric(
            pd.Series([row[column]]), errors="coerce"
        ).iloc[0]

        if pd.isna(company_value) or len(values) < 2:
            continue

        # Rank all companies in this sector.
        ranks = values.rank(pct=True, method="average") * 100

        # Find this company's rank using its company ID.
        company_rank = None

        for idx, sector_row in sector_data.iterrows():
            if sector_row["company_id"] == company_id:
                if idx in ranks.index:
                    company_rank = float(ranks.loc[idx])
                break

        if company_rank is None:
            continue

        if label in lower_is_better:
            company_rank = 100 - company_rank

        labels.append(label)
        company_values.append(company_rank)

        # The sector median is the 50th percentile reference.
        sector_values.append(50.0)

    if len(labels) < 3:
        raise ValueError(
            f"Insufficient sector KPI coverage for {company_id}"
        )

    fig = go.Figure()

    fig.add_trace(
        go.Scatterpolar(
            r=company_values,
            theta=labels,
            fill="toself",
            name=company_id,
        )
    )

    fig.add_trace(
        go.Scatterpolar(
            r=sector_values,
            theta=labels,
            mode="lines",
            name=f"{sector} Sector Median Reference",
            line=dict(dash="dash", width=2),
        )
    )

    fig.update_layout(
        title=f"{company_id} — Sector Quality Radar",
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

def export_missing_sector_radar_charts(output_dir=None):
    """Export sector-based radar charts only for companies without charts."""

    data = load_sector_radar_data()

    output_dir = Path(output_dir) if output_dir else RADAR_OUTPUT
    output_dir.mkdir(parents=True, exist_ok=True)

    existing = {
        path.name.replace("_radar.png", "").upper()
        for path in output_dir.glob("*_radar.png")
    }

    exported = []
    skipped = []

    for company_id in sorted(data["company_id"].dropna().unique()):
        company_id = str(company_id).strip().upper()

        # Preserve existing peer radar charts.
        if company_id in existing:
            continue

        try:
            fig = create_sector_radar_chart(company_id, data)

            output_path = output_dir / f"{company_id}_radar.png"

            fig.write_image(
                str(output_path),
                width=1200,
                height=900,
            )

            exported.append(company_id)

        except ValueError as error:
            skipped.append((company_id, str(error)))

    print(f"New charts exported: {len(exported)}")
    print(f"Companies skipped: {len(skipped)}")

    if skipped:
        print("Skipped companies:")
        for company_id, reason in skipped:
            print(f"{company_id}: {reason}")

    return exported, skipped
