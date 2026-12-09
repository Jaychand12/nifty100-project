from pathlib import Path
import pandas as pd

BASE = Path("data/processed/curated")
MASTER = pd.read_csv(BASE / "companies.csv")

master_ids = set(MASTER["id"].dropna().astype(str).str.strip())

datasets = [
    "analysis",
    "balancesheet",
    "cashflow",
    "documents",
    "financial_ratios",
    "market_cap",
    "peer_groups",
    "profitandloss",
    "prosandcons",
    "sectors",
    "stock_prices",
]

results = []

for name in datasets:
    df = pd.read_csv(BASE / f"{name}.csv")

    if "company_id" not in df.columns:
        continue

    ids = set(df["company_id"].dropna().astype(str).str.strip())
    unknown = sorted(ids - master_ids)

    print(f"\n{name}: {len(unknown)} unknown IDs")

    for ticker in unknown:
        print("  ", ticker)
        results.append({
            "dataset": name,
            "unknown_company_id": ticker,
        })

output = Path("data/processed/company_id_discrepancies.csv")
pd.DataFrame(results).to_csv(output, index=False)

print(f"\nAudit saved to {output}")