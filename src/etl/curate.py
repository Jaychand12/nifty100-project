from pathlib import Path
import pandas as pd
from src.etl.excel_reader import read_excel_dataset

OUTPUT_DIR = Path("data/processed/curated")
REVIEW_DIR = Path("data/processed/review")

BUSINESS_KEYS = {
    "analysis.xlsx": ["id"],
    "balancesheet.xlsx": ["company_id", "year"],
    "cashflow.xlsx": ["company_id", "year"],
    "companies.xlsx": ["id"],
    "documents.xlsx": ["company_id", "year"],
    "financial_ratios.xlsx": ["company_id", "year"],
    "market_cap.xlsx": ["company_id", "year"],
    "peer_groups.xlsx": ["peer_group_name", "company_id"],
    "profitandloss.xlsx": ["company_id", "year"],
    "prosandcons.xlsx": ["id"],
    "sectors.xlsx": ["company_id"],
    "stock_prices.xlsx": ["company_id", "date"],
}

GENERATED_COLUMNS = {
    "source_excel_row",
    "source_file",
}


def curate_dataset(filename):
    df, metadata = read_excel_dataset(filename)
    df = df.copy()
    df["source_file"] = filename

    keys = BUSINESS_KEYS[filename]

    missing_keys = [key for key in keys if key not in df.columns]
    if missing_keys:
        raise ValueError(
            f"{filename}: missing business key columns {missing_keys}"
        )

    payload_columns = [
        col for col in df.columns
        if col not in GENERATED_COLUMNS
        and (col != "id" or col in keys)
    ]

    curated_rows = []
    exact_duplicate_rows = []
    conflict_rows = []

    exact_duplicate_groups = 0
    conflicting_groups = 0

    grouped = df.groupby(keys, dropna=False, sort=False)

    for _, group in grouped:
        if len(group) == 1:
            curated_rows.append(group.iloc[0])
            continue

        unique_payloads = group[payload_columns].drop_duplicates()

        if len(unique_payloads) == 1:
            exact_duplicate_groups += 1
            curated_rows.append(group.iloc[0])

            exact_duplicate_rows.extend(
                group.iloc[1:].to_dict("records")
            )
        else:
            conflicting_groups += 1
            conflict_rows.extend(group.to_dict("records"))

            # Preserve every conflicting record.
            curated_rows.extend(
                row for _, row in group.iterrows()
            )

    curated = pd.DataFrame(curated_rows, columns=df.columns)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)

    stem = Path(filename).stem

    curated.to_csv(OUTPUT_DIR / f"{stem}.csv", index=False)

    if conflict_rows:
        pd.DataFrame(conflict_rows).to_csv(
            REVIEW_DIR / f"{stem}_conflicts.csv",
            index=False,
        )

    if exact_duplicate_rows:
        pd.DataFrame(exact_duplicate_rows).to_csv(
            REVIEW_DIR / f"{stem}_exact_duplicates_removed.csv",
            index=False,
        )

    return {
        "dataset": filename,
        "source_rows": len(df),
        "curated_rows": len(curated),
        "removed_exact_duplicates": len(exact_duplicate_rows),
        "exact_duplicate_groups": exact_duplicate_groups,
        "conflicting_groups": conflicting_groups,
        "conflict_rows": len(conflict_rows),
        "business_key": ", ".join(keys),
    }


def main():
    summaries = []

    for filename in BUSINESS_KEYS:
        summary = curate_dataset(filename)
        summaries.append(summary)

        print(
            f"{filename}: "
            f"{summary['source_rows']} -> "
            f"{summary['curated_rows']} rows | "
            f"exact removed={summary['removed_exact_duplicates']} | "
            f"conflicts={summary['conflicting_groups']}"
        )

    summary_df = pd.DataFrame(summaries)
    summary_df.to_csv(
        "data/processed/curation_summary.csv",
        index=False,
    )

    print("\nCuration summary saved.")
    print(summary_df.to_string(index=False))


if __name__ == "__main__":
    main()
