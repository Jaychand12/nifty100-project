import sqlite3
from pathlib import Path

DB_PATH = Path("db/nifty100.db")


def test_database_exists():
    assert DB_PATH.exists()


def test_expected_tables_exist():
    expected = {
        "analysis",
        "balancesheet",
        "cashflow",
        "companies",
        "documents",
        "financial_ratios",
        "market_cap",
        "peer_groups",
        "profitandloss",
        "prosandcons",
        "sectors",
        "stock_prices",
    }

    with sqlite3.connect(DB_PATH) as conn:
        actual = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }

    assert expected.issubset(actual)


def test_company_count():
    with sqlite3.connect(DB_PATH) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM companies"
        ).fetchone()[0]

    assert count == 100


def test_database_integrity():
    with sqlite3.connect(DB_PATH) as conn:
        result = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

    assert result == "ok"