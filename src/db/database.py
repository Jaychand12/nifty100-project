from pathlib import Path
import sqlite3
import pandas as pd

DATA_DIR = Path("data/processed/curated")
DB_PATH = Path("db/nifty100.db")

TABLES = [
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
]


def load_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        for table in TABLES:
            file_path = DATA_DIR / f"{table}.csv"

            df = pd.read_csv(file_path, low_memory=False)

            df.to_sql(
                table,
                conn,
                if_exists="replace",
                index=False,
            )

            print(f"{table}: {len(df)} rows loaded")

        print("\nDatabase created:", DB_PATH.resolve())


if __name__ == "__main__":
    load_database()