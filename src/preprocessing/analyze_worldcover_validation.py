from pathlib import Path
import pandas as pd


# --------------------------------------------------
# 1. Define input and output files
# --------------------------------------------------

input_file = Path(
    "data/processed/water_candidates/"
    "lusaka_candidate_worldcover_validation_20261203.csv"
)

output_file = Path(
    "data/processed/water_candidates/"
    "lusaka_worldcover_sentinel2_comparison_20261203.csv"
)

report_file = Path(
    "data/processed/water_candidates/"
    "lusaka_worldcover_sentinel2_analysis_20261203.txt"
)


# --------------------------------------------------
# 2. Check that the input file exists
# --------------------------------------------------

if not input_file.exists():
    raise FileNotFoundError(
        f"Input file not found: {input_file}"
    )


# --------------------------------------------------
# 3. Load the validation dataset
# --------------------------------------------------

data = pd.read_csv(input_file)

print("\nDataset loaded successfully.")
print("Number of candidates:", len(data))
print("Number of columns:", len(data.columns))


# --------------------------------------------------
# 4. Check required columns
# --------------------------------------------------

required_columns = [
    "candidate_id",
    "final_rank",
    "coverage_eligible",
    "mean_ndwi",
    "mean_mndwi",
    "permanent_water_pct",
    "built_up_pct",
    "tree_cover_pct",
    "grassland_pct",
    "worldcover_point_class",
]

missing_columns = [
    column for column in required_columns
    if column not in data.columns
]

if missing_columns:
    raise ValueError(
        "The following required columns are missing: "
        + ", ".join(missing_columns)
    )


# --------------------------------------------------
# 5. Prepare comparison table
# --------------------------------------------------

comparison = data[required_columns].copy()

numeric_columns = [
    "final_rank",
    "mean_ndwi",
    "mean_mndwi",
    "permanent_water_pct",
    "built_up_pct",
    "tree_cover_pct",
    "grassland_pct",
    "worldcover_point_class",
]

for column in numeric_columns:
    comparison[column] = pd.to_numeric(
        comparison[column],
        errors="coerce"
    )

comparison = comparison.sort_values(
    by="final_rank",
    na_position="last"
)


# --------------------------------------------------
# 6. Add descriptive observations
# --------------------------------------------------

comparison["ndwi_positive"] = (
    comparison["mean_ndwi"] > 0
)

comparison["mndwi_positive"] = (
    comparison["mean_mndwi"] > 0
)

comparison["water_dominant_buffer"] = (
    comparison["permanent_water_pct"] > 50
)

comparison["built_up_dominant_buffer"] = (
    comparison["built_up_pct"] > 50
)


# --------------------------------------------------
# 7. Save comparison CSV
# --------------------------------------------------

comparison.to_csv(
    output_file,
    index=False
)


# --------------------------------------------------
# 8. Create a descriptive analysis report
# --------------------------------------------------

report_lines = [
    "LUSAKA DISTRICT: WORLD COVER AND SENTINEL-2",
    "CANDIDATE COMPARISON",
    "=" * 55,
    "",
    f"Candidates analysed: {len(comparison)}",
    "",
    "PURPOSE",
    "This analysis compares Sentinel-2 water indicators",
    "with WorldCover land-cover information around the",
    "candidate locations.",
    "",
    "IMPORTANT LIMITATIONS",
    "- WorldCover represents land cover for 2021.",
    "- Sentinel-2 observations are from 2026.",
    "- WorldCover land-cover classes do not confirm",
    "  mosquito breeding activity.",
    "- A point-level class result is not independent",
    "  field validation.",
    "- Only six candidates are included, so the results",
    "  are descriptive and not statistically conclusive.",
    "",
    "CANDIDATE COMPARISON",
    "-" * 55,
]

for _, row in comparison.iterrows():
    report_lines.extend([
        "",
        f"Candidate: {row['candidate_id']}",
        f"Final rank: {row['final_rank']}",
        f"Coverage eligible: {row['coverage_eligible']}",
        f"Mean NDWI: {row['mean_ndwi']:.4f}",
        f"Mean MNDWI: {row['mean_mndwi']:.4f}",
        (
            "Permanent water in buffer: "
            f"{row['permanent_water_pct']:.2f}%"
        ),
        (
            "Built-up area in buffer: "
            f"{row['built_up_pct']:.2f}%"
        ),
        (
            "Tree cover in buffer: "
            f"{row['tree_cover_pct']:.2f}%"
        ),
        (
            "Grassland in buffer: "
            f"{row['grassland_pct']:.2f}%"
        ),
        (
            "WorldCover point class: "
            f"{row['worldcover_point_class']}"
        ),
    ])

report_lines.extend([
    "",
    "=" * 55,
    "INTERPRETATION",
    "",
    "Positive NDWI and MNDWI values indicate that the",
    "candidate has positive values for these water indices.",
    "They do not independently prove the presence of a",
    "mosquito breeding site.",
    "",
    "A high permanent-water percentage describes the",
    "WorldCover class distribution within the buffer.",
    "It should not be interpreted as proof that the water",
    "is stagnant or suitable for mosquito breeding.",
    "",
    "The existing coverage-aware candidate rankings have",
    "not been changed by this analysis.",
])

report_file.write_text(
    "\n".join(report_lines),
    encoding="utf-8"
)


# --------------------------------------------------
# 9. Display results
# --------------------------------------------------

print("\nCOMPARISON TABLE")
print(
    comparison[
        [
            "candidate_id",
            "final_rank",
            "coverage_eligible",
            "mean_ndwi",
            "mean_mndwi",
            "permanent_water_pct",
            "built_up_pct",
        ]
    ].to_string(index=False)
)

print("\nAnalysis completed successfully.")

print("\nFiles created:")
print(output_file)
print(report_file)