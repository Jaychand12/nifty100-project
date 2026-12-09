
from pathlib import Path
import re

import pandas as pd
from openpyxl import load_workbook


RAW_DIR = Path("data/raw")


def normalize_column_name(value):
    """Convert a column heading to lowercase snake_case."""
    text = str(value).strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def detect_header_row(worksheet):
    """Find the row containing the actual column headings."""
    for row_number in (1, 2):
        values = next(
            worksheet.iter_rows(
                min_row=row_number,
                max_row=row_number,
                values_only=True,
            )
        )

        cleaned = [
            str(value).strip().lower()
            for value in values
            if value is not None
        ]

        if "id" in cleaned and (
            "company_id" in cleaned or "company_name" in cleaned
        ):
            return row_number

    raise ValueError(
        f"Could not identify headers in worksheet: {worksheet.title}"
    )


def read_excel_dataset(filename):
    """Read a source workbook without modifying the original."""
    path = RAW_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"Workbook not found: {path}")

    workbook = load_workbook(
        path,
        read_only=True,
        data_only=True,
    )

    worksheet = workbook.active
    header_row = detect_header_row(worksheet)

    iterator = worksheet.iter_rows(
        min_row=header_row,
        values_only=True,
    )

    headers = next(iterator)
    headers = [normalize_column_name(value) for value in headers]

    records = []
    source_rows = []

    for excel_row, values in enumerate(
        iterator,
        start=header_row + 1,
    ):
        if not any(value is not None for value in values):
            continue

        records.append(values)
        source_rows.append(excel_row)

    workbook.close()

    dataframe = pd.DataFrame(records, columns=headers)
    dataframe["source_excel_row"] = source_rows

    metadata = {
        "filename": filename,
        "worksheet": worksheet.title,
        "header_row": header_row,
        "record_count": len(dataframe),
    }

    return dataframe, metadata
