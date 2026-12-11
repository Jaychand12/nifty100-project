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
    expense_ratio,
    other_income_contribution,
    depreciation_intensity,
    equity_multiplier,
    cwip_intensity,
    cfo_margin,
)

from src.analytics.cashflow import (
    free_cash_flow,
    cfo_to_pat_ratio,
    capex_intensity,
    fcf_conversion,
    cashflow_quality_status,
)

DB_PATH = Path("db/nifty100.db")


def rounded(value):
    return round(value, 4) if value is not None else None


def build_ratio_engine():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            WITH cashflow_agg AS (
                SELECT
                    company_id,
                    year,
                    COUNT(*) AS cf_count,
                    CASE WHEN COUNT(*) = 1
                         THEN MAX(operating_activity) END AS cfo,
                    CASE WHEN COUNT(*) = 1
                         THEN MAX(investing_activity) END AS investing,
                    CASE WHEN COUNT(*) = 1
                         THEN MAX(financing_activity) END AS financing,
                    CASE WHEN COUNT(*) = 1
                         THEN MAX(net_cash_flow) END AS net_cash_flow
                FROM cashflow
                GROUP BY company_id, year
            )
            SELECT
                p.expenses,
                p.depreciation,
                p.company_id,
                p.year,
                p.sales,
                p.operating_profit,
                p.other_income,
                p.interest,
                p.profit_before_tax,
                p.net_profit,
                b.equity_capital,
                b.reserves,
                b.borrowings,
                b.total_liabilities,
                b.fixed_assets,
                b.cwip,
                b.total_assets,
                cf.cf_count,
                cf.cfo,
                cf.investing,
                cf.financing,
                cf.net_cash_flow
            FROM profitandloss p
            LEFT JOIN balancesheet b
              ON p.company_id = b.company_id
             AND p.year = b.year
            LEFT JOIN cashflow_agg cf
              ON p.company_id = cf.company_id
             AND p.year = cf.year
            ORDER BY p.company_id, p.year
        """).fetchall()

        output = []

        for r in rows:
            cfo = r["cfo"]
            investing = r["investing"]
            pat = r["net_profit"]
            sales = r["sales"]

            # Duplicate cash-flow periods remain ambiguous.
            if r["cf_count"] is not None and r["cf_count"] > 1:
                cfo = None
                investing = None
                fcf = None
                cfo_pat = None
                capex_pct = None
                fcf_pct = None
                cf_status = "REVIEW_DUPLICATE"
            elif r["cf_count"] is None:
                fcf = None
                cfo_pat = None
                capex_pct = None
                fcf_pct = None
                cf_status = "MISSING_CASHFLOW"
            else:
                fcf = free_cash_flow(cfo, investing)
                cfo_pat = cfo_to_pat_ratio(cfo, pat)
                capex_pct = capex_intensity(investing, sales)
                fcf_pct = fcf_conversion(fcf, pat)
                cf_status = cashflow_quality_status(cfo, pat)

            output.append((
                r["company_id"],
                r["year"],
                rounded(net_profit_margin(pat, sales)),
                rounded(operating_profit_margin(
                    r["operating_profit"], sales
                )),
                rounded(pre_tax_margin(r["profit_before_tax"], sales)),
                rounded(return_on_equity(
                    pat, r["equity_capital"], r["reserves"]
                )),
                rounded(return_on_assets(pat, r["total_assets"])),
                rounded(return_on_capital_employed(
                    r["operating_profit"],
                    r["equity_capital"],
                    r["reserves"],
                    r["borrowings"],
                )),
                rounded(debt_to_equity(
                    r["borrowings"], r["equity_capital"], r["reserves"]
                )),
                rounded(interest_coverage_ratio(
                    r["operating_profit"], r["other_income"], r["interest"]
                )),
                rounded(asset_turnover(sales, r["total_assets"])),
                rounded(liabilities_to_assets(
                    r["total_liabilities"], r["total_assets"]
                )),
                rounded(borrowings_to_assets(
                    r["borrowings"], r["total_assets"]
                )),
                rounded(fixed_asset_turnover(sales, r["fixed_assets"])),
                rounded(fcf),
                rounded(cfo_pat),
                rounded(capex_pct),
                                rounded(expense_ratio(r["expenses"], sales)),
                rounded(other_income_contribution(
                    r["other_income"], r["profit_before_tax"]
                )),
                rounded(depreciation_intensity(r["depreciation"], sales)),
                rounded(equity_multiplier(
                    r["total_assets"], r["equity_capital"], r["reserves"]
                )),
                rounded(cwip_intensity(r["cwip"], r["total_assets"])),
                rounded(cfo_margin(cfo, sales)),
                rounded(fcf_pct),
                cf_status,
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
                free_cash_flow_cr REAL,
                cfo_to_pat_ratio REAL,
                capex_intensity_pct REAL,
                fcf_conversion_pct REAL,
                expense_ratio_pct REAL,
                other_income_contribution_pct REAL,
                depreciation_intensity_pct REAL,
                equity_multiplier REAL,
                cwip_intensity_pct REAL,
                cfo_margin_pct REAL,
                cashflow_quality_status TEXT,
                calculation_status TEXT,
                UNIQUE(company_id, year)
            );
        """)

        # Add columns safely for an existing table created by earlier versions.
        existing = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(derived_kpis)")
        }

        new_columns = {
            "free_cash_flow_cr": "REAL",
            "cfo_to_pat_ratio": "REAL",
            "capex_intensity_pct": "REAL",
           "expense_ratio_pct": "REAL",
            "other_income_contribution_pct": "REAL",
            "depreciation_intensity_pct": "REAL",
            "equity_multiplier": "REAL",
            "cwip_intensity_pct": "REAL",
            "cfo_margin_pct": "REAL",
            "fcf_conversion_pct": "REAL",
            "cashflow_quality_status": "TEXT",
        }

        for column, datatype in new_columns.items():
            if column not in existing:
                conn.execute(
                    f"ALTER TABLE derived_kpis ADD COLUMN {column} {datatype}"
                )

        conn.executemany("""
            INSERT INTO derived_kpis (
                company_id, year,
                net_profit_margin_pct, operating_profit_margin_pct,
                pre_tax_margin_pct, return_on_equity_pct,
                return_on_assets_pct, return_on_capital_employed_pct,
                debt_to_equity, interest_coverage, asset_turnover,
                liabilities_to_assets_pct, borrowings_to_assets_pct,
                fixed_asset_turnover, free_cash_flow_cr,
                expense_ratio_pct,
                other_income_contribution_pct,
                depreciation_intensity_pct,
                equity_multiplier,
                cwip_intensity_pct,
                cfo_margin_pct,
                cfo_to_pat_ratio, capex_intensity_pct,
                fcf_conversion_pct, cashflow_quality_status,
                calculation_status
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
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
                expense_ratio_pct=excluded.expense_ratio_pct,
                other_income_contribution_pct=excluded.other_income_contribution_pct,
                depreciation_intensity_pct=excluded.depreciation_intensity_pct,
                equity_multiplier=excluded.equity_multiplier,
                cwip_intensity_pct=excluded.cwip_intensity_pct,
                cfo_margin_pct=excluded.cfo_margin_pct,
                free_cash_flow_cr=excluded.free_cash_flow_cr,
                cfo_to_pat_ratio=excluded.cfo_to_pat_ratio,
                capex_intensity_pct=excluded.capex_intensity_pct,
                fcf_conversion_pct=excluded.fcf_conversion_pct,
                cashflow_quality_status=excluded.cashflow_quality_status,
                calculation_status=excluded.calculation_status
        """, output)

        conn.commit()
        print("Rows processed:", len(output))
        print("Table created/updated: derived_kpis")


if __name__ == "__main__":
    build_ratio_engine()