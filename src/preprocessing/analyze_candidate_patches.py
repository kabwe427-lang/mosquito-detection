import rasterio
import numpy as np
from scipy import ndimage

INPUT_RASTER = (
    "data/processed/water_candidates/"
    "lusaka_water_candidates_20261114.tif"
)

# Analyse blue and orange candidate classes separately.
CLASSES = {
    1: "Positive in one index only (orange)",
    2: "Positive in both indices (blue)"
}

# Eight-neighbour connectivity includes diagonal neighbours.
structure = np.ones((3, 3), dtype=np.uint8)

with rasterio.open(INPUT_RASTER) as src:
    data = src.read(1)
    valid_mask = src.read_masks(1) > 0

    pixel_area = abs(
        src.transform.a * src.transform.e
        - src.transform.b * src.transform.d
    )

print("\nWATER-CANDIDATE PATCH ANALYSIS")
print("=" * 55)
print(f"Approximate pixel area: {pixel_area:.2f} square metres")

for class_value, class_name in CLASSES.items():

    candidate_mask = (
        (data == class_value) & valid_mask
    )

    labels, number_of_patches = ndimage.label(
        candidate_mask,
        structure=structure
    )

    patch_sizes = np.bincount(labels.ravel())[1:]

    print(f"\n{class_name}")
    print("-" * 55)
    print(f"Total candidate pixels: {candidate_mask.sum():,}")
    print(f"Connected patches: {number_of_patches:,}")

    if number_of_patches == 0:
        print("No patches found.")
        continue

    categories = [
        ("1 pixel", patch_sizes == 1),
        ("2 pixels", patch_sizes == 2),
        ("3-5 pixels", (patch_sizes >= 3) & (patch_sizes <= 5)),
        ("6-10 pixels", (patch_sizes >= 6) & (patch_sizes <= 10)),
        ("More than 10 pixels", patch_sizes > 10)
    ]

    print("\nPatch size distribution:")

    for name, condition in categories:
        count = np.sum(condition)
        pixels = np.sum(patch_sizes[condition])

        print(
            f"{name}: {count:,} patches, "
            f"{pixels:,} pixels"
        )

    print("\nTen largest patches (pixels):")
    largest = np.sort(patch_sizes)[::-1][:10]
    print(largest.tolist())

print("\nPatch analysis completed successfully.")