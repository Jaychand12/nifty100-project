
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


OUTPUT_DIR = Path("output")

WORKBOOK_PATH = OUTPUT_DIR / "cashflow_intelligence.xlsx"
CAPITAL_SUMMARY_PATH = OUTPUT_DIR / "capital_allocation.csv"
CAPITAL_CHANGES_PATH = OUTPUT_DIR / "capital_allocation_changes.csv"


def style_sheet(ws):
    """Apply consistent header styling, filters, and column widths."""
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78",
    )

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

    for column_cells in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column_cells[0].column)

        for cell in column_cells:
            if cell.value is not None:
                max_length = max(
                    max_length,
                    len(str(cell.value)),
                )

        ws.column_dimensions[column_letter].width = min(
            max(max_length + 2, 12),
            38,
        )


def replace_sheet(workbook, sheet_name, dataframe):
    """Replace a generated sheet while preserving other workbook sheets."""
    if sheet_name in workbook.sheetnames:
        del workbook[sheet_name]

    ws = workbook.create_sheet(sheet_name)

    ws.append(list(dataframe.columns))

    for row in dataframe.itertuples(index=False, name=None):
        ws.append(
            [
                None if pd.isna(value) else value
                for value in row
            ]
        )

    style_sheet(ws)


def main():
    if not WORKBOOK_PATH.exists():
        raise FileNotFoundError(WORKBOOK_PATH)

    summary = pd.read_csv(CAPITAL_SUMMARY_PATH)
    changes = pd.read_csv(CAPITAL_CHANGES_PATH)

    workbook = load_workbook(WORKBOOK_PATH)

    replace_sheet(
        workbook,
        "Capital Allocation",
        summary,
    )

    replace_sheet(
        workbook,
        "Pattern Changes",
        changes,
    )

    workbook.save(WORKBOOK_PATH)

    print("Cashflow workbook integration completed")
    print("Capital Allocation rows:", len(summary))
    print("Pattern Changes rows:", len(changes))
    print("Workbook:", WORKBOOK_PATH.resolve())
    print("Sheets:", workbook.sheetnames)


if __name__ == "__main__":
    main()
