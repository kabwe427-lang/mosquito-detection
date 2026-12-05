import os
import numpy as np
import rasterio
import geopandas as gpd
import matplotlib.pyplot as plt

from matplotlib.colors import ListedColormap


# --------------------------------------------------
# 1. Define paths
# --------------------------------------------------

ndwi_file = (
    "data/processed/indices/"
    "lusaka_ndwi_20261114.tif"
)

mndwi_file = (
    "data/processed/indices/"
    "lusaka_mndwi_20261114.tif"
)

boundary_file = (
    "data/raw/lusaka_district_boundary.geojson"
)

output_dir = "data/processed/water_candidates"

os.makedirs(output_dir, exist_ok=True)

output_image = os.path.join(
    output_dir,
    "lusaka_threshold_comparison_20261114.png"
)


# --------------------------------------------------
# 2. Load spectral indices
# --------------------------------------------------

print("Loading NDWI and MNDWI...")

with rasterio.open(ndwi_file) as src:

    ndwi = src.read(1)
    ndwi_mask = src.dataset_mask() > 0

    transform = src.transform
    bounds = src.bounds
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
# 3. Load district boundary
# --------------------------------------------------

print("Loading Lusaka District boundary...")

boundary = gpd.read_file(boundary_file)

boundary = boundary.to_crs(crs)


# --------------------------------------------------
# 4. Identify valid pixels
# --------------------------------------------------

valid = (
    ndwi_mask
    & mndwi_mask
    & np.isfinite(ndwi)
    & np.isfinite(mndwi)
)


# --------------------------------------------------
# 5. Define threshold scenarios
# --------------------------------------------------

scenarios = [
    ("A: Threshold 0.00", 0.00),
    ("B: Threshold 0.05", 0.05),
    ("C: Threshold 0.10", 0.10)
]


# --------------------------------------------------
# 6. Create comparison maps
# --------------------------------------------------

print("Creating threshold comparison maps...")

fig, axes = plt.subplots(
    1, 3,
    figsize=(21, 9)
)

cmap = ListedColormap([
    "#eeeeee",
    "#f4a261",
    "#0077b6"
])

for ax, (title, threshold) in zip(
    axes, scenarios
):

    both_positive = (
        valid
        & (ndwi > threshold)
        & (mndwi > threshold)
    )

    either_positive = (
        valid
        & (
            (ndwi > threshold)
            | (mndwi > threshold)
        )
    )

    single_positive = (
        either_positive
        & ~both_positive
    )

    classification = np.full(
        ndwi.shape,
        255,
        dtype="uint8"
    )

    classification[valid] = 0

    classification[single_positive] = 1

    classification[both_positive] = 2

    display_data = np.ma.masked_where(
        ~valid,
        classification
    )

    both_count = np.count_nonzero(
        both_positive
    )

    ax.imshow(
        display_data,
        cmap=cmap,
        vmin=0,
        vmax=2,
        extent=[
            bounds.left,
            bounds.right,
            bounds.bottom,
            bounds.top
        ],
        interpolation="nearest"
    )

    boundary.boundary.plot(
        ax=ax,
        color="black",
        linewidth=1
    )

    ax.set_title(
        f"{title}\n"
        f"Both-positive pixels: {both_count:,}"
    )

    ax.set_xlabel("Easting (metres)")

    ax.set_ylabel("Northing (metres)")

    ax.set_aspect("equal")


# --------------------------------------------------
# 7. Add common legend
# --------------------------------------------------

from matplotlib.patches import Patch

legend_items = [
    Patch(
        facecolor="#eeeeee",
        label="Other surfaces"
    ),
    Patch(
        facecolor="#f4a261",
        label="Positive in one index only"
    ),
    Patch(
        facecolor="#0077b6",
        label="Positive in both indices"
    )
]

fig.legend(
    handles=legend_items,
    loc="lower center",
    ncol=3
)

fig.suptitle(
    "Water-Candidate Threshold Comparison - Lusaka District\n"
    "Sentinel-2 Acquisition: 14 November 2026",
    fontsize=15
)

plt.tight_layout(rect=[0, 0.08, 1, 0.91])


# --------------------------------------------------
# 8. Save comparison image
# --------------------------------------------------

plt.savefig(
    output_image,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nTHRESHOLD MAP COMPARISON COMPLETED")

print("Image saved to:", output_image)