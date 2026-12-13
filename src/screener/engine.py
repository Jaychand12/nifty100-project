
from pathlib import Path
import sqlite3

import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "db" / "nifty100.db"
DEFAULT_CONFIG = ROOT / "config" / "screener_config.yaml"


PRESET_NAMES = {
    "quality_compounder",
    "value_pick",
    "growth_accelerator",
    "dividend_champion",
    "debt_free_blue_chip",
    "turnaround_watch",
}


def load_config(config_path=DEFAULT_CONFIG):
    with open(config_path, encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError("Invalid screener configuration.")

    if len(config.get("presets", {})) != 6:
        raise ValueError("Expected exactly six Sprint 3 presets.")

    return config


def _annual_period(period):
    """Parse annual periods such as Mar 2024."""
    if not isinstance(period, str):
        return pd.NaT

    try:
        return pd.to_datetime(
            period.strip(),
            format="%b %Y",
            errors="raise",
        )
    except (ValueError, TypeError):
        return pd.NaT


def _latest_annual(df, period_col="year"):
    """Keep the latest valid annual row for each company."""
    df = df.copy()

    if df.empty:
        return df

    df["_parsed_period"] = df[period_col].map(_annual_period)
    df = df.dropna(subset=["_parsed_period"])

    df = df.sort_values(
        ["company_id", "_parsed_period"]
    )

    df = df.drop_duplicates(
        "company_id",
        keep="last",
    )

    return df.drop(columns=["_parsed_period"])


def _debt_trend(ratios):
    """Return whether latest D/E is lower than previous annual D/E."""
    history = ratios[
        ["company_id", "year", "debt_to_equity"]
    ].copy()

    history["_period"] = history["year"].map(_annual_period)

    history["debt_to_equity"] = pd.to_numeric(
        history["debt_to_equity"],
        errors="coerce",
    )

    history = history.dropna(
        subset=["_period", "debt_to_equity"]
    )

    history = history.sort_values(
        ["company_id", "_period"]
    )

    # Ensure two rows from the same annual period are not
    # incorrectly treated as two consecutive years.
    history = history.drop_duplicates(
        ["company_id", "_period"],
        keep="last",
    )

    result = {}

    for company_id, group in history.groupby("company_id"):
        group = group.sort_values("_period")

        if len(group) < 2:
            result[company_id] = False
            continue

        previous_de = group.iloc[-2]["debt_to_equity"]
        latest_de = group.iloc[-1]["debt_to_equity"]

        result[company_id] = latest_de < previous_de

    return result


def load_screener_data(db_path=DEFAULT_DB):
    """Load latest financial metrics and merge into one company row."""
    conn = sqlite3.connect(db_path)

    try:
        ratios = pd.read_sql_query(
            "SELECT * FROM financial_ratios",
            conn,
        )

        derived = pd.read_sql_query(
            "SELECT * FROM derived_kpis",
            conn,
        )

        pnl = pd.read_sql_query(
            "SELECT * FROM profitandloss",
            conn,
        )

        market = pd.read_sql_query(
            "SELECT * FROM market_cap",
            conn,
        )

        cagr = pd.read_sql_query(
            "SELECT * FROM cagr_kpis",
            conn,
        )

        companies = pd.read_sql_query(
            """
            SELECT id AS company_id, company_name
            FROM companies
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

    finally:
        conn.close()

    debt_trend = _debt_trend(ratios)

    ratios = _latest_annual(ratios)
    derived = _latest_annual(derived)
    pnl = _latest_annual(pnl)

    # Market capitalization records are keyed by calendar year.
    market["year_num"] = pd.to_numeric(
        market["year"],
        errors="coerce",
    )

    market = market.dropna(subset=["year_num"])
    market = market.sort_values("year_num")
    market = market.drop_duplicates(
        "company_id",
        keep="last",
    )
    market = market.drop(columns=["year_num"])

    cagr = cagr.sort_values("latest_period")
    cagr = cagr.drop_duplicates(
        "company_id",
        keep="last",
    )

    ratio_cols = [
        "company_id",
        "return_on_equity_pct",
        "debt_to_equity",
        "interest_coverage",
        "asset_turnover",
        "free_cash_flow_cr",
        "dividend_payout_ratio_pct",
    ]

    ratios = ratios[
        [column for column in ratio_cols if column in ratios.columns]
    ]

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

    derived = derived[
        [column for column in derived_cols if column in derived.columns]
    ]

    derived = derived.rename(
        columns={
            "return_on_capital_employed_pct": "roce_pct"
        }
    )

    pnl_cols = [
        "company_id",
        "sales",
        "net_profit",
        "eps",
    ]

    pnl = pnl[
        [column for column in pnl_cols if column in pnl.columns]
    ]

    market_cols = [
        "company_id",
        "market_cap_crore",
        "pe_ratio",
        "pb_ratio",
        "dividend_yield_pct",
    ]

    market = market[
        [column for column in market_cols if column in market.columns]
    ]

    cagr_cols = [
        "company_id",
        "sales_cagr_3y_pct",
        "sales_cagr_5y_pct",
        "pat_cagr_5y_pct",
        "eps_cagr_5y_pct",
    ]

    cagr = cagr[
        [column for column in cagr_cols if column in cagr.columns]
    ]

    data = ratios.merge(
        derived,
        on="company_id",
        how="outer",
        suffixes=("", "_derived"),
    )

    # Prefer financial_ratios and fill missing values from derived KPIs.
    for column in [
        "debt_to_equity",
        "interest_coverage",
        "asset_turnover",
        "free_cash_flow_cr",
    ]:
        derived_column = f"{column}_derived"

        if derived_column in data.columns:
            data[column] = data[column].combine_first(
                data[derived_column]
            )

            data = data.drop(columns=[derived_column])

    data = data.merge(
        pnl,
        on="company_id",
        how="left",
    )

    data = data.merge(
        market,
        on="company_id",
        how="left",
    )

    data = data.merge(
        cagr,
        on="company_id",
        how="left",
    )

    data = data.merge(
        companies,
        on="company_id",
        how="left",
    )

    data = data.merge(
        sectors,
        on="company_id",
        how="left",
    )

    data["_debt_declining"] = (
        data["company_id"].map(debt_trend).fillna(False)
    )

    # Debt-free firms may have no meaningful interest coverage denominator.
    debt_free = data["debt_to_equity"].eq(0)

    data.loc[
        debt_free & data["interest_coverage"].isna(),
        "interest_coverage",
    ] = float("inf")

    data["composite_quality_score"] = float("nan")

    return data


def _financial_sector_mask(data):
    """Identify financial-sector rows."""
    if "broad_sector" not in data.columns:
        return pd.Series(False, index=data.index)

    return data["broad_sector"].astype(str).str.contains(
        "financial",
        case=False,
        na=False,
    )


def _exclude_financials(data):
    """Exclude financial companies from D/E based screening."""
    return data.loc[~_financial_sector_mask(data)].copy()


def _numeric_mask(data, column, operator, threshold):
    """Apply a numeric comparison; missing values fail."""
    if column not in data.columns:
        raise ValueError(
            f"Required screener column '{column}' is missing."
        )

    values = pd.to_numeric(
        data[column],
        errors="coerce",
    )

    if operator == "gt":
        return values.notna() & (values > threshold)

    if operator == "lt":
        return values.notna() & (values < threshold)

    if operator == "eq":
        return values.notna() & (values == threshold)

    if operator == "ge":
        return values.notna() & (values >= threshold)

    if operator == "le":
        return values.notna() & (values <= threshold)

    raise ValueError(f"Unsupported comparison: {operator}")


def _sort_results(data, config_path=DEFAULT_CONFIG):
    """Sort by configured quality score, with safe fallback."""
    result = data.copy()

    settings = load_config(config_path).get("settings", {})
    sort_settings = settings.get("default_sort", {})

    sort_column = sort_settings.get(
        "column",
        "composite_quality_score",
    )

    ascending = sort_settings.get("ascending", False)

    if (
        sort_column not in result.columns
        or result[sort_column].isna().all()
    ):
        sort_column = "company_id"

    return result.sort_values(
        sort_column,
        ascending=ascending,
        na_position="last",
    ).reset_index(drop=True)


def apply_filters(data, thresholds, config_path=DEFAULT_CONFIG):
    """Apply configured inclusive minimum/maximum filters."""
    config = load_config(config_path)
    filters = config["filters"]
    settings = config.get("settings", {})

    result = data.copy()

    for filter_name, threshold in thresholds.items():
        if filter_name not in filters:
            raise ValueError(f"Unknown filter: {filter_name}")

        definition = filters[filter_name]

        if definition.get("enabled", True) is False:
            raise ValueError(
                f"Filter '{filter_name}' is disabled."
            )

        column = definition["column"]
        operator = definition["operator"]

        if column not in result.columns:
            raise ValueError(
                f"Configured column '{column}' is missing."
            )

        # Exclude Financials when using the D/E maximum filter.
        if (
            filter_name == "debt_to_equity_max"
            and settings.get(
                "exclude_financials_for_de", {}
            ).get("enabled", False)
        ):
            result = _exclude_financials(result)

        values = pd.to_numeric(
            result[column],
            errors="coerce",
        )

        if operator == "min":
            mask = values.notna() & (values >= threshold)

        elif operator == "max":
            mask = values.notna() & (values <= threshold)

        else:
            raise ValueError(
                f"Unsupported operator '{operator}' "
                f"for filter '{filter_name}'."
            )

        # Debt-free companies pass any minimum ICR requirement.
        if filter_name == "icr_min":
            debt_free = result["debt_to_equity"].eq(0)
            mask = mask | debt_free

        result = result.loc[mask].copy()

    return _sort_results(result, config_path)


def run_screener(
    thresholds,
    db_path=DEFAULT_DB,
    config_path=DEFAULT_CONFIG,
):
    """Run generic configurable screener filters."""
    data = load_screener_data(db_path)

    return apply_filters(
        data,
        thresholds,
        config_path,
    )


def _run_official_preset(preset_name, data):
    """Apply exact Sprint 3 preset conditions."""
    result = data.copy()

    if preset_name == "quality_compounder":
        result = _exclude_financials(result)

        conditions = [
            ("return_on_equity_pct", "gt", 15),
            ("debt_to_equity", "lt", 1),
            ("free_cash_flow_cr", "gt", 0),
            ("sales_cagr_5y_pct", "gt", 10),
        ]

    elif preset_name == "value_pick":
        result = _exclude_financials(result)

        conditions = [
            ("pe_ratio", "lt", 20),
            ("pb_ratio", "lt", 3),
            ("debt_to_equity", "lt", 2),
            ("dividend_yield_pct", "gt", 1),
        ]

    elif preset_name == "growth_accelerator":
        result = _exclude_financials(result)

        conditions = [
            ("pat_cagr_5y_pct", "gt", 20),
            ("sales_cagr_5y_pct", "gt", 15),
            ("debt_to_equity", "lt", 2),
        ]

    elif preset_name == "dividend_champion":
        conditions = [
            ("dividend_yield_pct", "gt", 2),
            ("dividend_payout_ratio_pct", "lt", 80),
            ("free_cash_flow_cr", "gt", 0),
        ]
    elif preset_name == "debt_free_blue_chip":
        conditions = [
        ("debt_to_equity", "eq", 0),
        ("return_on_equity_pct", "gt", 12),
        ("sales", "gt", 5000),
    ]

    elif preset_name == "turnaround_watch":
        result = _exclude_financials(result)

        conditions = [
            ("sales_cagr_3y_pct", "gt", 10),
            ("free_cash_flow_cr", "gt", 0),
        ]

        if "_debt_declining" not in result.columns:
            raise ValueError(
                "Debt-trend data is missing for Turnaround Watch."
            )

        result = result.loc[
            result["_debt_declining"].eq(True)
        ].copy()

    else:
        raise ValueError(f"Unsupported official preset: {preset_name}")

    for column, operator, threshold in conditions:
        mask = _numeric_mask(
            result,
            column,
            operator,
            threshold,
        )

        result = result.loc[mask].copy()

    return result


def run_screener_preset(
    preset_name,
    db_path=DEFAULT_DB,
    config_path=DEFAULT_CONFIG,
):
    """Run one of the six official Sprint 3 presets."""
    config = load_config(config_path)
    presets = config.get("presets", {})

    if preset_name not in presets:
        available = ", ".join(presets.keys())

        raise ValueError(
            f"Unknown preset '{preset_name}'. "
            f"Available presets: {available}"
        )

    if preset_name not in PRESET_NAMES:
        raise ValueError(
            f"Preset '{preset_name}' is not an official Sprint 3 preset."
        )

    data = load_screener_data(db_path)

    result = _run_official_preset(
        preset_name,
        data,
    )

    return _sort_results(result, config_path)
