import os
import csv
import numpy as np
import rasterio

from scipy import ndimage


# --------------------------------------------------
# 1. Define input and output paths
# --------------------------------------------------

ndwi_file = (
    "data/processed/indices/"
    "lusaka_ndwi_20261114.tif"
)

mndwi_file = (
    "data/processed/indices/"
    "lusaka_mndwi_20261114.tif"
)

output_dir = "data/processed/water_candidates"

os.makedirs(output_dir, exist_ok=True)

output_csv = os.path.join(
    output_dir,
    "lusaka_threshold_comparison_20261114.csv"
)


# --------------------------------------------------
# 2. Define experimental thresholds
# --------------------------------------------------

scenarios = [
    ("A", 0.00, 0.00),
    ("B", 0.05, 0.05),
    ("C", 0.10, 0.10)
]


# --------------------------------------------------
# 3. Load NDWI and MNDWI
# --------------------------------------------------

print("Loading NDWI and MNDWI...")

with rasterio.open(ndwi_file) as src:

    ndwi = src.read(1)

    ndwi_mask = src.dataset_mask() > 0

    transform = src.transform

    crs = src.crs

with rasterio.open(mndwi_file) as src:

    if (
        src.transform != transform
        or src.crs != crs
        or src.shape != ndwi.shape
    ):
        raise ValueError(
            "NDWI and MNDWI rasters are not aligned."
        )

    mndwi = src.read(1)

    mndwi_mask = src.dataset_mask() > 0


# --------------------------------------------------
# 4. Identify valid pixels
# --------------------------------------------------

valid = (
    ndwi_mask
    & mndwi_mask
    & np.isfinite(ndwi)
    & np.isfinite(mndwi)
)

print("Valid pixels:", np.count_nonzero(valid))


# --------------------------------------------------
# 5. Define connected-patch analysis
# --------------------------------------------------

structure = np.ones((3, 3), dtype=np.uint8)

pixel_area = abs(
    transform.a * transform.e
    - transform.b * transform.d
)

pixel_area_hectares = pixel_area / 10000


# --------------------------------------------------
# 6. Compare threshold scenarios
# --------------------------------------------------

results = []

print("\nTHRESHOLD SENSITIVITY ANALYSIS")
print("=" * 85)

print(
    "Scenario | Threshold | Both-positive pixels | "
    "Single-positive pixels | Patches | Largest patch"
)

print("-" * 85)

for name, ndwi_threshold, mndwi_threshold in scenarios:

    both_positive = (
        valid
        & (ndwi > ndwi_threshold)
        & (mndwi > mndwi_threshold)
    )

    either_positive = (
        valid
        & (
            (ndwi > ndwi_threshold)
            | (mndwi > mndwi_threshold)
        )
    )

    single_positive = (
        either_positive & ~both_positive
    )

    labels, patch_count = ndimage.label(
        both_positive,
        structure=structure
    )

    if patch_count > 0:

        patch_sizes = np.bincount(
            labels.ravel()
        )[1:]

        largest_patch = int(np.max(patch_sizes))

        median_patch = float(
            np.median(patch_sizes)
        )

        patches_over_10 = int(
            np.count_nonzero(patch_sizes > 10)
        )

    else:

        largest_patch = 0

        median_patch = 0

        patches_over_10 = 0

    both_count = np.count_nonzero(
        both_positive
    )

    single_count = np.count_nonzero(
        single_positive
    )

    both_area = (
        both_count * pixel_area_hectares
    )

    results.append({
        "scenario": name,
        "ndwi_threshold": ndwi_threshold,
        "mndwi_threshold": mndwi_threshold,
        "both_positive_pixels": both_count,
        "single_positive_pixels": single_count,
        "patch_count": patch_count,
        "largest_patch_pixels": largest_patch,
        "median_patch_pixels": median_patch,
        "patches_over_10_pixels": patches_over_10,
        "both_positive_area_hectares": both_area
    })

    print(
        f"{name:^8} | "
        f"{ndwi_threshold:^9.2f} | "
        f"{both_count:^20,} | "
        f"{single_count:^22,} | "
        f"{patch_count:^7,} | "
        f"{largest_patch:,}"
    )


# --------------------------------------------------
# 7. Save comparison results
# --------------------------------------------------

print("\nSaving comparison results...")

with open(
    output_csv,
    "w",
    newline="",
    encoding="utf-8"
) as csvfile:

    fieldnames = list(results[0].keys())

    writer = csv.DictWriter(
        csvfile,
        fieldnames=fieldnames
    )

    writer.writeheader()

    writer.writerows(results)


# --------------------------------------------------
# 8. Print final summary
# --------------------------------------------------

print("\nTHRESHOLD COMPARISON COMPLETED")
print("=" * 45)

for result in results:

    print(
        f"\nScenario {result['scenario']}:"
    )

    print(
        "Both-positive pixels:",
        result["both_positive_pixels"]
    )

    print(
        "Single-positive pixels:",
        result["single_positive_pixels"]
    )

    print(
        "Connected patches:",
        result["patch_count"]
    )

    print(
        "Largest patch:",
        result["largest_patch_pixels"],
        "pixels"
    )

    print(
        "Approximate dual-index area:",
        round(
            result["both_positive_area_hectares"],
            2
        ),
        "hectares"
    )

print("\nResults saved to:", output_csv)

