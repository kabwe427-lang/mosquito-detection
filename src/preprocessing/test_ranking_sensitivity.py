
import pandas as pd

INPUT_PATH = (
    "data/processed/water_candidates/"
    "lusaka_candidate_priority_ranking_20261114.csv"
)

OUTPUT_PATH = (
    "data/processed/water_candidates/"
    "lusaka_ranking_sensitivity_20261114.csv"
)

SCENARIOS = {
    "A_Current": {
        "spectral_score": 0.30,
        "persistence_score": 0.30,
        "visual_score": 0.25,
        "size_score": 0.15,
    },
    "B_Spectral": {
        "spectral_score": 0.40,
        "persistence_score": 0.25,
        "visual_score": 0.20,
        "size_score": 0.15,
    },
    "C_Persistence": {
        "spectral_score": 0.25,
        "persistence_score": 0.40,
        "visual_score": 0.20,
        "size_score": 0.15,
    },
}


def main():
    print("Loading candidate priority scores...")
    df = pd.read_csv(INPUT_PATH)

    required_columns = [
        "candidate_id",
        "spectral_score",
        "persistence_score",
        "visual_score",
        "size_score",
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    results = df[["candidate_id"]].copy()

    print("Testing alternative weighting scenarios...")

    for scenario, weights in SCENARIOS.items():

        if abs(sum(weights.values()) - 1.0) > 1e-9:
            raise ValueError(
                f"Weights for {scenario} must total 1.0"
            )

        score = sum(
            df[column] * weight
            for column, weight in weights.items()
        )

        results[f"{scenario}_score"] = score

        results[f"{scenario}_rank"] = (
            score.rank(
                method="min",
                ascending=False
            ).astype(int)
        )

    results.to_csv(OUTPUT_PATH, index=False)

    print("\nRANKING SENSITIVITY ANALYSIS COMPLETED")
    print("=" * 60)
    print(results.to_string(index=False))

    print("\nOutput saved to:")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()

