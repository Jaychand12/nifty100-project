import pytest

from src.analytics.cashflow import (
    safe_divide,
    free_cash_flow,
    cfo_to_pat_ratio,
    capex_intensity,
    fcf_conversion,
    cashflow_quality_status,
)


def test_safe_divide():
    assert safe_divide(10, 2) == 5
    assert safe_divide(10, 0) is None
    assert safe_divide(None, 2) is None


def test_free_cash_flow():
    assert free_cash_flow(100, -40) == 60
    assert free_cash_flow(100, 20) == 120
    assert free_cash_flow(None, -40) is None


def test_cfo_to_pat_ratio():
    assert cfo_to_pat_ratio(120, 100) == 1.2
    assert cfo_to_pat_ratio(100, 0) is None
    assert cfo_to_pat_ratio(None, 100) is None


def test_capex_intensity():
    assert capex_intensity(-25, 100) == 25
    assert capex_intensity(25, 0) is None
    assert capex_intensity(None, 100) is None


def test_fcf_conversion():
    assert fcf_conversion(80, 100) == 80
    assert fcf_conversion(80, 0) is None
    assert fcf_conversion(None, 100) is None


def test_cashflow_quality_status():
    assert cashflow_quality_status(120, 100) == "STRONG"
    assert cashflow_quality_status(80, 100) == "MODERATE"
    assert cashflow_quality_status(50, 100) == "WEAK"
    assert cashflow_quality_status(-20, 100) == "NEGATIVE_CFO"
    assert cashflow_quality_status(100, -10) == "PAT_NON_POSITIVE"
    assert cashflow_quality_status(None, 100) == "MISSING_DATA"
