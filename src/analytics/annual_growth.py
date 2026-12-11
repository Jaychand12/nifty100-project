import re
import sqlite3
from pathlib import Path

from src.analytics.growth import year_over_year_growth

DB_PATH = Path("db/nifty100.db")

PERIOD_PATTERN = re.compile(r"^(Mar|Jun|Sep|Dec)\s+(\d{4})$", re.IGNORECASE)


def parse_annual_period(period):
    if not period:
        return None

    match = PERIOD_PATTERN.match(period.strip())

    if not match:
        return None

    month = match.group(1).title()
    year = int(match.group(2))

    return month, year


def calculate_annual_growth(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT company_id, year, sales, operating_profit, net_profit, eps
        FROM profitandloss
        ORDER BY company_id, year
    """).fetchall()

    conn.close()

    grouped = {}

    for row in rows:
        parsed = parse_annual_period(row["year"])

        if parsed is None:
            continue

        month, year = parsed
        key = (row["company_id"], month)

        grouped.setdefault(key, {})[year] = dict(row)

    results = []

    for (company_id, month), annual_records in grouped.items():
        years = sorted(annual_records)

        for current_year in years:
            previous_year = current_year - 1

            if previous_year not in annual_records:
                continue

            previous = annual_records[previous_year]
            current = annual_records[current_year]

            sales_growth = year_over_year_growth(
                previous["sales"], current["sales"]
            )

            operating_profit_growth = year_over_year_growth(
                previous["operating_profit"], current["operating_profit"]
            )

            pat_growth = year_over_year_growth(
                previous["net_profit"], current["net_profit"]
            )

            eps_growth = year_over_year_growth(
                previous["eps"], current["eps"]
            )

            results.append({
                "company_id": company_id,
                "period": f"{month} {current_year}",
                "previous_period": f"{month} {previous_year}",
                "sales_growth_pct": sales_growth[0],
                "sales_growth_status": sales_growth[1],
                "operating_profit_growth_pct": operating_profit_growth[0],
                "operating_profit_growth_status": operating_profit_growth[1],
                "pat_growth_pct": pat_growth[0],
                "pat_growth_status": pat_growth[1],
                "eps_growth_pct": eps_growth[0],
                "eps_growth_status": eps_growth[1],
            })

    return results


if __name__ == "__main__":
    growth = calculate_annual_growth()

    print("Annual growth records:", len(growth))

    for row in growth[:10]:
        print(row)
def persist_annual_growth(db_path=DB_PATH):
    results = calculate_annual_growth(db_path)

    conn = sqlite3.connect(db_path)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS annual_growth_kpis (
            company_id TEXT NOT NULL,
            period TEXT NOT NULL,
            previous_period TEXT NOT NULL,
            sales_growth_pct REAL,
            sales_growth_status TEXT,
            operating_profit_growth_pct REAL,
            operating_profit_growth_status TEXT,
            pat_growth_pct REAL,
            pat_growth_status TEXT,
            eps_growth_pct REAL,
            eps_growth_status TEXT,
            PRIMARY KEY (company_id, period)
        )
    """)

    conn.executemany("""
        INSERT INTO annual_growth_kpis (
            company_id, period, previous_period,
            sales_growth_pct, sales_growth_status,
            operating_profit_growth_pct, operating_profit_growth_status,
            pat_growth_pct, pat_growth_status,
            eps_growth_pct, eps_growth_status
        )
        VALUES (
            :company_id, :period, :previous_period,
            :sales_growth_pct, :sales_growth_status,
            :operating_profit_growth_pct, :operating_profit_growth_status,
            :pat_growth_pct, :pat_growth_status,
            :eps_growth_pct, :eps_growth_status
        )
        ON CONFLICT(company_id, period) DO UPDATE SET
            previous_period = excluded.previous_period,
            sales_growth_pct = excluded.sales_growth_pct,
            sales_growth_status = excluded.sales_growth_status,
            operating_profit_growth_pct = excluded.operating_profit_growth_pct,
            operating_profit_growth_status = excluded.operating_profit_growth_status,
            pat_growth_pct = excluded.pat_growth_pct,
            pat_growth_status = excluded.pat_growth_status,
            eps_growth_pct = excluded.eps_growth_pct,
            eps_growth_status = excluded.eps_growth_status
    """, results)

    conn.commit()

    count = conn.execute(
        "SELECT COUNT(*) FROM annual_growth_kpis"
    ).fetchone()[0]

    conn.close()

    return len(results), count
