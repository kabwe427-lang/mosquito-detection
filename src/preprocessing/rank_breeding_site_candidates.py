
import os
import numpy as np
import pandas as pd

ASSESSMENT_PATH = (
    "data/processed/water_candidates/"
    "lusaka_candidate_assessment_20261114.csv"
)

OUTPUT_PATH = (
    "data/processed/water_candidates/"
    "lusaka_candidate_priority_ranking_20261114.csv"
)

# Provisional criterion weights
WEIGHTS = {
    "spectral_score": 0.30,
    "persistence_score": 0.30,
    "visual_score": 0.25,
    "size_score": 0.15
}

# Preliminary visual scores.
# These are subjective interpretations, not measured accuracy.
VISUAL_SCORES = {
    "C2_00698": 50,
    "C2_00047": 65,
    "C2_00730": 50,
    "C2_00374": 35,
    "C2_00191": 25,
    "C2_00617": 25
}


def minmax_score(series):

    minimum = series.min()
    maximum = series.max()

    if maximum == minimum:
        return pd.Series(
            50.0,
            index=series.index
        )

    return (
        (series - minimum)
        / (maximum - minimum)
        * 100
    )


def main():

    print("Loading candidate assessment...")

    df = pd.read_csv(ASSESSMENT_PATH)

    if len(df) != 6:
        raise ValueError(
            "Expected exactly six shortlisted candidates."
        )

    required_columns = {
        "candidate_id",
        "mean_ndwi",
        "mean_mndwi",
        "retention_percent",
        "area_hectares"
    }

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {sorted(missing)}"
        )

    if not df["candidate_id"].is_unique:
        raise ValueError("Duplicate candidate IDs found.")

    print("Calculating spectral evidence scores...")

    ndwi_score = minmax_score(df["mean_ndwi"])
    mndwi_score = minmax_score(df["mean_mndwi"])

    df["spectral_score"] = (
        ndwi_score + mndwi_score
    ) / 2

    print("Calculating persistence scores...")

    df["persistence_score"] = (
        df["retention_percent"].clip(0, 100)
    )

    print("Applying preliminary visual scores...")

    df["visual_score"] = (
        df["candidate_id"].map(VISUAL_SCORES)
    )

    if df["visual_score"].isna().any():
        raise ValueError(
            "A candidate is missing a visual score."
        )

    print("Calculating candidate size scores...")

    # Log transformation reduces the influence of the
    # exceptionally large candidate.
    log_area = np.log1p(
        df["area_hectares"].clip(lower=0)
    )

    df["size_score"] = minmax_score(log_area)

    print("Calculating weighted priority scores...")

    df["priority_score"] = (
        df["spectral_score"] * WEIGHTS["spectral_score"]
        + df["persistence_score"] * WEIGHTS["persistence_score"]
        + df["visual_score"] * WEIGHTS["visual_score"]
        + df["size_score"] * WEIGHTS["size_score"]
    )

    df["priority_rank"] = (
        df["priority_score"]
        .rank(method="min", ascending=False)
        .astype(int)
    )

    df = df.sort_values(
        ["priority_rank", "candidate_id"]
    ).reset_index(drop=True)

    df["ranking_method"] = (
        "Provisional weighted multi-criteria assessment"
    )

    os.makedirs(
        os.path.dirname(OUTPUT_PATH),
        exist_ok=True
    )

    df.to_csv(
        OUTPUT_PATH,
        index=False,
        float_format="%.4f"
    )

    print("\nCANDIDATE PRIORITY RANKING COMPLETED")
    print("Candidates ranked:", len(df))

    print("\nRANKING RESULTS")

    print(
        df[
            [
                "priority_rank",
                "candidate_id",
                "spectral_score",
                "persistence_score",
                "visual_score",
                "size_score",
                "priority_score"
            ]
        ].to_string(index=False)
    )

    print("\nOutput saved to:")
    print(OUTPUT_PATH)

    print("\nCriterion weights:")
    for criterion, weight in WEIGHTS.items():
        print(f"{criterion}: {weight * 100:.0f}%")


if __name__ == "__main__":
    main()

