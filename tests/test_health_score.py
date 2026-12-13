import pandas as pd

from src.analytics.health_score import calculate_health_score


def test_health_score_calculates_average():
    data = pd.DataFrame({
        "roe_pct_quality_percentile": [80.0],
        "roce_pct_quality_percentile": [60.0],
        "net_profit_margin_pct_quality_percentile": [40.0],
        "operating_profit_margin_pct_quality_percentile": [60.0],
        "debt_to_equity_quality_percentile": [80.0],
        "interest_coverage_quality_percentile": [60.0],
        "asset_turnover_quality_percentile": [40.0],
        "free_cash_flow_cr_quality_percentile": [60.0],
        "sales_cagr_5y_pct_quality_percentile": [80.0],
        "pat_cagr_5y_pct_quality_percentile": [40.0],
    })

    result = calculate_health_score(data)

    assert result.loc[0, "health_score"] == 60.0
    assert result.loc[0, "health_band"] == "Average"
    assert result.loc[0, "metric_coverage"] == 10


def test_insufficient_coverage_has_no_score():
    data = pd.DataFrame({
        "roe_pct_quality_percentile": [80.0],
        "roce_pct_quality_percentile": [60.0],
        "net_profit_margin_pct_quality_percentile": [40.0],
        "operating_profit_margin_pct_quality_percentile": [60.0],
        "debt_to_equity_quality_percentile": [80.0],
        "interest_coverage_quality_percentile": [60.0],
    })

    result = calculate_health_score(data)

    assert pd.isna(result.loc[0, "health_score"])
    assert pd.isna(result.loc[0, "health_band"])
    assert result.loc[0, "metric_coverage"] == 6