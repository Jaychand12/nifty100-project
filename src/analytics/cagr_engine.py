import re
import sqlite3
from pathlib import Path

from src.analytics.cagr import calculate_cagr

DB_PATH = Path("db/nifty100.db")
PERIOD_PATTERN = re.compile(r"^(Mar|Jun|Sep|Dec)\s+(\d{4})$", re.IGNORECASE)

METRICS = {
    "sales": "sales",
    "pat": "net_profit",
    "eps": "eps",
}

HORIZONS = (3, 5, 10)


def parse_period(period):
    if not period:
        return None

    match = PERIOD_PATTERN.fullmatch(period.strip())

    if not match:
        return None

    return match.group(1).title(), int(match.group(2))


def calculate_cagr_records(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT company_id, year, sales, net_profit, eps
        FROM profitandloss
    """).fetchall()

    conn.close()

    grouped = {}

    for row in rows:
        parsed = parse_period(row["year"])

        if parsed is None:
            continue

        fiscal_month, fiscal_year = parsed
        key = (row["company_id"], fiscal_month)

        grouped.setdefault(key, {})[fiscal_year] = dict(row)

    results = []

    for (company_id, fiscal_month), annual_records in grouped.items():
        latest_year = max(annual_records)
        latest = annual_records[latest_year]

        result = {
            "company_id": company_id,
            "fiscal_month": fiscal_month,
            "latest_period": f"{fiscal_month} {latest_year}",
        }

        for horizon in HORIZONS:
            start_year = latest_year - horizon
            start = annual_records.get(start_year)

            for metric, column in METRICS.items():
                if start is None:
                    value, status = None, "MISSING_PERIOD"
                else:
                    value, status = calculate_cagr(
                        start[column],
                        latest[column],
                        horizon,
                    )

                result[f"{metric}_cagr_{horizon}y_pct"] = value
                result[f"{metric}_cagr_{horizon}y_status"] = status

        results.append(result)

    return results


def persist_cagr(db_path=DB_PATH):
    results = calculate_cagr_records(db_path)

    metric_columns = [
        f"{metric}_cagr_{horizon}y_pct"
        for metric in METRICS
        for horizon in HORIZONS
    ]

    # Keep only company/fiscal-month records with at least one
    # successfully calculated CAGR value.
    results = [
        row for row in results
        if any(row[column] is not None for column in metric_columns)
    ]

    columns = []

    for metric in METRICS:
        for horizon in HORIZONS:
            columns.extend([
                f"{metric}_cagr_{horizon}y_pct",
                f"{metric}_cagr_{horizon}y_status",
            ])

    definitions = ", ".join(
        f"{column} REAL" if column.endswith("_pct")
        else f"{column} TEXT"
        for column in columns
    )

    conn = sqlite3.connect(db_path)

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cagr_kpis (
                company_id TEXT NOT NULL,
                fiscal_month TEXT NOT NULL,
                latest_period TEXT NOT NULL,
                """ + definitions + """,
                PRIMARY KEY (company_id, fiscal_month)
            )
        """)

        # Remove stale records and rebuild the table from current results.
        conn.execute("DELETE FROM cagr_kpis")

        all_columns = [
            "company_id",
            "fiscal_month",
            "latest_period",
        ] + columns

        placeholders = ", ".join(
            ":" + column for column in all_columns
        )

        conn.executemany(
            f"""
            INSERT INTO cagr_kpis ({", ".join(all_columns)})
            VALUES ({placeholders})
            """,
            results,
        )

        conn.commit()

        count = conn.execute(
            "SELECT COUNT(*) FROM cagr_kpis"
        ).fetchone()[0]

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    return len(results), count


if __name__ == "__main__":
    records = calculate_cagr_records()

    print("Calculated CAGR records:", len(records))
    print("Sample:", records[:3])

    processed, persisted = persist_cagr()

    print("Processed:", processed)
    print("Persisted rows:", persisted)
