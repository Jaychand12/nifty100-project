from pathlib import Path
import sqlite3
import pandas as pd

DB_PATH = Path("db/nifty100.db")

with sqlite3.connect(DB_PATH) as conn:
    tables = pd.read_sql_query(
        "SELECT name FROM sqlite_master "
        "WHERE type='table' ORDER BY name",
        conn,
    )["name"].tolist()

    for table in tables:
        df = pd.read_sql_query(
            f'SELECT * FROM "{table}"',
            conn,
        )

        missing = df.isna().sum()
        missing = missing[missing > 0]

        print(f"\n{table}: {len(df)} rows")

        if missing.empty:
            print("  No missing values")
        else:
            print("  Missing values by column:")
            print(missing.to_string())