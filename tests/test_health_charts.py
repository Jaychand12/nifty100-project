
import pandas as pd
import pytest
import plotly.graph_objects as go

from src.visualization.health_charts import (
    create_sector_health_heatmap,
    create_company_radar_chart,
)


def test_sector_health_heatmap_returns_figure():
    data = pd.DataFrame({
        "broad_sector": ["Energy", "Energy", "IT", "IT"],
        "health_band": ["Good", "Average", "Excellent", "Weak"],
    })

    fig = create_sector_health_heatmap(data)

    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 1


def test_company_radar_chart_returns_figure():
    data = pd.DataFrame({
        "company_id": ["TEST", "OTHER"],
        "roe_pct_quality_percentile": [80, 50],
        "roce_pct_quality_percentile": [70, 40],
        "debt_to_equity_quality_percentile": [90, 60],
    })

    fig = create_company_radar_chart("TEST", data)

    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 2


def test_radar_chart_unknown_company_raises_error():
    data = pd.DataFrame({
        "company_id": ["TEST"],
        "roe_pct_quality_percentile": [80],
    })

    with pytest.raises(ValueError, match="Company not found"):
        create_company_radar_chart("UNKNOWN", data)
