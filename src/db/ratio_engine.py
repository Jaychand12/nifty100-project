
import sqlite3
from pathlib import Path

from src.analytics.ratios import (
    net_profit_margin,
    operating_profit_margin,
    return_on_equity,
    return_on_assets,
    return_on_capital_employed,
    debt_to_equity,
    interest_coverage_ratio,
    asset_turnover,
    pre_tax_margin,
    liabilities_to_assets,
    borrowings_to_assets,
    fixed_asset_turnover,
)

DB_PATH = Path("db/nifty100.db")


def rounded(value):
    return round(value, 4) if value is not None else None


def build_ratio_engine():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT
                p.company_id, p.year, p.sales, p.operating_profit,
                p.other_income, p.interest, p.profit_before_tax,
                p.net_profit,
                b.equity_capital, b.reserves, b.borrowings,
                b.total_liabilities, b.fixed_assets, b.total_assets
            FROM profitandloss p
            LEFT JOIN balancesheet b
              ON p.company_id = b.company_id
             AND p.year = b.year
            ORDER BY p.company_id, p.year
        """).fetchall()

        output = []

        for r in rows:
            output.append((
                r["company_id"],
                r["year"],
                rounded(net_profit_margin(r["net_profit"], r["sales"])),
                rounded(operating_profit_margin(
                    r["operating_profit"], r["sales"]
                )),
                rounded(pre_tax_margin(
                    r["profit_before_tax"], r["sales"]
                )),
                rounded(return_on_equity(
                    r["net_profit"],
                    r["equity_capital"],
                    r["reserves"],
                )),
                rounded(return_on_assets(
                    r["net_profit"], r["total_assets"]
                )),
                rounded(return_on_capital_employed(
                    r["operating_profit"],
                    r["equity_capital"],
                    r["reserves"],
                    r["borrowings"],
                )),
                rounded(debt_to_equity(
                    r["borrowings"],
                    r["equity_capital"],
                    r["reserves"],
                )),
                rounded(interest_coverage_ratio(
                    r["operating_profit"],
                    r["other_income"],
                    r["interest"],
                )),
                rounded(asset_turnover(
                    r["sales"], r["total_assets"]
                )),
                rounded(liabilities_to_assets(
                    r["total_liabilities"], r["total_assets"]
                )),
                rounded(borrowings_to_assets(
                    r["borrowings"], r["total_assets"]
                )),
                rounded(fixed_asset_turnover(
                    r["sales"], r["fixed_assets"]
                )),
                "OK" if r["total_assets"] is not None
                else "MISSING_BALANCE_SHEET",
            ))

        conn.execute("""
            CREATE TABLE IF NOT EXISTS derived_kpis (
                company_id TEXT NOT NULL,
                year TEXT NOT NULL,
                net_profit_margin_pct REAL,
                operating_profit_margin_pct REAL,
                pre_tax_margin_pct REAL,
                return_on_equity_pct REAL,
                return_on_assets_pct REAL,
                return_on_capital_employed_pct REAL,
                debt_to_equity REAL,
                interest_coverage REAL,
                asset_turnover REAL,
                liabilities_to_assets_pct REAL,
                borrowings_to_assets_pct REAL,
                fixed_asset_turnover REAL,
                calculation_status TEXT,
                UNIQUE(company_id, year)
            );
        """)

        conn.executemany("""
            INSERT INTO derived_kpis VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            ON CONFLICT(company_id, year) DO UPDATE SET
                net_profit_margin_pct=excluded.net_profit_margin_pct,
                operating_profit_margin_pct=excluded.operating_profit_margin_pct,
                pre_tax_margin_pct=excluded.pre_tax_margin_pct,
                return_on_equity_pct=excluded.return_on_equity_pct,
                return_on_assets_pct=excluded.return_on_assets_pct,
                return_on_capital_employed_pct=excluded.return_on_capital_employed_pct,
                debt_to_equity=excluded.debt_to_equity,
                interest_coverage=excluded.interest_coverage,
                asset_turnover=excluded.asset_turnover,
                liabilities_to_assets_pct=excluded.liabilities_to_assets_pct,
                borrowings_to_assets_pct=excluded.borrowings_to_assets_pct,
                fixed_asset_turnover=excluded.fixed_asset_turnover,
                calculation_status=excluded.calculation_status
        """, output)

        conn.commit()
        print("Rows processed:", len(output))
        print("Table created/updated: derived_kpis")


if __name__ == "__main__":
    build_ratio_engine()
