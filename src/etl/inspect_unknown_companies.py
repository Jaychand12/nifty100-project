from pathlib import Path
import pandas as pd

BASE = Path("data/processed/curated")
master = pd.read_csv(BASE / "companies.csv")

print("MASTER COMPANY COLUMNS:")
print(master.columns.tolist())
print("\nMASTER COMPANY SAMPLE:")
print(master.head(10).to_string(index=False))

unknown_ids = {
    "WIPRO", "ULTRACEMCO", "UNIONBANK", "UNITDSPR",
    "VEDL", "ZOMATO", "ZYDUSLIFE", "AGTL", "VBL"
}

for file in sorted(BASE.glob("*.csv")):
    if file.stem == "companies":
        continue

    df = pd.read_csv(file)

    if "company_id" not in df.columns:
        continue

    rows = df[df["company_id"].astype(str).str.strip().isin(unknown_ids)]

    if rows.empty:
        continue

    useful = [
        c for c in [
            "company_id", "ticker", "symbol", "company_name",
            "name", "year", "date", "sector"
        ] if c in rows.columns
    ]

    print(f"\n--- {file.stem} ---")
    print(rows[useful].drop_duplicates().head(20).to_string(index=False))
