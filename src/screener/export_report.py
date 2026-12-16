
from pathlib import Path

import pandas as pd

from src.screener.engine import (
    PRESET_NAMES,
    run_screener_preset,
)


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "output"

PRESET_DESCRIPTIONS = {
    "quality_compounder": "Strong profitability, manageable debt and growth",
    "value_pick": "Attractive valuation and dividend characteristics",
    "growth_accelerator": "Strong revenue and profit growth",
    "dividend_champion": "Dividend yield with payout and cash-flow checks",
    "debt_free_blue_chip": "Debt-free companies with profitability and scale",
    "turnaround_watch": "Growth and improving debt trend",
}


def generate_screener_report():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = OUTPUT_DIR / "screener_output.xlsx"

    summary_rows = []
    all_results = []

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:

        for preset_name in sorted(PRESET_NAMES):
            result = run_screener_preset(preset_name)

            result = result.copy()
            result.insert(0, "screener_preset", preset_name)

            summary_rows.append({
                "preset": preset_name,
                "description": PRESET_DESCRIPTIONS[preset_name],
                "companies_found": len(result),
            })

            all_results.append(result)

            sheet_name = preset_name[:31]

            if result.empty:
                pd.DataFrame(
                    columns=["company_id", "company_name"]
                ).to_excel(
                    writer,
                    sheet_name=sheet_name,
                    index=False,
                )
            else:
                result.to_excel(
                    writer,
                    sheet_name=sheet_name,
                    index=False,
                )

            print(
                f"{preset_name}: {len(result)} companies"
            )

        summary = pd.DataFrame(summary_rows)

        summary.to_excel(
            writer,
            sheet_name="Summary",
            index=False,
        )

        combined = pd.concat(
            all_results,
            ignore_index=True,
        )

        combined.to_excel(
            writer,
            sheet_name="All Results",
            index=False,
        )

        # Basic Excel formatting
        for worksheet in writer.book.worksheets:
            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions

            for cell in worksheet[1]:
                cell.font = cell.font.copy(bold=True)

            for column_cells in worksheet.columns:
                column_letter = column_cells[0].column_letter
                max_length = max(
                    len(str(cell.value or ""))
                    for cell in column_cells
                )
                worksheet.column_dimensions[
                    column_letter
                ].width = min(max_length + 2, 35)

    print("\nSCREENER REPORT GENERATED")
    print("-------------------------")
    print(f"Presets: {len(summary_rows)}")
    print(f"Total preset results: {len(combined)}")
    print(f"Unique companies across presets: {combined['company_id'].nunique()}")
    print(f"Saved to: {output_path}")

    return summary


if __name__ == "__main__":
    generate_screener_report()
