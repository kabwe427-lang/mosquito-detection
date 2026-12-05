import os
import pandas as pd


# --------------------------------------------------
# 1. File paths and settings
# --------------------------------------------------

input_path = (
    "data/processed/water_candidates/"
    "lusaka_temporal_persistence_"
    "20261106_20261114_20261124.csv"
)

output_path = (
    "data/processed/water_candidates/"
    "lusaka_temporal_coverage_assessment_20261128.csv"
)

minimum_coverage = 90.0

dates = ["20261106", "20261114", "20261124"]


# --------------------------------------------------
# 2. Load three-date results
# --------------------------------------------------

print("Loading three-date temporal results...")

df = pd.read_csv(input_path)

print(f"Candidates loaded: {len(df)}")


# --------------------------------------------------
# 3. Check coverage for each observation date
# --------------------------------------------------

print("\nAssessing valid-pixel coverage...")

coverage_columns = []

for date in dates:

    column = f"{date}_coverage_percent"

    if column not in df.columns:
        raise ValueError(f"Missing coverage column: {column}")

    coverage_columns.append(column)

    df[f"{date}_coverage_pass"] = (
        df[column] >= minimum_coverage
    )


# --------------------------------------------------
# 4. Determine overall coverage status
# --------------------------------------------------

df["all_dates_coverage_pass"] = df[
    [f"{date}_coverage_pass" for date in dates]
].all(axis=1)

df["dates_below_90_percent"] = df.apply(
    lambda row: ", ".join(
        date
        for date in dates
        if not row[f"{date}_coverage_pass"]
    ) or "None",
    axis=1
)

df["coverage_status"] = df[
    "all_dates_coverage_pass"
].map({
    True: "Sufficient coverage",
    False: "Insufficient coverage"
})


# --------------------------------------------------
# 5. Assign interpretation guidance
# --------------------------------------------------

df["interpretation_guidance"] = df[
    "all_dates_coverage_pass"
].map({
    True: (
        "Suitable for three-date comparison "
        "under the 90% coverage rule"
    ),
    False: (
        "Interpret cautiously; one or more dates "
        "have insufficient valid-pixel coverage"
    )
})


# --------------------------------------------------
# 6. Save coverage assessment
# --------------------------------------------------

os.makedirs(os.path.dirname(output_path), exist_ok=True)

df.to_csv(output_path, index=False)


# --------------------------------------------------
# 7. Display summary
# --------------------------------------------------

print("\nTEMPORAL COVERAGE ASSESSMENT COMPLETED")
print("=" * 55)

print(f"Minimum coverage requirement: {minimum_coverage}%")

print(
    f"Candidates meeting requirement: "
    f"{df['all_dates_coverage_pass'].sum()}"
)

print(
    f"Candidates requiring caution: "
    f"{(~df['all_dates_coverage_pass']).sum()}"
)

summary_columns = [
    "candidate_id",
    *coverage_columns,
    "coverage_status",
    "dates_below_90_percent",
]

print("\nCOVERAGE ASSESSMENT RESULTS")
print("=" * 85)

print(
    df[summary_columns].round(2).to_string(index=False)
)

print(f"\nResults saved to: {output_path}")