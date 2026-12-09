from pathlib import Path
import sqlite3
import pandas as pd

DB_PATH = Path("db/nifty100.db")
OUTPUT_PATH = Path("reports/missing_value_summary.csv")

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

records = []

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

        for column in df.columns:
            missing = int(df[column].isna().sum())

            records.append({
                "table": table,
                "column": column,
                "total_rows": len(df),
                "missing_values": missing,
                "missing_percentage": round(
                    missing / len(df) * 100, 2
                ) if len(df) else 0,
            })

report = pd.DataFrame(records)
report = report[report["missing_values"] > 0]
report = report.sort_values(
    ["table", "missing_values"],
    ascending=[True, False],
)

report.to_csv(OUTPUT_PATH, index=False)

print(report.to_string(index=False))
print(f"\nReport saved to: {OUTPUT_PATH}")
print(f"Total missing cells: {report['missing_values'].sum()}")