from pathlib import Path

import numpy as np
import rasterio


def calculate_temporal_persistence(water_paths, output_path):
    """
    Compare potential-water classifications across three dates.

    Output bands:
        1. Number of valid water observations
        2. Number of valid observations
        3. Persistence percentage
    """

    if len(water_paths) != 3:
        raise ValueError("Exactly three water rasters are required.")

    water_arrays = []
    valid_arrays = []
    reference_grid = None
    reference_profile = None

    for path in water_paths:
        path = Path(path)

        if not path.exists():
            raise FileNotFoundError(f"Water raster not found: {path}")

        with rasterio.open(path) as src:
            grid = (
                src.width,
                src.height,
                src.crs,
                src.transform,
            )

            if reference_grid is None:
                reference_grid = grid
                reference_profile = src.profile.copy()
            elif grid != reference_grid:
                raise ValueError(
                    f"Water raster is not aligned: {path.name}"
                )

            water = src.read(1)
            valid = src.dataset_mask() > 0

            if not np.isin(water[valid], [0, 1]).all():
                raise ValueError(
                    f"Unexpected water values in {path.name}"
                )

            water_arrays.append(water == 1)
            valid_arrays.append(valid)

    water_stack = np.stack(water_arrays)
    valid_stack = np.stack(valid_arrays)

    water_count = np.sum(
        water_stack & valid_stack,
        axis=0,
    )

    valid_count = np.sum(valid_stack, axis=0)

    persistence = np.zeros(
        valid_count.shape,
        dtype=np.float32,
    )

    observed = valid_count > 0

    persistence[observed] = (
        water_count[observed] /
        valid_count[observed]
    ) * 100.0

    output = np.stack([
        water_count.astype(np.uint8),
        valid_count.astype(np.uint8),
        np.rint(persistence).astype(np.uint8),
    ])

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    profile = reference_profile.copy()
    profile.update(
        driver="GTiff",
        count=3,
        dtype="uint8",
        compress="deflate",
        nodata=None,
    )

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(output)

        dst.write_mask(
            observed.astype(np.uint8) * 255
        )

        dst.set_band_description(
            1, "Water_Observation_Count"
        )
        dst.set_band_description(
            2, "Valid_Observation_Count"
        )
        dst.set_band_description(
            3, "Persistence_Percentage"
        )

        dst.update_tags(
            method="Three-date pixel-level temporal comparison",
            water_threshold="NDWI > 0.05 and MNDWI > 0.05",
            interpretation=(
                "Persistence measures repeated spectral water "
                "classification, not mosquito breeding activity."
            ),
        )

    return {
        "output": str(output_path),
        "pixels_with_observations": int(observed.sum()),
        "pixels_with_water_observations": int(
            np.count_nonzero(water_count > 0)
        ),
        "pixels_detected_on_all_three_dates": int(
            np.count_nonzero(water_count == 3)
        ),
    }