
import os
import geopandas as gpd
import numpy as np
import rasterio

from rasterio.mask import raster_geometry_mask


# --------------------------------------------------
# 1. Define input and output files
# --------------------------------------------------

input_file = (
    "data/raw/sentinel2/"
    "lusaka_sentinel2_20261124.tif"
)

boundary_file = (
    "data/raw/lusaka_district_boundary.geojson"
)

output_dir = "data/processed/sentinel2"
os.makedirs(output_dir, exist_ok=True)

output_file = os.path.join(
    output_dir,
    "lusaka_sentinel2_20261124_processed.tif"
)


# --------------------------------------------------
# 2. Load the district boundary
# --------------------------------------------------

print("Loading Lusaka District boundary...")

gdf = gpd.read_file(boundary_file)

if gdf.empty or gdf.geometry.is_empty.any():
    raise ValueError("District boundary is empty or invalid.")

if not gdf.geometry.is_valid.all():
    raise ValueError("District boundary contains invalid geometry.")


# --------------------------------------------------
# 3. Open original Sentinel-2 imagery
# --------------------------------------------------

print("Opening Sentinel-2 imagery...")

with rasterio.open(input_file) as src:

    gdf = gdf.to_crs(src.crs)
    geometries = gdf.geometry.values

    # --------------------------------------------------
    # 4. Create district boundary mask
    # --------------------------------------------------

    print("Clipping imagery to Lusaka District...")

    outside_mask, clipped_transform, window = (
        raster_geometry_mask(
            src,
            geometries,
            crop=True,
            invert=False
        )
    )

    clipped_data = src.read(window=window)

    # --------------------------------------------------
    # 5. Apply SCL cloud and shadow masking
    # --------------------------------------------------

    print("Applying SCL cloud and shadow masking...")

    scl = clipped_data[5]

    invalid_classes = [0, 1, 3, 7, 8, 9, 10, 11]

    cloud_mask = np.isin(
        scl,
        invalid_classes
    )

    # Combine boundary and cloud masks
    invalid_mask = outside_mask | cloud_mask

    # --------------------------------------------------
    # 6. Prepare output metadata
    # --------------------------------------------------

    output_meta = src.meta.copy()

    output_meta.update({
        "driver": "GTiff",
        "height": clipped_data.shape[1],
        "width": clipped_data.shape[2],
        "transform": clipped_transform,
        "nodata": None,
        "compress": "deflate"
    })


# --------------------------------------------------
# 7. Save processed imagery and validity mask
# --------------------------------------------------

print("Saving processed imagery...")

with rasterio.open(
    output_file,
    "w",
    **output_meta
) as dst:

    dst.write(clipped_data)

    # Preserve valid zero values using a separate mask
    valid_mask = (~invalid_mask).astype("uint8") * 255
    dst.write_mask(valid_mask)

    band_names = [
        "B02_Blue",
        "B03_Green",
        "B04_Red",
        "B08_NIR",
        "B11_SWIR",
        "SCL"
    ]

    for band, name in enumerate(band_names, start=1):
        dst.set_band_description(band, name)


# --------------------------------------------------
# 8. Print preprocessing summary
# --------------------------------------------------

total_pixels = invalid_mask.size
invalid_pixels = np.count_nonzero(invalid_mask)
valid_pixels = total_pixels - invalid_pixels

print("\nPreprocessing completed successfully!")
print("Output saved to:", output_file)
print(
    "Processed dimensions:",
    clipped_data.shape[2],
    "x",
    clipped_data.shape[1]
)
print("Total pixels:", total_pixels)
print("Valid pixels:", valid_pixels)
print("Invalid pixels:", invalid_pixels)

