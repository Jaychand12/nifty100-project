
from pathlib import Path

import pandas as pd

from src.etl.excel_reader import read_excel_dataset


RAW_DIR = Path("data/raw")
OUTPUT_DIR = Path("data/processed")


def audit_duplicates():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    summary = []
    conflict_frames = []

    for path in sorted(RAW_DIR.glob("*.xlsx")):
        df, _ = read_excel_dataset(path.name)

        if not {"company_id", "year"}.issubset(df.columns):
            continue

        keys = ["company_id", "year"]
        payload_columns = [
            col for col in df.columns
            if col not in {"id", "source_excel_row"}
        ]

        repeated_groups = 0
        exact_groups = 0
        conflicting_groups = 0
        extra_rows = 0

        grouped = df.groupby(keys, dropna=False)

        for key, group in grouped:
            if len(group) < 2:
                continue

            repeated_groups += 1
            extra_rows += len(group) - 1

            unique_payloads = group[payload_columns].drop_duplicates()

            if len(unique_payloads) == 1:
                exact_groups += 1
            else:
                conflicting_groups += 1

                conflict = group.copy()
                conflict["source_dataset"] = path.stem
                conflict_frames.append(conflict)

        summary.append(
            {
                "dataset": path.stem,
                "repeated_groups": repeated_groups,
                "exact_duplicate_groups": exact_groups,
                "conflicting_groups": conflicting_groups,
                "extra_rows_in_groups": extra_rows,
            }
        )

    summary_df = pd.DataFrame(summary)
    summary_df.to_csv(
        OUTPUT_DIR / "duplicate_key_audit.csv",
        index=False,
    )

    if conflict_frames:
        conflicts_df = pd.concat(conflict_frames, ignore_index=True)
    else:
        conflicts_df = pd.DataFrame()

    conflicts_df.to_csv(
        OUTPUT_DIR / "duplicate_conflicts.csv",
        index=False,
    )

    print(summary_df.to_string(index=False))
    print("\nConflicting groups' rows:", len(conflicts_df))
    print("Saved duplicate_key_audit.csv")
    print("Saved duplicate_conflicts.csv")


if __name__ == "__main__":
    audit_duplicates()
