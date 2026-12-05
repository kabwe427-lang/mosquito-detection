from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

INPUT_FILE = (
    BASE_DIR
    / "lusaka_consolidated_candidate_assessment_sentinel1_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_sentinel1_candidate_stability_comparison_20261205.csv"
)

# Load the integrated assessment.
data = pd.read_csv(INPUT_FILE)

required_columns = [
    "candidate_id",
    "final_rank",
    "coverage_eligible",
    "number_of_dates",
    "VV_std_dB",
    "VH_std_dB",
    "VV_range_dB",
    "VH_range_dB",
]

missing_columns = [
    column for column in required_columns
    if column not in data.columns
]

if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")

if data["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs detected.")

if data[["VV_std_dB", "VH_std_dB"]].isnull().any().any():
    raise ValueError("Missing Sentinel-1 variability measurements.")

if not (data["number_of_dates"] == 3).all():
    raise ValueError("Expected three Sentinel-1 dates per candidate.")

# Select the measurements needed for the comparison.
comparison = data[
    [
        "candidate_id",
        "final_rank",
        "coverage_eligible",
        "number_of_dates",
        "VV_std_dB",
        "VH_std_dB",
        "VV_range_dB",
        "VH_range_dB",
    ]
].copy()

# Lower standard deviation means more stable measurements.
# These are separate descriptive comparisons, not water rankings.
comparison["VV_variability_order"] = (
    comparison["VV_std_dB"]
    .rank(method="min", ascending=True)
    .astype(int)
)

comparison["VH_variability_order"] = (
    comparison["VH_std_dB"]
    .rank(method="min", ascending=True)
    .astype(int)
)

# Keep the existing candidate order.
comparison = comparison.sort_values(
    "final_rank",
    na_position="last"
)

comparison.to_csv(OUTPUT_FILE, index=False)

print("Sentinel-1 stability comparison completed.")
print("Candidates analysed:", len(comparison))
print("Output columns:", len(comparison.columns))

print("\nRadar variability comparison:")
print(
    comparison[
        [
            "candidate_id",
            "final_rank",
            "coverage_eligible",
            "VV_std_dB",
            "VV_variability_order",
            "VH_std_dB",
            "VH_variability_order",
        ]
    ].to_string(index=False)
)

print("\nImportant interpretation:")
print(
    "Lower variability indicates more stable backscatter, "
    "not confirmed water or mosquito breeding."
)

print("\nOutput saved to:")
print(OUTPUT_FILE)