import rasterio
import numpy as np
import pandas as pd
from scipy import ndimage

PATCH_ID = "C2_00698"

CLASSIFIED_RASTER = (
    "data/processed/water_candidates/"
    "lusaka_water_candidates_20261114.tif"
)

INDEX_FILES = {
    "NDVI": "data/processed/indices/lusaka_ndvi_20261114.tif",
    "NDWI": "data/processed/indices/lusaka_ndwi_20261114.tif",
    "MNDWI": "data/processed/indices/lusaka_mndwi_20261114.tif"
}

print("Identifying candidate patch...")

with rasterio.open(CLASSIFIED_RASTER) as src:

    classification = src.read(1)

    valid = src.read_masks(1) > 0

    candidate_mask = (
        (classification == 2) & valid
    )

    labels, number_of_patches = ndimage.label(
        candidate_mask,
        structure=np.ones((3, 3), dtype=np.uint8)
    )

    component_number = int(PATCH_ID.split("_")[1])

    if component_number > number_of_patches:
        raise ValueError("Candidate patch not found.")

    patch_mask = labels == component_number

    if not patch_mask.any():
        raise ValueError("Candidate patch is empty.")

    print(f"Candidate pixels: {patch_mask.sum():,}")

print("\nANALYSING SPECTRAL INDICES")
print("=" * 55)

results = []

for index_name, file_path in INDEX_FILES.items():

    print(f"\nReading {index_name}...")

    with rasterio.open(file_path) as src:

        values = src.read(1)

        index_valid = src.read_masks(1) > 0

        if values.shape != patch_mask.shape:
            raise ValueError(
                f"{index_name} dimensions do not match."
            )

        selected = values[
            patch_mask & index_valid & np.isfinite(values)
        ]

        if selected.size == 0:
            print("No valid values found.")
            continue

        results.append({
            "index": index_name,
            "mean": np.mean(selected),
            "median": np.median(selected),
            "minimum": np.min(selected),
            "maximum": np.max(selected),
            "valid_pixels": selected.size
        })

        print(f"Mean: {np.mean(selected):.4f}")
        print(f"Median: {np.median(selected):.4f}")
        print(f"Minimum: {np.min(selected):.4f}")
        print(f"Maximum: {np.max(selected):.4f}")
        print(f"Valid pixels: {selected.size:,}")

print("\nSPECTRAL ANALYSIS COMPLETED")
print("=" * 55)

df = pd.DataFrame(results)

print(df.to_string(index=False))