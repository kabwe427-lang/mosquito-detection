from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

INPUT_FILE = (
    BASE_DIR
    / "lusaka_consolidated_candidate_assessment_sentinel1_20261205.csv"
)

STABILITY_FILE = (
    BASE_DIR
    / "lusaka_sentinel1_candidate_stability_comparison_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_multi_source_evidence_comparison_20261205.csv"
)

# Load both datasets.
assessment = pd.read_csv(INPUT_FILE)
stability = pd.read_csv(STABILITY_FILE)

print("Integrated assessment records:", len(assessment))
print("Sentinel-1 stability records:", len(stability))

# Check candidate identifiers.
if assessment["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs in assessment.")

if stability["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs in stability data.")

if set(assessment["candidate_id"]) != set(stability["candidate_id"]):
    raise ValueError("Candidate IDs do not match.")

# Select Sentinel-1 stability evidence.
stability_columns = [
    "candidate_id",
    "VV_variability_order",
    "VH_variability_order",
]

stability_evidence = stability[stability_columns].copy()

# Combine the two datasets.
comparison = assessment.merge(
    stability_evidence,
    on="candidate_id",
    how="left",
    validate="one_to_one",
)

# Select evidence from all four sources.
comparison_columns = [
    "candidate_id",
    "final_rank",
    "coverage_eligible",
    "coverage_status",
    "mean_ndwi",
    "mean_mndwi",
    "ndwi_positive",
    "mndwi_positive",
    "permanent_water_pct",
    "built_up_pct",
    "tree_cover_pct",
    "grassland_pct",
    "water_dominant_buffer",
    "built_up_dominant_buffer",
    "preliminary_interpretation",
    "visual_confidence",
    "field_verification_required",
    "VV_mean_dB",
    "VH_mean_dB",
    "VV_std_dB",
    "VH_std_dB",
    "VV_variability_order",
    "VH_variability_order",
    "number_of_dates",
]

missing_columns = [
    column for column in comparison_columns
    if column not in comparison.columns
]

if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")

evidence_matrix = comparison[comparison_columns].copy()

# Verify that the original rankings remain unchanged.
if not evidence_matrix["final_rank"].equals(
    assessment["final_rank"]
):
    raise ValueError("Original rankings have changed.")

if not evidence_matrix["coverage_eligible"].equals(
    assessment["coverage_eligible"]
):
    raise ValueError("Coverage eligibility has changed.")

if evidence_matrix[
    ["VV_variability_order", "VH_variability_order"]
].isnull().any().any():
    raise ValueError("Missing Sentinel-1 stability comparisons.")

# Save the evidence comparison.
evidence_matrix.to_csv(OUTPUT_FILE, index=False)

print("\nMulti-source evidence comparison completed.")
print("Candidates:", len(evidence_matrix))
print("Evidence columns:", len(evidence_matrix.columns))

print("\nCandidate evidence matrix:")
print(
    evidence_matrix[
        [
            "candidate_id",
            "final_rank",
            "coverage_eligible",
            "visual_confidence",
            "VV_variability_order",
            "VH_variability_order",
            "field_verification_required",
        ]
    ].to_string(index=False)
)

print("\nOriginal rankings preserved.")
print("Output saved to:")
print(OUTPUT_FILE)