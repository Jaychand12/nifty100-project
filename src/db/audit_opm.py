
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "data" / "processed" / "curated" / "profitandloss.csv"
OUTPUT = ROOT / "reports" / "opm_quality_audit.csv"

df = pd.read_csv(INPUT)

# Calculate an independent ratio where inputs are available.
valid = df["sales"].notna() & df["sales"].ne(0) & df["operating_profit"].notna()

df["calculated_opm_pct"] = pd.NA
df.loc[valid, "calculated_opm_pct"] = (
    df.loc[valid, "operating_profit"] / df.loc[valid, "sales"] * 100
)

df["opm_difference_pct_points"] = (
    df["opm_percentage"] - df["calculated_opm_pct"]
).abs()

df["opm_quality_flag"] = "REVIEW"

df.loc[df["opm_percentage"].isna(), "opm_quality_flag"] = (
    "SOURCE_OPM_MISSING"
)

df.loc[
    df["opm_percentage"].notna()
    & df["calculated_opm_pct"].notna()
    & df["opm_difference_pct_points"].le(1),
    "opm_quality_flag",
] = "MATCH_WITHIN_1_PP"

df.loc[
    df["sales"].isna()
    | df["sales"].eq(0)
    | df["operating_profit"].isna(),
    "opm_quality_flag",
] = "CALCULATION_INPUT_MISSING_OR_INVALID"

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUTPUT, index=False)

print("OPM audit completed.")
print("Rows:", len(df))
print("\nQuality flags:")
print(df["opm_quality_flag"].value_counts(dropna=False))
print("\nSaved:", OUTPUT)
