from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

INPUT_FILE = (
    BASE_DIR
    / "lusaka_final_consolidated_candidate_assessment_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_final_assessment_quality_audit_20261205.txt"
)

data = pd.read_csv(INPUT_FILE)

checks = []

def record_check(name, passed, details):
    checks.append({
        "check": name,
        "status": "PASS" if passed else "REVIEW",
        "details": details,
    })

# 1. Candidate count and uniqueness.
record_check(
    "Candidate count",
    len(data) == 6,
    f"Expected 6; found {len(data)}."
)

record_check(
    "Unique candidate IDs",
    data["candidate_id"].is_unique,
    f"Unique IDs: {data['candidate_id'].nunique()}."
)

expected_ids = {
    "C2_00698",
    "C2_00047",
    "C2_00730",
    "C2_00191",
    "C2_00374",
    "C2_00617",
}

record_check(
    "Expected candidate IDs",
    set(data["candidate_id"]) == expected_ids,
    f"Found IDs: {sorted(data['candidate_id'].tolist())}."
)

# 2. Ranking checks.
ranked = data.dropna(subset=["final_rank"])

expected_ranks = {1, 2, 3, 4, 5}

record_check(
    "Ranked candidate count",
    len(ranked) == 5,
    f"Expected 5 ranked candidates; found {len(ranked)}."
)

record_check(
    "Ranking sequence",
    set(ranked["final_rank"]) == expected_ranks,
    f"Observed ranks: {sorted(ranked['final_rank'].tolist())}."
)

record_check(
    "Investigation-only candidate",
    pd.isna(
        data.loc[
            data["candidate_id"] == "C2_00617",
            "final_rank"
        ].iloc[0]
    ),
    "C2_00617 should remain unranked."
)

# 3. Temporal eligibility.
eligible = data[
    data["candidate_id"] != "C2_00617"
]

record_check(
    "Temporal eligibility",
    (
        data.loc[
            data["candidate_id"] != "C2_00617",
            "coverage_eligible"
        ].eq(True).all()
        and
        data.loc[
            data["candidate_id"] == "C2_00617",
            "coverage_eligible"
        ].eq(False).all()
    ),
    "Five candidates eligible; C2_00617 remains investigation-only."
)

# 4. Opportunistic observation checks.
target = data[data["candidate_id"] == "C2_00047"]

observation_checks = {
    "Observation date": (
        target["observation_date"].iloc[0] == "August 2026"
    ),
    "Water-body type": (
        target["observed_water_body_type"].iloc[0] == "Reservoir"
    ),
    "Feature confirmation": (
        str(target["candidate_feature_confirmed"].iloc[0]).startswith("Yes")
    ),
    "Breeding not assessed": (
        str(target["mosquito_breeding_activity"].iloc[0])
        .strip().rstrip(".") == "Not assessed"
    ),
}

for name, passed in observation_checks.items():
    record_check(
        f"C2_00047: {name}",
        passed,
        "Observation record checked."
    )

# 5. Missing-value overview.
missing_count = int(data.isna().sum().sum())

record_check(
    "Missing values reviewed",
    True,
    f"Total missing cells: {missing_count}. "
    "Missing values must be interpreted according to field meaning."
)

# 6. Field verification requirement.
if "field_verification_required" in data.columns:
    field_check = (
        data["field_verification_required"]
        .astype(str)
        .str.strip()
        .str.lower()
        .eq("yes")
        .all()
        and
        data["field_verification_status"]
        .astype(str)
        .str.contains("on-site investigation needed", case=False)
        .all()
    )
else:
    field_check = False

record_check(
    "Field verification requirement",
    field_check,
    "All candidates should remain flagged for field verification."
)

# 7. Save audit report.
report = pd.DataFrame(checks)

with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
    file.write("FINAL CONSOLIDATED CANDIDATE ASSESSMENT\n")
    file.write("QUALITY CONTROL AUDIT\n")
    file.write("=" * 55 + "\n\n")

    file.write(report.to_string(index=False))
    file.write("\n\n")

    file.write(
        f"Total checks: {len(report)}\n"
    )

    file.write(
        f"Passed: {(report['status'] == 'PASS').sum()}\n"
    )

    file.write(
        f"Require review: {(report['status'] == 'REVIEW').sum()}\n"
    )

    file.write(
        f"Total candidates: {len(data)}\n"
    )

print("Final quality-control audit completed.")
print("\nAudit results:")
print(report.to_string(index=False))

print("\nTotal checks:", len(report))
print("Passed:", (report["status"] == "PASS").sum())
print("Require review:", (report["status"] == "REVIEW").sum())

print("\nAudit report saved to:")
print(OUTPUT_FILE)