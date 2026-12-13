
import pandas as pd
import streamlit as st

from src.screener.engine import (
    load_screener_data,
    run_screener_preset,
)


st.title("Financial Screener")
st.caption(
    "Discover companies using predefined investment strategies "
    "and financial quality metrics."
)

PRESETS = {
    "Quality Compounder": "quality_compounder",
    "Value Pick": "value_pick",
    "Growth Accelerator": "growth_accelerator",
    "Dividend Champion": "dividend_champion",
    "Debt-Free Blue Chip": "debt_free_blue_chip",
    "Turnaround Watch": "turnaround_watch",
}

try:
    all_data = load_screener_data()
except Exception as exc:
    st.error(f"Unable to load screener data: {exc}")
    st.stop()

if all_data.empty:
    st.warning("No screener data is available.")
    st.stop()

st.sidebar.header("Screener Filters")

selected_preset_label = st.sidebar.selectbox(
    "Investment Strategy",
    list(PRESETS.keys()),
)

selected_preset = PRESETS[selected_preset_label]

sector_values = (
    all_data["broad_sector"]
    .dropna()
    .astype(str)
    .unique()
    .tolist()
)

sector_values = sorted(sector_values)

selected_sectors = st.sidebar.multiselect(
    "Select Sector(s)",
    options=sector_values,
    default=sector_values,
)

use_roe_filter = st.sidebar.checkbox(
    "Apply Minimum ROE Filter"
)

minimum_roe = 0.0

if use_roe_filter:
    minimum_roe = st.sidebar.slider(
        "Minimum ROE (%)",
        min_value=0.0,
        max_value=50.0,
        value=15.0,
        step=1.0,
    )

try:
    results = run_screener_preset(selected_preset)
except Exception as exc:
    st.error(f"Unable to run screener: {exc}")
    st.stop()

if "broad_sector" in results.columns:
    results = results[
        results["broad_sector"].isin(selected_sectors)
    ].copy()

if use_roe_filter:
    roe_column = "return_on_equity_pct"

    if roe_column in results.columns:
        roe_values = pd.to_numeric(
            results[roe_column],
            errors="coerce",
        )

        results = results[
            roe_values >= minimum_roe
        ].copy()
    else:
        st.warning("ROE data is unavailable.")

st.subheader(f"Strategy: {selected_preset_label}")

metric1, metric2, metric3 = st.columns(3)

with metric1:
    st.metric("Companies Matching", len(results))

with metric2:
    st.metric("Companies in Dataset", len(all_data))

with metric3:
    match_percentage = (
        len(results) / len(all_data) * 100
        if len(all_data)
        else 0
    )

    st.metric("Match Rate", f"{match_percentage:.1f}%")

st.divider()

if results.empty:
    st.warning(
        "No companies match the selected strategy and filters. "
        "Try selecting more sectors or changing the ROE threshold."
    )
else:
    display_columns = [
        "company_id",
        "company_name",
        "broad_sector",
        "return_on_equity_pct",
        "roce_pct",
        "debt_to_equity",
        "free_cash_flow_cr",
        "sales_cagr_5y_pct",
        "pat_cagr_5y_pct",
        "pe_ratio",
        "market_cap_crore",
    ]

    available_columns = [
        column
        for column in display_columns
        if column in results.columns
    ]

    display_results = results[available_columns].copy()

    rename_columns = {
        "company_id": "Ticker",
        "company_name": "Company",
        "broad_sector": "Sector",
        "return_on_equity_pct": "ROE (%)",
        "roce_pct": "ROCE (%)",
        "debt_to_equity": "Debt/Equity",
        "free_cash_flow_cr": "FCF (₹ Cr)",
        "sales_cagr_5y_pct": "Sales CAGR 5Y (%)",
        "pat_cagr_5y_pct": "PAT CAGR 5Y (%)",
        "pe_ratio": "P/E",
        "market_cap_crore": "Market Cap (₹ Cr)",
    }

    display_results = display_results.rename(
        columns=rename_columns
    )

    st.subheader("Matching Companies")

    st.dataframe(
        display_results,
        use_container_width=True,
        hide_index=True,
    )

    csv_data = display_results.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Screener Results CSV",
        data=csv_data,
        file_name="nifty100_screener_results.csv",
        mime="text/csv",
    )

st.caption(
    "Results are based on available financial data and the "
    "selected predefined strategy. This is an analytical tool, "
    "not investment advice."
)
