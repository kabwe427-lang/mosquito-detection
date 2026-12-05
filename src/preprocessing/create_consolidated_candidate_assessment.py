from pathlib import Path
import pandas as pd

# --------------------------------------------------
# 1. Define project file paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

worldcover_file = (
    BASE_DIR
    / "data/processed/water_candidates/"
    / "lusaka_worldcover_sentinel2_comparison_20261203.csv"
)

visual_file = (
    BASE_DIR
    / "data/processed/water_candidates/"
    / "lusaka_candidate_visual_inspection_20261204.csv"
)

output_file = (
    BASE_DIR
    / "data/processed/water_candidates/"
    / "lusaka_consolidated_candidate_assessment_20261204.csv"
)

# --------------------------------------------------
# 2. Load both datasets
# --------------------------------------------------

worldcover = pd.read_csv(worldcover_file)
visual = pd.read_csv(visual_file)

# --------------------------------------------------
# 3. Validate the candidate identifiers
# --------------------------------------------------

for name, dataframe in [
    ("WorldCover comparison", worldcover),
    ("Visual inspection", visual),
]:
    if "candidate_id" not in dataframe.columns:
        raise ValueError(
            f"{name} file is missing candidate_id."
        )

    if dataframe["candidate_id"].duplicated().any():
        raise ValueError(
            f"{name} file contains duplicate candidate IDs."
        )

# --------------------------------------------------
# 4. Merge the datasets
# --------------------------------------------------

assessment = pd.merge(
    worldcover,
    visual,
    on="candidate_id",
    how="outer",
    suffixes=("_worldcover", "_visual"),
    indicator=True,
    validate="one_to_one",
)

# --------------------------------------------------
# 5. Preserve the original ranking and status
# --------------------------------------------------

if "final_rank_worldcover" in assessment.columns:
    assessment["final_rank"] = (
        assessment["final_rank_worldcover"]
        .combine_first(assessment["final_rank_visual"])
    )

if "coverage_status_worldcover" in assessment.columns:
    assessment["coverage_status"] = (
        assessment["coverage_status_worldcover"]
        .combine_first(assessment["coverage_status_visual"])
    )

# --------------------------------------------------
# 6. Sort eligible candidates by original rank
# --------------------------------------------------

if "final_rank" in assessment.columns:
    assessment = assessment.sort_values(
        by="final_rank",
        na_position="last"
    )

# --------------------------------------------------
# 7. Save the consolidated assessment
# --------------------------------------------------

assessment = assessment.drop(columns=["_merge"])

assessment.to_csv(output_file, index=False)

# --------------------------------------------------
# 8. Display verification information
# --------------------------------------------------

print("\nCONSOLIDATED CANDIDATE ASSESSMENT")
print("---------------------------------")

print("Total candidates:", len(assessment))
print("Total columns:", len(assessment.columns))
print("Output file:", output_file)

display_columns = [
    column for column in [
        "candidate_id",
        "final_rank",
        "coverage_status",
        "visual_interpretation",
        "field_validation_priority",
    ]
    if column in assessment.columns
]

print("\nCandidate summary:")
print(
    assessment[display_columns].to_string(index=False)
)

print("\nConsolidated assessment created successfully.")