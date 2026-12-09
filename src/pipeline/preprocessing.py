from pathlib import Path

import numpy as np
import rasterio
from rasterio.mask import raster_geometry_mask

from src.pipeline.validation import (
    ACCEPTED_SCL_CLASSES,
    validate_boundary,
)


def preprocess_image(image_path, boundary_path, output_path):
    """
    Crop one Sentinel-2 image to a district boundary
    and create a valid-pixel mask.
    """

    image_path = Path(image_path)
    output_path = Path(output_path)

    boundary = validate_boundary(boundary_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with rasterio.open(image_path) as src:

        projected_boundary = boundary.to_crs(src.crs)

        geometries = [
            geometry.__geo_interface__
            for geometry in projected_boundary.geometry
        ]

        outside_mask, transform, window = raster_geometry_mask(
            src,
            geometries,
            crop=True,
            invert=False,
        )

        data = src.read(window=window)

        # Identify pixels inside the district.
        inside = ~outside_mask

        # Read the Scene Classification Layer.
        scl = data[5]

        # Exclude unsuitable SCL classes.
        accepted_scl = np.isin(
            scl,
            list(ACCEPTED_SCL_CLASSES),
        )

        # Require finite values in all spectral bands.
        finite_bands = np.isfinite(
            data[:5]
        ).all(axis=0)

        # Combine all validity conditions.
        valid_mask = (
            inside
            & accepted_scl
            & finite_bands
        )

        if not valid_mask.any():
            raise ValueError(
                f"No usable pixels remain in {image_path.name}."
            )

        # Preserve source values but mark invalid pixels.
        processed = data.astype(np.float32, copy=True)

        processed[:, ~valid_mask] = 0

        metadata = src.meta.copy()

        metadata.update(
            {
                "driver": "GTiff",
                "height": processed.shape[1],
                "width": processed.shape[2],
                "transform": transform,
                "count": 6,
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

            dst.write(processed)

            # Store validity separately from pixel values.
            dst.write_mask(
                valid_mask.astype(np.uint8) * 255
            )

            for index, description in enumerate(
                src.descriptions,
                start=1,
            ):
                dst.set_band_description(
                    index,
                    description,
                )

            dst.update_tags(
                source_image=image_path.name,
                processing="District crop and SCL masking",
                valid_scl_classes="2,4,5,6",
            )

    return {
        "input": image_path.name,
        "output": str(output_path),
        "width": processed.shape[2],
        "height": processed.shape[1],
        "total_pixels": int(valid_mask.size),
        "valid_pixels": int(valid_mask.sum()),
        "valid_percentage": float(
            valid_mask.mean() * 100
        ),
    }