

from pathlib import Path
import sqlite3

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "db" / "nifty100.db"


PEER_METRICS = {
    "roe_pct": {
        "table": "financial_ratios",
        "column": "return_on_equity_pct",
        "higher_is_better": True,
    },
    "roce_pct": {
        "table": "derived_kpis",
        "column": "return_on_capital_employed_pct",
        "higher_is_better": True,
    },
    "net_profit_margin_pct": {
        "table": "derived_kpis",
        "column": "net_profit_margin_pct",
        "higher_is_better": True,
    },
    "operating_profit_margin_pct": {
        "table": "derived_kpis",
        "column": "operating_profit_margin_pct",
        "higher_is_better": True,
    },
    "debt_to_equity": {
        "table": "derived_kpis",
        "column": "debt_to_equity",
        "higher_is_better": False,
    },
    "interest_coverage": {
        "table": "derived_kpis",
        "column": "interest_coverage",
        "higher_is_better": True,
    },
    "asset_turnover": {
        "table": "derived_kpis",
        "column": "asset_turnover",
        "higher_is_better": True,
    },
    "free_cash_flow_cr": {
        "table": "derived_kpis",
        "column": "free_cash_flow_cr",
        "higher_is_better": True,
    },
    "sales_cagr_5y_pct": {
        "table": "cagr_kpis",
        "column": "sales_cagr_5y_pct",
        "higher_is_better": True,
    },
    "pat_cagr_5y_pct": {
        "table": "cagr_kpis",
        "column": "pat_cagr_5y_pct",
        "higher_is_better": True,
    },
}


def _latest_annual(df):
    """Return the latest valid annual row for each company."""
    df = df.copy()

    df["_period"] = pd.to_datetime(
        df["year"].astype(str).str.strip(),
        format="%b %Y",
        errors="coerce",
    )

    df = df.dropna(subset=["_period"])
    df = df.sort_values(["company_id", "_period"])
    df = df.drop_duplicates("company_id", keep="last")

    return df.drop(columns="_period")


def load_peer_data(db_path=DEFAULT_DB):
    """Load peer memberships and latest company KPI values."""
    with sqlite3.connect(db_path) as conn:
        peer_groups = pd.read_sql_query(
            """
            SELECT peer_group_name, company_id, is_benchmark
            FROM peer_groups
            """,
            conn,
        )

        ratios = pd.read_sql_query(
            """
            SELECT company_id, year, return_on_equity_pct
            FROM financial_ratios
            """,
            conn,
        )

        derived = pd.read_sql_query(
            """
            SELECT
                company_id,
                year,
                return_on_capital_employed_pct,
                net_profit_margin_pct,
                operating_profit_margin_pct,
                debt_to_equity,
                interest_coverage,
                asset_turnover,
                free_cash_flow_cr
            FROM derived_kpis
            """,
            conn,
        )

        cagr = pd.read_sql_query(
            """
            SELECT
                company_id,
                sales_cagr_5y_pct,
                pat_cagr_5y_pct
            FROM cagr_kpis
            """,
            conn,
        )

    ratios = _latest_annual(ratios)
    derived = _latest_annual(derived)

    ratios = ratios.rename(
        columns={"return_on_equity_pct": "roe_pct"}
    )

    derived = derived.rename(
        columns={
            "return_on_capital_employed_pct": "roce_pct"
        }
    )

    data = ratios[["company_id", "roe_pct"]].merge(
        derived.drop(columns="year"),
        on="company_id",
        how="outer",
    )

    data = data.merge(cagr, on="company_id", how="left")

    data = data.merge(
        peer_groups,
        on="company_id",
        how="inner",
    )

    return data
def calculate_peer_comparisons(data):
    """Calculate peer medians, percentile ranks, and benchmark values."""
    data = data.copy()

    for metric, definition in PEER_METRICS.items():
        if metric not in data.columns:
            continue

        values = pd.to_numeric(data[metric], errors="coerce")

        data[f"{metric}_peer_median"] = (
            values.groupby(data["peer_group_name"])
            .transform("median")
        )

        data[f"{metric}_percentile"] = (
            values.groupby(data["peer_group_name"])
            .rank(pct=True, method="average") * 100
        )

        benchmark_values = data.loc[
            data["is_benchmark"].eq(1),
            ["peer_group_name", metric],
        ].drop_duplicates("peer_group_name")

        benchmark_map = benchmark_values.set_index(
            "peer_group_name"
        )[metric]

        data[f"{metric}_benchmark"] = (
            data["peer_group_name"].map(benchmark_map)
        )

        if not definition["higher_is_better"]:
            data[f"{metric}_quality_percentile"] = (
                100 - data[f"{metric}_percentile"]
            )
        else:
            data[f"{metric}_quality_percentile"] = (
                data[f"{metric}_percentile"]
            )

    return data
def save_peer_comparisons(data, db_path=DEFAULT_DB):
    """Persist peer comparison metrics into SQLite."""

    records = []

    for metric in PEER_METRICS:
        for _, row in data.iterrows():
            records.append(
                (
                    row["peer_group_name"],
                    row["company_id"],
                    int(row["is_benchmark"]),
                    metric,
                    row.get(metric),
                    row.get(f"{metric}_peer_median"),
                    row.get(f"{metric}_percentile"),
                    row.get(f"{metric}_benchmark"),
                    row.get(f"{metric}_quality_percentile"),
                )
            )

    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS peer_percentiles (
                peer_group_name TEXT NOT NULL,
                company_id TEXT NOT NULL,
                is_benchmark INTEGER NOT NULL,
                metric TEXT NOT NULL,
                metric_value REAL,
                peer_median REAL,
                percentile REAL,
                benchmark_value REAL,
                quality_percentile REAL,
                PRIMARY KEY (
                    peer_group_name,
                    company_id,
                    metric
                )
            )
        """)

        conn.executemany("""
            INSERT OR REPLACE INTO peer_percentiles (
                peer_group_name,
                company_id,
                is_benchmark,
                metric,
                metric_value,
                peer_median,
                percentile,
                benchmark_value,
                quality_percentile
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, records)

    return len(records)