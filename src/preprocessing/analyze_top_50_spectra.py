import rasterio
import numpy as np
import pandas as pd

from scipy import ndimage

CLASSIFIED_RASTER = (
    "data/processed/water_candidates/"
    "lusaka_water_candidates_20261114.tif"
)

PRIORITY_CSV = (
    "data/processed/water_candidates/"
    "lusaka_top_50_blue_candidates_20261114.csv"
)

OUTPUT_CSV = (
    "data/processed/water_candidates/"
    "lusaka_top_50_spectral_analysis_20261114.csv"
)

INDEX_FILES = {
    "NDVI": "data/processed/indices/lusaka_ndvi_20261114.tif",
    "NDWI": "data/processed/indices/lusaka_ndwi_20261114.tif",
    "MNDWI": "data/processed/indices/lusaka_mndwi_20261114.tif"
}

print("Loading the 50 priority candidates...")

priority = pd.read_csv(PRIORITY_CSV)

print("Loading classified candidate raster...")

with rasterio.open(CLASSIFIED_RASTER) as src:

    classification = src.read(1)
    valid = src.read_masks(1) > 0

    blue_mask = (classification == 2) & valid

    labels, number_of_patches = ndimage.label(
        blue_mask,
        structure=np.ones((3, 3), dtype=np.uint8)
    )

print(f"Total blue patches: {number_of_patches}")

# Load and validate all spectral-index rasters.
index_data = {}

for name, path in INDEX_FILES.items():

    print(f"Loading {name}...")

    with rasterio.open(path) as src:

        if src.shape != classification.shape:
            raise ValueError(f"{name} dimensions do not match.")

        index_data[name] = {
            "values": src.read(1),
            "valid": src.read_masks(1) > 0
        }

results = []

print("\nAnalysing priority candidates...")

for _, candidate in priority.iterrows():

    patch_id = candidate["patch_id"]

    component_number = int(patch_id.split("_")[1])

    patch_mask = labels == component_number

    if not patch_mask.any():
        print(f"Warning: {patch_id} was not found.")
        continue

    record = {
        "priority_rank": int(candidate["priority_rank"]),
        "patch_id": patch_id,
        "pixel_count": int(candidate["pixel_count"]),
        "area_hectares": candidate["area_hectares"]
    }

    for name, data in index_data.items():

        values = data["values"]
        index_valid = data["valid"]

        selected = values[
            patch_mask & index_valid & np.isfinite(values)
        ]

        if selected.size == 0:
            raise ValueError(
                f"No valid {name} values for {patch_id}."
            )

        record[f"{name}_mean"] = float(np.mean(selected))
        record[f"{name}_median"] = float(np.median(selected))
        record[f"{name}_minimum"] = float(np.min(selected))
        record[f"{name}_maximum"] = float(np.max(selected))

        if name in ["NDWI", "MNDWI"]:
            record[f"{name}_positive_percent"] = (
                np.sum(selected > 0) / selected.size * 100
            )

    results.append(record)

df = pd.DataFrame(results)

df = df.sort_values("priority_rank")

df.to_csv(OUTPUT_CSV, index=False)

print("\nCOMPARATIVE SPECTRAL ANALYSIS COMPLETED")
print("=" * 60)

print(f"Candidates analysed: {len(df)}")

print("\nFirst 10 candidates:")

columns = [
    "priority_rank",
    "patch_id",
    "area_hectares",
    "NDVI_mean",
    "NDWI_mean",
    "MNDWI_mean"
]

print(df[columns].head(10).to_string(index=False))

print(f"\nResults saved to: {OUTPUT_CSV}")