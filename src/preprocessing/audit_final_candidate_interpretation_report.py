from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

SOURCE_FILE = (
    BASE_DIR
    / "lusaka_final_assessment_with_sentinel1_stability_20261205.csv"
)

REPORT_FILE = (
    BASE_DIR
    / "lusaka_final_candidate_interpretation_report_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_final_candidate_interpretation_report_audit_20261205.csv"
)

source = pd.read_csv(SOURCE_FILE)
report = pd.read_csv(REPORT_FILE)

checks = []


def add_check(name, passed, details):
    checks.append({
        "check": name,
        "status": "PASS" if passed else "FAIL",
        "details": details
    })


def values_match(source_col, report_col):
    left = (
        source.set_index("candidate_id")[source_col]
        .sort_index()
    )
    right = (
        report.set_index("candidate_id")[report_col]
        .sort_index()
    )

    left = left.astype("string").fillna("<MISSING>")
    right = right.astype("string").fillna("<MISSING>")

    return left.equals(right)

# 1. Candidate count
add_check(
    "Candidate count",
    len(source) == 6 and len(report) == 6,
    f"Source: {len(source)}; report: {len(report)}."
)

# 2. Candidate ID consistency
add_check(
    "Candidate ID consistency",
    set(source["candidate_id"]) == set(report["candidate_id"]),
    "The source and report contain the same candidate IDs."
)

# 3. Duplicate candidate IDs
add_check(
    "Duplicate candidate IDs",
    not report["candidate_id"].duplicated().any(),
    "The report contains no duplicate candidate IDs."
)

# 4. Ranking preservation
add_check(
    "Ranking preservation",
    values_match("final_rank", "final_rank"),
    "Original candidate rankings are preserved."
)

# 5. Coverage eligibility preservation
add_check(
    "Coverage eligibility preservation",
    values_match("coverage_eligible", "coverage_eligible"),
    "Original coverage eligibility is preserved."
)

# 6. Coverage status preservation
add_check(
    "Coverage status preservation",
    values_match("coverage_status", "coverage_status"),
    "Original coverage status is preserved."
)

# 7. Evidence preservation
evidence_columns = {
    "spectral_evidence": "spectral_evidence",
    "spectral_evidence_limitation": "spectral_limitation",
    "landcover_context": "landcover_context",
    "landcover_limitation": "landcover_limitation",
    "visual_evidence": "visual_evidence",
    "visual_evidence_limitation": "visual_limitation",
    "radar_temporal_observations": "radar_temporal_evidence",
    "VV_variability_order": "VV_variability_order",
    "VH_variability_order": "VH_variability_order",
    "VV_range_dB": "VV_range_dB",
    "VH_range_dB": "VH_range_dB",
    "sentinel1_coverage_interpretation": "radar_coverage_interpretation",
    "radar_limitation": "radar_limitation",
    "overall_assessment": "overall_assessment",
    "uncertainty_status": "uncertainty_status",
    "observed_water_presence": "observed_water_presence",
    "candidate_feature_confirmed": "candidate_feature_confirmed",
    "mosquito_breeding_activity": "mosquito_breeding_activity",
    "ground_observation_limitation": "ground_observation_limitation",
    "field_verification_status": "field_verification_status"
}

evidence_results = []

for source_col, report_col in evidence_columns.items():
    evidence_results.append(
        values_match(source_col, report_col)
    )

add_check(
    "Evidence preservation",
    all(evidence_results),
    f"{sum(evidence_results)} of {len(evidence_results)} evidence fields preserved."
)

# 8. C2_00617 investigation-only classification
caution = report[
    report["candidate_id"] == "C2_00617"
]

caution_ok = (
    len(caution) == 1
    and caution.iloc[0]["coverage_eligible"] == False
    and pd.isna(caution.iloc[0]["final_rank"])
    and caution.iloc[0]["coverage_status"] == "investigation_only"
)

add_check(
    "C2_00617 coverage caution",
    caution_ok,
    "C2_00617 remains unranked and classified as investigation_only."
)

# 9. Field verification required for every candidate
add_check(
    "Field verification requirement",
    report["field_verification_required"].eq("Yes").all(),
    "All candidates require on-site field verification."
)

# 10. No breeding-site confirmation
add_check(
    "Breeding-site confirmation",
    report["breeding_site_confirmation"].eq("Not confirmed").all(),
    "No candidate is presented as a confirmed mosquito breeding site."
)

# 11. Interpretation limitation
limitation_ok = (
    report["interpretation_limitation"]
    .astype(str)
    .str.contains("satellite", case=False).all()
    and
    report["interpretation_limitation"]
    .astype(str)
    .str.contains("field", case=False).all()
)

add_check(
    "Interpretation limitation",
    limitation_ok,
    "The report communicates satellite-screening limitations and the need for field verification."
)

# 12. No new numerical scoring or ranking
forbidden_columns = {
    "new_score",
    "interpretation_score",
    "priority_score",
    "new_rank",
    "interpretation_rank"
}

unexpected_columns = forbidden_columns.intersection(
    set(report.columns)
)

add_check(
    "No new scoring or ranking",
    len(unexpected_columns) == 0,
    "No new numerical score or ranking columns were introduced."
)

# 13. Breeding activity remains unassessed
def normalize_breeding_status(series):
    return (
        series.fillna("")
        .astype(str)
        .str.strip()
        .str.rstrip(".")
        .str.strip()
        .str.lower()
    )


breeding_ok = (
    normalize_breeding_status(
        source["mosquito_breeding_activity"]
    ).eq("not assessed").all()
    and
    normalize_breeding_status(
        report["mosquito_breeding_activity"]
    ).eq("not assessed").all()
)

add_check(
    "Breeding activity remains unassessed",
    breeding_ok,
    "All candidates retain the Not assessed status; punctuation differences are ignored."
)

# Save audit
audit = pd.DataFrame(checks)
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
audit.to_csv(OUTPUT_FILE, index=False)

print("Final candidate interpretation report audit completed.")
print()
print(audit.to_string(index=False))
print()
print("Audit summary:")
print(audit["status"].value_counts().to_string())
print()
print(f"Audit saved to: {OUTPUT_FILE}")