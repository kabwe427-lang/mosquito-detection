from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

SOURCE_FILE = (
    BASE_DIR
    / "lusaka_multi_source_evidence_comparison_20261205.csv"
)

SUMMARY_FILE = (
    BASE_DIR
    / "lusaka_evidence_agreement_summary_20261205.csv"
)

AUDIT_FILE = (
    BASE_DIR
    / "lusaka_evidence_agreement_summary_audit_20261205.csv"
)

source = pd.read_csv(SOURCE_FILE)
summary = pd.read_csv(SUMMARY_FILE)

checks = []


def record_check(name, passed, details):
    checks.append({
        "check": name,
        "status": "PASS" if passed else "FAIL",
        "details": details
    })


# 1. Candidate count
record_check(
    "Candidate count",
    len(summary) == 6,
    f"Expected 6; found {len(summary)}."
)

# 2. Candidate ID consistency
record_check(
    "Candidate ID consistency",
    set(source["candidate_id"]) == set(summary["candidate_id"]),
    "Summary candidate IDs match the source."
)

# 3. Duplicate candidate IDs
record_check(
    "Duplicate candidate IDs",
    not summary["candidate_id"].duplicated().any(),
    "No duplicate candidate IDs found."
)

# 4. Ranking preservation
source_ranks = source.set_index("candidate_id")["final_rank"].sort_index()
summary_ranks = summary.set_index("candidate_id")["final_rank"].sort_index()

record_check(
    "Ranking preservation",
    source_ranks.equals(summary_ranks),
    "Original final ranks are unchanged."
)

# 5. Coverage eligibility preservation
source_coverage = (
    source.set_index("candidate_id")["coverage_eligible"].sort_index()
)

summary_coverage = (
    summary.set_index("candidate_id")["coverage_eligible"].sort_index()
)

record_check(
    "Coverage eligibility preservation",
    source_coverage.equals(summary_coverage),
    "Original coverage eligibility is unchanged."
)

# 6. Sentinel-1 measurements
radar_columns = [
    "VV_variability_order",
    "VH_variability_order",
    "VV_range_dB",
    "VH_range_dB",
    "sentinel1_coverage_interpretation",
]

radar_match = all(
    source.set_index("candidate_id")[column]
    .sort_index()
    .equals(
        summary.set_index("candidate_id")[column].sort_index()
    )
    for column in radar_columns
)

record_check(
    "Sentinel-1 evidence preservation",
    radar_match,
    "Radar variability, ranges and coverage interpretation match."
)

# 7. Ground observation preservation
ground_columns = [
    "observed_water_presence",
    "mosquito_breeding_activity",
    "ground_observation_limitation",
]

ground_match = all(
    source.set_index("candidate_id")[column]
    .sort_index()
    .equals(
        summary.set_index("candidate_id")[column].sort_index()
    )
    for column in ground_columns
)

record_check(
    "Ground observation preservation",
    ground_match,
    "Ground observations and limitations match the source."
)

# 8. Radar limitation
radar_limitation_ok = summary[
    "radar_stability_observation"
].astype(str).str.contains(
    "not water or breeding-site confirmation",
    case=False,
    regex=False
).all()

record_check(
    "Radar evidence limitation",
    radar_limitation_ok,
    "Radar stability is not presented as water or breeding confirmation."
)

# 9. Field verification requirement
field_check_ok = (
    summary["field_verification_required"]
    .astype(str)
    .str.strip()
    .str.lower()
    .eq("yes")
    .all()
)

record_check(
    "Field verification requirement",
    field_check_ok,
    "All candidates retain the field verification requirement."
)

# 10. No new ranking or score
unexpected_score_columns = [
    column for column in summary.columns
    if "score" in column.lower()
    or "new_rank" in column.lower()
]

record_check(
    "No new score or ranking",
    len(unexpected_score_columns) == 0,
    "No new numerical score or ranking columns found."
)

# Save audit
audit = pd.DataFrame(checks)
audit.to_csv(AUDIT_FILE, index=False)

print("Evidence agreement summary audit completed.")
print(f"Checks performed: {len(audit)}")
print(f"PASS: {(audit['status'] == 'PASS').sum()}")
print(f"FAIL: {(audit['status'] == 'FAIL').sum()}")

print("\nAudit results:")
print(audit.to_string(index=False))

print("\nAudit saved to:")
print(AUDIT_FILE)

if (audit["status"] == "FAIL").any():
    raise SystemExit("Audit failed. Review the failed checks.")