import sqlite3
import pandas as pd

DB_PATH = "db/nifty100.db"

checks = {
    "financial_ratios": [
        "interest_coverage",
        "operating_profit_margin_pct",
        "earnings_per_share",
        "dividend_payout_ratio_pct",
    ],
    "profitandloss": [
        "dividend_payout",
        "tax_percentage",
        "opm_percentage",
        "operating_profit",
        "eps",
    ],
}

with sqlite3.connect(DB_PATH) as conn:
    for table, columns in checks.items():
        df = pd.read_sql_query(
            f'SELECT * FROM "{table}"',
            conn,
        )

        print(f"\n{'=' * 60}")
        print(table)

        for column in columns:
            missing = df[df[column].isna()]

            if not missing.empty:
                print(f"\nMissing: {column}")
                print(missing.to_string(index=False))