
import os
import numpy as np
import rasterio
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from scipy import ndimage

SATELLITE_PATH = (
    "data/processed/sentinel2/"
    "lusaka_sentinel2_20261114_processed.tif"
)

NDWI_PATH = "data/processed/indices/lusaka_ndwi_20261114.tif"
MNDWI_PATH = "data/processed/indices/lusaka_mndwi_20261114.tif"

OUTPUT_PATH = (
    "data/processed/water_candidates/"
    "lusaka_stable_candidate_details_20261114.png"
)

THRESHOLD = 0.05
MARGIN = 60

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

    print("Loading Sentinel-2 satellite imagery...")

    with rasterio.open(SATELLITE_PATH) as src:

        # Band order: B02, B03, B04, B08, B11, SCL
        blue = src.read(1)
        green = src.read(2)
        red = src.read(3)

        satellite_mask = src.dataset_mask() > 0

        transform = src.transform
        crs = src.crs

    print("Preparing true-colour satellite image...")

    rgb = np.dstack((red, green, blue)).astype(np.float32)

    for band in range(3):

        values = rgb[:, :, band][satellite_mask]

        lower, upper = np.percentile(values, [2, 98])

        if upper > lower:
            rgb[:, :, band] = np.clip(
                (rgb[:, :, band] - lower) / (upper - lower),
                0,
                1
            )

    rgb[~satellite_mask] = 1.0

    print("Loading spectral indices...")

    with rasterio.open(NDWI_PATH) as ndwi_src, \
            rasterio.open(MNDWI_PATH) as mndwi_src:

        ndwi = ndwi_src.read(1)
        mndwi = mndwi_src.read(1)

        valid = (
            (ndwi_src.read_masks(1) > 0)
            & (mndwi_src.read_masks(1) > 0)
            & np.isfinite(ndwi)
            & np.isfinite(mndwi)
        )

        if (
            ndwi_src.shape != mndwi_src.shape
            or ndwi_src.transform != mndwi_src.transform
            or ndwi_src.crs != mndwi_src.crs
            or ndwi_src.shape != rgb.shape[:2]
            or ndwi_src.transform != transform
            or ndwi_src.crs != crs
        ):
            raise ValueError(
                "Satellite imagery and index rasters do not match."
            )

    print("Reconstructing candidate patches...")

    scenario_a = (
        valid
        & (ndwi > 0.00)
        & (mndwi > 0.00)
    )

    labels_a, _ = ndimage.label(
        scenario_a,
        structure=np.ones((3, 3), dtype=np.uint8)
    )

    scenario_b = (
        valid
        & (ndwi > THRESHOLD)
        & (mndwi > THRESHOLD)
    )

    print("Creating six detailed inspection panels...")

    fig, axes = plt.subplots(
        2, 3,
        figsize=(18, 12)
    )

    axes = axes.flatten()

    for i, (patch_number, candidate_id) in enumerate(
        CANDIDATES.items()
    ):

        ax = axes[i]

        original_patch = labels_a == patch_number
        retained = original_patch & scenario_b

        rows, cols = np.where(retained)

        if len(rows) == 0:
            ax.set_title(f"{candidate_id} - No retained pixels")
            ax.axis("off")
            continue

        row_min = max(0, rows.min() - MARGIN)
        row_max = min(rgb.shape[0], rows.max() + MARGIN + 1)

        col_min = max(0, cols.min() - MARGIN)
        col_max = min(rgb.shape[1], cols.max() + MARGIN + 1)

        rgb_crop = rgb[
            row_min:row_max,
            col_min:col_max
        ]

        mask_crop = retained[
            row_min:row_max,
            col_min:col_max
        ]

        component_labels, component_count = ndimage.label(
            mask_crop,
            structure=np.ones((3, 3), dtype=np.uint8)
        )

        ax.imshow(rgb_crop, interpolation="nearest")

        overlay = np.where(mask_crop, 1.0, np.nan)

        ax.imshow(
            overlay,
            cmap=ListedColormap([COLORS[i]]),
            alpha=0.75,
            interpolation="nearest"
        )

        ax.set_title(
            f"{candidate_id}\n"
            f"Retained pixels: {len(rows)} | "
            f"Components: {component_count}",
            fontsize=11
        )

        ax.set_xlabel("Image columns")
        ax.set_ylabel("Image rows")

        ax.tick_params(labelsize=8)

        print(
            f"{candidate_id}: "
            f"{len(rows)} retained pixels, "
            f"{component_count} component(s)"
        )

    fig.suptitle(
        "Detailed Inspection of Stable Water Candidates\n"
        "Sentinel-2 True Colour Imagery - 14 November 2026\n"
        "Coloured overlays: Scenario B retained pixels",
        fontsize=15
    )

    plt.tight_layout(rect=[0, 0, 1, 0.91])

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

    print("\nDETAILED CANDIDATE MAP COMPLETED")
    print("Image saved to:", OUTPUT_PATH)


if __name__ == "__main__":
    main()

