
import os
import numpy as np
import pandas as pd
import rasterio
from scipy import ndimage

NDWI_PATH = "data/processed/indices/lusaka_ndwi_20261114.tif"
MNDWI_PATH = "data/processed/indices/lusaka_mndwi_20261114.tif"

OUTPUT_DIR = "data/processed/water_candidates"

SCENARIOS = {
    "A": 0.00,
    "B": 0.05,
    "C": 0.10,
}

# Eight-neighbour connectivity
STRUCTURE = np.ones((3, 3), dtype=np.uint8)


def main():
    print("Loading NDWI and MNDWI...")

    with rasterio.open(NDWI_PATH) as ndwi_src, \
            rasterio.open(MNDWI_PATH) as mndwi_src:

        if (
            ndwi_src.shape != mndwi_src.shape
            or ndwi_src.transform != mndwi_src.transform
            or ndwi_src.crs != mndwi_src.crs
        ):
            raise ValueError("NDWI and MNDWI rasters do not match.")

        ndwi = ndwi_src.read(1)
        mndwi = mndwi_src.read(1)

        valid = (
            (ndwi_src.read_masks(1) > 0)
            & (mndwi_src.read_masks(1) > 0)
            & np.isfinite(ndwi)
            & np.isfinite(mndwi)
        )

        pixel_area_m2 = abs(
            ndwi_src.transform.a * ndwi_src.transform.e
            - ndwi_src.transform.b * ndwi_src.transform.d
        )

    print("Valid pixels:", int(valid.sum()))

    scenario_masks = {}
    scenario_labels = {}
    summary_rows = []
    inventory_rows = []

    print("\nAnalysing connected patches...")

    for scenario, threshold in SCENARIOS.items():

        candidate_mask = (
            valid
            & (ndwi > threshold)
            & (mndwi > threshold)
        )

        labels, patch_count = ndimage.label(
            candidate_mask,
            structure=STRUCTURE
        )

        scenario_masks[scenario] = candidate_mask
        scenario_labels[scenario] = labels

        sizes = np.bincount(labels.ravel())[1:]
        total_pixels = int(sizes.sum())

        if patch_count > 0:
            largest = int(sizes.max())
            median_size = float(np.median(sizes))
            mean_size = float(np.mean(sizes))
        else:
            largest = 0
            median_size = 0.0
            mean_size = 0.0

        summary_rows.append({
            "scenario": scenario,
            "threshold": threshold,
            "patch_count": int(patch_count),
            "candidate_pixels": total_pixels,
            "candidate_area_hectares": (
                total_pixels * pixel_area_m2 / 10000
            ),
            "largest_patch_pixels": largest,
            "largest_patch_hectares": (
                largest * pixel_area_m2 / 10000
            ),
            "median_patch_pixels": median_size,
            "mean_patch_pixels": mean_size,
        })

        for patch_number, pixel_count in enumerate(sizes, start=1):
            inventory_rows.append({
                "scenario": scenario,
                "threshold": threshold,
                "patch_id": f"{scenario}_{patch_number:05d}",
                "pixel_count": int(pixel_count),
                "area_hectares": (
                    pixel_count * pixel_area_m2 / 10000
                ),
            })

        print(
            f"Scenario {scenario}: "
            f"{patch_count} patches, "
            f"{total_pixels} candidate pixels, "
            f"largest patch {largest} pixels"
        )

    print("\nTracking Scenario A patches...")

    baseline_labels = scenario_labels["A"]
    baseline_sizes = np.bincount(baseline_labels.ravel())[1:]

    persistence_rows = []

    for patch_number, original_size in enumerate(
        baseline_sizes, start=1
    ):
        original_patch = baseline_labels == patch_number

        row = {
            "scenario_A_patch_id": f"A_{patch_number:05d}",
            "original_pixels": int(original_size),
            "original_area_hectares": (
                original_size * pixel_area_m2 / 10000
            ),
        }

        for scenario in ["B", "C"]:
            retained = (
                original_patch & scenario_masks[scenario]
            )

            retained_pixels = int(retained.sum())

            retained_labels, retained_patch_count = ndimage.label(
                retained,
                structure=STRUCTURE
            )

            retention = (
                retained_pixels / original_size * 100
                if original_size > 0 else 0
            )

            row[f"{scenario}_retained_pixels"] = retained_pixels
            row[f"{scenario}_retention_percent"] = retention
            row[f"{scenario}_resulting_patches"] = int(
                retained_patch_count
            )

        persistence_rows.append(row)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    summary_path = os.path.join(
        OUTPUT_DIR,
        "lusaka_patch_scenario_summary_20261114.csv"
    )

    inventory_path = os.path.join(
        OUTPUT_DIR,
        "lusaka_patch_inventory_20261114.csv"
    )

    persistence_path = os.path.join(
        OUTPUT_DIR,
        "lusaka_patch_persistence_20261114.csv"
    )

    pd.DataFrame(summary_rows).to_csv(
        summary_path, index=False
    )

    pd.DataFrame(inventory_rows).to_csv(
        inventory_path, index=False
    )

    pd.DataFrame(persistence_rows).to_csv(
        persistence_path, index=False
    )

    print("\nPATCH-LEVEL COMPARISON COMPLETED")
    print("=" * 45)
    print("Scenario summary:", summary_path)
    print("Patch inventory:", inventory_path)
    print("Patch persistence:", persistence_path)

    print("\nAll three CSV files have been saved.")


if __name__ == "__main__":
    main()

