
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from src.screener.engine import (
    load_config,
    run_screener,
    run_screener_preset,
)
from src.analytics.excel_report import export_financial_intelligence_report
from src.analytics.peer_engine import (
    load_peer_data,
    calculate_peer_comparisons,
)
from src.analytics.health_score import calculate_health_score
from src.visualization.health_charts import (
    create_sector_health_heatmap,
    create_company_radar_chart,
)

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "db" / "nifty100.db"

st.set_page_config(
    page_title="N100 Financial Intelligence",
    page_icon="📊",
    layout="wide",
)

st.title("📊 N100 Financial Intelligence Platform")
st.caption("Financial analysis, company screening, and investment insights")

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Choose a page",
    [
        "Dashboard Overview",
        "Company Health",
        "Stock Screener",
        "Peer Comparison",
        "Reports",
    ],
)

if not DB_PATH.exists():
    st.error("Database not found. Please verify db/nifty100.db.")
    st.stop()


@st.cache_data
def get_health_data():
    raw_data = load_peer_data()
    peer_data = calculate_peer_comparisons(raw_data)
    health_data = calculate_health_score(peer_data)

    with sqlite3.connect(DB_PATH) as conn:
        sectors = pd.read_sql_query(
            "SELECT company_id, broad_sector FROM sectors",
            conn,
        )

    health_data = health_data.merge(
        sectors,
        on="company_id",
        how="left",
    )

    return peer_data, health_data


if page == "Dashboard Overview":
    st.header("Dashboard Overview")

    st.success("Financial Intelligence Platform is connected.")

    col1, col2, col3 = st.columns(3)

    col1.metric("Database", "Connected")
    col2.metric("Peer Companies", "56")
    col3.metric("Analytics", "Available")

    st.info(
        "Explore Company Health, Stock Screener, "
        "Peer Comparison, and Reports using the sidebar."
    )


elif page == "Company Health":
    st.header("Company Health Analysis")

    try:
        peer_data, health_data = get_health_data()

        scored = health_data.dropna(subset=["health_score"])

        total_companies = health_data["company_id"].nunique()
        average_score = scored["health_score"].mean()
        excellent_count = (scored["health_band"] == "Excellent").sum()

        col1, col2, col3 = st.columns(3)

        col1.metric("Companies Analyzed", total_companies)
        col2.metric(
            "Average Health Score",
            f"{average_score:.2f}" if pd.notna(average_score) else "N/A",
        )
        col3.metric("Excellent Companies", int(excellent_count))

        st.subheader("Health Score Distribution")

        distribution = (
            scored["health_band"]
            .astype(str)
            .value_counts()
            .reindex(
                ["Poor", "Weak", "Average", "Good", "Excellent"],
                fill_value=0,
            )
            .rename_axis("Health Band")
            .reset_index(name="Company Count")
        )

        fig = px.bar(
            distribution,
            x="Health Band",
            y="Company Count",
            color="Health Band",
            title="Companies by Health Band",
        )

        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Sector Health Heatmap")

        sector_data = health_data.dropna(subset=["broad_sector"])

        heatmap = create_sector_health_heatmap(sector_data)

        st.plotly_chart(heatmap, use_container_width=True)

        st.subheader("Company Health Scores")

        display_data = health_data[
            [
                "company_id",
                "broad_sector",
                "health_score",
                "health_band",
                "metric_coverage",
            ]
        ].sort_values("health_score", ascending=False, na_position="last")

        st.dataframe(
            display_data,
            use_container_width=True,
            hide_index=True,
        )

        st.subheader("Company Quality Radar")

        company_ids = sorted(peer_data["company_id"].dropna().unique())

        selected_company = st.selectbox(
            "Select a company",
            company_ids,
        )

        selected_row = health_data[
            health_data["company_id"] == selected_company
        ].iloc[0]

        score_col1, score_col2, score_col3 = st.columns(3)

        score_col1.metric(
            "Health Score",
            (
                f"{selected_row['health_score']:.2f}"
                if pd.notna(selected_row["health_score"])
                else "Not Scored"
            ),
        )

        score_col2.metric(
            "Health Band",
            str(selected_row["health_band"]),
        )

        score_col3.metric(
            "Metric Coverage",
            f"{int(selected_row['metric_coverage'])}/10",
        )

        radar = create_company_radar_chart(
            selected_company,
            data=peer_data,
        )

        st.plotly_chart(radar, use_container_width=True)

    except Exception as exc:
        st.error(f"Unable to load Company Health: {exc}")


elif page == "Stock Screener":
    st.header("Stock Screener")
    st.write("Find companies using configurable financial thresholds.")

    try:
        config = load_config()
        presets = config.get("presets", {})

        preset_name = st.selectbox(
            "Select Screener Preset",
            options=list(presets.keys()),
            format_func=lambda key: presets[key].get("name", key),
        )

        selected_preset = presets[preset_name]

        st.caption(selected_preset.get("description", ""))

        thresholds = selected_preset["thresholds"].copy()

        st.subheader("Adjust Financial Filters")

        for key, default_value in thresholds.items():
            filter_info = config["filters"].get(key, {})
            label = filter_info.get("description", key)

            thresholds[key] = st.number_input(
                label,
                value=float(default_value),
                step=0.5,
                key=f"screener_{preset_name}_{key}",
            )

        if st.button("Run Screener", type="primary"):
            results = run_screener(thresholds)

            st.subheader("Screener Results")

            col1, col2 = st.columns(2)
            col1.metric("Matching Companies", len(results))
            col2.metric("Filters Applied", len(thresholds))

            if results.empty:
                st.warning("No companies matched the selected filters.")
            else:
                st.dataframe(
                    results,
                    use_container_width=True,
                    hide_index=True,
                )

                csv_data = results.to_csv(index=False).encode("utf-8")

                st.download_button(
                    label="Download Results as CSV",
                    data=csv_data,
                    file_name=f"{preset_name}_screener_results.csv",
                    mime="text/csv",
                )

    except Exception as exc:
        st.error(f"Unable to run Stock Screener: {exc}")
elif page == "Peer Comparison":
    st.header("Peer Comparison")
    st.write("Compare a company's financial metrics with its peer-group median.")

    try:
        peer_data = calculate_peer_comparisons(load_peer_data())

        if peer_data.empty:
            st.warning("No peer comparison data available.")
            st.stop()

        # Peer group selection
        peer_groups = sorted(
            peer_data["peer_group_name"].dropna().unique().tolist()
        )

        selected_group = st.selectbox(
            "Select Peer Group",
            peer_groups,
        )

        group_data = peer_data[
            peer_data["peer_group_name"] == selected_group
        ].copy()

        # Company selection
        company_options = group_data["company_id"].astype(str).tolist()

        selected_company = st.selectbox(
            "Select Company",
            company_options,
        )

        company_row = group_data[
            group_data["company_id"].astype(str) == selected_company
        ].iloc[0]

        # Identify available metrics dynamically
        median_columns = [
            col for col in group_data.columns
            if col.endswith("_peer_median")
        ]

        metrics = {
            col.replace("_peer_median", ""): col
            for col in median_columns
            if col.replace("_peer_median", "") in group_data.columns
        }

        if not metrics:
            st.warning("Peer median metrics were not found.")
            st.stop()

        selected_metric = st.selectbox(
            "Select Financial Metric",
            list(metrics.keys()),
        )

        median_column = metrics[selected_metric]
        percentile_column = f"{selected_metric}_percentile"

        company_value = company_row[selected_metric]
        peer_median = company_row[median_column]

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Company Value",
            f"{company_value:.2f}"
            if pd.notna(company_value)
            else "N/A",
        )

        col2.metric(
            "Peer Group Median",
            f"{peer_median:.2f}"
            if pd.notna(peer_median)
            else "N/A",
        )

        if percentile_column in group_data.columns:
            percentile = company_row[percentile_column]

            col3.metric(
                "Peer Percentile",
                f"{percentile:.1f}"
                if pd.notna(percentile)
                else "N/A",
            )

        # Comparison chart
        chart_data = pd.DataFrame(
            {
                "Category": ["Selected Company", "Peer Median"],
                "Value": [company_value, peer_median],
            }
        ).dropna()

        st.subheader(f"{selected_metric} Comparison")

        if not chart_data.empty:
            st.bar_chart(
                chart_data.set_index("Category"),
                y="Value",
            )
        else:
            st.info("No values available to chart for this metric.")

        # Peer-group table
        st.subheader("Peer Group Companies")

        display_columns = [
            "company_id",
            selected_metric,
            median_column,
        ]

        if percentile_column in group_data.columns:
            display_columns.append(percentile_column)

        st.dataframe(
            group_data[display_columns].sort_values(
                selected_metric,
                ascending=False,
                na_position="last",
            ),
            use_container_width=True,
            hide_index=True,
        )

    except Exception as exc:
        st.error(f"Unable to load Peer Comparison: {exc}")

elif page == "Reports":
    st.header("Financial Reports")
    st.write("Generate and download project financial intelligence reports.")

    report_path = ROOT / "reports" / "financial_intelligence.xlsx"

    if st.button("Generate Excel Report", type="primary"):
        try:
            export_financial_intelligence_report(
                output_path=report_path
            )
            st.success("Excel report generated successfully.")
        except Exception as exc:
            st.error(f"Report generation failed: {exc}")

    if report_path.exists():
        with open(report_path, "rb") as report:
            st.download_button(
                label="Download Financial Intelligence Excel Report",
                data=report.read(),
                file_name="financial_intelligence.xlsx",
                mime=(
                    "application/vnd.openxmlformats-officedocument"
                    ".spreadsheetml.sheet"
                ),
            )
    else:
        st.info("Generate the Excel report to enable download.")