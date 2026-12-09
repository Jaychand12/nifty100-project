
from pathlib import Path

import pandas as pd

from src.etl.excel_reader import read_excel_dataset


RAW_DIR = Path("data/raw")
OUTPUT_DIR = Path("data/processed")


def run_ingestion_audit():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    datasets = {}
    audit_rows = []

    for path in sorted(RAW_DIR.glob("*.xlsx")):
        df, metadata = read_excel_dataset(path.name)
        datasets[path.stem] = df

        duplicate_ids = 0
        if "id" in df.columns:
            duplicate_ids = int(df["id"].duplicated().sum())

        payload_columns = [
            column
            for column in df.columns
            if column not in {"id", "source_excel_row"}
        ]

        exact_duplicate_payloads = int(
            df[payload_columns].duplicated().sum()
        )

        repeated_company_year_groups = 0
        if {"company_id", "year"}.issubset(df.columns):
            repeated_company_year_groups = int(
                (
                    df.groupby(["company_id", "year"], dropna=False)
                    .size()
                    .gt(1)
                ).sum()
            )

        audit_rows.append(
            {
                "dataset": path.stem,
                "records": len(df),
                "columns": len(df.columns),
                "header_row": metadata["header_row"],
                "missing_cells": int(df.isna().sum().sum()),
                "columns_with_missing": int(df.isna().any().sum()),
                "duplicate_ids": duplicate_ids,
                "exact_duplicate_payload_rows": exact_duplicate_payloads,
                "repeated_company_year_groups": repeated_company_year_groups,
            }
        )

    audit = pd.DataFrame(audit_rows)

    output_path = OUTPUT_DIR / "ingestion_audit.csv"
    audit.to_csv(output_path, index=False)

    print(audit.to_string(index=False))
    print(f"\nAudit saved to: {output_path}")
    print(f"Datasets loaded: {len(datasets)}")
    print(f"Total records: {sum(len(df) for df in datasets.values())}")

    return datasets, audit


if __name__ == "__main__":
    run_ingestion_audit()
