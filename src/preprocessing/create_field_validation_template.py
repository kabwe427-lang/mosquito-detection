from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

INPUT_FILE = (
    BASE_DIR
    / "lusaka_revised_candidate_assessment_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_field_validation_template_20261205.csv"
)

data = pd.read_csv(INPUT_FILE)

# Create a field validation template using existing candidate IDs
# and rankings without changing the original assessment.

template = data[
    [
        "candidate_id",
        "final_rank",
        "screening_status",
        "mean_ndwi",
        "mean_mndwi",
        "visual_confidence",
    ]
].copy()

# Add blank fields for future authorized field observations.
field_columns = [
    "inspection_date",
    "observer_reference",
    "site_access_permission",
    "site_feature_type",
    "standing_water_observed",
    "water_condition_notes",
    "surrounding_environment",
    "qualified_personnel_observations",
    "field_evidence_reference",
    "satellite_field_agreement",
    "field_validation_outcome",
    "uncertainty_notes",
]

for column in field_columns:
    template[column] = ""

# Add instructions to clarify how the template should be used.
template["record_status"] = "Pending field inspection"

template["inspection_guidance"] = (
    "Complete only using authorized observations. "
    "Do not infer missing observations."
)

template.to_csv(OUTPUT_FILE, index=False)

print("Field validation template created.")
print("Candidate records:", len(template))
print("Field observation columns:", len(field_columns))

print("\nCandidate IDs:")
print(template["candidate_id"].to_string(index=False))

print("\nRecord status:")
print(template["record_status"].value_counts().to_string())

print("\nOutput saved to:")
print(OUTPUT_FILE)