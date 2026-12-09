from pathlib import Path

import numpy as np
import rasterio


def calculate_indices(input_path, output_path):
    """
    Calculate NDVI, NDWI and MNDWI from a preprocessed
    six-band Sentinel-2 image.
    """

    input_path = Path(input_path)
    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with rasterio.open(input_path) as src:

        # Read the spectral bands.
        green = src.read(2).astype(np.float32)
        red = src.read(3).astype(np.float32)
        nir = src.read(4).astype(np.float32)
        swir = src.read(5).astype(np.float32)

        # Preserve the preprocessing validity mask.
        valid_mask = src.dataset_mask() > 0

        # Calculate index denominators.
        ndvi_denominator = nir + red
        ndwi_denominator = green + nir
        mndwi_denominator = green + swir

        epsilon = 1e-6

        # Exclude invalid or zero-denominator pixels.
        valid_mask &= (
            np.isfinite(green)
            & np.isfinite(red)
            & np.isfinite(nir)
            & np.isfinite(swir)
            & (green > 0)
            & (red > 0)
            & (nir > 0)
            & (swir > 0)
            & np.isfinite(ndvi_denominator)
            & np.isfinite(ndwi_denominator)
            & np.isfinite(mndwi_denominator)
            & (np.abs(ndvi_denominator) > epsilon)
            & (np.abs(ndwi_denominator) > epsilon)
            & (np.abs(mndwi_denominator) > epsilon)
        )
        if not valid_mask.any():
            raise ValueError(
                f"No valid pixels available in {input_path.name}."
            )

        # Initialise output arrays.
        ndvi = np.zeros(red.shape, dtype=np.float32)
        ndwi = np.zeros(red.shape, dtype=np.float32)
        mndwi = np.zeros(red.shape, dtype=np.float32)

        # Calculate the indices.
        ndvi[valid_mask] = (
            nir[valid_mask] - red[valid_mask]
        ) / ndvi_denominator[valid_mask]

        ndwi[valid_mask] = (
            green[valid_mask] - nir[valid_mask]
        ) / ndwi_denominator[valid_mask]

        mndwi[valid_mask] = (
            green[valid_mask] - swir[valid_mask]
        ) / mndwi_denominator[valid_mask]

        # Store all three indices in one raster.
        output_data = np.stack(
            [ndvi, ndwi, mndwi]
        )

        metadata = src.meta.copy()

        metadata.update(
            {
                "driver": "GTiff",
                "count": 3,
                "dtype": "float32",
                "compress": "deflate",
                "nodata": None,
            }
        )

        with rasterio.open(
            output_path,
            "w",
            **metadata,
        ) as dst:

            dst.write(output_data)

            dst.write_mask(
                valid_mask.astype(np.uint8) * 255
            )

            dst.set_band_description(1, "NDVI")
            dst.set_band_description(2, "NDWI")
            dst.set_band_description(3, "MNDWI")

            dst.update_tags(
                source_image=input_path.name,
                processing="Sentinel-2 spectral index calculation",
                formulas=(
                    "NDVI=(B08-B04)/(B08+B04); "
                    "NDWI=(B03-B08)/(B03+B08); "
                    "MNDWI=(B03-B11)/(B03+B11)"
                ),
            )

    return {
        "input": input_path.name,
        "output": str(output_path),
        "valid_pixels": int(valid_mask.sum()),
        "valid_percentage": float(valid_mask.mean() * 100),
        "ndvi_min": float(ndvi[valid_mask].min()),
        "ndvi_max": float(ndvi[valid_mask].max()),
        "ndwi_min": float(ndwi[valid_mask].min()),
        "ndwi_max": float(ndwi[valid_mask].max()),
        "mndwi_min": float(mndwi[valid_mask].min()),
        "mndwi_max": float(mndwi[valid_mask].max()),
    }
