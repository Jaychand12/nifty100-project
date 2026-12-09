
import pytest

from src.etl.loader import normalize_year, normalize_ticker


@pytest.mark.parametrize(
    "value, expected",
    [
        (2024, 2024),
        ("2024", 2024),
        ("FY 2024", 2024),
        ("2023-24", 2024),
        ("2024-25", 2025),
        ("FY 2023-24", 2024),
    ],
)
def test_normalize_year(value, expected):
    assert normalize_year(value) == expected


@pytest.mark.parametrize(
    "value",
    [None, "", "hello", "2023-25", "1800"],
)
def test_invalid_year(value):
    with pytest.raises(ValueError):
        normalize_year(value)


@pytest.mark.parametrize(
    "value, expected",
    [
        (" tcs ", "TCS"),
        ("reliance.ns", "RELIANCE"),
        ("  infy.bo ", "INFY"),
        ("M&M", "M&M"),
    ],
)
def test_normalize_ticker(value, expected):
    assert normalize_ticker(value) == expected


def test_empty_ticker():
    with pytest.raises(ValueError):
        normalize_ticker(" ")
