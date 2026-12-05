from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

INPUT_FILE = (
    BASE_DIR
    / "lusaka_multi_source_evidence_comparison_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_revised_candidate_assessment_20261205.csv"
)

data = pd.read_csv(INPUT_FILE)

required = [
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
    "number_of_dates",
]

missing = [column for column in required if column not in data.columns]

if missing:
    raise ValueError(f"Missing required columns: {missing}")

if data["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs detected.")

# Preserve the existing Sentinel-2 coverage eligibility.
data["screening_status"] = data["coverage_eligible"].map({
    True: "Eligible for comparative screening",
    False: "Investigation only - insufficient Sentinel-2 coverage",
})

# Describe spectral evidence without treating the indices
# as independent sources.
data["spectral_evidence"] = data.apply(
    lambda row: (
        "Both NDWI and MNDWI positive"
        if row["ndwi_positive"] and row["mndwi_positive"]
        else "Partial or no agreement between indices"
    ),
    axis=1,
)

data["spectral_evidence_limitation"] = (
    "NDWI and MNDWI use the same Sentinel-2 imagery; "
    "they are related indicators, not independent validation."
)

# Describe WorldCover as historical context.
def describe_landcover(row):
    if row["water_dominant_buffer"]:
        return "Water-dominant surrounding land-cover context"
    if row["built_up_dominant_buffer"]:
        return "Built-up-dominant surrounding land-cover context"
    return "Neither water nor built-up land cover is dominant"

data["landcover_context"] = data.apply(
    describe_landcover,
    axis=1,
)

data["landcover_limitation"] = (
    "WorldCover 2021 provides historical context, "
    "not direct validation of 2026 water conditions."
)

# Keep visual interpretation and confidence as recorded.
data["visual_evidence"] = data["preliminary_interpretation"]

data["visual_evidence_limitation"] = (
    "Satellite visual interpretation is preliminary "
    "and requires field confirmation."
)

# Retain radar measurements as descriptive observations.
# Do not apply arbitrary variability thresholds.
data["radar_temporal_observations"] = data.apply(
    lambda row: (
        f"VV mean: {row['VV_mean_dB']:.3f} dB; "
        f"VH mean: {row['VH_mean_dB']:.3f} dB; "
        f"VV standard deviation: {row['VV_std_dB']:.3f} dB; "
        f"VH standard deviation: {row['VH_std_dB']:.3f} dB; "
        f"observations: {int(row['number_of_dates'])}"
    ),
    axis=1,
)

data["radar_limitation"] = (
    "Radar backscatter and variability are descriptive only; "
    "no unvalidated threshold is used to classify candidates. "
    "Measurements represent the surrounding 250 m buffer."
)

data["acquisition_date_limitation"] = (
    "Sentinel-1 and Sentinel-2 acquisition dates are not fully matched."
)

# Avoid presenting a numerical score or an unvalidated
# overall evidence category.
data["overall_assessment"] = data["coverage_eligible"].map({
    True: "Candidate retained for further investigation",
    False: "Investigation only; temporal coverage limitation",
})

data["uncertainty_status"] = (
    "Surface-water interpretation remains uncertain; "
    "satellite observations cannot confirm mosquito breeding."
)

data["field_verification_status"] = (
    "Required - on-site investigation needed to establish "
    "whether suitable mosquito breeding conditions exist."
)

# Preserve original candidate order and rankings.
data = data.sort_values(
    by=["final_rank", "candidate_id"],
    na_position="last",
)

data.to_csv(OUTPUT_FILE, index=False)

print("Revised candidate assessment completed.")
print("Candidates assessed:", len(data))

print("\nRevised assessment:")
print(
    data[
        [
            "candidate_id",
            "final_rank",
            "screening_status",
            "spectral_evidence",
            "landcover_context",
            "visual_confidence",
            "overall_assessment",
        ]
    ].to_string(index=False)
)

verification_count = (
    data["field_verification_required"]
    .astype(str)
    .str.strip()
    .str.lower()
    .eq("yes")
    .sum()
)

print(
    "Candidates requiring field verification:",
    verification_count,
)

print(
    "Original rankings preserved:",
    data["final_rank"].equals(
        pd.read_csv(INPUT_FILE)["final_rank"]
    ),
)

print("\nNo numerical evidence score or arbitrary radar threshold was used.")

print("\nOutput saved to:")
print(OUTPUT_FILE)