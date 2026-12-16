from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_DIR = ROOT / "output"
REPORT_DIR = ROOT / "reports"

OUTPUT_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

FEATURES = [
    "return_on_equity_pct",
    "debt_to_equity",
    "sales_cagr_5y_pct",
    "fcf_cagr_5y_pct",
    "operating_profit_margin_pct",
]

CORRELATION_KPIS = [
    "return_on_equity_pct",
    "return_on_capital_employed_pct",
    "net_profit_margin_pct",
    "operating_profit_margin_pct",
    "debt_to_equity",
    "interest_coverage",
    "asset_turnover",
    "free_cash_flow_cr",
    "sales_cagr_5y_pct",
    "pat_cagr_5y_pct",
]


def get_connection():
    return sqlite3.connect(DB_PATH)



def load_latest_kpis():
    """Load the latest annual KPI record per company, excluding interim periods."""
    conn = get_connection()

    query = """
        SELECT d.*
        FROM derived_kpis d
        INNER JOIN (
            SELECT
                company_id,
                MAX(
                    CAST(substr(year, 5, 4) AS INTEGER)
                ) AS latest_year
            FROM derived_kpis
            WHERE (
                year LIKE 'Mar %'
                OR year LIKE 'Jun %'
                OR year LIKE 'Sep %'
                OR year LIKE 'Dec %'
            )
            GROUP BY company_id
        ) latest
        ON d.company_id = latest.company_id
        AND CAST(substr(d.year, 5, 4) AS INTEGER) = latest.latest_year
        WHERE (
            d.year LIKE 'Mar %'
            OR d.year LIKE 'Jun %'
            OR d.year LIKE 'Sep %'
            OR d.year LIKE 'Dec %'
        )
    """

    df = pd.read_sql_query(query, conn)

    sectors = pd.read_sql_query(
        """
        SELECT company_id, broad_sector, sub_sector
        FROM sectors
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

    conn.close()

    df = df.merge(sectors, on="company_id", how="left")
    df = df.merge(cagr, on="company_id", how="left")

    return df



def load_cluster_labels():
    """Load clustering labels generated during Day 36."""
    path = OUTPUT_DIR / "cluster_labels.csv"

    if not path.exists():
        raise FileNotFoundError(
            "cluster_labels.csv not found. Run clustering.py first."
        )

    labels = pd.read_csv(path)

    return labels





def create_cluster_statistics(df, labels):
    """Create mean and median metrics for each cluster."""
    merged = df.merge(labels, on="company_id", how="inner")

    records = []

    for cluster_id, group in merged.groupby("cluster_id"):
        cluster_name = group["cluster_name"].iloc[0]

        for feature in FEATURES:
            if feature not in group.columns:
                continue

            values = pd.to_numeric(group[feature], errors="coerce")

            records.append(
                {
                    "cluster_id": cluster_id,
                    "cluster_name": cluster_name,
                    "company_count": group["company_id"].nunique(),
                    "metric": feature,
                    "mean": values.mean(),
                    "median": values.median(),
                    "min": values.min(),
                    "max": values.max(),
                }
            )

    stats = pd.DataFrame(records)

    stats.to_csv(
        OUTPUT_DIR / "cluster_statistics.csv",
        index=False,
    )

    print("Cluster statistics saved.")
    print(stats.to_string(index=False))

    return merged


def create_correlation_heatmap(df):
    """Create a correlation heatmap for the ten requested KPIs."""
    available = [
        column
        for column in CORRELATION_KPIS
        if column in df.columns
    ]

    data = df[available].apply(
        pd.to_numeric,
        errors="coerce",
    )

    # Remove KPIs with no usable values or no variation.
    data = data.dropna(axis=1, how="all")
    data = data.loc[:, data.nunique(dropna=True) > 1]

    correlation = data.corr()

    if correlation.empty:
        print("Correlation heatmap skipped: no usable KPI data.")
        return

    fig, ax = plt.subplots(figsize=(13, 10))

    image = ax.imshow(
        correlation,
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
    )

    ax.set_xticks(range(len(correlation.columns)))
    ax.set_yticks(range(len(correlation.columns)))

    ax.set_xticklabels(
        correlation.columns,
        rotation=45,
        ha="right",
    )
    ax.set_yticklabels(correlation.columns)

    ax.set_title("Latest-Year Financial KPI Correlation Heatmap")

    fig.colorbar(image, ax=ax, label="Correlation")
    fig.tight_layout()

    output_path = REPORT_DIR / "correlation_heatmap.png"
    fig.savefig(output_path, dpi=150)
    plt.close(fig)

    print(f"Correlation heatmap saved: {output_path}")


def create_sector_outliers(df):
    """Find KPI observations with absolute sector z-score greater than 3."""
    available_metrics = [
        column
        for column in CORRELATION_KPIS
        if column in df.columns
    ]

    records = []

    for sector, group in df.groupby("broad_sector", dropna=False):
        for metric in available_metrics:
            values = pd.to_numeric(
                group[metric],
                errors="coerce",
            )

            mean = values.mean()
            std = values.std(ddof=0)

            if pd.isna(std) or std == 0:
                continue

            z_scores = (values - mean) / std

            flagged = group.loc[
                z_scores.abs() > 3,
                ["company_id"],
            ]

            for index in flagged.index:
                records.append(
                    {
                        "company_id": group.loc[index, "company_id"],
                        "broad_sector": sector,
                        "metric": metric,
                        "value": values.loc[index],
                        "sector_mean": mean,
                        "sector_std": std,
                        "z_score": z_scores.loc[index],
                    }
                )

    outliers = pd.DataFrame(records)

    outliers.to_csv(
        OUTPUT_DIR / "sector_outliers.csv",
        index=False,
    )

    print(
        f"Sector outlier report saved. "
        f"Flagged observations: {len(outliers)}"
    )

    return outliers


def create_portfolio_statistics(df):
    """Calculate distribution statistics for the latest KPI values."""
    available = [
        column
        for column in CORRELATION_KPIS
        if column in df.columns
    ]

    data = df[available].apply(
        pd.to_numeric,
        errors="coerce",
    )

    records = []

    for metric in available:
        values = data[metric].dropna()

        if values.empty:
            continue

        records.append(
            {
                "metric": metric,
                "company_count": values.count(),
                "P10": values.quantile(0.10),
                "P25": values.quantile(0.25),
                "P50": values.quantile(0.50),
                "P75": values.quantile(0.75),
                "P90": values.quantile(0.90),
                "Mean": values.mean(),
                "Std": values.std(ddof=0),
            }
        )

    stats = pd.DataFrame(records)

    stats.to_csv(
        OUTPUT_DIR / "portfolio_statistics.csv",
        index=False,
    )

    print("Portfolio statistics saved.")
    print(stats.to_string(index=False))


def main():
    print("Starting Day 37 cluster analysis...")

    df = load_latest_kpis()
    labels = load_cluster_labels()

    print(f"Latest KPI records loaded: {len(df)}")

    merged = create_cluster_statistics(df, labels)

    create_correlation_heatmap(df)
    create_sector_outliers(df)
    create_portfolio_statistics(df)

    print("\nDay 37 analytics completed.")
    print(f"Clustered companies: {merged['company_id'].nunique()}")


if __name__ == "__main__":
    main()