from pathlib import Path

import pandas as pd


# --------------------------------------------------
# 1. FILE PATHS
# --------------------------------------------------

INPUT_FILE = Path(
    "data/processed/water_candidates/"
    "lusaka_sentinel1_corrected_measurements_202611.csv"
)

OUTPUT_FILE = Path(
    "data/processed/water_candidates/"
    "lusaka_sentinel1_temporal_stability_20261205.csv"
)


# --------------------------------------------------
# 2. LOAD AND VALIDATE DATA
# --------------------------------------------------

df = pd.read_csv(INPUT_FILE)

required_columns = [
    "candidate_id",
    "acquisition_date",
    "VV_buffer_mean_dB",
    "VH_buffer_mean_dB",
]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

df["acquisition_date"] = pd.to_datetime(
    df["acquisition_date"]
)

for column in ["VV_buffer_mean_dB", "VH_buffer_mean_dB"]:
    df[column] = pd.to_numeric(df[column], errors="coerce")

if df[required_columns].isnull().any().any():
    raise ValueError(
        "Missing values found in required measurement columns."
    )

if df.duplicated(
    subset=["candidate_id", "acquisition_date"]
).any():
    raise ValueError(
        "Duplicate candidate-date records found."
    )


# --------------------------------------------------
# 3. EXPECTED ACQUISITION DATES
# --------------------------------------------------

expected_dates = 3

date_counts = df.groupby("candidate_id")[
    "acquisition_date"
].nunique()

if not (date_counts == expected_dates).all():
    raise ValueError(
        "Some candidates do not have exactly three acquisition dates."
    )


# --------------------------------------------------
# 4. TEMPORAL SUMMARY
# --------------------------------------------------

summary = df.groupby("candidate_id").agg(
    number_of_records=("acquisition_date", "count"),
    number_of_dates=("acquisition_date", "nunique"),

    VV_mean_dB=("VV_buffer_mean_dB", "mean"),
    VV_std_dB=("VV_buffer_mean_dB", "std"),
    VV_min_dB=("VV_buffer_mean_dB", "min"),
    VV_max_dB=("VV_buffer_mean_dB", "max"),

    VH_mean_dB=("VH_buffer_mean_dB", "mean"),
    VH_std_dB=("VH_buffer_mean_dB", "std"),
    VH_min_dB=("VH_buffer_mean_dB", "min"),
    VH_max_dB=("VH_buffer_mean_dB", "max"),
)

summary["VV_range_dB"] = (
    summary["VV_max_dB"] - summary["VV_min_dB"]
)

summary["VH_range_dB"] = (
    summary["VH_max_dB"] - summary["VH_min_dB"]
)


# --------------------------------------------------
# 5. FIRST-TO-LAST ACQUISITION CHANGE
# --------------------------------------------------

ordered = df.sort_values("acquisition_date")

for polarization in ["VV", "VH"]:
    column = f"{polarization}_buffer_mean_dB"

    first_values = (
        ordered.groupby("candidate_id")[column].first()
    )

    last_values = (
        ordered.groupby("candidate_id")[column].last()
    )

    summary[f"{polarization}_first_to_last_change_dB"] = (
        last_values - first_values
    )


# --------------------------------------------------
# 6. CANDIDATE STATUS
# --------------------------------------------------

summary["candidate_status"] = "Eligible"

summary.loc[
    summary.index == "C2_00617",
    "candidate_status"
] = "Investigation only"


# --------------------------------------------------
# 7. SAVE RESULTS
# --------------------------------------------------

summary = summary.reset_index()

summary.to_csv(OUTPUT_FILE, index=False)

print("Sentinel-1 temporal stability analysis completed.")
print("Input records:", len(df))
print("Candidates analysed:", len(summary))

print("\nAcquisition dates:")
for date in sorted(df["acquisition_date"].unique()):
    print(date)

print("\nTemporal stability summary:")
print(summary.to_string(index=False))

print("\nOutput saved to:")
print(OUTPUT_FILE)