import rasterio
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from rasterio.windows import Window
from scipy import ndimage

PATCH_ID = "C2_00497"

CANDIDATE_CSV = (
    "data/processed/water_candidates/"
    "lusaka_candidate_patches_20261114.csv"
)

CLASSIFIED_RASTER = (
    "data/processed/water_candidates/"
    "lusaka_water_candidates_20261114.tif"
)

SENTINEL_RASTER = (
    "data/processed/sentinel2/"
    "lusaka_sentinel2_20261114_processed.tif"
)

OUTPUT_IMAGE = (
    "data/processed/water_candidates/"
    f"candidate_{PATCH_ID}_satellite_inspection.png"
)

print("Loading candidate information...")

df = pd.read_csv(CANDIDATE_CSV)
candidate = df[df["patch_id"] == PATCH_ID]

if candidate.empty:
    raise ValueError(f"Candidate {PATCH_ID} not found.")

candidate = candidate.iloc[0]

print("Opening classified candidate raster...")

with rasterio.open(CLASSIFIED_RASTER) as classified:

    classification = classified.read(1)

    candidate_mask = (
        (classification == 2)
        & (classified.read_masks(1) > 0)
    )

    labels, number_of_patches = ndimage.label(
        candidate_mask,
        structure=np.ones((3, 3), dtype=np.uint8)
    )

    component_number = int(PATCH_ID.split("_")[1])

    if component_number > number_of_patches:
        raise ValueError("Candidate component not found.")

    patch_mask = labels == component_number

    if not patch_mask.any():
        raise ValueError("Candidate patch is empty.")

    with rasterio.open(SENTINEL_RASTER) as src:

        row, col = src.index(
            candidate["easting_m"],
            candidate["northing_m"]
        )

        # Extract approximately 1 km around the candidate.
        half_size = 50

        row_start = max(0, row - half_size)
        col_start = max(0, col - half_size)

        height = min(
            2 * half_size,
            src.height - row_start
        )

        width = min(
            2 * half_size,
            src.width - col_start
        )

        window = Window(
            col_start,
            row_start,
            width,
            height
        )

        print("Extracting satellite imagery...")

        # Bands: 1 Blue, 2 Green, 3 Red.
        blue = src.read(1, window=window)
        green = src.read(2, window=window)
        red = src.read(3, window=window)

        valid = src.read_masks(1, window=window) > 0

        # Build natural-colour RGB image.
        rgb = np.dstack([red, green, blue]).astype(
            np.float32
        )

        for band in range(3):

            values = rgb[:, :, band][valid]

            if values.size == 0:
                raise ValueError("No valid imagery in this area.")

            lower, upper = np.percentile(
                values,
                [2, 98]
            )

            if upper > lower:
                rgb[:, :, band] = np.clip(
                    (rgb[:, :, band] - lower)
                    / (upper - lower),
                    0,
                    1
                )

        rgb[~valid] = 0

        local_patch = patch_mask[
            row_start:row_start + height,
            col_start:col_start + width
        ]

        transform = src.window_transform(window)

        left = transform.c
        top = transform.f
        right = left + width * transform.a
        bottom = top + height * transform.e

        print("Creating inspection image...")

        fig, ax = plt.subplots(figsize=(10, 10))

        ax.imshow(
            rgb,
            extent=[left, right, bottom, top]
        )

        # Outline the exact candidate patch.
        if local_patch.any():
            ax.contour(
                local_patch.astype(float),
                levels=[0.5],
                colors=["yellow"],
                linewidths=1.2,
                origin="upper",
                extent=[left, right, bottom, top]
            )

        ax.set_title(
            "Sentinel-2 Natural Colour Inspection\n"
            f"Candidate {PATCH_ID} -14 November 2026"
        )

        ax.set_xlabel("Easting (metres)")
        ax.set_ylabel("Northing (metres)")

        ax.set_aspect("equal")

        plt.tight_layout()

        plt.savefig(
            OUTPUT_IMAGE,
            dpi=250,
            bbox_inches="tight"
        )

        plt.close()

print("\nSATELLITE INSPECTION IMAGE CREATED")
print("=" * 45)
print(f"Candidate: {PATCH_ID}")
print(f"Candidate pixels: {int(candidate['pixel_count'])}")
print(f"Approximate area: {candidate['area_hectares']:.2f} hectares")
print(f"Image saved to: {OUTPUT_IMAGE}")