
from pathlib import Path
import sqlite3
import re

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "db" / "nifty100.db"
OUTPUT_PATH = ROOT / "output" / "pros_cons_generated.csv"
COVERAGE_PATH = ROOT / "output" / "pros_cons_coverage.csv"


PRO_TEXT = {
    "P01": "Consistently high return on equity above 20% demonstrates exceptional capital efficiency",
    "P02": "Strong free cash flow generation over 5 years signals healthy business fundamentals",
    "P03": "Debt-free balance sheet provides financial flexibility and eliminates interest burden",
    "P04": "Revenue growing at above 15% CAGR over 5 years reflects strong business momentum",
    "P05": "Operating profit margin above 25% indicates strong pricing power and cost discipline",
    "P06": "Net profit compounding at above 20% over 5 years creates significant shareholder value",
    "P07": "Very high interest coverage ratio reflects negligible financial stress from debt servicing",
    "P08": "Consistent dividend yield above 2% backed by positive free cash flow",
    "P09": "Earnings per share growing above 15% CAGR indicates strong earnings quality and compounding",
    "P10": "Return on equity improving for 3 consecutive years shows strengthening business quality",
    "P11": "Revenue growing slower than profits shows improving operating leverage and scale benefits",
    "P12": "Growing asset base funded by internal accruals reflects self-sustaining growth",
}

CON_TEXT = {
    "C01": "Debt-to-equity ratio of {value:.2f} is elevated for a non-financial company and warrants monitoring",
    "C02": "Free cash flow negative for 3 consecutive years raises concern about cash generation quality",
    "C03": "Operating margins declining for 3 consecutive years suggest pricing or cost pressure",
    "C04": "Company reported a net loss in the most recent financial year",
    "C05": "Revenue contraction over 2 consecutive years indicates demand weakness or market share loss",
    "C06": "Interest coverage ratio below 1.5x indicates the company is at risk of not meeting its debt obligations",
    "C07": "Dividend payout ratio above 100% means the company is paying dividends from reserves, which is unsustainable",
    "C08": "Rising debt-to-equity ratio over 3 years suggests increasing financial leverage risk",
    "C09": "Earnings per share declining for 3 consecutive years reflects deteriorating profitability",
    "C10": "Return on capital employed below 10% suggests the business is not generating sufficient returns on invested capital",
    "C11": "Borrowings exceeding 3 times EBITDA indicate elevated gross leverage and limit financial flexibility",
    "C12": "Revenue growing at below 5% over 5 years lags inflation and suggests limited business momentum",
}


def read_table(conn, table):
    return pd.read_sql_query(f"SELECT * FROM {table}", conn)


def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        tables = {
            "companies": read_table(conn, "companies"),
            "ratios": read_table(conn, "financial_ratios"),
            "cagr": read_table(conn, "cagr_kpis"),
            "pnl": read_table(conn, "profitandloss"),
            "balance": read_table(conn, "balancesheet"),
            "cashflow": read_table(conn, "cashflow"),
            "market": read_table(conn, "market_cap"),
            "derived": read_table(conn, "derived_kpis"),
        }

        # Sector metadata is optional in some DB versions.
        try:
            tables["sectors"] = read_table(conn, "sectors")
        except Exception:
            tables["sectors"] = pd.DataFrame()

    return tables


def valid(value):
    return pd.notna(value)


def numeric(value):
    try:
        return pd.notna(value) and float(value) == float(value)
    except (TypeError, ValueError):
        return False


def add_rule(records, company, kind, rule_id, text, confidence=85):
    confidence = max(0, min(100, confidence))

    if confidence > 60:
        records.append({
            "company_id": company,
            "type": kind,
            "rule_id": rule_id,
            "text": text,
            "confidence_pct": confidence,
        })


def year_number(value):
    if pd.isna(value):
        return None

    match = re.search(r"(\d{4})", str(value))
    return int(match.group(1)) if match else None


def annual_data(df):
    """
    Keep dated annual observations, exclude TTM and sort by numeric year.
    """
    if df.empty or "year" not in df.columns:
        return df.copy()

    result = df.copy()
    result["_year_num"] = result["year"].apply(year_number)
    result = result.dropna(subset=["_year_num"])
    result["_year_num"] = result["_year_num"].astype(int)

    # When multiple observations exist for a year, keep the last row.
    result = result.sort_values("_year_num")
    result = result.drop_duplicates("_year_num", keep="last")

    return result.sort_values("_year_num").reset_index(drop=True)


def latest_valid(df, column):
    if df.empty or column not in df.columns:
        return None

    values = df.dropna(subset=[column])
    if values.empty:
        return None

    return values.iloc[-1][column]


def consecutive_increase(series, observations=4):
    s = pd.to_numeric(series, errors="coerce").dropna().tail(observations)
    return (
        len(s) == observations
        and all(s.iloc[i] > s.iloc[i - 1] for i in range(1, observations))
    )


def consecutive_decrease(series, observations=4):
    s = pd.to_numeric(series, errors="coerce").dropna().tail(observations)
    return (
        len(s) == observations
        and all(s.iloc[i] < s.iloc[i - 1] for i in range(1, observations))
    )


def cagr_value(row, column):
    if row is None or column not in row.index:
        return None

    value = row[column]
    return float(value) if numeric(value) else None


def company_sector(data, company):
    companies = data["companies"]
    row = companies[companies["id"] == company]

    if not row.empty and "broad_sector" in row.columns:
        value = row.iloc[0]["broad_sector"]
        if valid(value):
            return str(value)

    sectors = data["sectors"]
    if not sectors.empty and "company_id" in sectors.columns:
        sector_row = sectors[sectors["company_id"] == company]
        if not sector_row.empty:
            for col in ("broad_sector", "sector", "sector_name"):
                if col in sector_row.columns and valid(sector_row.iloc[0][col]):
                    return str(sector_row.iloc[0][col])

    return ""


def is_financial_sector(sector):
    sector = str(sector).lower()
    keywords = (
        "financial",
        "bank",
        "insurance",
        "finance",
        "nbfc",
    )
    return any(word in sector for word in keywords)


def latest_cagr_row(df):
    if df.empty:
        return None
    return df.iloc[-1]


def generate():
    data = load_data()
    records = []

    companies = data["companies"]["id"].dropna().unique()

    for company in companies:
        r = annual_data(
            data["ratios"].query("company_id == @company")
        )
        p = annual_data(
            data["pnl"].query("company_id == @company")
        )
        b = annual_data(
            data["balance"].query("company_id == @company")
        )
        cf = annual_data(
            data["cashflow"].query("company_id == @company")
        )
        derived = annual_data(
            data["derived"].query("company_id == @company")
        )

        g = data["cagr"].query("company_id == @company")
        m = data["market"].query("company_id == @company")

        latest_r = r.iloc[-1] if not r.empty else None
        latest_p = p.iloc[-1] if not p.empty else None
        latest_b = b.iloc[-1] if not b.empty else None
        latest_cf = cf.iloc[-1] if not cf.empty else None
        latest_derived = derived.iloc[-1] if not derived.empty else None
        latest_g = latest_cagr_row(g)
        latest_m = m.iloc[-1] if not m.empty else None

        sector = company_sector(data, company)
        non_financial = not is_financial_sector(sector)

        # =========================================================
        # PROS
        # =========================================================

        # P01: ROE >20% for 3 consecutive annual observations
        if "return_on_equity_pct" in r.columns:
            roe = pd.to_numeric(r["return_on_equity_pct"], errors="coerce").dropna().tail(3)
            if len(roe) == 3 and (roe > 20).all():
                add_rule(records, company, "pro", "P01", PRO_TEXT["P01"], 85)

        # P02: Positive free cash flow for 5 consecutive years
        fcf_col = "free_cash_flow_cr"
        if fcf_col in r.columns:
            fcf = pd.to_numeric(r[fcf_col], errors="coerce").dropna().tail(5)
            if len(fcf) == 5 and (fcf > 0).all():
                add_rule(records, company, "pro", "P02", PRO_TEXT["P02"], 90)

        # P03: Latest debt/equity = 0
        if latest_r is not None:
            de = latest_r.get("debt_to_equity")
            if numeric(de) and float(de) == 0:
                add_rule(records, company, "pro", "P03",
                         "Debt-free balance sheet provides financial flexibility and eliminates interest burden",
                         85)

        # P04: Sales CAGR 5Y >15%
        sales_cagr_5 = cagr_value(latest_g, "sales_cagr_5y_pct")
        if sales_cagr_5 is not None and sales_cagr_5 > 15:
            add_rule(records, company, "pro", "P04", PRO_TEXT["P04"], 90)

        # P05: Latest OPM >25%
        opm = latest_valid(r, "operating_profit_margin_pct")
        if opm is not None and opm > 25:
            add_rule(records, company, "pro", "P05", PRO_TEXT["P05"], 85)

        # P06: PAT CAGR 5Y >20%
        pat_cagr_5 = cagr_value(latest_g, "pat_cagr_5y_pct")
        if pat_cagr_5 is not None and pat_cagr_5 > 20:
            add_rule(records, company, "pro", "P06", PRO_TEXT["P06"], 90)

        # P07: ICR >10 or debt-free
        if latest_r is not None:
            icr = latest_r.get("interest_coverage")
            de = latest_r.get("debt_to_equity")

            if (numeric(icr) and icr > 10) or (numeric(de) and de == 0):
                add_rule(records, company, "pro", "P07", PRO_TEXT["P07"], 85)

        # P08: Dividend yield >2% and positive FCF
        if latest_m is not None and latest_r is not None:
            div_yield = latest_m.get("dividend_yield_pct")
            fcf = latest_r.get("free_cash_flow_cr")

            if numeric(div_yield) and numeric(fcf):
                if div_yield > 2 and fcf > 0:
                    add_rule(records, company, "pro", "P08", PRO_TEXT["P08"], 85)

        # P09: EPS CAGR 5Y >15%
        eps_cagr_5 = cagr_value(latest_g, "eps_cagr_5y_pct")
        if eps_cagr_5 is not None and eps_cagr_5 > 15:
            add_rule(records, company, "pro", "P09", PRO_TEXT["P09"], 90)

        # P10: ROE increases for 3 consecutive year-over-year steps
        if "return_on_equity_pct" in r.columns:
            if consecutive_increase(r["return_on_equity_pct"], 4):
                add_rule(records, company, "pro", "P10", PRO_TEXT["P10"], 85)

        # P11: PAT CAGR exceeds sales CAGR (operating leverage)
        if sales_cagr_5 is not None and pat_cagr_5 is not None:
            if pat_cagr_5 > sales_cagr_5:
                add_rule(records, company, "pro", "P11", PRO_TEXT["P11"], 80)

        # P12: Total assets rising while borrowings are falling
        if not b.empty and {"total_assets", "borrowings"}.issubset(b.columns):
            recent_b = b.dropna(subset=["total_assets", "borrowings"]).tail(3)

            if len(recent_b) == 3:
                assets_up = consecutive_increase(recent_b["total_assets"], 3)
                debt_down = consecutive_decrease(recent_b["borrowings"], 3)

                if assets_up and debt_down:
                    add_rule(records, company, "pro", "P12", PRO_TEXT["P12"], 80)

        # =========================================================
        # CONS
        # =========================================================

        # C01: D/E >2 for non-financial companies
        if latest_r is not None:
            de = latest_r.get("debt_to_equity")

            if non_financial and numeric(de) and de > 2:
                add_rule(
                    records, company, "con", "C01",
                    CON_TEXT["C01"].format(value=de), 85
                )

        # C02: FCF negative for 3 consecutive years
        if "free_cash_flow_cr" in r.columns:
            fcf = pd.to_numeric(r["free_cash_flow_cr"], errors="coerce").dropna().tail(3)
            if len(fcf) == 3 and (fcf < 0).all():
                add_rule(records, company, "con", "C02", CON_TEXT["C02"], 85)

        # C03: OPM declining for 3 consecutive annual steps
        if "operating_profit_margin_pct" in r.columns:
            if consecutive_decrease(r["operating_profit_margin_pct"], 4):
                add_rule(records, company, "con", "C03", CON_TEXT["C03"], 85)

        # C04: Latest reported net profit negative
        if latest_p is not None:
            net_profit = latest_p.get("net_profit")
            if numeric(net_profit) and net_profit < 0:
                add_rule(records, company, "con", "C04", CON_TEXT["C04"], 90)

        # C05: Sales decline in 2 consecutive year-over-year changes
        if "sales" in p.columns:
            sales = pd.to_numeric(p["sales"], errors="coerce").dropna().tail(3)
            if len(sales) == 3 and sales.iloc[0] > sales.iloc[1] > sales.iloc[2]:
                add_rule(records, company, "con", "C05", CON_TEXT["C05"], 85)

        # C06: Interest coverage <1.5
        if latest_r is not None:
            icr = latest_r.get("interest_coverage")
            if numeric(icr) and icr < 1.5:
                add_rule(records, company, "con", "C06", CON_TEXT["C06"], 85)

        # C07: Dividend payout >100%
        if latest_r is not None:
            payout = latest_r.get("dividend_payout_ratio_pct")
            if numeric(payout) and payout > 100:
                add_rule(records, company, "con", "C07", CON_TEXT["C07"], 85)

        # C08: Debt/equity rising for 3 consecutive annual steps
        if "debt_to_equity" in r.columns:
            if consecutive_increase(r["debt_to_equity"], 4):
                add_rule(records, company, "con", "C08", CON_TEXT["C08"], 85)

        # C09: EPS declining for 3 consecutive annual steps
        if "earnings_per_share" in r.columns:
            if consecutive_decrease(r["earnings_per_share"], 4):
                add_rule(records, company, "con", "C09", CON_TEXT["C09"], 85)

        # C10: Latest valid annual ROCE <10.
        # Excludes TTM and null ROCE values before selecting latest.
        if "return_on_capital_employed_pct" in derived.columns:
            valid_roce = derived.dropna(
                subset=["return_on_capital_employed_pct", "_year_num"]
            )

            if not valid_roce.empty:
                latest_roce = valid_roce.iloc[-1][
                    "return_on_capital_employed_pct"
                ]

                if numeric(latest_roce) and latest_roce < 10:
                    add_rule(records, company, "con", "C10", CON_TEXT["C10"], 85)

        # C11: Gross borrowings / EBITDA >3.
        # Cash is not separately available in this dataset, so we do
        # not mislabel gross leverage as net debt/EBITDA.
        if latest_p is not None and latest_b is not None:
            borrowings = latest_b.get("borrowings")
            operating_profit = latest_p.get("operating_profit")
            depreciation = latest_p.get("depreciation")

            if numeric(borrowings) and numeric(operating_profit) and numeric(depreciation):
                ebitda = operating_profit + depreciation

                if ebitda > 0 and borrowings / ebitda > 3:
                    add_rule(records, company, "con", "C11", CON_TEXT["C11"], 80)

        # C12: Sales CAGR 5Y <5%
        if sales_cagr_5 is not None and sales_cagr_5 < 5:
            add_rule(records, company, "con", "C12", CON_TEXT["C12"], 85)

    # =============================================================
    # SAVE OUTPUTS
    # =============================================================

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    output = pd.DataFrame(
        records,
        columns=[
            "company_id",
            "type",
            "rule_id",
            "text",
            "confidence_pct",
        ],
    )

    output.to_csv(OUTPUT_PATH, index=False)

    all_companies = set(companies)
    pros = set(output.loc[output["type"] == "pro", "company_id"])
    cons = set(output.loc[output["type"] == "con", "company_id"])

    coverage = pd.DataFrame({
        "company_id": sorted(all_companies),
    })
    coverage["has_pro"] = coverage["company_id"].isin(pros)
    coverage["has_con"] = coverage["company_id"].isin(cons)
    coverage["missing_pro"] = ~coverage["has_pro"]
    coverage["missing_con"] = ~coverage["has_con"]
    coverage["missing_either"] = (
        coverage["missing_pro"] | coverage["missing_con"]
    )

    coverage.to_csv(COVERAGE_PATH, index=False)

    print("Generated rows:", len(output))
    print("Companies:", len(all_companies))
    print("Companies with no pro:", coverage["missing_pro"].sum())
    print("Companies with no con:", coverage["missing_con"].sum())
    print("Companies missing either:", coverage["missing_either"].sum())
    print("Output:", OUTPUT_PATH)
    print("Coverage:", COVERAGE_PATH)

    if not output.empty:
        print("\nRule counts:")
        print(output.groupby(["type", "rule_id"]).size().to_string())


if __name__ == "__main__":
    generate()
