
import os
import numpy as np
import rasterio
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from scipy import ndimage
from matplotlib.patches import Patch

NDWI_PATH = "data/processed/indices/lusaka_ndwi_20261114.tif"
MNDWI_PATH = "data/processed/indices/lusaka_mndwi_20261114.tif"
BOUNDARY_PATH = "data/raw/lusaka_district_boundary.geojson"

OUTPUT_PATH = (
    "data/processed/water_candidates/"
    "lusaka_stable_candidates_map_20261114.png"
)

THRESHOLD = 0.05

# Scenario A patch labels corresponding to the six shortlisted candidates
CANDIDATES = {
    698: "C2_00698",
    47: "C2_00047",
    730: "C2_00730",
    374: "C2_00374",
    191: "C2_00191",
    617: "C2_00617",
}

COLORS = [
    "#e41a1c",
    "#377eb8",
    "#4daf4a",
    "#984ea3",
    "#ff7f00",
    "#a65628",
]


def main():

    print("Loading NDWI and MNDWI...")

    with rasterio.open(NDWI_PATH) as ndwi_src, \
            rasterio.open(MNDWI_PATH) as mndwi_src:

        if (
            ndwi_src.shape != mndwi_src.shape
            or ndwi_src.transform != mndwi_src.transform
            or ndwi_src.crs != mndwi_src.crs
        ):
            raise ValueError("Index rasters do not match.")

        ndwi = ndwi_src.read(1)
        mndwi = mndwi_src.read(1)

        valid = (
            (ndwi_src.read_masks(1) > 0)
            & (mndwi_src.read_masks(1) > 0)
            & np.isfinite(ndwi)
            & np.isfinite(mndwi)
        )

        transform = ndwi_src.transform
        crs = ndwi_src.crs
        height, width = ndwi_src.shape

    print("Reconstructing Scenario A candidate patches...")

    scenario_a = (
        valid
        & (ndwi > 0.00)
        & (mndwi > 0.00)
    )

    labels_a, _ = ndimage.label(
        scenario_a,
        structure=np.ones((3, 3), dtype=np.uint8)
    )

    print("Identifying Scenario B retained pixels...")

    scenario_b = (
        valid
        & (ndwi > THRESHOLD)
        & (mndwi > THRESHOLD)
    )

    output = np.zeros((height, width), dtype=np.uint8)

    for map_code, (patch_number, candidate_id) in enumerate(
        CANDIDATES.items(), start=1
    ):

        original_patch = labels_a == patch_number

        retained = original_patch & scenario_b

        output[retained] = map_code

        print(
            f"{candidate_id}: "
            f"{int(retained.sum())} retained pixels"
        )

    print("Loading Lusaka District boundary...")

    boundary = gpd.read_file(BOUNDARY_PATH)

    if boundary.empty:
        raise ValueError("Lusaka boundary is empty.")

    boundary = boundary.to_crs(crs)

    left = transform.c
    top = transform.f
    right = left + width * transform.a
    bottom = top + height * transform.e

    extent = [left, right, bottom, top]

    cmap = ListedColormap(COLORS)
    cmap.set_bad(alpha=0)

    print("Creating spatial map...")

    fig, ax = plt.subplots(figsize=(12, 12))

    ax.imshow(
        np.ma.masked_equal(output, 0),
        extent=extent,
        origin="upper",
        cmap=cmap,
        vmin=0.5,
        vmax=6.5,
        interpolation="nearest"
    )

    boundary.boundary.plot(
        ax=ax,
        color="black",
        linewidth=1.2
    )

    legend_items = [
        Patch(
            facecolor=COLORS[i],
            label=candidate_id
        )
        for i, candidate_id in enumerate(CANDIDATES.values())
    ]

    ax.legend(
        handles=legend_items,
        title="Shortlisted candidates",
        loc="lower left",
        fontsize=9
    )

    ax.set_title(
        "Stable Water Candidates - Lusaka District\n"
        "Scenario B: NDWI > 0.05 and MNDWI > 0.05\n"
        "14 November 2026",
        fontsize=13
    )

    ax.set_xlabel("Easting (metres)")
    ax.set_ylabel("Northing (metres)")
    ax.set_aspect("equal")

    plt.tight_layout()

    os.makedirs(
        os.path.dirname(OUTPUT_PATH),
        exist_ok=True
    )

    plt.savefig(
        OUTPUT_PATH,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("\nSTABLE CANDIDATE MAP COMPLETED")
    print("Image saved to:", OUTPUT_PATH)


if __name__ == "__main__":
    main()

