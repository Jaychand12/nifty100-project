from src.analytics.ratios import (
    debt_to_equity,
    interest_coverage_ratio,
    net_debt,
    asset_turnover,
    high_leverage_flag,
    icr_warning,
)
import pytest

from src.analytics.ratios import (
    net_profit_margin,
    operating_profit_margin,
    return_on_equity,
    return_on_assets,
    return_on_capital_employed,
)


def test_net_profit_margin():
    assert net_profit_margin(200, 1000) == 20


def test_npm_zero_sales():
    assert net_profit_margin(100, 0) is None


def test_operating_profit_margin():
    assert operating_profit_margin(150, 1000) == 15


def test_opm_zero_sales():
    assert operating_profit_margin(150, 0) is None


def test_roe():
    assert return_on_equity(100, 50, 450) == 20


def test_roe_negative_equity():
    assert return_on_equity(100, 50, -100) is None


def test_roa():
    assert return_on_assets(100, 2000) == 5


def test_roce():
    assert return_on_capital_employed(150, 100, 400, 500) == 15
def test_debt_to_equity():
    assert debt_to_equity(500, 100, 400) == 1


def test_debt_free_company():
    assert debt_to_equity(0, 100, 400) == 0.0


def test_negative_equity_debt_ratio():
    assert debt_to_equity(100, 50, -100) is None


def test_interest_coverage():
    assert interest_coverage_ratio(200, 50, 50) == 5


def test_zero_interest():
    assert interest_coverage_ratio(200, 50, 0) is None


def test_net_debt():
    assert net_debt(500, 100) == 400


def test_asset_turnover():
    assert asset_turnover(1000, 500) == 2


def test_high_leverage_warning():
    assert high_leverage_flag(6, "Industrials") is True
    assert high_leverage_flag(6, "Financials") is False


def test_icr_warning():
    assert icr_warning(1.2) is True
    assert icr_warning(2.0) is False