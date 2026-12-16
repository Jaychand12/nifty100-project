
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

REVIEW_DIR = ROOT / "data" / "processed" / "review"
OUTPUT_DIR = ROOT / "output"

CONFLICT_FILES = [
    "analysis_conflicts.csv",
    "cashflow_conflicts.csv",
    "documents_conflicts.csv",
    "financial_ratios_conflicts.csv",
    "prosandcons_conflicts.csv",
]


def generate_validation_report():
    """Combine existing curation conflicts into a traceable review report."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    all_failures = []

    for filename in CONFLICT_FILES:
        file_path = REVIEW_DIR / filename

        if not file_path.exists():
            print(f"WARNING: Missing review file: {filename}")
            continue

        df = pd.read_csv(file_path)

        if df.empty:
            continue

        dataset = filename.replace("_conflicts.csv", "")

        for _, row in df.iterrows():
            failure = {
                "dataset": dataset,
                "issue_type": "CONFLICTING_BUSINESS_KEY",
                "company_id": row.get("company_id"),
                "year": row.get("year"),
                "source_excel_row": row.get("source_excel_row"),
                "source_file": row.get("source_file"),
                "record_id": row.get("id"),
                "details": (
                    "Multiple records share the same business key "
                    "but contain different payload values. "
                    "Manual review required."
                ),
            }

            all_failures.append(failure)

    columns = [
        "dataset",
        "issue_type",
        "company_id",
        "year",
        "source_excel_row",
        "source_file",
        "record_id",
        "details",
    ]

    report = pd.DataFrame(all_failures, columns=columns)

    output_path = OUTPUT_DIR / "validation_failures.csv"
    report.to_csv(output_path, index=False)

    print("\nVALIDATION REPORT")
    print("-----------------")
    print(f"Total review records: {len(report)}")

    if not report.empty:
        print("\nRecords by dataset:")
        print(report.groupby("dataset").size().to_string())

    print(f"\nReport saved to: {output_path}")

    return report


if __name__ == "__main__":
    generate_validation_report()
