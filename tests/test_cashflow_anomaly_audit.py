from pathlib import Path
import pandas as pd

AUDIT_FILE = Path(
    "data/processed/review/abb_adaniensol_cashflow_match_audit.csv"
)


def test_abb_adaniensol_cashflow_match_audit():
    assert AUDIT_FILE.exists()

    df = pd.read_csv(AUDIT_FILE)

    assert len(df) == 11
    assert df["all_three_cashflow_fields_match"].all()
    assert df["period"].nunique() == 11
    assert df["abb_source_excel_row"].notna().all()
    assert df["adaniensol_source_excel_row"].notna().all()
