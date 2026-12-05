
import os
import numpy as np
import rasterio


# --------------------------------------------------
# 1. Define input and output paths
# --------------------------------------------------

input_file = (
    "data/processed/sentinel2/"
    "lusaka_sentinel2_20261124_processed.tif"
)

output_dir = "data/processed/indices"

os.makedirs(output_dir, exist_ok=True)


# --------------------------------------------------
# 2. Open processed Sentinel-2 imagery
# --------------------------------------------------

print("Opening processed Sentinel-2 imagery...")

with rasterio.open(input_file) as src:

    # Read spectral bands
    green = src.read(2).astype("float32")
    red = src.read(3).astype("float32")
    nir = src.read(4).astype("float32")
    swir = src.read(5).astype("float32")

    # Read the existing validity mask
    valid_pixels = src.dataset_mask() > 0

    # Prepare output metadata
    output_meta = src.meta.copy()

    output_meta.update({
        "driver": "GTiff",
        "count": 1,
        "dtype": "float32",
        "nodata": None,
        "compress": "deflate"
    })


# --------------------------------------------------
# 3. Calculate NDVI
# --------------------------------------------------

print("Calculating NDVI...")

ndvi_denominator = nir + red

ndvi_valid = (
    valid_pixels
    & np.isfinite(nir)
    & np.isfinite(red)
    & (np.abs(ndvi_denominator) > 1e-6)
)

ndvi = np.zeros_like(nir, dtype="float32")

np.divide(
    nir - red,
    ndvi_denominator,
    out=ndvi,
    where=ndvi_valid
)


# --------------------------------------------------
# 4. Calculate NDWI
# --------------------------------------------------

print("Calculating NDWI...")

ndwi_denominator = green + nir

ndwi_valid = (
    valid_pixels
    & np.isfinite(green)
    & np.isfinite(nir)
    & (np.abs(ndwi_denominator) > 1e-6)
)

ndwi = np.zeros_like(green, dtype="float32")

np.divide(
    green - nir,
    ndwi_denominator,
    out=ndwi,
    where=ndwi_valid
)


# --------------------------------------------------
# 5. Calculate MNDWI
# --------------------------------------------------

print("Calculating MNDWI...")

mndwi_denominator = green + swir

mndwi_valid = (
    valid_pixels
    & np.isfinite(green)
    & np.isfinite(swir)
    & (np.abs(mndwi_denominator) > 1e-6)
)

mndwi = np.zeros_like(green, dtype="float32")

np.divide(
    green - swir,
    mndwi_denominator,
    out=mndwi,
    where=mndwi_valid
)


# --------------------------------------------------
# 6. Save the three indices separately
# --------------------------------------------------

indices = [
    ("NDVI", ndvi, ndvi_valid),
    ("NDWI", ndwi, ndwi_valid),
    ("MNDWI", mndwi, mndwi_valid)
]

for name, data, validity in indices:

    output_file = os.path.join(
        output_dir,
        f"lusaka_{name.lower()}_20261124.tif"
    )

    with rasterio.open(
        output_file,
        "w",
        **output_meta
    ) as dst:

        dst.write(data, 1)

        dst.write_mask(
            validity.astype("uint8") * 255
        )

        dst.set_band_description(1, name)

    print(f"{name} saved to: {output_file}")

    print(
        f"{name} valid pixels:",
        np.count_nonzero(validity)
    )


print("\nSpectral index calculation completed!")

