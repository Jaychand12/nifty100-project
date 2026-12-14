
from pathlib import Path
import re
import sqlite3

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_DIR = ROOT / "output"

# Handles standard years, whitespace, negative percentages,
# TTM and last-year labels present in the source data.
PATTERN = re.compile(
    r"(?P<period>\d+\s*Years?|\d+\s*Year|TTM|Last\s+Year)"
    r"\s*:?\s*(?P<value>-?\d+(?:\.\d+)?)\s*%",
    re.IGNORECASE,
)

METRIC_COLUMNS = {
    "compounded_sales_growth": "sales",
    "compounded_profit_growth": "profit",
    "stock_price_cagr": "stock_price",
    "roe": "roe",
}


def parse_text(text):
    if pd.isna(text):
        return None

    match = PATTERN.search(str(text))

    if not match:
        return None

    period_text = match.group("period").strip().lower()

    if period_text == "ttm" or period_text == "last year":
        period_years = 1
    else:
        period_years = int(
            re.search(r"\d+", period_text).group()
        )

    return {
        "period_years": period_years,
        "value_pct": float(match.group("value")),
    }


def load_analysis():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            """
            SELECT company_id,
                   compounded_sales_growth,
                   compounded_profit_growth,
                   stock_price_cagr,
                   roe
            FROM analysis
            """,
            conn,
        )


def load_computed_cagr():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            """
            SELECT company_id,
                   sales_cagr_3y_pct,
                   sales_cagr_5y_pct,
                   sales_cagr_10y_pct,
                   pat_cagr_3y_pct,
                   pat_cagr_5y_pct,
                   pat_cagr_10y_pct
            FROM cagr_kpis
            """,
            conn,
        )


def run_parser():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    analysis = load_analysis()
    parsed_rows = []
    failure_rows = []

    for _, row in analysis.iterrows():
        company_id = row["company_id"]

        for column, metric_type in METRIC_COLUMNS.items():
            raw_text = row[column]
            result = parse_text(raw_text)

            if result is None:
                failure_rows.append(
                    {
                        "company_id": company_id,
                        "metric_type": metric_type,
                        "raw_text": raw_text,
                        "reason": "Pattern did not match",
                    }
                )
                continue

            parsed_rows.append(
                {
                    "company_id": company_id,
                    "metric_type": metric_type,
                    "period_years": result["period_years"],
                    "value_pct": result["value_pct"],
                }
            )

    parsed_df = pd.DataFrame(
        parsed_rows,
        columns=[
            "company_id",
            "metric_type",
            "period_years",
            "value_pct",
        ],
    )

    failures_df = pd.DataFrame(
        failure_rows,
        columns=[
            "company_id",
            "metric_type",
            "raw_text",
            "reason",
        ],
    )

    parsed_path = OUTPUT_DIR / "analysis_parsed.csv"
    failures_path = OUTPUT_DIR / "parse_failures.csv"

    parsed_df.to_csv(parsed_path, index=False)
    failures_df.to_csv(failures_path, index=False)

    # Cross-validate comparable sales and profit CAGR periods.
    computed = load_computed_cagr()
    divergence_rows = []

    if not parsed_df.empty and not computed.empty:
        merged = parsed_df.merge(
            computed,
            on="company_id",
            how="left",
        )

        for _, item in merged.iterrows():
            years = int(item["period_years"])

            if years not in (3, 5, 10):
                continue

            if item["metric_type"] == "sales":
                computed_column = f"sales_cagr_{years}y_pct"
            elif item["metric_type"] == "profit":
                computed_column = f"pat_cagr_{years}y_pct"
            else:
                continue

            computed_value = item[computed_column]

            if pd.isna(computed_value):
                continue

            difference = abs(
                item["value_pct"] - computed_value
            )

            if difference > 5:
                divergence_rows.append(
                    {
                        "company_id": item["company_id"],
                        "metric_type": item["metric_type"],
                        "period_years": years,
                        "parsed_value_pct": item["value_pct"],
                        "computed_value_pct": computed_value,
                        "difference_percentage_points": difference,
                        "manual_review": True,
                    }
                )

    divergence_df = pd.DataFrame(
        divergence_rows,
        columns=[
            "company_id",
            "metric_type",
            "period_years",
            "parsed_value_pct",
            "computed_value_pct",
            "difference_percentage_points",
            "manual_review",
        ],
    )

    divergence_path = OUTPUT_DIR / "cagr_divergence_flags.csv"
    divergence_df.to_csv(divergence_path, index=False)

    print(f"Parsed records: {len(parsed_df)}")
    print(f"Parse failures: {len(failures_df)}")
    print(f"CAGR divergence flags: {len(divergence_df)}")
    print(f"Parsed output: {parsed_path}")
    print(f"Failure output: {failures_path}")
    print(f"Review flags: {divergence_path}")


if __name__ == "__main__":
    run_parser()
