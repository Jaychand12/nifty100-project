
from pathlib import Path
import sqlite3

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_DIR = ROOT / "output"

EXCEL_PATH = OUTPUT_DIR / "cashflow_intelligence.xlsx"
DISTRESS_PATH = OUTPUT_DIR / "cashflow_distress.csv"


def read_table(conn, table):
    return pd.read_sql_query(f"SELECT * FROM {table}", conn)


def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        return {
            "companies": read_table(conn, "companies"),
            "pnl": read_table(conn, "profitandloss"),
            "cashflow": read_table(conn, "cashflow"),
            "balance": read_table(conn, "balancesheet"),
        }


def year_number(value):
    import re

    if pd.isna(value):
        return None

    match = re.search(r"(\d{4})", str(value))
    return int(match.group(1)) if match else None


def clean_annual(df):
    if df.empty:
        return df.copy()

    result = df.copy()
    result["year_num"] = result["year"].apply(year_number)
    result = result.dropna(subset=["year_num"])
    result["year_num"] = result["year_num"].astype(int)
    result = result.sort_values("year_num")
    result = result.drop_duplicates(["company_id", "year_num"], keep="last")

    return result.sort_values("year_num").reset_index(drop=True)


def safe_divide(numerator, denominator):
    if pd.isna(numerator) or pd.isna(denominator):
        return None

    if denominator == 0:
        return None

    return numerator / denominator


def classify_quality(ratio):
    if pd.isna(ratio):
        return "Not Available"

    if ratio > 1:
        return "High Quality"

    if ratio >= 0.5:
        return "Moderate"

    return "Accrual Risk"


def classify_capex(intensity):
    if pd.isna(intensity):
        return "Not Available"

    if intensity < 3:
        return "Asset Light"

    if intensity <= 8:
        return "Moderate"

    return "Capital Intensive"


def build_company_metrics(data):
    pnl = clean_annual(data["pnl"])
    cashflow = clean_annual(data["cashflow"])
    balance = clean_annual(data["balance"])

    companies = data["companies"]["id"].dropna().unique()
    annual_rows = []
    summary_rows = []
    distress_rows = []

    for company in companies:
        p = pnl[pnl.company_id == company].copy()
        cf = cashflow[cashflow.company_id == company].copy()
        b = balance[balance.company_id == company].copy()

        # Combine by company and fiscal year
        merged = p.merge(
            cf,
            on=["company_id", "year", "year_num"],
            how="outer",
            suffixes=("_pnl", "_cf"),
        )

        merged = merged.merge(
            b[["company_id", "year", "year_num", "borrowings"]],
            on=["company_id", "year", "year_num"],
            how="left",
        )

        merged = merged.sort_values("year_num")

        if merged.empty:
            continue

        merged["cfo_pat_ratio"] = merged.apply(
            lambda row: safe_divide(
                row.get("operating_activity"),
                row.get("net_profit"),
            ),
            axis=1,
        )

        merged["capex_intensity_pct"] = merged.apply(
            lambda row: (
                abs(row["investing_activity"]) / row["sales"] * 100
                if pd.notna(row.get("investing_activity"))
                and pd.notna(row.get("sales"))
                and row["sales"] > 0
                else None
            ),
            axis=1,
        )

        merged["cashflow_quality"] = merged["cfo_pat_ratio"].apply(
            classify_quality
        )

        merged["capex_classification"] = merged[
            "capex_intensity_pct"
        ].apply(classify_capex)

        merged["distress_signal"] = (
            (merged["operating_activity"] < 0)
            & (merged["financing_activity"] > 0)
        )

        # Deleveraging requires financing outflow and falling borrowings.
        merged["borrowings_previous"] = merged["borrowings"].shift(1)

        merged["deleveraging_signal"] = (
            (merged["financing_activity"] < 0)
            & (merged["borrowings"] < merged["borrowings_previous"])
            & merged["borrowings"].notna()
            & merged["borrowings_previous"].notna()
        )

        merged["company_id"] = company

        annual_rows.append(merged)

        latest = merged.iloc[-1]

        last5 = merged.tail(5)
        valid_ratios = last5["cfo_pat_ratio"].dropna()

        avg_cfo_pat_5y = (
            valid_ratios.mean() if not valid_ratios.empty else None
        )

        summary = {
            "company_id": company,
            "latest_year": latest.get("year"),
            "latest_cfo_cr": latest.get("operating_activity"),
            "latest_pat_cr": latest.get("net_profit"),
            "latest_cfo_pat_ratio": latest.get("cfo_pat_ratio"),
            "avg_cfo_pat_ratio_5y": avg_cfo_pat_5y,
            "cashflow_quality": classify_quality(avg_cfo_pat_5y),
            "latest_capex_intensity_pct": latest.get("capex_intensity_pct"),
            "capex_classification": latest.get("capex_classification"),
            "distress_signal": bool(latest.get("distress_signal", False)),
            "deleveraging_signal": bool(
                latest.get("deleveraging_signal", False)
            ),
        }

        summary_rows.append(summary)

        if bool(latest.get("distress_signal", False)):
            distress_rows.append({
                "company_id": company,
                "year": latest.get("year"),
                "cfo_cr": latest.get("operating_activity"),
                "financing_cashflow_cr": latest.get("financing_activity"),
                "signal": "Negative CFO with positive financing cash flow",
            })

    annual = pd.concat(annual_rows, ignore_index=True) if annual_rows else pd.DataFrame()
    summary = pd.DataFrame(summary_rows)
    distress = pd.DataFrame(distress_rows)

    return annual, summary, distress


def save_outputs(annual, summary, distress):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(EXCEL_PATH, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Company Summary", index=False)
        annual.to_excel(writer, sheet_name="Annual Detail", index=False)

        for sheet_name in writer.sheets:
            ws = writer.sheets[sheet_name]
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions

            for column_cells in ws.columns:
                max_length = max(
                    len(str(cell.value)) if cell.value is not None else 0
                    for cell in column_cells
                )
                column_letter = column_cells[0].column_letter
                ws.column_dimensions[column_letter].width = min(
                    max_length + 2, 32
                )

    distress.to_csv(DISTRESS_PATH, index=False)


def main():
    data = load_data()
    annual, summary, distress = build_company_metrics(data)
    save_outputs(annual, summary, distress)

    print("Cashflow intelligence completed")
    print("Companies summarized:", len(summary))
    print("Annual records:", len(annual))
    print("Distress signals:", len(distress))
    print("Excel:", EXCEL_PATH)
    print("Distress CSV:", DISTRESS_PATH)

    if not summary.empty:
        print("\nCashflow quality distribution:")
        print(summary["cashflow_quality"].value_counts(dropna=False))

        print("\nCapEx classification distribution:")
        print(summary["capex_classification"].value_counts(dropna=False))


if __name__ == "__main__":
    main()
