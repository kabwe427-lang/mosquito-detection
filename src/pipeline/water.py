from pathlib import Path

import numpy as np
import rasterio


WATER_INDEX_THRESHOLD = 0.05


def identify_water_pixels(
    index_path,
    output_path,
    threshold=WATER_INDEX_THRESHOLD,
):
    """
    Identify potential water pixels where both NDWI
    and MNDWI exceed the specified threshold.
    """

    index_path = Path(index_path)
    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with rasterio.open(index_path) as src:

        if src.count != 3:
            raise ValueError(
                "Expected exactly three index bands."
            )

        if src.descriptions != ("NDVI", "NDWI", "MNDWI"):
            raise ValueError(
                "Unexpected spectral index band order."
            )

        ndwi = src.read(2)
        mndwi = src.read(3)

        valid_mask = src.dataset_mask() > 0

        valid_mask &= (
            np.isfinite(ndwi)
            & np.isfinite(mndwi)
        )

        if not valid_mask.any():
            raise ValueError(
                f"No valid pixels in {index_path.name}."
            )

        water_mask = (
            valid_mask
            & (ndwi > threshold)
            & (mndwi > threshold)
        )

        metadata = src.meta.copy()

        metadata.update(
            {
                "driver": "GTiff",
                "count": 1,
                "dtype": "uint8",
                "compress": "deflate",
                "nodata": None,
            }
        )

        with rasterio.open(
            output_path,
            "w",
            **metadata,
        ) as dst:

            dst.write(
                water_mask.astype(np.uint8),
                1,
            )

            dst.write_mask(
                valid_mask.astype(np.uint8) * 255
            )

            dst.set_band_description(
                1,
                "Potential water pixels",
            )

            dst.update_tags(
                source_image=index_path.name,
                ndwi_threshold=str(threshold),
                mndwi_threshold=str(threshold),
                rule="NDWI > threshold AND MNDWI > threshold",
                interpretation=(
                    "Potential water screening; "
                    "not confirmation of mosquito breeding."
                ),
            )

    return {
        "input": index_path.name,
        "output": str(output_path),
        "threshold": threshold,
        "valid_pixels": int(valid_mask.sum()),
        "potential_water_pixels": int(water_mask.sum()),
        "potential_water_percentage": float(
            water_mask.sum() / valid_mask.sum() * 100
        ),
    }