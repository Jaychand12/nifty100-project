import sqlite3
import csv
from pathlib import Path

DB_PATH = "db/nifty100.db"
OUTPUT = Path("data/processed/review/cashflow_kpi_audit.csv")

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

query = """
SELECT company_id, year,
       COUNT(*) AS period_count,
       MIN(operating_activity) AS operating_activity,
       MIN(investing_activity) AS investing_activity,
       MIN(financing_activity) AS financing_activity,
       MIN(net_cash_flow) AS net_cash_flow
FROM cashflow
GROUP BY company_id, year
ORDER BY company_id, year
"""

rows = conn.execute(query).fetchall()

with OUTPUT.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "company_id", "year", "period_count",
            "operating_activity", "investing_activity",
            "financing_activity", "net_cash_flow",
            "free_cash_flow", "status"
        ]
    )
    writer.writeheader()

    for row in rows:
        unique_period = row["period_count"] == 1

        fcf = None
        status = "REVIEW_DUPLICATE"

        if unique_period:
            cfo = row["operating_activity"]
            investing = row["investing_activity"]

            if cfo is None or investing is None:
                status = "MISSING_INPUT"
            else:
                fcf = cfo + investing
                status = "CALCULATED"

        writer.writerow({
            "company_id": row["company_id"],
            "year": row["year"],
            "period_count": row["period_count"],
            "operating_activity": row["operating_activity"],
            "investing_activity": row["investing_activity"],
            "financing_activity": row["financing_activity"],
            "net_cash_flow": row["net_cash_flow"],
            "free_cash_flow": fcf,
            "status": status
        })

conn.close()

print("Cashflow audit created:", OUTPUT)
print("Company/year periods:", len(rows))
print("Duplicate periods:", sum(r["period_count"] > 1 for r in rows))
print("Unique periods:", sum(r["period_count"] == 1 for r in rows))
