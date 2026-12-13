
from pathlib import Path
import sqlite3

import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "db" / "nifty100.db"
DEFAULT_CONFIG = ROOT / "config" / "screener_config.yaml"


def load_config(config_path=DEFAULT_CONFIG):
    with open(config_path, encoding="utf-8") as file:
        return yaml.safe_load(file)


def _annual_period(period):
    """Parse periods like Mar 2024; reject TTM and partial periods."""
    if not isinstance(period, str):
        return pd.NaT

    period = period.strip()

    try:
        return pd.to_datetime(period, format="%b %Y", errors="raise")
    except (ValueError, TypeError):
        return pd.NaT


def _latest_annual(df, period_col="year"):
    """Return one latest valid annual record per company."""
    df = df.copy()
    df["_parsed_period"] = df[period_col].map(_annual_period)
    df = df.dropna(subset=["_parsed_period"])

    if df.empty:
        return df.drop(columns=["_parsed_period"])

    df = df.sort_values(["company_id", "_parsed_period"])
    df = df.drop_duplicates("company_id", keep="last")

    return df.drop(columns=["_parsed_period"])


def load_screener_data(db_path=DEFAULT_DB):
    """Load latest annual KPI records and merge them by company."""
    conn = sqlite3.connect(db_path)

    try:
        ratios = pd.read_sql_query(
            "SELECT * FROM financial_ratios", conn
        )
        derived = pd.read_sql_query(
            "SELECT * FROM derived_kpis", conn
        )
        pnl = pd.read_sql_query(
            "SELECT * FROM profitandloss", conn
        )
        market = pd.read_sql_query(
            "SELECT * FROM market_cap", conn
        )
        cagr = pd.read_sql_query(
            "SELECT * FROM cagr_kpis", conn
        )
        companies = pd.read_sql_query(
            "SELECT id AS company_id, company_name FROM companies",
            conn
        )
        sectors = pd.read_sql_query(
            "SELECT company_id, broad_sector FROM sectors", conn
        )
    finally:
        conn.close()

    ratios = _latest_annual(ratios)
    derived = _latest_annual(derived)
    pnl = _latest_annual(pnl)

    # Market-cap dataset uses integer calendar years.
    market["year_num"] = pd.to_numeric(
        market["year"], errors="coerce"
    )
    market = market.dropna(subset=["year_num"])
    market = market.sort_values("year_num")
    market = market.drop_duplicates("company_id", keep="last")
    market = market.drop(columns=["year_num"])

    # CAGR table contains selected records per company.
    cagr = cagr.sort_values("latest_period")
    cagr = cagr.drop_duplicates("company_id", keep="last")

    ratio_cols = [
        "company_id",
        "return_on_equity_pct",
        "debt_to_equity",
        "interest_coverage",
        "asset_turnover",
        "free_cash_flow_cr",
        "dividend_payout_ratio_pct",
    ]
    ratios = ratios[[c for c in ratio_cols if c in ratios.columns]]

    derived_cols = [
        "company_id",
        "return_on_capital_employed_pct",
        "net_profit_margin_pct",
        "operating_profit_margin_pct",
        "free_cash_flow_cr",
        "interest_coverage",
        "debt_to_equity",
        "asset_turnover",
    ]
    derived = derived[[c for c in derived_cols if c in derived.columns]]
    derived = derived.rename(
        columns={"return_on_capital_employed_pct": "roce_pct"}
    )

    pnl_cols = ["company_id", "sales", "net_profit", "eps"]
    pnl = pnl[[c for c in pnl_cols if c in pnl.columns]]

    market_cols = [
        "company_id",
        "market_cap_crore",
        "pe_ratio",
        "pb_ratio",
        "dividend_yield_pct",
    ]
    market = market[[c for c in market_cols if c in market.columns]]

    cagr_cols = [
        "company_id",
        "sales_cagr_5y_pct",
        "pat_cagr_5y_pct",
        "eps_cagr_5y_pct",
    ]
    cagr = cagr[[c for c in cagr_cols if c in cagr.columns]]

    data = ratios.merge(
        derived,
        on="company_id",
        how="outer",
        suffixes=("", "_derived"),
    )

    # Prefer financial_ratios, fill missing values from derived KPIs.
    for col in [
        "debt_to_equity",
        "interest_coverage",
        "asset_turnover",
        "free_cash_flow_cr",
    ]:
        derived_col = f"{col}_derived"

        if derived_col in data.columns:
            data[col] = data[col].combine_first(data[derived_col])
            data = data.drop(columns=[derived_col])

    data = data.merge(pnl, on="company_id", how="left")
    data = data.merge(market, on="company_id", how="left")
    data = data.merge(cagr, on="company_id", how="left")
    data = data.merge(companies, on="company_id", how="left")
    data = data.merge(sectors, on="company_id", how="left")

    # Debt-free companies have no meaningful ICR denominator.
    debt_free = data["debt_to_equity"].eq(0)
    data.loc[
        debt_free & data["interest_coverage"].isna(),
        "interest_coverage",
    ] = float("inf")

    data["composite_quality_score"] = float("nan")

    return data


def apply_filters(data, thresholds, config_path=DEFAULT_CONFIG):
    """Apply enabled filters supplied in thresholds."""
    config = load_config(config_path)
    filters = config["filters"]
    settings = config.get("settings", {})

    result = data.copy()

    for filter_name, threshold in thresholds.items():
        if filter_name not in filters:
            raise ValueError(f"Unknown filter: {filter_name}")

        definition = filters[filter_name]

        # Disabled filters must not be applied.
        if definition.get("enabled", True) is False:
            raise ValueError(
                f"Filter '{filter_name}' is disabled because "
                "its data has not been validated."
            )

        column = definition["column"]
        operator = definition["operator"]

        if column not in result.columns:
            raise ValueError(
                f"Configured column '{column}' for "
                f"'{filter_name}' is missing from screener data."
            )

        # D/E is not meaningful for Financials companies.
        if (
            filter_name == "debt_to_equity_max"
            and settings.get("exclude_financials_for_de", {}).get("enabled")
            and "broad_sector" in result.columns
        ):
            result = result[
                ~result["broad_sector"].astype(str).str.contains(
                    "financial", case=False, na=False
                )
            ]

        values = pd.to_numeric(result[column], errors="coerce")

        if operator == "min":
            mask = values.notna() & (values >= threshold)
        elif operator == "max":
            mask = values.notna() & (values <= threshold)
        else:
            raise ValueError(
                f"Unsupported operator '{operator}' "
                f"for filter '{filter_name}'."
            )

        # Debt-free companies pass any minimum ICR threshold.
        if filter_name == "icr_min":
            debt_free = (
                result["debt_to_equity"].eq(0)
                if "debt_to_equity" in result.columns
                else pd.Series(False, index=result.index)
            )
            mask = mask | debt_free

        result = result.loc[mask].copy()

    sort_settings = settings.get("default_sort", {})
    sort_column = sort_settings.get(
        "column", "composite_quality_score"
    )
    ascending = sort_settings.get("ascending", False)

    if (
    sort_column not in result.columns
    or result[sort_column].isna().all()
):
        sort_column = "company_id"

    result = result.sort_values(
        sort_column,
        ascending=ascending,
        na_position="last",
    ).reset_index(drop=True)

    return result


def run_screener(
    thresholds,
    db_path=DEFAULT_DB,
    config_path=DEFAULT_CONFIG,
):
    data = load_screener_data(db_path)
    return apply_filters(data, thresholds, config_path)
def run_screener_preset(
    preset_name,
    db_path=DEFAULT_DB,
    config_path=DEFAULT_CONFIG,
):
    """Run the screener using a predefined YAML preset."""
    config = load_config(config_path)

    presets = config.get("presets", {})

    if preset_name not in presets:
        available = ", ".join(presets.keys())
        raise ValueError(
            f"Unknown preset '{preset_name}'. Available presets: {available}"
        )

    thresholds = presets[preset_name]["thresholds"]

    return run_screener(
        thresholds,
        db_path=db_path,
        config_path=config_path,
    )