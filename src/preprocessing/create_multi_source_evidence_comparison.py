from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

INPUT_FILE = (
    BASE_DIR
    / "lusaka_final_assessment_with_sentinel1_stability_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_multi_source_evidence_comparison_20261205.csv"
)

# Load the latest integrated assessment.
assessment = pd.read_csv(INPUT_FILE)

print("Integrated assessment records:", len(assessment))

# Check candidate identifiers.
if assessment["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs detected.")

if len(assessment) != 6:
    raise ValueError(
        f"Expected 6 candidates; found {len(assessment)}."
    )

# Select evidence from all sources.
comparison_columns = [
    "candidate_id",
    "final_rank",
    "coverage_eligible",
    "coverage_status",

    # Sentinel-2 spectral evidence
    "mean_ndwi",
    "mean_mndwi",
    "ndwi_positive",
    "mndwi_positive",
    "spectral_evidence",
    "spectral_evidence_limitation",

    # Land-cover evidence
    "permanent_water_pct",
    "built_up_pct",
    "tree_cover_pct",
    "grassland_pct",
    "water_dominant_buffer",
    "built_up_dominant_buffer",
    "landcover_context",
    "landcover_limitation",

    # Visual evidence
    "visual_confidence",
    "visual_evidence",
    "visual_evidence_limitation",

    # Sentinel-1 radar evidence
    "VV_mean_dB",
    "VH_mean_dB",
    "VV_std_dB",
    "VH_std_dB",
    "VV_variability_order",
    "VH_variability_order",
    "VV_range_dB",
    "VH_range_dB",
    "number_of_dates",
    "radar_temporal_observations",
    "radar_limitation",
    "sentinel1_coverage_interpretation",
    "sentinel1_evidence_limitation",

    # Ground observations
    "observation_date",
    "observation_location",
    "observation_proximity",
    "candidate_feature_confirmed",
    "observed_water_body_type",
    "observed_water_presence",
    "possible_water_management",
    "reported_environmental_observation",
    "mosquito_breeding_activity",
    "ground_observation_limitation",

    # Overall assessment
    "preliminary_interpretation",
    "overall_assessment",
    "uncertainty_status",
    "field_verification_required",
    "field_verification_status",
    "screening_status",
    "acquisition_date_limitation",
]

# Verify that all required columns exist.
missing_columns = [
    column
    for column in comparison_columns
    if column not in assessment.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

# Create the evidence matrix.
evidence_matrix = assessment[comparison_columns].copy()

# Preserve the original candidate rankings.
if not evidence_matrix["final_rank"].equals(
    assessment["final_rank"]
):
    raise ValueError("Original rankings have changed.")

if not evidence_matrix["coverage_eligible"].equals(
    assessment["coverage_eligible"]
):
    raise ValueError("Coverage eligibility has changed.")

# Check Sentinel-1 measurements.
radar_columns = [
    "VV_mean_dB",
    "VH_mean_dB",
    "VV_std_dB",
    "VH_std_dB",
    "VV_range_dB",
    "VH_range_dB",
    "VV_variability_order",
    "VH_variability_order",
]

if evidence_matrix[radar_columns].isnull().any().any():
    raise ValueError("Missing Sentinel-1 measurements.")

# Check that evidence limitations are documented.
limitation_columns = [
    "spectral_evidence_limitation",
    "landcover_limitation",
    "visual_evidence_limitation",
    "radar_limitation",
    "sentinel1_evidence_limitation",
    "ground_observation_limitation",
]

for column in limitation_columns:
    if evidence_matrix[column].isnull().any():
        raise ValueError(
            f"Missing evidence limitations in {column}."
        )

# Save the comparison.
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
            "VV_range_dB",
            "VH_range_dB",
            "field_verification_required",
        ]
    ].to_string(index=False)
)

print("\nOriginal rankings preserved.")
print("Evidence limitations documented.")
print("Output saved to:")
print(OUTPUT_FILE)