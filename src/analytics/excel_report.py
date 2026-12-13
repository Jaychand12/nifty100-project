
import sqlite3
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "db" / "nifty100.db"
DEFAULT_OUTPUT = ROOT / "reports" / "financial_intelligence.xlsx"


def export_financial_intelligence_report(
    db_path=DEFAULT_DB,
    output_path=DEFAULT_OUTPUT,
):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        health = pd.read_sql_query(
            """
            SELECT
                h.peer_group_name,
                h.company_id,
                c.company_name,
                s.broad_sector,
                h.health_score,
                h.health_band,
                h.metric_coverage
            FROM company_health_scores h
            LEFT JOIN companies c ON h.company_id = c.id
            LEFT JOIN sectors s ON h.company_id = s.company_id
            ORDER BY h.health_score DESC
            """,
            conn,
        )

        sector_summary = pd.read_sql_query(
            """
            SELECT *
            FROM sector_health_summary
            ORDER BY average_health_score DESC
            """,
            conn,
        )

        peer = pd.read_sql_query(
            """
            SELECT
                peer_group_name,
                company_id,
                metric,
                metric_value,
                peer_median,
                percentile,
                benchmark_value,
                quality_percentile
            FROM peer_percentiles
            ORDER BY peer_group_name, company_id, metric
            """,
            conn,
        )

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        health.to_excel(writer, sheet_name="Company Health", index=False)
        sector_summary.to_excel(
            writer,
            sheet_name="Sector Summary",
            index=False,
        )
        peer.to_excel(writer, sheet_name="Peer Comparisons", index=False)

        band_colors = {
            "Excellent": "C6EFCE",
            "Good": "E2F0D9",
            "Average": "FFEB9C",
            "Weak": "F4B183",
            "Poor": "F4CCCC",
        }

        for worksheet in writer.book.worksheets:
            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions

            for cell in worksheet[1]:
                cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor="1F4E78",
                )
                cell.font = Font(
                    bold=True,
                    color="FFFFFF",
                    size=11,
                )
                cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center",
                    wrap_text=True,
                )

            worksheet.row_dimensions[1].height = 25

            for column_cells in worksheet.columns:
                max_length = max(
                    len(str(cell.value)) if cell.value is not None else 0
                    for cell in column_cells
                )

                worksheet.column_dimensions[
                    column_cells[0].column_letter
                ].width = min(max(max_length + 2, 12), 40)

            headers = {
                cell.value: cell.column
                for cell in worksheet[1]
            }

            for header in [
                "health_score",
                "average_health_score",
                "median_health_score",
                "percentile",
                "quality_percentile",
            ]:
                if header in headers:
                    column = headers[header]

                    for row in range(2, worksheet.max_row + 1):
                        worksheet.cell(
                            row=row,
                            column=column,
                        ).number_format = "0.00"

            if "health_band" in headers:
                band_column = headers["health_band"]

                for row in range(2, worksheet.max_row + 1):
                    cell = worksheet.cell(
                        row=row,
                        column=band_column,
                    )

                    color = band_colors.get(cell.value)

                    if color:
                        cell.fill = PatternFill(
                            fill_type="solid",
                            fgColor=color,
                        )

    return output_path
