from pathlib import Path

import pandas as pd


# --------------------------------------------------
# 1. FILE PATHS
# --------------------------------------------------

BASE_DIR = Path("data/processed/water_candidates")

ASSESSMENT_FILE = (
    BASE_DIR / "lusaka_consolidated_candidate_assessment_20261204.csv"
)

SENTINEL1_FILE = (
    BASE_DIR / "lusaka_sentinel1_temporal_stability_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR / "lusaka_consolidated_candidate_assessment_sentinel1_20261205.csv"
)


# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

assessment = pd.read_csv(ASSESSMENT_FILE)
sentinel1 = pd.read_csv(SENTINEL1_FILE)

print("Original assessment records:", len(assessment))
print("Sentinel-1 records:", len(sentinel1))


# --------------------------------------------------
# 3. VALIDATE CANDIDATE IDENTIFIERS
# --------------------------------------------------

if "candidate_id" not in assessment.columns:
    raise ValueError("candidate_id missing from original assessment.")

if "candidate_id" not in sentinel1.columns:
    raise ValueError("candidate_id missing from Sentinel-1 summary.")

if assessment["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs in original assessment.")

if sentinel1["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs in Sentinel-1 summary.")

assessment_ids = set(assessment["candidate_id"])
sentinel1_ids = set(sentinel1["candidate_id"])

if assessment_ids != sentinel1_ids:
    raise ValueError(
        "Candidate IDs do not match.\n"
        f"Missing from Sentinel-1: {assessment_ids - sentinel1_ids}\n"
        f"Extra in Sentinel-1: {sentinel1_ids - assessment_ids}"
    )


# --------------------------------------------------
# 4. SELECT SENTINEL-1 EVIDENCE
# --------------------------------------------------

sentinel1_columns = [
    "candidate_id",
    "number_of_records",
    "number_of_dates",
    "VV_mean_dB",
    "VV_std_dB",
    "VV_min_dB",
    "VV_max_dB",
    "VH_mean_dB",
    "VH_std_dB",
    "VH_min_dB",
    "VH_max_dB",
    "VV_range_dB",
    "VH_range_dB",
    "VV_first_to_last_change_dB",
    "VH_first_to_last_change_dB",
]

missing_columns = [
    column for column in sentinel1_columns
    if column not in sentinel1.columns
]

if missing_columns:
    raise ValueError(
        f"Missing Sentinel-1 columns: {missing_columns}"
    )

sentinel1_evidence = sentinel1[sentinel1_columns].copy()


# --------------------------------------------------
# 5. MERGE ASSESSMENTS
# --------------------------------------------------

consolidated = assessment.merge(
    sentinel1_evidence,
    on="candidate_id",
    how="left",
    validate="one_to_one",
)


# --------------------------------------------------
# 6. VERIFY INTEGRATION
# --------------------------------------------------

if len(consolidated) != len(assessment):
    raise ValueError("Unexpected change in candidate record count.")

if consolidated["VV_mean_dB"].isnull().any():
    raise ValueError("Missing Sentinel-1 VV measurements after merging.")

if consolidated["VH_mean_dB"].isnull().any():
    raise ValueError("Missing Sentinel-1 VH measurements after merging.")

# Preserve the original Sentinel-2 ranking.
if not consolidated["final_rank"].equals(assessment["final_rank"]):
    raise ValueError("Original candidate rankings have changed.")

# Preserve investigation-only status.
if not consolidated["coverage_eligible"].equals(
    assessment["coverage_eligible"]
):
    raise ValueError("Original coverage eligibility has changed.")


# --------------------------------------------------
# 7. SAVE CONSOLIDATED ASSESSMENT
# --------------------------------------------------

consolidated.to_csv(OUTPUT_FILE, index=False)


# --------------------------------------------------
# 8. DISPLAY RESULTS
# --------------------------------------------------

print("\nSentinel-1 integration completed successfully.")

print("Original columns:", len(assessment.columns))
print("New columns:", len(consolidated.columns))
print("Candidate records:", len(consolidated))

print("\nIntegrated candidate evidence:")

display_columns = [
    "candidate_id",
    "final_rank",
    "coverage_eligible",
    "visual_confidence",
    "VV_mean_dB",
    "VV_std_dB",
    "VH_mean_dB",
    "VH_std_dB",
    "number_of_dates",
]

print(
    consolidated[display_columns].to_string(index=False)
)

print("\nOriginal rankings preserved:")
print(
    consolidated[
        ["candidate_id", "final_rank", "coverage_eligible"]
    ].to_string(index=False)
)

print("\nOutput saved to:")
print(OUTPUT_FILE)