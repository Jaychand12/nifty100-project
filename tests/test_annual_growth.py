import sqlite3

from src.analytics.annual_growth import (
    parse_annual_period,
    calculate_annual_growth,
)


def test_parse_annual_period():
    assert parse_annual_period("Mar 2024") == ("Mar", 2024)


def test_parse_ttm_period():
    assert parse_annual_period("TTM") is None


def test_parse_invalid_period():
    assert parse_annual_period("2024") is None


def test_annual_growth_skips_missing_year(tmp_path):
    db_path = tmp_path / "test.db"

    conn = sqlite3.connect(db_path)

    conn.execute("""
        CREATE TABLE profitandloss (
            company_id TEXT,
            year TEXT,
            sales REAL,
            operating_profit REAL,
            net_profit REAL,
            eps REAL
        )
    """)

    conn.executemany("""
        INSERT INTO profitandloss VALUES (?, ?, ?, ?, ?, ?)
    """, [
        ("TEST", "Mar 2021", 100, 20, 10, 5),
        ("TEST", "Mar 2023", 150, 30, 15, 7),
    ])

    conn.commit()
    conn.close()

    results = calculate_annual_growth(db_path)

    assert results == []
