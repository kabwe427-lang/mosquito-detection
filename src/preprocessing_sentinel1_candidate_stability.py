from pathlib import Path
import pandas as pd

# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = (
    BASE_DIR
    / "data"
    / "processed"
    / "water_candidates"
)

INPUT_FILE = (
    DATA_DIR
    / "lusaka_sentinel1_temporal_stability_20261205.csv"
)

OUTPUT_FILE = (
    DATA_DIR
    / "lusaka_sentinel1_candidate_stability_assessment_20261205.csv"
)


def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    df = pd.read_csv(INPUT_FILE)

    required_columns = [
        "candidate_id",
        "number_of_records",
        "number_of_dates",
        "VV_mean_dB",
        "VV_std_dB",
        "VH_mean_dB",
        "VH_std_dB",
        "VV_range_dB",
        "VH_range_dB",
        "VV_first_to_last_change_dB",
        "VH_first_to_last_change_dB",
        "candidate_status",
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    # Assess whether sufficient temporal observations exist.
    df["temporal_observation_check"] = (
        df["number_of_dates"] >= 2
    )

    # Describe variability without assuming that
    # low variability proves permanent water.
    df["VV_variability_interpretation"] = (
        df["VV_std_dB"].apply(
            lambda x:
            "Lower observed variability"
            if pd.notna(x) and x < 2
            else "Moderate or higher observed variability"
            if pd.notna(x)
            else "Insufficient data"
        )
    )

    df["VH_variability_interpretation"] = (
        df["VH_std_dB"].apply(
            lambda x:
            "Lower observed variability"
            if pd.notna(x) and x < 2
            else "Moderate or higher observed variability"
            if pd.notna(x)
            else "Insufficient data"
        )
    )

    # Preserve the original Sentinel-1 assessment.
    df["radar_stability_assessment"] = (
        df["candidate_status"]
    )

    df["interpretation_limitation"] = (
        "Radar temporal stability is supporting evidence only. "
        "Backscatter variability can be influenced by vegetation, "
        "surface moisture, soil conditions and other factors. "
        "It does not independently confirm mosquito breeding."
    )

    df.to_csv(OUTPUT_FILE, index=False)

    print("Sentinel-1 candidate stability assessment completed.")
    print(f"Candidates assessed: {len(df)}")
    print(f"Output saved: {OUTPUT_FILE}")

    print("\nAssessment summary:")

    print(
        df[
            [
                "candidate_id",
                "number_of_dates",
                "VV_variability_interpretation",
                "VH_variability_interpretation",
                "radar_stability_assessment",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
