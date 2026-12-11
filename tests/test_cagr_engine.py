import sqlite3

from src.analytics.cagr_engine import (
    parse_period,
    calculate_cagr_records,
    persist_cagr,
)


def create_test_db(path):
    conn = sqlite3.connect(path)
    conn.execute("""
        CREATE TABLE profitandloss (
            company_id TEXT,
            year TEXT,
            sales REAL,
            net_profit REAL,
            eps REAL
        )
    """)
    conn.commit()
    conn.close()


def test_parse_period():
    assert parse_period("Mar 2020") == ("Mar", 2020)
    assert parse_period("Dec 2023") == ("Dec", 2023)
    assert parse_period("TTM") is None
    assert parse_period("Mar 2016 9m") is None
    assert parse_period("Mar 2023 15") is None


def test_calculate_three_year_cagr(tmp_path):
    db = tmp_path / "test.db"
    create_test_db(db)

    conn = sqlite3.connect(db)
    conn.executemany("""
        INSERT INTO profitandloss
        VALUES (?, ?, ?, ?, ?)
    """, [
        ("TEST", "Mar 2020", 100, 50, 10),
        ("TEST", "Mar 2021", 110, 55, 11),
        ("TEST", "Mar 2022", 121, 60, 12),
        ("TEST", "Mar 2023", 133.1, 66.55, 13.31),
    ])
    conn.commit()
    conn.close()

    records = calculate_cagr_records(db)

    assert len(records) == 1

    record = records[0]

    assert record["sales_cagr_3y_status"] == "NORMAL"
    assert round(record["sales_cagr_3y_pct"], 2) == 10.00
    assert record["pat_cagr_3y_status"] == "NORMAL"
    assert round(record["pat_cagr_3y_pct"], 2) == 10.00
    assert record["sales_cagr_5y_status"] == "MISSING_PERIOD"


def test_persistence_refresh_removes_stale_rows(tmp_path):
    db = tmp_path / "test.db"
    create_test_db(db)

    conn = sqlite3.connect(db)

    rows = []

    for company in ("A", "B"):
        rows.extend([
            (company, "Mar 2020", 100, 50, 10),
            (company, "Mar 2021", 110, 55, 11),
            (company, "Mar 2022", 121, 60, 12),
            (company, "Mar 2023", 133.1, 66.55, 13.31),
        ])

    conn.executemany("""
        INSERT INTO profitandloss
        VALUES (?, ?, ?, ?, ?)
    """, rows)

    conn.commit()
    conn.close()

    processed, persisted = persist_cagr(db)

    assert processed == 2
    assert persisted == 2

    conn = sqlite3.connect(db)
    conn.execute("""
        DELETE FROM profitandloss
        WHERE company_id = 'B'
    """)
    conn.commit()
    conn.close()

    processed, persisted = persist_cagr(db)

    assert processed == 1
    assert persisted == 1

    conn = sqlite3.connect(db)
    companies = conn.execute("""
        SELECT company_id FROM cagr_kpis
    """).fetchall()
    conn.close()

    assert companies == [("A",)]
