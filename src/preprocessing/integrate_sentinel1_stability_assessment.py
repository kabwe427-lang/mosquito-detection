from pathlib import Path
import pandas as pd

BASE_DIR = Path("data/processed/water_candidates")

ASSESSMENT_FILE = (
    BASE_DIR
    / "lusaka_final_consolidated_candidate_assessment_20261205.csv"
)

STABILITY_FILE = (
    BASE_DIR
    / "lusaka_sentinel1_candidate_stability_comparison_20261205.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "lusaka_final_assessment_with_sentinel1_stability_20261205.csv"
)


def main():

    assessment = pd.read_csv(ASSESSMENT_FILE)
    stability = pd.read_csv(STABILITY_FILE)

    # Check candidate identifiers.
    if assessment["candidate_id"].duplicated().any():
        raise ValueError("Duplicate IDs in consolidated assessment.")

    if stability["candidate_id"].duplicated().any():
        raise ValueError("Duplicate IDs in stability comparison.")

    if set(assessment["candidate_id"]) != set(stability["candidate_id"]):
        raise ValueError("Candidate IDs do not match.")

    # Preserve original rankings.
    original_ranks = assessment.set_index(
        "candidate_id"
    )["final_rank"].copy()

    # Compare existing variability measurements.
    check_columns = [
        "VV_std_dB",
        "VH_std_dB",
        "VV_variability_order",
        "VH_variability_order",
    ]

    merged_check = assessment[
        ["candidate_id"] + check_columns
    ].merge(
        stability[["candidate_id"] + check_columns],
        on="candidate_id",
        suffixes=("_assessment", "_stability"),
        validate="one_to_one"
    )

    for column in check_columns:
        left = merged_check[f"{column}_assessment"]
        right = merged_check[f"{column}_stability"]

        if column.endswith("_order"):
            matches = left.equals(right)
        else:
            matches = (
                (left - right).abs().fillna(0) < 1e-9
            ).all()

        if not matches:
            raise ValueError(
                f"Sentinel-1 measurement mismatch: {column}"
            )

    # Add only the missing radar range measurements.
    radar_columns = [
        "candidate_id",
        "VV_range_dB",
        "VH_range_dB",
    ]

    result = assessment.merge(
        stability[radar_columns],
        on="candidate_id",
        how="left",
        validate="one_to_one",
        sort=False
    )

    if len(result) != len(assessment):
        raise ValueError("Candidate count changed.")

    # Verify original rankings.
    updated_ranks = result.set_index(
        "candidate_id"
    )["final_rank"]

    if not original_ranks.equals(updated_ranks):
        raise ValueError("Original rankings changed.")

    if result[
        ["VV_range_dB", "VH_range_dB"]
    ].isnull().any().any():
        raise ValueError("Missing radar range measurements.")

    # Add coverage interpretation.
    result["sentinel1_coverage_interpretation"] = (
        result["coverage_eligible"].map({
            True: "Eligible for three-date radar comparison",
            False: "Coverage caution: interpret radar evidence carefully"
        })
    )

    result["sentinel1_evidence_limitation"] = (
        "VV and VH temporal variability provide supporting "
        "radar evidence only. Three observation dates cannot "
        "establish long-term water persistence or mosquito "
        "breeding activity."
    )

    result.to_csv(OUTPUT_FILE, index=False)

    print("Sentinel-1 stability integration completed.")

    print("\nIntegration verification:")
    print("Original candidates:", len(assessment))
    print("Integrated candidates:", len(result))
    print("Original columns:", len(assessment.columns))
    print("Integrated columns:", len(result.columns))
    print("Radar measurement consistency: PASS")
    print("Candidate ranking preservation: PASS")
    print("Missing radar range measurements: NONE")

    print("\nCandidate ranking verification:")

    print(
        result[
            [
                "candidate_id",
                "final_rank",
                "coverage_eligible",
                "VV_variability_order",
                "VH_variability_order",
                "VV_range_dB",
                "VH_range_dB",
                "sentinel1_coverage_interpretation",
            ]
        ].to_string(index=False)
    )

    print("\nOutput saved to:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()