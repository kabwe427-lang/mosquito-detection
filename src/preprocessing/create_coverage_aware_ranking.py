import os
import pandas as pd


# --------------------------------------------------
# 1. File paths and settings
# --------------------------------------------------

ranking_path = (
    "data/processed/water_candidates/"
    "lusaka_candidate_priority_ranking_20261114.csv"
)

coverage_path = (
    "data/processed/water_candidates/"
    "lusaka_temporal_coverage_assessment_20261128.csv"
)

output_path = (
    "data/processed/water_candidates/"
    "lusaka_final_coverage_aware_ranking_20261128.csv"
)

minimum_coverage = 90.0

dates = ["20261106", "20261114", "20261124"]


# --------------------------------------------------
# 2. Load original ranking and coverage assessment
# --------------------------------------------------

print("Loading original candidate ranking...")

ranking = pd.read_csv(ranking_path)

print("Loading temporal coverage assessment...")

coverage = pd.read_csv(coverage_path)


# --------------------------------------------------
# 3. Validate input data
# --------------------------------------------------

if ranking["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs in ranking file.")

if coverage["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs in coverage file.")

if set(ranking["candidate_id"]) != set(coverage["candidate_id"]):
    raise ValueError(
        "Candidate IDs do not match between the two files."
    )

if "priority_score" not in ranking.columns:
    raise ValueError("Original priority_score column is missing.")

for date in dates:

    column = f"{date}_coverage_percent"

    if column not in coverage.columns:
        raise ValueError(f"Missing coverage column: {column}")


# --------------------------------------------------
# 4. Merge the two datasets
# --------------------------------------------------

print("Combining ranking and coverage information...")

df = ranking.merge(
    coverage[
        [
            "candidate_id",
            *[f"{date}_coverage_percent" for date in dates],
        ]
    ],
    on="candidate_id",
    how="left",
    validate="one_to_one"
)


# --------------------------------------------------
# 5. Apply the coverage requirement
# --------------------------------------------------

coverage_columns = [
    f"{date}_coverage_percent"
    for date in dates
]

df["coverage_eligible"] = (
    df[coverage_columns]
    .ge(minimum_coverage)
    .all(axis=1)
)

df["coverage_status"] = df["coverage_eligible"].map({
    True: "Eligible",
    False: "Requires further investigation"
})


# --------------------------------------------------
# 6. Preserve original scores and assign final ranks
# --------------------------------------------------

df["priority_score"] = pd.to_numeric(
    df["priority_score"],
    errors="raise"
)

df["final_rank"] = pd.NA

eligible_indices = df.index[df["coverage_eligible"]]

eligible_sorted = df.loc[eligible_indices].sort_values(
    by=["priority_score", "candidate_id"],
    ascending=[False, True]
)

for rank_number, index in enumerate(
    eligible_sorted.index,
    start=1
):
    df.loc[index, "final_rank"] = rank_number


# --------------------------------------------------
# 7. Add interpretation guidance
# --------------------------------------------------

df["interpretation_guidance"] = df["coverage_eligible"].map({
    True: (
        "Meets the 90% coverage requirement on all three dates. "
        "Original preliminary priority score retained."
    ),
    False: (
        "Does not meet the 90% coverage requirement on all "
        "three dates. Excluded from final eligible ranking."
    )
})


# --------------------------------------------------
# 8. Sort and save final results
# --------------------------------------------------

df = df.sort_values(
    by=["coverage_eligible", "priority_score"],
    ascending=[False, False]
)

os.makedirs(os.path.dirname(output_path), exist_ok=True)

df.to_csv(output_path, index=False)


# --------------------------------------------------
# 9. Display final ranking
# --------------------------------------------------

print("\nFINAL COVERAGE-AWARE RANKING")
print("=" * 75)

print(f"Minimum coverage requirement: {minimum_coverage}%")

print(
    f"Eligible candidates: "
    f"{df['coverage_eligible'].sum()}"
)

print(
    f"Candidates requiring investigation: "
    f"{(~df['coverage_eligible']).sum()}"
)

summary_columns = [
    "final_rank",
    "candidate_id",
    "priority_score",
    "priority_rank",
    *coverage_columns,
    "coverage_status",
]

print(
    df[summary_columns].to_string(
        index=False
    )
)

print("\nOriginal priority scores were preserved.")

print(f"Results saved to: {output_path}")