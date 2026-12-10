from src.analytics.cagr import calculate_cagr


def test_normal_cagr():
    value, status = calculate_cagr(100, 121, 2)
    assert round(value, 2) == 10.00
    assert status == "NORMAL"


def test_zero_base():
    value, status = calculate_cagr(0, 100, 5)
    assert value is None
    assert status == "ZERO_BASE"


def test_turnaround():
    value, status = calculate_cagr(-100, 100, 5)
    assert value is None
    assert status == "TURNAROUND"


def test_decline_to_loss():
    value, status = calculate_cagr(100, -50, 3)
    assert value is None
    assert status == "DECLINE_TO_LOSS"


def test_both_negative():
    value, status = calculate_cagr(-100, -50, 3)
    assert value is None
    assert status == "BOTH_NEGATIVE"


def test_missing_data():
    value, status = calculate_cagr(None, 100, 3)
    assert value is None
    assert status == "MISSING_DATA"


def test_invalid_period():
    value, status = calculate_cagr(100, 150, 0)
    assert value is None
    assert status == "INVALID_PERIOD"


def test_zero_end_value():
    value, status = calculate_cagr(100, 0, 3)
    assert value == -100.0
    assert status == "NORMAL"