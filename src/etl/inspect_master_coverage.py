from pathlib import Path
import pandas as pd

master = pd.read_csv("data/processed/curated/companies.csv")

print("MASTER COUNT:", len(master))
print("\nMASTER IDS:")
print(sorted(master["id"].dropna().astype(str).str.strip()))

print("\nMASTER COMPANY NAME SEARCH:")
terms = [
    "UltraTech",
    "Union Bank",
    "United Spirits",
    "Vedanta",
    "Wipro",
    "Zomato",
    "Zydus",
    "Varun Beverages",
    "Adani Total Gas",
]

for term in terms:
    matches = master[
        master["company_name"].astype(str).str.contains(
            term, case=False, na=False
        )
    ]

    print(f"\n{term}:")
    if matches.empty:
        print("  Not found")
    else:
        print(matches[["id", "company_name"]].to_string(index=False))