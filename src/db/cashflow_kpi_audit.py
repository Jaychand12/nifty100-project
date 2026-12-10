import sqlite3
import csv
from pathlib import Path

DB_PATH = "db/nifty100.db"
OUTPUT = Path("data/processed/review/cashflow_kpi_audit.csv")

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

query = """
SELECT
    company_id,
    year,
    COUNT(*) AS period_count,
    CASE WHEN COUNT(*) = 1 THEN MAX(operating_activity) END AS operating_activity,
    CASE WHEN COUNT(*) = 1 THEN MAX(investing_activity) END AS investing_activity,
    CASE WHEN COUNT(*) = 1 THEN MAX(financing_activity) END AS financing_activity,
    CASE WHEN COUNT(*) = 1 THEN MAX(net_cash_flow) END AS net_cash_flow
FROM cashflow
GROUP BY company_id, year
ORDER BY company_id, year
"""

rows = conn.execute(query).fetchall()

with OUTPUT.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "company_id",
            "year",
            "period_count",
            "operating_activity",
            "investing_activity",
            "financing_activity",
            "net_cash_flow",
            "free_cash_flow",
            "status",
        ],
    )
    writer.writeheader()

    for row in rows:
        fcf = None

        if row["period_count"] > 1:
            status = "REVIEW_DUPLICATE"
        elif (
            row["operating_activity"] is None
            or row["investing_activity"] is None
        ):
            status = "MISSING_INPUT"
        else:
            fcf = (
                row["operating_activity"]
                + row["investing_activity"]
            )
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
            "status": status,
        })

conn.close()

print("Cashflow audit created:", OUTPUT)
print("Company/year periods:", len(rows))
print("Duplicate periods:", sum(r["period_count"] > 1 for r in rows))
print("Unique periods:", sum(r["period_count"] == 1 for r in rows))