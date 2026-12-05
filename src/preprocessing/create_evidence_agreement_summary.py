from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

INPUT_FILE = (
    BASE_DIR
    / "lusaka_multi_source_evidence_comparison_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_evidence_agreement_summary_20261205.csv"
)

data = pd.read_csv(INPUT_FILE)

if data["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs detected.")

if len(data) != 6:
    raise ValueError(f"Expected 6 candidates; found {len(data)}.")

required = [
    "candidate_id",
    "final_rank",
    "coverage_eligible",
    "ndwi_positive",
    "mndwi_positive",
    "water_dominant_buffer",
    "built_up_dominant_buffer",
    "preliminary_interpretation",
    "visual_confidence",
    "VV_variability_order",
    "VH_variability_order",
    "VV_range_dB",
    "VH_range_dB",
    "sentinel1_coverage_interpretation",
    "observed_water_presence",
    "mosquito_breeding_activity",
    "ground_observation_limitation",
    "field_verification_required",
]

missing = [c for c in required if c not in data.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")


def classify_spectral(row):
    ndwi = bool(row["ndwi_positive"])
    mndwi = bool(row["mndwi_positive"])

    if ndwi and mndwi:
        return "Both indices positive"
    if ndwi or mndwi:
        return "One index positive"
    return "Neither index positive"


def classify_landcover(row):
    water = bool(row["water_dominant_buffer"])
    built = bool(row["built_up_dominant_buffer"])

    if water and built:
        return "Water- and built-up-dominant"
    if water:
        return "Water-dominant"
    if built:
        return "Built-up-dominant"
    return "Neither dominant"


summary = data[
    [
        "candidate_id",
        "final_rank",
        "coverage_eligible",
        "preliminary_interpretation",
        "visual_confidence",
        "VV_variability_order",
        "VH_variability_order",
        "VV_range_dB",
        "VH_range_dB",
        "sentinel1_coverage_interpretation",
        "observed_water_presence",
        "mosquito_breeding_activity",
        "ground_observation_limitation",
        "field_verification_required",
    ]
].copy()

summary["spectral_index_agreement"] = data.apply(
    classify_spectral, axis=1
)

summary["worldcover_context"] = data.apply(
    classify_landcover, axis=1
)

summary["radar_stability_observation"] = (
    "Relative backscatter variability across three dates; "
    "not water or breeding-site confirmation"
)

summary["ground_evidence_interpretation"] = (
    "Interpret using the recorded observation and its limitations"
)

summary = summary[
    [
        "candidate_id",
        "final_rank",
        "coverage_eligible",
        "spectral_index_agreement",
        "worldcover_context",
        "preliminary_interpretation",
        "visual_confidence",
        "VV_variability_order",
        "VH_variability_order",
        "VV_range_dB",
        "VH_range_dB",
        "sentinel1_coverage_interpretation",
        "radar_stability_observation",
        "observed_water_presence",
        "mosquito_breeding_activity",
        "ground_observation_limitation",
        "ground_evidence_interpretation",
        "field_verification_required",
    ]
]

if not summary["final_rank"].equals(data["final_rank"]):
    raise ValueError("Original candidate rankings have changed.")

if not summary["coverage_eligible"].equals(
    data["coverage_eligible"]
):
    raise ValueError("Coverage eligibility has changed.")

summary.to_csv(OUTPUT_FILE, index=False)

print("Evidence agreement summary completed.")
print("Candidates:", len(summary))
print("Columns:", len(summary.columns))

print("\nEvidence agreement:")
print(summary.to_string(index=False))

print("\nNo new numerical score or ranking was calculated.")
print("Output saved to:")
print(OUTPUT_FILE)