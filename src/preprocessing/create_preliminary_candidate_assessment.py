from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

INPUT_FILE = (
    BASE_DIR
    / "lusaka_evidence_agreement_summary_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_preliminary_candidate_assessment_20261205.csv"
)

data = pd.read_csv(INPUT_FILE)

required_columns = [
    "candidate_id",
    "final_rank",
    "coverage_eligible",
    "spectral_index_agreement",
    "worldcover_context",
    "visual_confidence",
    "VV_variability_order",
    "VH_variability_order",
    "field_verification_required",
]

missing = [
    column for column in required_columns
    if column not in data.columns
]

if missing:
    raise ValueError(f"Missing required columns: {missing}")

if data["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs detected.")

def assess_candidate(row):

    # Insufficient Sentinel-2 temporal coverage.
    if not row["coverage_eligible"]:
        return pd.Series([
            "Limited supporting evidence",
            "Insufficient Sentinel-2 temporal coverage."
        ])

    # Identify important uncertainties.
    concerns = []

    if row["spectral_index_agreement"] != "Both indices positive":
        concerns.append("Water-index agreement is incomplete")

    if row["worldcover_context"] != "Water-dominant":
        concerns.append("Surrounding land-cover context is not water-dominant")

    if row["visual_confidence"] == "Low":
        concerns.append("Low visual interpretation confidence")

    if row["VV_variability_order"] >= 5:
        concerns.append("High relative VV variability")

    if row["VH_variability_order"] >= 5:
        concerns.append("High relative VH variability")

    # Stronger supporting evidence requires agreement
    # across the principal evidence categories.
    if (
        row["spectral_index_agreement"] == "Both indices positive"
        and row["worldcover_context"] == "Water-dominant"
        and row["visual_confidence"] in ["Medium", "High"]
        and row["VV_variability_order"] < 5
        and row["VH_variability_order"] < 5
    ):
        return pd.Series([
            "Stronger supporting evidence",
            "Compatible spectral, land-cover and visual observations; "
            "no high relative radar variability warning."
        ])

    if concerns:
        reason = "; ".join(concerns) + "."
    else:
        reason = (
            "Some supporting observations are present, "
            "but the evidence does not meet all stronger-evidence criteria."
        )

    return pd.Series([
        "Mixed supporting evidence",
        reason
    ])


data[
    [
        "preliminary_evidence_category",
        "assessment_explanation",
    ]
] = data.apply(assess_candidate, axis=1)

# Preserve the original candidate ranking.
data = data.sort_values(
    "final_rank",
    na_position="last"
)

if data["candidate_id"].nunique() != 6:
    raise ValueError("Expected six unique candidates.")

if data["final_rank"].notna().sum() != 5:
    raise ValueError("Expected five ranked candidates.")

if data["coverage_eligible"].sum() != 5:
    raise ValueError("Expected five coverage-eligible candidates.")

data.to_csv(OUTPUT_FILE, index=False)

print("Preliminary candidate assessment completed.")
print("Candidates assessed:", len(data))

print("\nAssessment results:")
print(
    data[
        [
            "candidate_id",
            "final_rank",
            "coverage_eligible",
            "preliminary_evidence_category",
            "assessment_explanation",
        ]
    ].to_string(index=False)
)

print("\nOriginal rankings preserved.")
print("No numerical score was calculated.")
print("Field verification remains necessary.")

print("\nOutput saved to:")
print(OUTPUT_FILE)