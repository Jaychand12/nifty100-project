
from pathlib import Path
import sqlite3

import pandas as pd


DB_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


def load_data():
    """Load annual financial statements for capital allocation analysis."""
    with sqlite3.connect(DB_PATH) as conn:
        pnl = pd.read_sql_query(
            """
            SELECT company_id, year, net_profit, dividend_payout
            FROM profitandloss
            """,
            conn,
        )

        balance = pd.read_sql_query(
            """
            SELECT company_id, year, reserves, borrowings,
                   investments, fixed_assets, cwip, total_assets
            FROM balancesheet
            """,
            conn,
        )

        cashflow = pd.read_sql_query(
            """
            SELECT company_id, year, operating_activity,
                   investing_activity, financing_activity
            FROM cashflow
            """,
            conn,
        )

        companies = pd.read_sql_query(
            "SELECT id AS company_id, company_name FROM companies",
            conn,
        )

    return pnl, balance, cashflow, companies


def clean_annual(df):
    """Keep March year-end records and normalize their year labels."""
    df = df.copy()

    year_text = df["year"].astype(str).str.strip()

    march_mask = year_text.str.match(
        r"(?i)^Mar(?:ch)?[\s-]+\d{2,4}(?:\s+\d+)?$"
    )

    df = df.loc[march_mask].copy()

    extracted = (
        df["year"]
        .astype(str)
        .str.extract(r"(?i)^Mar(?:ch)?[\s-]+(\d{2,4})")[0]
    )

    def normalize_year(value):
        if pd.isna(value):
            return None

        year = int(value)

        if year < 100:
            year += 2000 if year < 70 else 1900

        return year

    df["year_num"] = extracted.map(normalize_year)
    df = df.dropna(subset=["year_num"])
    df["year_num"] = df["year_num"].astype(int)

    df["year"] = df["year_num"].map(
        lambda year: f"Mar {year}"
    )

    df = df.sort_values(["company_id", "year_num"])

    df = df.drop_duplicates(
        subset=["company_id", "year_num"],
        keep="last",
    )

    return df


def classify_pattern(row):
    """
    Classify observable capital allocation signals.

    These classifications describe financial patterns only.
    They do not establish management intent or investment quality.
    """
    reserves_change = row.get("reserves_change")
    borrowings_change = row.get("borrowings_change")
    investments_change = row.get("investments_change")
    fixed_assets_change = row.get("fixed_assets_change")
    cwip_change = row.get("cwip_change")
    dividend = row.get("dividend_payout")

    cfo = row.get("operating_activity")
    cfi = row.get("investing_activity")
    cff = row.get("financing_activity")

    # Positive CFO with investing outflow and financing outflow.
    if pd.notna(cfo) and pd.notna(cfi) and pd.notna(cff):
        if cfo > 0 and cfi < 0 and cff < 0:
            return "Internal Funding & Debt/Equity Repayment"

        if cfo < 0 and cff > 0:
            return "External Funding with Negative Operating Cashflow"

    # Borrowings decline and financing cashflow is negative.
    if (
        pd.notna(borrowings_change)
        and borrowings_change < 0
        and pd.notna(cff)
        and cff < 0
    ):
        return "Deleveraging"

    # Investment balance increases while operating cashflow is positive.
    if (
        pd.notna(investments_change)
        and investments_change > 0
        and pd.notna(cfo)
        and cfo > 0
    ):
        return "Investment Expansion"

    # Fixed assets and CWIP both increase.
    if (
        pd.notna(fixed_assets_change)
        and fixed_assets_change > 0
        and pd.notna(cwip_change)
        and cwip_change > 0
    ):
        return "Capacity Expansion"

    # Positive dividend payout ratio.
    if pd.notna(dividend) and dividend > 0:
        return "Dividend Distribution"

    # Reserves rise without borrowings rising.
    if (
        pd.notna(reserves_change)
        and reserves_change > 0
        and (
            pd.isna(borrowings_change)
            or borrowings_change <= 0
        )
    ):
        return "Retained Earnings & Conservative Funding"

    # Debt and fixed assets both increase.
    if (
        pd.notna(borrowings_change)
        and borrowings_change > 0
        and pd.notna(fixed_assets_change)
        and fixed_assets_change > 0
    ):
        return "Borrowing-Funded Asset Expansion"

    required = [
        reserves_change,
        borrowings_change,
        investments_change,
        fixed_assets_change,
        cwip_change,
        cfo,
        cfi,
        cff,
    ]

    available = sum(
        pd.notna(value) for value in required
    )

    if available < 3:
        return "Insufficient Data"

    return "Mixed / Unclassified"


def build_annual_data(pnl, balance, cashflow):
    """Merge statements and calculate year-over-year changes."""
    pnl = clean_annual(pnl)
    balance = clean_annual(balance)
    cashflow = clean_annual(cashflow)

    # Retain normalized year_num for reliable joins.
    pnl = pnl.drop(columns=["year"])
    balance = balance.drop(columns=["year"])
    cashflow = cashflow.drop(columns=["year"])

    data = pnl.merge(
        balance,
        on=["company_id", "year_num"],
        how="outer",
        suffixes=("_pnl", "_bs"),
    )

    data = data.merge(
        cashflow,
        on=["company_id", "year_num"],
        how="left",
    )

    data["year"] = data["year_num"].map(
        lambda year: f"Mar {int(year)}"
    )

    data = data.sort_values(
        ["company_id", "year_num"]
    )

    change_columns = [
        "reserves",
        "borrowings",
        "investments",
        "fixed_assets",
        "cwip",
        "total_assets",
    ]

    for col in change_columns:
        if col in data.columns:
            data[f"{col}_change"] = (
                data.groupby("company_id")[col].diff()
            )

    data["capital_allocation_pattern"] = data.apply(
        classify_pattern,
        axis=1,
    )

    return data


def build_company_summary(annual, companies):
    """Return each company's latest valid March annual record."""
    latest = (
        annual.sort_values(["company_id", "year_num"])
        .groupby("company_id", as_index=False)
        .tail(1)
        .copy()
    )

    latest = latest.merge(
        companies,
        on="company_id",
        how="left",
    )

    columns = [
        "company_id",
        "company_name",
        "year",
        "capital_allocation_pattern",
        "reserves_change",
        "borrowings_change",
        "investments_change",
        "fixed_assets_change",
        "cwip_change",
        "operating_activity",
        "investing_activity",
        "financing_activity",
    ]

    latest = latest[columns]

    return latest.sort_values("company_name")


def build_pattern_changes(annual):
    """Identify changes in pattern labels between annual observations."""
    data = annual.sort_values(
        ["company_id", "year_num"]
    ).copy()

    data["previous_pattern"] = (
        data.groupby("company_id")[
            "capital_allocation_pattern"
        ].shift(1)
    )

    changes = data[
        data["previous_pattern"].notna()
        & (
            data["previous_pattern"]
            != data["capital_allocation_pattern"]
        )
    ].copy()

    changes = changes[
        [
            "company_id",
            "year",
            "previous_pattern",
            "capital_allocation_pattern",
        ]
    ]

    changes = changes.rename(
        columns={
            "capital_allocation_pattern": "new_pattern"
        }
    )

    return changes


def main():
    pnl, balance, cashflow, companies = load_data()

    annual = build_annual_data(
        pnl,
        balance,
        cashflow,
    )

    summary = build_company_summary(
        annual,
        companies,
    )

    changes = build_pattern_changes(annual)

    annual_path = (
        OUTPUT_DIR / "capital_allocation_annual.csv"
    )
    summary_path = (
        OUTPUT_DIR / "capital_allocation.csv"
    )
    changes_path = (
        OUTPUT_DIR / "capital_allocation_changes.csv"
    )

    annual.to_csv(annual_path, index=False)
    summary.to_csv(summary_path, index=False)
    changes.to_csv(changes_path, index=False)

    print("Capital allocation analysis completed")
    print(
        "Companies summarized:",
        summary["company_id"].nunique(),
    )
    print("Annual records:", len(annual))
    print("Pattern changes:", len(changes))

    print("\nLatest pattern distribution:")
    print(
        summary["capital_allocation_pattern"]
        .value_counts()
    )

    print("\nSummary:", summary_path.resolve())
    print("Annual history:", annual_path.resolve())
    print("Pattern changes:", changes_path.resolve())


if __name__ == "__main__":
    main()
