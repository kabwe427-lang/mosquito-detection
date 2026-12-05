
import os
import numpy as np
import rasterio
import geopandas as gpd
import matplotlib.pyplot as plt

from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch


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

boundary_file = (
    "data/raw/lusaka_district_boundary.geojson"
)

output_dir = "data/processed/water_candidates"

os.makedirs(output_dir, exist_ok=True)

raster_output = os.path.join(
    output_dir,
    "lusaka_water_candidates_20261114.tif"
)

map_output = os.path.join(
    output_dir,
    "lusaka_water_candidates_20261114.png"
)


# --------------------------------------------------
# 2. Load the district boundary
# --------------------------------------------------

print("Loading Lusaka District boundary...")

boundary = gpd.read_file(boundary_file)


# --------------------------------------------------
# 3. Load NDWI and MNDWI
# --------------------------------------------------

print("Opening NDWI and MNDWI imagery...")

with rasterio.open(ndwi_file) as ndwi_src:

    ndwi = ndwi_src.read(1)

    ndwi_mask = ndwi_src.dataset_mask() > 0

    metadata = ndwi_src.meta.copy()

    transform = ndwi_src.transform

    bounds = ndwi_src.bounds

    crs = ndwi_src.crs

    with rasterio.open(mndwi_file) as mndwi_src:

        if (
            mndwi_src.transform != transform
            or mndwi_src.crs != crs
            or mndwi_src.shape != ndwi_src.shape
        ):
            raise ValueError(
                "NDWI and MNDWI rasters are not aligned."
            )

        mndwi = mndwi_src.read(1)

        mndwi_mask = (
            mndwi_src.dataset_mask() > 0
        )


# --------------------------------------------------
# 4. Identify potential water candidates
# --------------------------------------------------

print("Classifying potential water candidates...")

valid = ndwi_mask & mndwi_mask

both_positive = (
    valid
    & (ndwi > 0)
    & (mndwi > 0)
)

either_positive = (
    valid
    & ((ndwi > 0) | (mndwi > 0))
)

single_positive = either_positive & ~both_positive


# Classification:
# 0 = Other surfaces
# 1 = Positive in one index only
# 2 = Positive in both indices
# 255 = Invalid / outside study area

classification = np.full(
    ndwi.shape,
    255,
    dtype="uint8"
)

classification[valid] = 0

classification[single_positive] = 1

classification[both_positive] = 2


# --------------------------------------------------
# 5. Save classified water-candidate raster
# --------------------------------------------------

print("Saving classified raster...")

metadata.update({
    "driver": "GTiff",
    "count": 1,
    "dtype": "uint8",
    "nodata": 255,
    "compress": "deflate"
})

with rasterio.open(
    raster_output,
    "w",
    **metadata
) as dst:

    dst.write(classification, 1)

    dst.write_mask(
        valid.astype("uint8") * 255
    )

    dst.set_band_description(
        1,
        "Potential water candidate classes"
    )

    dst.update_tags(
        classification="0=Other;1=One index positive;2=Both indices positive",
        ndwi_threshold=">0",
        mndwi_threshold=">0",
        acquisition_date="2026-11-14"
    )


# --------------------------------------------------
# 6. Calculate candidate areas
# --------------------------------------------------

pixel_area = abs(
    transform.a * transform.e
    - transform.b * transform.d
)

pixel_area_hectares = pixel_area / 10000

both_count = np.count_nonzero(both_positive)

single_count = np.count_nonzero(single_positive)

both_area = both_count * pixel_area_hectares

single_area = single_count * pixel_area_hectares


# --------------------------------------------------
# 7. Load boundary in raster CRS
# --------------------------------------------------

boundary = boundary.to_crs(crs)


# --------------------------------------------------
# 8. Create water-candidate map
# --------------------------------------------------

print("Creating water-candidate map...")

display_data = np.ma.masked_where(
    ~valid,
    classification
)

cmap = ListedColormap([
    "#eeeeee",
    "#f4a261",
    "#0077b6"
])

fig, ax = plt.subplots(figsize=(12, 10))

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
    linewidth=1.5
)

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

ax.legend(
    handles=legend_items,
    loc="lower right"
)

ax.set_title(
    "Potential Surface Water Candidates - Lusaka District\n"
    "Sentinel-2 Acquisition: 14 November 2026"
)

ax.set_xlabel("Easting (metres)")
ax.set_ylabel("Northing (metres)")

ax.set_aspect("equal")

plt.tight_layout()

plt.savefig(
    map_output,
    dpi=300,
    bbox_inches="tight"
)

plt.close()


# --------------------------------------------------
# 9. Print results
# --------------------------------------------------

print("\nWater-candidate mapping completed!")

print("Raster saved to:", raster_output)

print("Map saved to:", map_output)

print("Valid pixels:", np.count_nonzero(valid))

print("Positive in both indices:", both_count)

print("Positive in one index only:", single_count)

print(
    "Both-indices candidate area:",
    round(both_area, 2),
    "hectares"
)

print(
    "Single-index candidate area:",
    round(single_area, 2),
    "hectares"
)

