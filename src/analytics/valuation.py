
from pathlib import Path
import sqlite3

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_DIR = ROOT / "output"


def load_valuation_data():
    with sqlite3.connect(DB_PATH) as conn:
        data = pd.read_sql_query(
            """
            SELECT
                m.company_id,
                c.company_name,
                s.broad_sector,
                m.year,
                m.market_cap_crore,
                m.enterprise_value_crore,
                m.pe_ratio,
                m.pb_ratio,
                m.ev_ebitda,
                m.dividend_yield_pct
            FROM market_cap m
            LEFT JOIN companies c
                ON c.id = m.company_id
            LEFT JOIN sectors s
                ON s.company_id = m.company_id
            ORDER BY m.company_id, m.year DESC
            """,
            conn,
        )

    if data.empty:
        raise ValueError("No market valuation data found.")

    data = data.drop_duplicates(
        subset=["company_id"],
        keep="first",
    )

    return data


def create_valuation_flags(data):
    data = data.copy()

    numeric_columns = [
        "pe_ratio",
        "pb_ratio",
        "ev_ebitda",
        "dividend_yield_pct",
        "market_cap_crore",
        "enterprise_value_crore",
    ]

    for column in numeric_columns:
        data[column] = pd.to_numeric(
            data[column],
            errors="coerce",
        )

    flags = []

    for _, row in data.iterrows():
        company_flags = []

        if pd.notna(row["pe_ratio"]) and row["pe_ratio"] > 50:
            company_flags.append("High P/E")

        if pd.notna(row["pb_ratio"]) and row["pb_ratio"] > 8:
            company_flags.append("High P/B")

        if pd.notna(row["ev_ebitda"]) and row["ev_ebitda"] > 30:
            company_flags.append("High EV/EBITDA")

        if (
            pd.notna(row["dividend_yield_pct"])
            and row["dividend_yield_pct"] < 0.5
        ):
            company_flags.append("Low Dividend Yield")

        flags.append(
            "; ".join(company_flags)
            if company_flags
            else "No threshold flags"
        )

    data["valuation_flags"] = flags

    return data


def run_valuation_engine():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    data = load_valuation_data()
    data = create_valuation_flags(data)

    summary_path = OUTPUT_DIR / "valuation_summary.xlsx"
    flags_path = OUTPUT_DIR / "valuation_flags.csv"

    data.to_excel(
        summary_path,
        index=False,
        sheet_name="Valuation Summary",
    )

    flagged = data[
        data["valuation_flags"] != "No threshold flags"
    ].copy()

    flagged.to_csv(
        flags_path,
        index=False,
    )

    print(f"Companies analyzed: {len(data)}")
    print(f"Flagged companies: {len(flagged)}")
    print(f"Excel summary: {summary_path}")
    print(f"CSV flags: {flags_path}")

    return data, flagged


if __name__ == "__main__":
    run_valuation_engine()
