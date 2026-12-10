from src.analytics.ratios import (
    pre_tax_margin,
    reported_tax_rate,
    liabilities_to_assets,
    borrowings_to_assets,
    fixed_asset_turnover,
)


def test_pre_tax_margin():
    assert pre_tax_margin(250, 1000) == 25


def test_pre_tax_margin_zero_sales():
    assert pre_tax_margin(250, 0) is None


def test_reported_tax_rate():
    assert reported_tax_rate(500, 25) == 25


def test_reported_tax_rate_loss():
    assert reported_tax_rate(-100, 20) is None
def test_liabilities_to_assets():
    assert liabilities_to_assets(600, 1000) == 60


def test_borrowings_to_assets():
    assert borrowings_to_assets(300, 1000) == 30


def test_fixed_asset_turnover():
    assert fixed_asset_turnover(1000, 250) == 4


def test_fixed_asset_turnover_zero():
    assert fixed_asset_turnover(1000, 0) is None
