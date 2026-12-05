from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

REVISED_FILE = (
    BASE_DIR
    / "lusaka_revised_candidate_assessment_20261205.csv"
)

OBSERVATION_FILE = (
    BASE_DIR
    / "lusaka_candidate_assessment_with_opportunistic_observation_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_final_consolidated_candidate_assessment_20261205.csv"
)

# Load both assessment files.
revised = pd.read_csv(REVISED_FILE)
observations = pd.read_csv(OBSERVATION_FILE)

# Confirm that both files contain the same candidates.
if set(revised["candidate_id"]) != set(observations["candidate_id"]):
    raise ValueError("Candidate IDs do not match between input files.")

if len(revised) != 6 or len(observations) != 6:
    raise ValueError("Expected exactly six candidates in each input file.")

# Confirm that the original rankings are unchanged.
ranking_check = revised[
    ["candidate_id", "final_rank"]
].merge(
    observations[["candidate_id", "final_rank"]],
    on="candidate_id",
    suffixes=("_original", "_observation")
)

if not (
    ranking_check["final_rank_original"].fillna(-1)
    == ranking_check["final_rank_observation"].fillna(-1)
).all():
    raise ValueError("Candidate rankings have changed.")

# Select only the newly added observation fields.
observation_columns = [
    "candidate_id",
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
]

observation_data = observations[observation_columns].copy()

# Merge the observation information with the revised assessment.
final_assessment = revised.merge(
    observation_data,
    on="candidate_id",
    how="left",
    validate="one_to_one",
)

# Confirm that the opportunistic observation is attached
# only to C2_00047.
target = final_assessment[
    final_assessment["candidate_id"] == "C2_00047"
]

if len(target) != 1:
    raise ValueError("C2_00047 observation record is missing.")

if target.iloc[0]["observed_water_body_type"] != "Reservoir":
    raise ValueError("Reservoir observation was not integrated.")

if str(target.iloc[0]["mosquito_breeding_activity"]).strip().rstrip(".") != "Not assessed":
    raise ValueError("Mosquito breeding status must remain unassessed.")

# Save the final consolidated assessment.
final_assessment.to_csv(OUTPUT_FILE, index=False)

print("Final consolidated candidate assessment created.")

print("\nCandidate summary:")
print(
    final_assessment[
        [
            "candidate_id",
            "final_rank",
            "observation_date",
            "observed_water_body_type",
            "candidate_feature_confirmed",
            "mosquito_breeding_activity",
        ]
    ].to_string(index=False)
)

print("\nTotal candidates:", len(final_assessment))
print("\nOriginal rankings preserved: Yes")
print("C2_00047 reservoir observation verified: Yes")
print("Mosquito breeding status incorrectly confirmed: No")

print("\nOutput saved to:")
print(OUTPUT_FILE)