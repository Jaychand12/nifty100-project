from src.analytics.balance_sheet import (
    total_equity,
    equity_ratio,
    borrowings_to_assets_ratio,
    fixed_assets_ratio,
    investments_to_assets_ratio,
    net_assets,
)


def test_total_equity():
    assert total_equity(100, 500) == 600


def test_equity_ratio():
    assert equity_ratio(600, 1000) == 60


def test_borrowings_to_assets():
    assert borrowings_to_assets_ratio(200, 1000) == 20


def test_fixed_assets_ratio():
    assert fixed_assets_ratio(300, 1000) == 30


def test_investments_to_assets():
    assert investments_to_assets_ratio(100, 1000) == 10


def test_net_assets():
    assert net_assets(1000, 700) == 300


def test_zero_assets():
    assert equity_ratio(100, 0) is None


def test_missing_data():
    assert net_assets(None, 500) is None
from src.analytics.balance_sheet import reconciliation_status


def test_reconciliation_exact():
    assert reconciliation_status(0) == "PASS"


def test_reconciliation_rounding():
    assert reconciliation_status(1) == "ROUNDING"
    assert reconciliation_status(-1) == "ROUNDING"


def test_reconciliation_review():
    assert reconciliation_status(5) == "REVIEW"


def test_reconciliation_missing():
    assert reconciliation_status(None) == "MISSING_DATA"