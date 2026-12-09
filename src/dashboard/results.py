from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

OUTPUT_ROOT = (
    ROOT / "data" / "processed" / "districts"
)

REQUIRED_COLUMNS = [
    "candidate_id",
    "district_name",
    "pixel_count",
    "area_m2",
    "area_hectares",
    "longitude",
    "latitude",
    "water_observations",
    "valid_observations",
    "persistence_pct",
    "observation_coverage_pct",
    "repeated_detection_pct",
    "all_three_dates_pct",
    "screening_category",
]


def discover_runs(output_root=OUTPUT_ROOT):
    """
    Find candidate CSV files from completed district runs.
    Newest runs are listed first.
    """

    output_root = Path(output_root)

    if not output_root.exists():
        return []

    runs = []

    for csv_path in output_root.glob(
        "*/runs/*/candidates/*_candidates.csv"
    ):
        district_slug = csv_path.parts[-5]
        run_id = csv_path.parts[-3]

        try:
            preview = pd.read_csv(csv_path, nrows=1)

            if "district_name" in preview.columns and not preview.empty:
                district_name = str(
                    preview.iloc[0]["district_name"]
                )
            else:
                district_name = district_slug.title()

            runs.append({
                "district_slug": district_slug,
                "district_name": district_name,
                "run_id": run_id,
                "csv_path": csv_path,
            })

        except Exception:
            continue

    return sorted(
        runs,
        key=lambda item: (
            item["district_slug"],
            item["run_id"],
        ),
        reverse=True,
    )


def load_candidates(csv_path):
    """
    Load and validate candidate results from one processing run.
    """

    csv_path = Path(csv_path)

    if not csv_path.exists():
        raise FileNotFoundError(
            f"Candidate results not found: {csv_path}"
        )

    data = pd.read_csv(csv_path)

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            "Candidate CSV is missing required columns: "
            + ", ".join(missing_columns)
        )

    if data.empty:
        raise ValueError(
            "The selected processing run contains no candidates."
        )

    return data