import os

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from scipy import ndimage


# --------------------------------------------------
# 1. File paths and settings
# --------------------------------------------------

candidate_raster_path = (
    "data/processed/water_candidates/"
    "lusaka_water_candidates_20261114.tif"
)

shortlist_path = (
    "data/processed/water_candidates/"
    "lusaka_stable_candidate_shortlist_20261114.csv"
)

index_files = {
    "20261106": {
        "ndwi": "data/processed/indices/lusaka_ndwi_20261106.tif",
        "mndwi": "data/processed/indices/lusaka_mndwi_20261106.tif",
    },
    "20261114": {
        "ndwi": "data/processed/indices/lusaka_ndwi_20261114.tif",
        "mndwi": "data/processed/indices/lusaka_mndwi_20261114.tif",
    },
    "20261124": {
        "ndwi": "data/processed/indices/lusaka_ndwi_20261124.tif",
        "mndwi": "data/processed/indices/lusaka_mndwi_20261124.tif",
    },
}

threshold = 0.05

output_path = (
    "data/processed/water_candidates/"
    "lusaka_temporal_persistence_"
    "20261106_20261114_20261124.csv"
)


# --------------------------------------------------
# 2. Load baseline candidate raster
# --------------------------------------------------

print("Loading baseline candidate raster...")

with rasterio.open(candidate_raster_path) as src:
    candidate_data = src.read(1)
    candidate_profile = src.profile.copy()

    candidate_transform = src.transform
    candidate_crs = src.crs
    candidate_shape = src.shape

print("Candidate raster loaded.")


# --------------------------------------------------
# 3. Reconstruct candidate patches
# --------------------------------------------------

print("Reconstructing candidate patches...")

structure = np.ones((3, 3), dtype=np.uint8)

labels, number_of_labels = ndimage.label(
    candidate_data == 2,
    structure=structure
)

print(f"Candidate patches reconstructed: {number_of_labels}")


# --------------------------------------------------
# 4. Load stable candidate shortlist
# --------------------------------------------------

print("Loading stable candidate shortlist...")

shortlist = pd.read_csv(shortlist_path)

candidate_ids = shortlist["candidate_id"].tolist()

print(f"Candidates to analyse: {len(candidate_ids)}")


# --------------------------------------------------
# 5. Load and validate all six index rasters
# --------------------------------------------------

print("Loading and checking index rasters...")

index_data = {}

for date, files in index_files.items():

    index_data[date] = {}

    for index_name, file_path in files.items():

        with rasterio.open(file_path) as src:

            if src.shape != candidate_shape:
                raise ValueError(
                    f"Dimension mismatch: {file_path}"
                )

            if src.crs != candidate_crs:
                raise ValueError(
                    f"CRS mismatch: {file_path}"
                )

            if src.transform != candidate_transform:
                raise ValueError(
                    f"Transform mismatch: {file_path}"
                )

            index_data[date][index_name] = {
                "data": src.read(1),
                "mask": src.dataset_mask() > 0,
            }

        print(f"Validated: {file_path}")


# --------------------------------------------------
# 6. Analyse candidates across three dates
# --------------------------------------------------

print("\nAnalysing temporal persistence...")

results = []

for candidate_id in candidate_ids:

    label_number = int(candidate_id.split("_")[1])

    candidate_mask = labels == label_number

    original_pixels = int(candidate_mask.sum())

    if original_pixels == 0:
        print(f"Warning: {candidate_id} was not found.")
        continue

    result = {
        "candidate_id": candidate_id,
        "original_pixels": original_pixels,
    }

    for date in index_files:

        ndwi_info = index_data[date]["ndwi"]
        mndwi_info = index_data[date]["mndwi"]

        ndwi = ndwi_info["data"]
        mndwi = mndwi_info["data"]

        valid_mask = (
            candidate_mask
            & ndwi_info["mask"]
            & mndwi_info["mask"]
            & np.isfinite(ndwi)
            & np.isfinite(mndwi)
        )

        valid_pixels = int(valid_mask.sum())

        if valid_pixels == 0:
            result[f"{date}_valid_pixels"] = 0
            result[f"{date}_coverage_percent"] = 0.0
            result[f"{date}_mean_ndwi"] = np.nan
            result[f"{date}_mean_mndwi"] = np.nan
            result[f"{date}_ndwi_above_005_percent"] = np.nan
            result[f"{date}_mndwi_above_005_percent"] = np.nan
            result[f"{date}_both_above_005_percent"] = np.nan

            continue

        candidate_ndwi = ndwi[valid_mask]
        candidate_mndwi = mndwi[valid_mask]

        ndwi_positive = candidate_ndwi > threshold
        mndwi_positive = candidate_mndwi > threshold

        both_positive = ndwi_positive & mndwi_positive

        result[f"{date}_valid_pixels"] = valid_pixels

        result[f"{date}_coverage_percent"] = (
            valid_pixels / original_pixels
        ) * 100

        result[f"{date}_mean_ndwi"] = float(
            np.mean(candidate_ndwi)
        )

        result[f"{date}_mean_mndwi"] = float(
            np.mean(candidate_mndwi)
        )

        result[f"{date}_ndwi_above_005_percent"] = (
            np.mean(ndwi_positive) * 100
        )

        result[f"{date}_mndwi_above_005_percent"] = (
            np.mean(mndwi_positive) * 100
        )

        result[f"{date}_both_above_005_percent"] = (
            np.mean(both_positive) * 100
        )

    results.append(result)

    print(f"Completed: {candidate_id}")


# --------------------------------------------------
# 7. Save results
# --------------------------------------------------

os.makedirs(os.path.dirname(output_path), exist_ok=True)

results_df = pd.DataFrame(results)

results_df.to_csv(output_path, index=False)

print("\nTHREE-DATE TEMPORAL ANALYSIS COMPLETED")
print("=" * 55)

print(f"Candidates analysed: {len(results_df)}")
print(f"Threshold: {threshold}")
print(f"Results saved to: {output_path}")

summary_columns = [
    "candidate_id",
    "original_pixels",
    "20261106_both_above_005_percent",
    "20261114_both_above_005_percent",
    "20261124_both_above_005_percent",
]

print("\nTHREE-DATE COMPARISON")
print("=" * 75)

print(
    results_df[summary_columns].round(2).to_string(index=False)
)