from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

INPUT_FILE = (
    BASE_DIR
    / "lusaka_revised_candidate_assessment_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_candidate_assessment_with_opportunistic_observation_20261205.csv"
)

data = pd.read_csv(INPUT_FILE)

target_id = "C2_00047"

if target_id not in data["candidate_id"].values:
    raise ValueError(f"Candidate {target_id} not found.")

# Add separate fields for the opportunistic observation.
data["observation_date"] = "Not recorded"
data["observation_location"] = "Not recorded"
data["observation_proximity"] = "Not assessed"
data["candidate_feature_confirmed"] = "Not assessed"
data["observed_water_body_type"] = "Not assessed"
data["observed_water_presence"] = "Not assessed"
data["possible_water_management"] = "Not verified"
data["reported_environmental_observation"] = "Not recorded"
data["mosquito_breeding_activity"] = "Not assessed"
data["ground_observation_limitation"] = (
    "No formal field validation conducted."
)

# Record the observation for C2_00047 only.
mask = data["candidate_id"] == target_id

data.loc[mask, "observation_date"] = "August 2026"

data.loc[mask, "observation_location"] = (
    "Along Munali Road, heading towards Chamba Valley, Lusaka."
)

data.loc[mask, "observation_proximity"] = (
    "Observed while passing the area."
)

data.loc[mask, "candidate_feature_confirmed"] = (
    "Yes; researcher confirms it is the same feature "
    "identified in satellite imagery."
)

data.loc[mask, "observed_water_body_type"] = "Reservoir"

data.loc[mask, "observed_water_presence"] = (
    "Water observed in the reservoir."
)

data.loc[mask, "possible_water_management"] = (
    "Possibly managed by Lusaka Water and Sewerage Company; "
    "not independently verified."
)

data.loc[mask, "reported_environmental_observation"] = (
    "Researcher reported noticing a sewage-like odour "
    "while passing the area. Odour source is unknown."
)

data.loc[mask, "mosquito_breeding_activity"] = (
    "Not assessed."
)

data.loc[mask, "ground_observation_limitation"] = (
    "Informal observation from August 2026. The researcher "
    "identified the same reservoir feature shown in satellite "
    "imagery. Management and odour source are unverified. "
    "Mosquito breeding activity was not assessed."
)

# Preserve the original candidate rankings.
data.to_csv(OUTPUT_FILE, index=False)

print("Opportunistic ground observation updated.")

print("\nUpdated observation:")
print(
    data.loc[
        mask,
        [
            "candidate_id",
            "observation_date",
            "observed_water_body_type",
            "candidate_feature_confirmed",
            "possible_water_management",
            "mosquito_breeding_activity",
        ]
    ].to_string(index=False)
)

print("\nOther candidates unchanged:")
print(data.loc[~mask, "candidate_id"].to_list())

print("\nTotal candidates:", len(data))
print("\nOutput saved to:")
print(OUTPUT_FILE)