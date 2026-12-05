import pandas as pd

INPUT_CSV = (
    "data/processed/water_candidates/"
    "lusaka_candidate_patches_20261114.csv"
)

OUTPUT_CSV = (
    "data/processed/water_candidates/"
    "lusaka_top_50_blue_candidates_20261114.csv"
)

print("Loading candidate patch records...")

df = pd.read_csv(INPUT_CSV)

# Select blue candidates only.
blue_candidates = df[
    df["class_code"] == 2
].copy()

# Sort by patch size, largest first.
priority = blue_candidates.sort_values(
    by="pixel_count",
    ascending=False
)

# Extract the 50 largest patches.
top_50 = priority.head(50).copy()

# Assign priority ranks.
top_50.insert(
    0,
    "priority_rank",
    range(1, len(top_50) + 1)
)

# Save the results.
top_50.to_csv(OUTPUT_CSV, index=False)

print("\nPRIORITY CANDIDATE EXTRACTION COMPLETED")
print("=" * 50)

print(f"Total blue patches: {len(blue_candidates):,}")
print(f"Priority patches extracted: {len(top_50)}")

print("\nTop 10 priority candidates:")

print(
    top_50[
        [
            "priority_rank",
            "patch_id",
            "pixel_count",
            "area_hectares",
            "longitude",
            "latitude"
        ]
    ].head(10).to_string(index=False)
)

print(f"\nResults saved to: {OUTPUT_CSV}")