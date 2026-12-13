import pandas as pd
import pytest

from src.screener.engine import apply_filters


def sample_data():
    return pd.DataFrame({
        "company_id": ["A", "B", "C"],
        "return_on_equity_pct": [20, 10, 25],
        "debt_to_equity": [0.2, 0.8, 0.0],
        "interest_coverage": [5, 2, None],
        "free_cash_flow_cr": [100, 50, 200],
        "sales_cagr_5y_pct": [15, 8, 20],
        "pat_cagr_5y_pct": [12, 5, 18],
        "operating_profit_margin_pct": [18, 10, 22],
        "net_profit": [100, 50, 150],
        "eps_cagr_5y_pct": [10, 5, 15],
        "asset_turnover": [1.2, 0.8, 1.5],
        "sales": [1000, 500, 1500],
        "market_cap_crore": [10000, 5000, 15000],
        "pe_ratio": [20, 30, 15],
        "pb_ratio": [3, 4, 2],
        "dividend_yield_pct": [1, 2, 3],
        "composite_quality_score": [80, 60, 90],
        "broad_sector": ["Industrials", "Financials", "IT"],
    })


def test_roe_min_filter():
    result = apply_filters(sample_data(), {"roe_min": 15})
    assert set(result["company_id"]) == {"A", "C"}


def test_disabled_pe_filter_raises_error():
    with pytest.raises(ValueError, match="disabled"):
        apply_filters(sample_data(), {"pe_max": 25})


def test_disabled_pb_filter_raises_error():
    with pytest.raises(ValueError, match="disabled"):
        apply_filters(sample_data(), {"pb_max": 3})


def test_disabled_dividend_yield_filter_raises_error():
    with pytest.raises(ValueError, match="disabled"):
        apply_filters(sample_data(), {"dividend_yield_min": 2})


def test_disabled_market_cap_filter_raises_error():
    with pytest.raises(ValueError, match="disabled"):
        apply_filters(sample_data(), {"market_cap_min": 10000})


def test_unknown_filter_raises_error():
    with pytest.raises(ValueError, match="Unknown filter"):
        apply_filters(sample_data(), {"unknown_filter": 10})
from src.screener.engine import load_config, run_screener_preset


def test_six_presets_are_configured():
    config = load_config()
    assert len(config["presets"]) == 6


def test_all_presets_run():
    preset_names = load_config()["presets"].keys()

    for preset_name in preset_names:
        result = run_screener_preset(preset_name)
        assert isinstance(result, pd.DataFrame)
        assert "company_id" in result.columns


def test_unknown_preset_raises_error():
    with pytest.raises(ValueError, match="Unknown preset"):
        run_screener_preset("invalid_preset")