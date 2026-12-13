
from pathlib import Path

from openpyxl import load_workbook

from src.analytics.excel_report import export_financial_intelligence_report


def test_excel_report_creates_workbook(tmp_path):
    output = tmp_path / "financial_intelligence.xlsx"

    result = export_financial_intelligence_report(
        output_path=output
    )

    assert result.exists()
    assert result.stat().st_size > 0


def test_excel_report_contains_expected_sheets(tmp_path):
    output = tmp_path / "financial_intelligence.xlsx"

    export_financial_intelligence_report(
        output_path=output
    )

    workbook = load_workbook(output, read_only=True)

    assert workbook.sheetnames == [
        "Company Health",
        "Sector Summary",
        "Peer Comparisons",
    ]

    workbook.close()


def test_excel_report_sheets_contain_data(tmp_path):
    output = tmp_path / "financial_intelligence.xlsx"

    export_financial_intelligence_report(
        output_path=output
    )

    workbook = load_workbook(output, read_only=True, data_only=True)

    expected_rows = {
        "Company Health": 57,
        "Sector Summary": 8,
        "Peer Comparisons": 561,
    }

    for sheet, rows in expected_rows.items():
        worksheet = workbook[sheet]
        assert worksheet.max_row == rows
        assert worksheet.max_column > 1

    workbook.close()
