from typing import Optional


def safe_divide(numerator: Optional[float], denominator: Optional[float]):
    if numerator is None or denominator is None:
        return None

    if denominator == 0:
        return None

    return numerator / denominator


def total_equity(equity_capital, reserves):
    if equity_capital is None or reserves is None:
        return None

    return equity_capital + reserves


def equity_ratio(equity, total_assets):
    result = safe_divide(equity, total_assets)
    return result * 100 if result is not None else None


def borrowings_to_assets_ratio(borrowings, total_assets):
    result = safe_divide(borrowings, total_assets)
    return result * 100 if result is not None else None


def fixed_assets_ratio(fixed_assets, total_assets):
    result = safe_divide(fixed_assets, total_assets)
    return result * 100 if result is not None else None


def investments_to_assets_ratio(investments, total_assets):
    result = safe_divide(investments, total_assets)
    return result * 100 if result is not None else None


def net_assets(total_assets, total_liabilities):
    if total_assets is None or total_liabilities is None:
        return None

    return total_assets - total_liabilities
def reconciliation_status(difference):
    if difference is None:
        return "MISSING_DATA"

    if difference == 0:
        return "PASS"

    if abs(difference) <= 1:
        return "ROUNDING"

    return "REVIEW"
def calculate_balance_sheet_kpis(db_path="db/nifty100.db"):
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT company_id, year, equity_capital, reserves,
               borrowings, fixed_assets, investments, total_assets,
               total_liabilities, other_liabilities
        FROM balancesheet
        ORDER BY company_id, year
    """).fetchall()

    conn.close()

    results = []

    for row in rows:
        equity = total_equity(row["equity_capital"], row["reserves"])

        difference = row["total_assets"] - (
            row["equity_capital"] + row["reserves"]
            + row["borrowings"] + row["other_liabilities"]
        )

        results.append({
            "company_id": row["company_id"],
            "period": row["year"],
            "equity": equity,
            "equity_ratio_pct": equity_ratio(equity, row["total_assets"]),
            "borrowings_to_assets_pct": borrowings_to_assets_ratio(
                row["borrowings"], row["total_assets"]
            ),
            "fixed_assets_to_assets_pct": fixed_assets_ratio(
                row["fixed_assets"], row["total_assets"]
            ),
            "investments_to_assets_pct": investments_to_assets_ratio(
                row["investments"], row["total_assets"]
            ),
            "reconciliation_difference": difference,
            "reconciliation_status": reconciliation_status(difference),
        })

    return results
def persist_balance_sheet_kpis(db_path="db/nifty100.db"):
    import sqlite3

    results = calculate_balance_sheet_kpis(db_path)

    conn = sqlite3.connect(db_path)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS balance_sheet_kpis (
            company_id TEXT NOT NULL,
            period TEXT NOT NULL,
            equity REAL,
            equity_ratio_pct REAL,
            borrowings_to_assets_pct REAL,
            fixed_assets_to_assets_pct REAL,
            investments_to_assets_pct REAL,
            reconciliation_difference REAL,
            reconciliation_status TEXT,
            PRIMARY KEY (company_id, period)
        )
    """)

    conn.executemany("""
        INSERT INTO balance_sheet_kpis (
            company_id, period, equity,
            equity_ratio_pct, borrowings_to_assets_pct,
            fixed_assets_to_assets_pct, investments_to_assets_pct,
            reconciliation_difference, reconciliation_status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(company_id, period) DO UPDATE SET
            equity = excluded.equity,
            equity_ratio_pct = excluded.equity_ratio_pct,
            borrowings_to_assets_pct = excluded.borrowings_to_assets_pct,
            fixed_assets_to_assets_pct = excluded.fixed_assets_to_assets_pct,
            investments_to_assets_pct = excluded.investments_to_assets_pct,
            reconciliation_difference = excluded.reconciliation_difference,
            reconciliation_status = excluded.reconciliation_status
    """, [
        (
            r["company_id"], r["period"], r["equity"],
            r["equity_ratio_pct"], r["borrowings_to_assets_pct"],
            r["fixed_assets_to_assets_pct"], r["investments_to_assets_pct"],
            r["reconciliation_difference"], r["reconciliation_status"]
        )
        for r in results
    ])

    conn.commit()
    conn.close()

    return len(results)