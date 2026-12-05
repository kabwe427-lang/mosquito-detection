from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

INPUT_FILE = (
    BASE_DIR
    / "lusaka_preliminary_candidate_assessment_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_candidate_methodology_audit_20261205.csv"
)

data = pd.read_csv(INPUT_FILE)

required = [
    "candidate_id",
    "final_rank",
    "coverage_eligible",
    "spectral_index_agreement",
    "worldcover_context",
    "visual_confidence",
    "VV_variability_order",
    "VH_variability_order",
    "preliminary_evidence_category",
]

missing = [c for c in required if c not in data.columns]

if missing:
    raise ValueError(f"Missing required columns: {missing}")

if data["candidate_id"].duplicated().any():
    raise ValueError("Duplicate candidate IDs detected.")

def expected_category(row):

    if not row["coverage_eligible"]:
        return "Limited supporting evidence"

    stronger = (
        row["spectral_index_agreement"] == "Both indices positive"
        and row["worldcover_context"] == "Water-dominant"
        and row["visual_confidence"] in ["Medium", "High"]
        and row["VV_variability_order"] < 5
        and row["VH_variability_order"] < 5
    )

    if stronger:
        return "Stronger supporting evidence"

    return "Mixed supporting evidence"


audit = data[
    [
        "candidate_id",
        "final_rank",
        "coverage_eligible",
        "preliminary_evidence_category",
    ]
].copy()

audit["expected_category"] = data.apply(
    expected_category,
    axis=1
)

audit["classification_rule_check"] = (
    audit["preliminary_evidence_category"]
    == audit["expected_category"]
).map({
    True: "PASS",
    False: "REVIEW"
})

audit["radar_threshold_status"] = (
    "Exploratory; thresholds require scientific justification"
)

audit["worldcover_status"] = (
    "2021 historical land-cover context; not 2026 validation"
)

audit["spectral_independence_status"] = (
    "NDWI and MNDWI share Sentinel-2 imagery; not independent sources"
)

audit["field_verification_status"] = (
    "Required; satellite evidence does not confirm breeding"
)

audit["overall_methodology_status"] = (
    "Preliminary screening only; not validated classification"
)

audit.to_csv(OUTPUT_FILE, index=False)

print("Candidate methodology audit completed.")
print("Candidates audited:", len(audit))

print("\nClassification consistency:")
print(
    audit[
        [
            "candidate_id",
            "preliminary_evidence_category",
            "expected_category",
            "classification_rule_check",
        ]
    ].to_string(index=False)
)

print("\nAudit summary:")
print(
    "Classification mismatches:",
    (audit["classification_rule_check"] == "REVIEW").sum()
)

print("\nMethodological limitations:")
print("1. Radar variability thresholds are exploratory.")
print("2. WorldCover represents 2021 land-cover conditions.")
print("3. NDWI and MNDWI are derived from the same sensor.")
print("4. Sentinel-1 and Sentinel-2 acquisition dates are not fully matched.")
print("5. Field verification is necessary to confirm breeding sites.")

print("\nNo candidate rankings or classifications were changed.")
print("Output saved to:")
print(OUTPUT_FILE)