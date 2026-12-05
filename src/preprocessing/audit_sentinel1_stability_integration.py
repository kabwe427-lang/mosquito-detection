from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

SOURCE_FILE = (
    BASE_DIR
    / "lusaka_final_consolidated_candidate_assessment_20261205.csv"
)

STABILITY_FILE = (
    BASE_DIR
    / "lusaka_sentinel1_candidate_stability_comparison_20261205.csv"
)

INTEGRATED_FILE = (
    BASE_DIR
    / "lusaka_final_assessment_with_sentinel1_stability_20261205.csv"
)

AUDIT_FILE = (
    BASE_DIR
    / "lusaka_sentinel1_stability_integration_audit_20261205.csv"
)


def main():

    source = pd.read_csv(SOURCE_FILE)
    stability = pd.read_csv(STABILITY_FILE)
    integrated = pd.read_csv(INTEGRATED_FILE)

    checks = []

    def record(name, passed, details):
        checks.append({
            "check": name,
            "status": "PASS" if passed else "FAIL",
            "details": details
        })

    # 1. Candidate count
    record(
        "Candidate count",
        len(integrated) == 6,
        f"Expected 6; found {len(integrated)}."
    )

    # 2. Candidate identifiers
    record(
        "Candidate ID consistency",
        set(source["candidate_id"]) ==
        set(integrated["candidate_id"]) ==
        set(stability["candidate_id"]),
        "Candidate identifiers match across all three datasets."
    )

    # 3. Duplicate candidates
    record(
        "Duplicate candidate IDs",
        not integrated["candidate_id"].duplicated().any(),
        "No duplicate candidate IDs detected."
    )

    # 4. Ranking preservation
    source_ranks = source.set_index(
        "candidate_id"
    )["final_rank"].sort_index()

    integrated_ranks = integrated.set_index(
        "candidate_id"
    )["final_rank"].sort_index()

    record(
        "Original ranking preservation",
        source_ranks.equals(integrated_ranks),
        "Original candidate rankings remain unchanged."
    )

    # 5. Radar measurements
    radar_fields = [
        "VV_std_dB",
        "VH_std_dB",
        "VV_variability_order",
        "VH_variability_order",
    ]

    comparison = integrated.merge(
        stability,
        on="candidate_id",
        suffixes=("_integrated", "_source"),
        validate="one_to_one"
    )

    radar_match = True

    for field in radar_fields:
        left = comparison[f"{field}_integrated"]
        right = comparison[f"{field}_source"]

        if field.endswith("_order"):
            matches = left.equals(right)
        else:
            matches = (
                (left - right).abs().fillna(0) < 1e-9
            ).all()

        if not matches:
            radar_match = False

    record(
        "Sentinel-1 measurement consistency",
        radar_match,
        "Integrated VV and VH measurements match the source."
    )

    # 6. Radar range measurements
    range_fields = ["VV_range_dB", "VH_range_dB"]

    range_match = True

    for field in range_fields:
        check = comparison[f"{field}_integrated"].equals(
            comparison[f"{field}_source"]
        )

        if not check:
            range_match = False

    record(
        "Radar range consistency",
        range_match,
        "VV and VH ranges match the source comparison."
    )

    # 7. Coverage eligibility
    coverage_match = integrated.merge(
        source[["candidate_id", "coverage_eligible"]],
        on="candidate_id",
        suffixes=("_integrated", "_source"),
        validate="one_to_one"
    )

    coverage_pass = coverage_match[
        "coverage_eligible_integrated"
    ].equals(
        coverage_match["coverage_eligible_source"]
    )

    record(
        "Coverage eligibility",
        coverage_pass,
        "Coverage eligibility matches the original assessment."
    )

    # 8. Missing radar measurements
    missing_radar = integrated[
        radar_fields + range_fields
    ].isnull().any().any()

    record(
        "Missing radar measurements",
        not missing_radar,
        "No missing VV or VH measurements."
        if not missing_radar
        else "Missing radar measurements detected."
    )

    # 9. Evidence limitations
    limitation_pass = (
        integrated["sentinel1_evidence_limitation"]
        .notna()
        .all()
        and
        integrated["sentinel1_evidence_limitation"]
        .str.len()
        .gt(0)
        .all()
    )

    record(
        "Radar evidence limitations",
        limitation_pass,
        "Evidence limitations are documented for all candidates."
    )

    # 10. Coverage interpretation
    expected = integrated["coverage_eligible"].map({
        True: "Eligible for three-date radar comparison",
        False: "Coverage caution: interpret radar evidence carefully"
    })

    interpretation_pass = (
        integrated["sentinel1_coverage_interpretation"]
        .equals(expected)
    )

    record(
        "Coverage interpretation",
        interpretation_pass,
        "Coverage descriptions agree with eligibility flags."
    )

    # Save audit results
    audit = pd.DataFrame(checks)
    audit.to_csv(AUDIT_FILE, index=False)

    print("Sentinel-1 integration audit completed.")
    print("\nAudit results:")
    print(audit.to_string(index=False))

    print("\nPassed:", (audit["status"] == "PASS").sum())
    print("Failed:", (audit["status"] == "FAIL").sum())

    print("\nAudit saved to:")
    print(AUDIT_FILE)

    if (audit["status"] == "FAIL").any():
        raise ValueError(
            "Quality-control audit failed. Review failed checks."
        )


if __name__ == "__main__":
    main()