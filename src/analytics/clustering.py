
"""Company clustering for the N100 Financial Intelligence Platform.

Uses NumPy-based KMeans because scikit-learn's compiled extension is
blocked by the local Windows Application Control policy.
"""

from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_DIR = ROOT / "output"
REPORT_DIR = ROOT / "reports"

FEATURES = [
    "return_on_equity_pct",
    "debt_to_equity",
    "sales_cagr_5y_pct",
    "fcf_cagr_5y_pct",
    "operating_profit_margin_pct",
]

RANDOM_STATE = 42
N_CLUSTERS = 5


def parse_year(value):
    """Extract year from values such as 'Mar 2024' or '2024'."""
    if value is None:
        return None

    text = str(value)

    for part in text.split():
        if part.isdigit() and len(part) == 4:
            return int(part)

    return None


def load_clustering_data():
    """Load latest financial features and sector membership."""

    conn = sqlite3.connect(DB_PATH)

    try:
        derived = pd.read_sql_query(
            """
            SELECT company_id, year,
                   return_on_equity_pct,
                   debt_to_equity,
                   operating_profit_margin_pct,
                   free_cash_flow_cr
            FROM derived_kpis
            """,
            conn,
        )

        cagr = pd.read_sql_query(
            """
            SELECT company_id, latest_period,
                   sales_cagr_5y_pct
            FROM cagr_kpis
            """,
            conn,
        )

        sectors = pd.read_sql_query(
            """
            SELECT company_id, broad_sector
            FROM sectors
            """,
            conn,
        )

        companies = pd.read_sql_query(
            """
            SELECT id AS company_id, company_name
            FROM companies
            """,
            conn,
        )

    finally:
        conn.close()

    derived["parsed_year"] = derived["year"].apply(parse_year)

    derived = derived.dropna(subset=["parsed_year"])

    # Latest annual KPI record per company.
    derived = derived.sort_values("parsed_year")

    latest = derived.groupby("company_id").tail(1).copy()

    latest = latest.rename(
        columns={
            "return_on_equity_pct": "return_on_equity_pct",
            "debt_to_equity": "debt_to_equity",
            "operating_profit_margin_pct":
                "operating_profit_margin_pct",
        }
    )

    # Calculate 5-year FCF CAGR from positive endpoints
    # exactly five fiscal years apart.
    fcf_cagr = {}

    for company_id, group in derived.groupby("company_id"):
        group = group.sort_values("parsed_year")

        records = {
            int(row["parsed_year"]): row["free_cash_flow_cr"]
            for _, row in group.iterrows()
            if pd.notna(row["free_cash_flow_cr"])
        }

        if not records:
            fcf_cagr[company_id] = np.nan
            continue

        latest_year = max(records)
        start_year = latest_year - 5

        start_fcf = records.get(start_year)
        end_fcf = records.get(latest_year)

        if (
            start_fcf is not None
            and end_fcf is not None
            and start_fcf > 0
            and end_fcf > 0
        ):
            fcf_cagr[company_id] = (
                (end_fcf / start_fcf) ** (1 / 5) - 1
            ) * 100
        else:
            fcf_cagr[company_id] = np.nan

    latest["fcf_cagr_5y_pct"] = latest["company_id"].map(
        fcf_cagr
    )

    # Use latest available five-year sales CAGR per company.
    cagr["period_year"] = cagr["latest_period"].apply(parse_year)
    cagr = cagr.sort_values("period_year")
    cagr_latest = cagr.groupby("company_id").tail(1)

    latest = latest.merge(
        cagr_latest[["company_id", "sales_cagr_5y_pct"]],
        on="company_id",
        how="left",
    )

    latest = latest.merge(
        sectors.drop_duplicates("company_id"),
        on="company_id",
        how="left",
    )

    latest = latest.merge(
        companies.drop_duplicates("company_id"),
        on="company_id",
        how="left",
    )

    latest = latest.rename(
        columns={"fcf_cagr_5y_pct": "fcf_cagr_5yr"}
    )

    latest["fcf_cagr_5y_pct"] = latest["fcf_cagr_5yr"]

    return latest


def impute_sector_medians(df):
    """Impute missing values using sector then global medians."""

    result = df.copy()

    for feature in FEATURES:
        result[feature] = pd.to_numeric(
            result[feature], errors="coerce"
        )

        result[feature] = result.groupby(
            "broad_sector"
        )[feature].transform(
            lambda values: values.fillna(values.median())
        )

        global_median = result[feature].median()

        if pd.isna(global_median):
            global_median = 0.0

        result[feature] = result[feature].fillna(global_median)

    return result


def standardize(values):
    """Standardize columns using population mean and std."""

    means = values.mean(axis=0)
    stds = values.std(axis=0)

    stds[stds == 0] = 1.0

    scaled = (values - means) / stds

    return scaled, means, stds


def kmeans(values, k, random_state=42, max_iter=300):
    """Run KMeans using NumPy and deterministic seeded initialization."""

    rng = np.random.default_rng(random_state)

    n_samples = values.shape[0]

    if k > n_samples:
        raise ValueError("k cannot exceed number of samples")

    # KMeans++ centroid initialization.
    centers = [values[rng.integers(n_samples)]]

    for _ in range(1, k):
        distances = np.min(
            np.stack(
                [
                    np.sum((values - center) ** 2, axis=1)
                    for center in centers
                ],
                axis=1,
            ),
            axis=1,
        )

        total = distances.sum()

        if total == 0:
            candidates = [
                i for i in range(n_samples)
                if not any(
                    np.array_equal(values[i], center)
                    for center in centers
                )
            ]

            if not candidates:
                centers.append(values[rng.integers(n_samples)])
            else:
                centers.append(values[rng.choice(candidates)])
        else:
            probabilities = distances / total
            centers.append(
                values[rng.choice(n_samples, p=probabilities)]
            )

    centers = np.array(centers, dtype=float)

    for _ in range(max_iter):
        distances = np.sum(
            (values[:, None, :] - centers[None, :, :]) ** 2,
            axis=2,
        )

        labels = np.argmin(distances, axis=1)

        new_centers = centers.copy()

        for cluster in range(k):
            members = values[labels == cluster]

            if len(members):
                new_centers[cluster] = members.mean(axis=0)
            else:
                # Recover empty cluster by selecting a distant point.
                farthest = np.argmax(
                    np.min(distances, axis=1)
                )
                new_centers[cluster] = values[farthest]

        if np.allclose(centers, new_centers):
            centers = new_centers
            break

        centers = new_centers

    distances = np.sum(
        (values[:, None, :] - centers[None, :, :]) ** 2,
        axis=2,
    )

    labels = np.argmin(distances, axis=1)

    inertia = float(
        np.sum(
            (values - centers[labels]) ** 2
        )
    )

    distance_from_centroid = np.sqrt(
        np.min(distances, axis=1)
    )

    return labels, centers, inertia, distance_from_centroid


def create_elbow_plot(values):
    """Create elbow plot for k values 2 through 10."""

    inertias = []

    max_k = min(10, len(values))

    for k in range(2, max_k + 1):
        _, _, inertia, _ = kmeans(
            values,
            k,
            random_state=RANDOM_STATE,
        )

        inertias.append(inertia)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(9, 5))
    plt.plot(
        range(2, max_k + 1),
        inertias,
        marker="o",
    )
    plt.title("KMeans Elbow Plot")
    plt.xlabel("Number of Clusters (k)")
    plt.ylabel("Inertia")
    plt.xticks(range(2, max_k + 1))
    plt.grid(True)
    plt.tight_layout()

    plt.savefig(
        REPORT_DIR / "elbow_plot.png",
        dpi=150,
    )

    plt.close()


def assign_cluster_names(df):
    """Assign unique descriptive archetypes based on cluster profiles."""

    profiles = df.groupby("cluster_id")[FEATURES].median()

    names = {}
    used_names = set()

    for cluster_id, row in profiles.iterrows():
        roe = row["return_on_equity_pct"]
        growth = row["sales_cagr_5y_pct"]
        margin = row["operating_profit_margin_pct"]
        debt = row["debt_to_equity"]
        fcf = row["fcf_cagr_5y_pct"]

        candidates = []

        if pd.notna(roe):
            candidates.append((roe, "High Return"))

        if pd.notna(growth):
            candidates.append((growth, "Growth"))

        if pd.notna(margin):
            candidates.append((margin, "High Margin"))

        if pd.notna(fcf):
            candidates.append((fcf, "Cash Flow Growth"))

        if pd.notna(debt):
            candidates.append((debt, "Leverage"))

        # Rank clusters using their profile metrics.
        if (
            pd.notna(roe)
            and pd.notna(margin)
            and pd.notna(debt)
            and roe >= profiles["return_on_equity_pct"].median()
            and margin >= profiles[
                "operating_profit_margin_pct"
            ].median()
            and debt <= profiles["debt_to_equity"].median()
        ):
            base_name = "Quality Leaders"

        elif (
            pd.notna(growth)
            and growth >= profiles["sales_cagr_5y_pct"].median()
        ):
            base_name = "Growth Companies"

        elif (
            pd.notna(fcf)
            and fcf >= profiles["fcf_cagr_5y_pct"].median()
        ):
            base_name = "Cash Flow Growers"

        elif (
            pd.notna(debt)
            and debt > profiles["debt_to_equity"].median()
        ):
            base_name = "Higher Leverage"

        else:
            base_name = "Balanced Companies"

        # Ensure names are unique.
        name = base_name

        if name in used_names:
            distinguishing_metric = max(
                candidates,
                key=lambda item: item[0],
                default=(0, "Distinct Profile"),
            )[1]

            name = f"{base_name} - {distinguishing_metric}"

        counter = 2
        while name in used_names:
            name = f"{base_name} - Profile {counter}"
            counter += 1

        names[cluster_id] = name
        used_names.add(name)

    return df["cluster_id"].map(names)

def run_clustering():
    """Run the full clustering workflow and export results."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = load_clustering_data()

    df = df.drop_duplicates("company_id")

    df = df.dropna(subset=["company_id"])

    if len(df) < N_CLUSTERS:
        raise ValueError(
            "Not enough companies to create five clusters"
        )

    df = impute_sector_medians(df)

    values = df[FEATURES].to_numpy(dtype=float)

    scaled, _, _ = standardize(values)

    create_elbow_plot(scaled)

    labels, centers, inertia, distances = kmeans(
        scaled,
        N_CLUSTERS,
        random_state=RANDOM_STATE,
    )

    df["cluster_id"] = labels
    df["distance_from_centroid"] = distances

    df["cluster_name"] = assign_cluster_names(df)

    output = df[
        [
            "company_id",
            "cluster_id",
            "cluster_name",
            "distance_from_centroid",
        ]
    ].copy()

    output.to_csv(
        OUTPUT_DIR / "cluster_labels.csv",
        index=False,
    )

    print("Clustering completed.")
    print("Companies:", len(output))
    print("Clusters:", output["cluster_id"].nunique())
    print("Inertia:", round(inertia, 3))
    print("CSV:", OUTPUT_DIR / "cluster_labels.csv")
    print("Elbow plot:", REPORT_DIR / "elbow_plot.png")

    print("\nCluster counts:")
    print(output["cluster_id"].value_counts().sort_index())

    return output


if __name__ == "__main__":
    run_clustering()
