
import sqlite3
from pathlib import Path

DB_PATH = Path("db/nifty100.db")


def test_derived_kpis_table_exists():
    with sqlite3.connect(DB_PATH) as conn:
        result = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type='table' AND name='derived_kpis'
        """).fetchone()

    assert result is not None


def test_derived_kpis_have_unique_company_year():
    with sqlite3.connect(DB_PATH) as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM derived_kpis"
        ).fetchone()[0]

        unique_pairs = conn.execute("""
            SELECT COUNT(*)
            FROM (
                SELECT DISTINCT company_id, year
                FROM derived_kpis
            )
        """).fetchone()[0]

    assert total == unique_pairs


def test_derived_kpis_row_count_matches_profitandloss():
    with sqlite3.connect(DB_PATH) as conn:
        source_count = conn.execute(
            "SELECT COUNT(*) FROM profitandloss"
        ).fetchone()[0]

        derived_count = conn.execute(
            "SELECT COUNT(*) FROM derived_kpis"
        ).fetchone()[0]

    assert derived_count == source_count


def test_derived_kpis_status_is_valid():
    with sqlite3.connect(DB_PATH) as conn:
        statuses = conn.execute("""
            SELECT DISTINCT calculation_status
            FROM derived_kpis
        """).fetchall()

    allowed = {"OK", "MISSING_BALANCE_SHEET"}
    assert all(row[0] in allowed for row in statuses)
