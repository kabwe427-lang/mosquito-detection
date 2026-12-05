from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

SOURCE_FILE = (
    BASE_DIR
    / "lusaka_final_assessment_with_sentinel1_stability_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_final_candidate_interpretation_report_20261205.csv"
)

df = pd.read_csv(SOURCE_FILE)

required_columns = [
    "candidate_id",
    "final_rank",
    "coverage_status",
    "coverage_eligible",
    "spectral_evidence",
    "spectral_evidence_limitation",
    "landcover_context",
    "landcover_limitation",
    "visual_evidence",
    "visual_evidence_limitation",
    "radar_temporal_observations",
    "radar_limitation",
    "overall_assessment",
    "uncertainty_status",
    "field_verification_status",
    "candidate_feature_confirmed",
    "observed_water_presence",
    "mosquito_breeding_activity",
    "ground_observation_limitation",
    "VV_variability_order",
    "VH_variability_order",
    "VV_range_dB",
    "VH_range_dB",
    "sentinel1_coverage_interpretation",
]

missing = [
    column for column in required_columns
    if column not in df.columns
]

if missing:
    raise ValueError(f"Missing required columns: {missing}")

if len(df) != 6:
    raise ValueError(
        f"Expected 6 candidates; found {len(df)}."
    )

if df["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs detected.")

original_ranks = {
    "C2_00698": 1,
    "C2_00047": 2,
    "C2_00730": 3,
    "C2_00191": 4,
    "C2_00374": 5,
}

expected_investigation_only = {"C2_00617"}

if set(df["candidate_id"]) != (
    set(original_ranks) | expected_investigation_only
):
    raise ValueError("Unexpected candidate IDs.")

# Preserve the established ranking and coverage status.
for candidate_id, expected_rank in original_ranks.items():
    actual_rank = df.loc[
        df["candidate_id"] == candidate_id,
        "final_rank"
    ].iloc[0]

    if actual_rank != expected_rank:
        raise ValueError(
            f"Unexpected rank for {candidate_id}."
        )

investigation_only = df[
    df["candidate_id"].isin(expected_investigation_only)
]

if not investigation_only["final_rank"].isna().all():
    raise ValueError(
        "Investigation-only candidate must remain unranked."
    )

if investigation_only["coverage_eligible"].any():
    raise ValueError(
        "Investigation-only candidate has unexpected coverage eligibility."
    )


def interpret_candidate(row):

    candidate_id = row["candidate_id"]

    if candidate_id == "C2_00698":
        interpretation = (
            "Strong supporting evidence for further surface-water "
            "investigation; water presence remains unverified."
        )
        verification_objective = (
            "Determine whether the suspected water feature is present "
            "and assess its condition."
        )

    elif candidate_id == "C2_00047":
        interpretation = (
            "Supporting satellite evidence and an informal observation "
            "of water in the same reservoir feature; current conditions "
            "and breeding activity remain unverified."
        )
        verification_objective = (
            "Verify the reservoir's current condition, water persistence "
            "and management."
        )

    elif candidate_id == "C2_00730":
        interpretation = (
            "Possible surface-water feature; built-up surroundings "
            "introduce additional interpretation uncertainty."
        )
        verification_objective = (
            "Determine whether the suspected feature contains surface "
            "water and establish its relationship to surrounding "
            "urban surfaces."
        )

    elif candidate_id == "C2_00191":
        interpretation = (
            "Possible small water feature; vegetation and low visual "
            "confidence require additional investigation."
        )
        verification_objective = (
            "Check whether a small water feature is present and whether "
            "vegetation affects its satellite interpretation."
        )

    elif candidate_id == "C2_00374":
        interpretation = (
            "Possible surface-water feature; comparatively high VV "
            "variability warrants further investigation."
        )
        verification_objective = (
            "Verify surface-water presence and investigate possible "
            "causes of the variable radar response."
        )

    else:
        interpretation = (
            "Investigation-only candidate; insufficient temporal "
            "coverage prevents inclusion in the ranked shortlist."
        )
        verification_objective = (
            "Obtain additional suitable observations and reassess "
            "temporal coverage before considering eligibility."
        )

    return interpretation, verification_objective


records = []

for _, row in df.iterrows():

    interpretation, objective = interpret_candidate(row)

    records.append({
        "candidate_id": row["candidate_id"],
        "final_rank": row["final_rank"],
        "coverage_status": row["coverage_status"],
        "coverage_eligible": row["coverage_eligible"],
        "spectral_evidence": row["spectral_evidence"],
        "spectral_limitation": row["spectral_evidence_limitation"],
        "landcover_context": row["landcover_context"],
        "landcover_limitation": row["landcover_limitation"],
        "visual_evidence": row["visual_evidence"],
        "visual_limitation": row["visual_evidence_limitation"],
        "radar_temporal_evidence": row["radar_temporal_observations"],
        "VV_variability_order": row["VV_variability_order"],
        "VH_variability_order": row["VH_variability_order"],
        "VV_range_dB": row["VV_range_dB"],
        "VH_range_dB": row["VH_range_dB"],
        "radar_coverage_interpretation": (
            row["sentinel1_coverage_interpretation"]
        ),
        "radar_limitation": row["radar_limitation"],
        "overall_assessment": row["overall_assessment"],
        "uncertainty_status": row["uncertainty_status"],
        "candidate_interpretation": interpretation,
        "observed_water_presence": row["observed_water_presence"],
        "candidate_feature_confirmed": (
            row["candidate_feature_confirmed"]
        ),
        "mosquito_breeding_activity": (
            row["mosquito_breeding_activity"]
        ),
        "ground_observation_limitation": (
            row["ground_observation_limitation"]
        ),
        "field_verification_objective": objective,
        "field_verification_status": (
            row["field_verification_status"]
        ),
        "field_verification_required": "Yes",
        "breeding_site_confirmation": "Not confirmed",
        "interpretation_limitation": (
            "Satellite evidence supports screening only; "
            "formal field verification is required."
        ),
    })

report = pd.DataFrame(records)

# Restore original candidate order.
report["_order"] = report["candidate_id"].map({
    "C2_00698": 1,
    "C2_00047": 2,
    "C2_00730": 3,
    "C2_00191": 4,
    "C2_00374": 5,
    "C2_00617": 6,
})

report = (
    report.sort_values("_order")
    .drop(columns="_order")
)

report.to_csv(OUTPUT_FILE, index=False)

print("Final candidate interpretation report completed.")
print(f"Candidates: {len(report)}")
print(f"Columns: {len(report.columns)}")

print("\nCandidate interpretation overview:")

print(
    report[
        [
            "candidate_id",
            "final_rank",
            "coverage_status",
            "candidate_interpretation",
            "field_verification_required",
            "breeding_site_confirmation",
        ]
    ].to_string(index=False)
)

print("\nOriginal candidate rankings preserved.")
print("No new numerical score calculated.")
print("No mosquito breeding site classified as confirmed.")

print("\nOutput saved to:")
print(OUTPUT_FILE)