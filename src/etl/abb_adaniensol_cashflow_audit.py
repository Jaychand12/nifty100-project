from pathlib import Path
import pandas as pd

from src.etl.excel_reader import read_excel_dataset

OUTPUT_FILE = Path("data/processed/review/abb_adaniensol_cashflow_match_audit.csv")

FIELDS = [
    "cash_from_operations_cr",
    "free_cash_flow_cr",
    "capex_cr",
]

def main():
    df, _ = read_excel_dataset("financial_ratios.xlsx")

    abb = df[df["company_id"] == "ABB"]
    adani = df[df["company_id"] == "ADANIENSOL"]

    matches = []

    for _, a in abb.iterrows():
        candidates = adani[adani["year"] == a["year"]]

        for _, b in candidates.iterrows():
            equal_fields = [
                field for field in FIELDS
                if pd.notna(a[field])
                and pd.notna(b[field])
                and a[field] == b[field]
            ]

            if len(equal_fields) == len(FIELDS):
                matches.append({
                    "period": a["year"],
                    "abb_id": a["id"],
                    "abb_source_excel_row": a["source_excel_row"],
                    "adaniensol_id": b["id"],
                    "adaniensol_source_excel_row": b["source_excel_row"],
                    "cash_from_operations_cr": a["cash_from_operations_cr"],
                    "free_cash_flow_cr": a["free_cash_flow_cr"],
                    "capex_cr": a["capex_cr"],
                    "all_three_cashflow_fields_match": True,
                    "interpretation": "Potential source contamination; not proof of attribution",
                })

    result = pd.DataFrame(matches)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT_FILE, index=False)

    print("Matching ABB/ADANIENSOL periods:", len(result))
    print(result.to_string(index=False))
    print("Saved:", OUTPUT_FILE)

if __name__ == "__main__":
    main()
