
import pandas as pd
import pytest

from src.analytics.peer_engine import (
    PEER_METRICS,
    calculate_peer_comparisons,
)


@pytest.fixture
def sample_peer_data():
    return pd.DataFrame(
        {
            "peer_group_name": ["IT", "IT", "IT", "IT"],
            "company_id": ["AAA", "BBB", "CCC", "DDD"],
            "is_benchmark": [1, 0, 0, 0],
            "roe_pct": [10, 20, 30, 40],
            "debt_to_equity": [4, 3, 2, 1],
            "roce_pct": [10, 20, 30, 40],
            "net_profit_margin_pct": [5, 10, 15, 20],
            "operating_profit_margin_pct": [5, 10, 15, 20],
            "interest_coverage": [1, 2, 3, 4],
            "asset_turnover": [0.5, 1, 1.5, 2],
            "free_cash_flow_cr": [10, 20, 30, 40],
            "sales_cagr_5y_pct": [2, 4, 6, 8],
            "pat_cagr_5y_pct": [3, 6, 9, 12],
        }
    )


def test_peer_metrics_contains_ten_metrics():
    assert len(PEER_METRICS) == 10


def test_percentiles_calculated_within_peer_group(sample_peer_data):
    result = calculate_peer_comparisons(sample_peer_data)

    assert result["roe_pct_percentile"].tolist() == [
        25.0, 50.0, 75.0, 100.0
    ]


def test_lower_debt_gets_higher_quality_percentile(sample_peer_data):
    result = calculate_peer_comparisons(sample_peer_data)

    quality = result["debt_to_equity_quality_percentile"].tolist()

    assert quality == [0.0, 25.0, 50.0, 75.0]


def test_peer_median_is_calculated(sample_peer_data):
    result = calculate_peer_comparisons(sample_peer_data)

    assert result["roe_pct_peer_median"].tolist() == [
        25.0, 25.0, 25.0, 25.0
    ]


def test_benchmark_value_is_mapped(sample_peer_data):
    result = calculate_peer_comparisons(sample_peer_data)

    assert result["roe_pct_benchmark"].tolist() == [
        10, 10, 10, 10
    ]


def test_missing_metric_remains_missing():
    data = pd.DataFrame(
        {
            "peer_group_name": ["IT", "IT"],
            "company_id": ["AAA", "BBB"],
            "is_benchmark": [1, 0],
            "roe_pct": [10, None],
        }
    )

    result = calculate_peer_comparisons(data)

    assert pd.isna(result.loc[1, "roe_pct_percentile"])
    assert pd.isna(
        result.loc[1, "roe_pct_quality_percentile"]
    )


def test_missing_required_columns_raise_error():
    data = pd.DataFrame({"company_id": ["AAA"]})

    with pytest.raises(ValueError, match="Missing required"):
        calculate_peer_comparisons(data)
