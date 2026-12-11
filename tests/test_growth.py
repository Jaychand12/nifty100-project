from src.analytics.growth import year_over_year_growth


def test_positive_growth():
    assert year_over_year_growth(100, 120) == (20.0, "NORMAL")


def test_negative_growth():
    assert year_over_year_growth(100, 80) == (-20.0, "NORMAL")


def test_zero_base():
    assert year_over_year_growth(0, 80) == (None, "ZERO_BASE")


def test_negative_base():
    assert year_over_year_growth(-10, 20) == (None, "NEGATIVE_BASE")


def test_missing_data():
    assert year_over_year_growth(None, 20) == (None, "MISSING_DATA")
