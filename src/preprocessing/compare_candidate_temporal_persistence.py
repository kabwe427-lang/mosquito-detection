
import os
import numpy as np
import pandas as pd
import rasterio
from scipy import ndimage


# --------------------------------------------------
# 1. Define input and output files
# --------------------------------------------------

candidate_raster = (
    "data/processed/water_candidates/"
    "lusaka_water_candidates_20261114.tif"
)

shortlist_file = (
    "data/processed/water_candidates/"
    "lusaka_stable_candidate_shortlist_20261114.csv"
)

index_files = {
    "20261106": {
        "NDWI": "data/processed/indices/lusaka_ndwi_20261106.tif",
        "MNDWI": "data/processed/indices/lusaka_mndwi_20261106.tif"
    },
    "20261114": {
        "NDWI": "data/processed/indices/lusaka_ndwi_20261114.tif",
        "MNDWI": "data/processed/indices/lusaka_mndwi_20261114.tif"
    }
}

output_file = (
    "data/processed/water_candidates/"
    "lusaka_temporal_persistence_20261106_20261114.csv"
)

THRESHOLD = 0.05


# --------------------------------------------------
# 2. Load original candidate information
# --------------------------------------------------

print("Loading shortlisted candidates...")

shortlist = pd.read_csv(shortlist_file)

candidate_ids = shortlist["candidate_id"].tolist()

print("Candidates:", len(candidate_ids))


# --------------------------------------------------
# 3. Reconstruct original class-2 patches
# --------------------------------------------------

print("\nReconstructing original candidate patches...")

structure = np.ones((3, 3), dtype=np.uint8)

with rasterio.open(candidate_raster) as src:

    candidate_data = src.read(1)

    candidate_valid = src.read_masks(1) > 0

    candidate_mask = (
        (candidate_data == 2)
        & candidate_valid
    )

    labels, number_of_patches = ndimage.label(
        candidate_mask,
        structure=structure
    )

    reference_profile = (
        src.width,
        src.height,
        src.crs,
        src.transform
    )

print("Total class-2 patches:", number_of_patches)


# --------------------------------------------------
# 4. Load spectral indices for both dates
# --------------------------------------------------

print("\nLoading spectral index rasters...")

index_data = {}

for date, paths in index_files.items():

    index_data[date] = {}

    for index_name, path in paths.items():

        with rasterio.open(path) as src:

            current_profile = (
                src.width,
                src.height,
                src.crs,
                src.transform
            )

            if current_profile != reference_profile:
                raise ValueError(
                    f"Spatial mismatch: {path}"
                )

            index_data[date][index_name] = {
                "data": src.read(1).astype("float32"),
                "valid": src.read_masks(1) > 0
            }

print("All four index rasters loaded and aligned.")


# --------------------------------------------------
# 5. Compare the six original candidate patches
# --------------------------------------------------

print("\nComparing candidate persistence...")

records = []

for candidate_id in candidate_ids:

    # Candidate IDs follow the original class-2
    # connected-component numbering.
    patch_number = int(candidate_id.split("_")[1])

    patch_mask = labels == patch_number

    original_pixels = int(
        np.count_nonzero(patch_mask)
    )

    if original_pixels == 0:
        raise ValueError(
            f"Candidate patch not found: {candidate_id}"
        )

    record = {
        "candidate_id": candidate_id,
        "original_pixels": original_pixels
    }

    for date in ["20261106", "20261114"]:

        ndwi_info = index_data[date]["NDWI"]
        mndwi_info = index_data[date]["MNDWI"]

        ndwi = ndwi_info["data"]
        mndwi = mndwi_info["data"]

        valid = (
            patch_mask
            & ndwi_info["valid"]
            & mndwi_info["valid"]
            & np.isfinite(ndwi)
            & np.isfinite(mndwi)
        )

        valid_pixels = int(
            np.count_nonzero(valid)
        )

        coverage = (
            valid_pixels / original_pixels * 100
        )

        prefix = date

        record[f"{prefix}_valid_pixels"] = valid_pixels

        record[f"{prefix}_coverage_percent"] = round(
            coverage, 2
        )

        if valid_pixels == 0:

            record[f"{prefix}_mean_NDWI"] = np.nan
            record[f"{prefix}_mean_MNDWI"] = np.nan
            record[f"{prefix}_NDWI_above_005_percent"] = np.nan
            record[f"{prefix}_MNDWI_above_005_percent"] = np.nan
            record[f"{prefix}_both_above_005_percent"] = np.nan

            continue

        patch_ndwi = ndwi[valid]
        patch_mndwi = mndwi[valid]

        record[f"{prefix}_mean_NDWI"] = round(
            float(np.mean(patch_ndwi)), 4
        )

        record[f"{prefix}_mean_MNDWI"] = round(
            float(np.mean(patch_mndwi)), 4
        )

        ndwi_positive = patch_ndwi > THRESHOLD
        mndwi_positive = patch_mndwi > THRESHOLD

        record[f"{prefix}_NDWI_above_005_percent"] = round(
            float(np.mean(ndwi_positive) * 100), 2
        )

        record[f"{prefix}_MNDWI_above_005_percent"] = round(
            float(np.mean(mndwi_positive) * 100), 2
        )

        both_positive = (
            ndwi_positive & mndwi_positive
        )

        record[f"{prefix}_both_above_005_percent"] = round(
            float(np.mean(both_positive) * 100), 2
        )

    records.append(record)

    print(
        f"Completed {candidate_id}: "
        f"{original_pixels} original pixels"
    )


# --------------------------------------------------
# 6. Save temporal comparison results
# --------------------------------------------------

results = pd.DataFrame(records)

os.makedirs(
    os.path.dirname(output_file),
    exist_ok=True
)

results.to_csv(
    output_file,
    index=False
)


# --------------------------------------------------
# 7. Print summary
# --------------------------------------------------

print("\nTEMPORAL PERSISTENCE ANALYSIS COMPLETED")
print("=" * 60)

print("Candidates analysed:", len(results))
print("Threshold:", THRESHOLD)

print("\nComparison results:")

display_columns = [
    "candidate_id",
    "original_pixels",
    "20261106_both_above_005_percent",
    "20261114_both_above_005_percent"
]

print(
    results[display_columns].to_string(index=False)
)

print("\nFull results saved to:")
print(output_file)

