from pathlib import Path

import pandas as pd

from src.analytics.peer_engine import (
    DEFAULT_DB,
    PEER_METRICS,
    load_peer_data,
    calculate_peer_comparisons,
)


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / "reports" / "peer_comparison.xlsx"


def export_peer_comparison_report(
    db_path=DEFAULT_DB,
    output_path=DEFAULT_OUTPUT,
):
    """Export peer-group comparisons into an Excel workbook."""

    data = load_peer_data(db_path)
    comparisons = calculate_peer_comparisons(data)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    metric_columns = list(PEER_METRICS.keys())

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        for peer_group, group in comparisons.groupby(
            "peer_group_name",
            sort=True,
        ):
            report = group[
                [
                    "company_id",
                    "is_benchmark",
                    *metric_columns,
                ]
            ].copy()

            for metric in metric_columns:
                report[f"{metric}_peer_median"] = group[
                    f"{metric}_peer_median"
                ]

                report[f"{metric}_percentile"] = group[
                    f"{metric}_percentile"
                ]

                report[f"{metric}_benchmark"] = group[
                    f"{metric}_benchmark"
                ]

                report[f"{metric}_quality_percentile"] = group[
                    f"{metric}_quality_percentile"
                ]

            report = report.sort_values(
                "company_id"
            )

            sheet_name = str(peer_group)[:31]

            report.to_excel(
                writer,
                sheet_name=sheet_name,
                index=False,
            )

            worksheet = writer.sheets[sheet_name]
            worksheet.freeze_panes = "C2"
            worksheet.auto_filter.ref = worksheet.dimensions

            for column_cells in worksheet.columns:
                max_length = max(
                    len(str(cell.value or ""))
                    for cell in column_cells
                )

                worksheet.column_dimensions[
                    column_cells[0].column_letter
                ].width = min(max_length + 2, 28)

    return output_path


if __name__ == "__main__":
    path = export_peer_comparison_report()
    print(f"Peer comparison workbook created: {path}")
    print(f"Exists: {path.exists()}")
    print(f"Size: {path.stat().st_size:,} bytes")