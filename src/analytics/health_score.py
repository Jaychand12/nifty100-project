import sqlite3
from pathlib import Path
import pandas as pd
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "db" / "nifty100.db"

HEALTH_METRICS = [
    "roe_pct",
    "roce_pct",
    "net_profit_margin_pct",
    "operating_profit_margin_pct",
    "debt_to_equity",
    "interest_coverage",
    "asset_turnover",
    "free_cash_flow_cr",
    "sales_cagr_5y_pct",
    "pat_cagr_5y_pct",
]

MINIMUM_METRIC_COVERAGE = 7


def calculate_health_score(data, min_coverage=7):
    df = data.copy()

    score_columns = [
        f"{metric}_quality_percentile"
        for metric in [
            "roe_pct",
            "roce_pct",
            "net_profit_margin_pct",
            "operating_profit_margin_pct",
            "debt_to_equity",
            "interest_coverage",
            "asset_turnover",
            "free_cash_flow_cr",
            "sales_cagr_5y_pct",
            "pat_cagr_5y_pct",
        ]
        if f"{metric}_quality_percentile" in df.columns
    ]

    if not score_columns:
        raise ValueError("No quality percentile columns found.")

    df["metric_coverage"] = df[score_columns].notna().sum(axis=1)

    df["health_score"] = df[score_columns].mean(axis=1).round(2)

    df.loc[
        df["metric_coverage"] < min_coverage,
        "health_score"
    ] = pd.NA

    df["health_band"] = pd.cut(
        df["health_score"],
        bins=[-0.01, 20, 40, 60, 80, 100],
        labels=["Poor", "Weak", "Average", "Good", "Excellent"],
        include_lowest=True,
    )

    return df
def save_health_scores(data, db_path=DEFAULT_DB):
    df = data.copy()

    required = [
        "peer_group_name",
        "company_id",
        "health_score",
        "health_band",
        "metric_coverage",
    ]

    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS company_health_scores (
                peer_group_name TEXT NOT NULL,
                company_id TEXT NOT NULL,
                health_score REAL,
                health_band TEXT,
                metric_coverage INTEGER NOT NULL,
                PRIMARY KEY (peer_group_name, company_id)
            )
        """)

        conn.executemany("""
            INSERT OR REPLACE INTO company_health_scores
            (peer_group_name, company_id, health_score,
             health_band, metric_coverage)
            VALUES (?, ?, ?, ?, ?)
        """, [
            (
                row.peer_group_name,
                row.company_id,
                None if pd.isna(row.health_score) else float(row.health_score),
                None if pd.isna(row.health_band) else str(row.health_band),
                int(row.metric_coverage),
            )
            for row in df[required].itertuples(index=False)
        ])

    return len(df)
def calculate_sector_health_summary(data, db_path=DEFAULT_DB):
    df = data.copy()

    with sqlite3.connect(db_path) as conn:
        sectors = pd.read_sql_query(
            """
            SELECT company_id, broad_sector
            FROM sectors
            """,
            conn,
        )

    df = df.merge(sectors, on="company_id", how="left")

    summary = (
        df.groupby("broad_sector", dropna=False)
        .agg(
            company_count=("company_id", "nunique"),
            scored_companies=("health_score", "count"),
            average_health_score=("health_score", "mean"),
            median_health_score=("health_score", "median"),
            excellent_count=("health_band", lambda x: (x == "Excellent").sum()),
            good_count=("health_band", lambda x: (x == "Good").sum()),
            average_count=("health_band", lambda x: (x == "Average").sum()),
            weak_count=("health_band", lambda x: (x == "Weak").sum()),
            poor_count=("health_band", lambda x: (x == "Poor").sum()),
        )
        .reset_index()
    )

    summary["average_health_score"] = summary["average_health_score"].round(2)
    summary["median_health_score"] = summary["median_health_score"].round(2)

    return summary.sort_values(
        "average_health_score", ascending=False, na_position="last"
    )
def save_sector_health_summary(data, db_path=DEFAULT_DB):
    summary = calculate_sector_health_summary(data, db_path)

    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sector_health_summary (
                broad_sector TEXT PRIMARY KEY,
                company_count INTEGER NOT NULL,
                scored_companies INTEGER NOT NULL,
                average_health_score REAL,
                median_health_score REAL,
                excellent_count INTEGER NOT NULL,
                good_count INTEGER NOT NULL,
                average_count INTEGER NOT NULL,
                weak_count INTEGER NOT NULL,
                poor_count INTEGER NOT NULL
            )
        """)

        conn.execute("DELETE FROM sector_health_summary")

        summary.to_sql(
            "sector_health_summary",
            conn,
            if_exists="append",
            index=False,
        )

    return len(summary)
def load_health_heatmap_data(db_path=DEFAULT_DB):
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query("""
            SELECT
                h.company_id,
                s.broad_sector,
                h.health_score,
                h.health_band,
                h.metric_coverage
            FROM company_health_scores h
            LEFT JOIN sectors s
                ON h.company_id = s.company_id
            ORDER BY s.broad_sector, h.health_score DESC
        """, conn)

    return df
def create_health_band_matrix(data):
    df = data.copy()

    bands = ["Poor", "Weak", "Average", "Good", "Excellent"]

    matrix = pd.crosstab(
        df["broad_sector"],
        df["health_band"],
        dropna=False,
    )

    matrix = matrix.reindex(columns=bands, fill_value=0)

    return matrix