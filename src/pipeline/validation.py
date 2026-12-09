from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from shapely.geometry import box


EXPECTED_BANDS = (
    "B02_Blue",
    "B03_Green",
    "B04_Red",
    "B08_NIR",
    "B11_SWIR",
    "SCL",
)

# Classes unsuitable for spectral analysis.
INVALID_SCL_CLASSES = {0, 1, 3, 7, 8, 9, 10, 11}

# Classes retained for analysis.
ACCEPTED_SCL_CLASSES = {2, 4, 5, 6}


def validate_boundary(boundary_path):
    """Validate and load a district boundary."""

    boundary_path = Path(boundary_path)

    if not boundary_path.exists():
        raise FileNotFoundError(
            f"Boundary file not found: {boundary_path}"
        )

    boundary = gpd.read_file(boundary_path)

    if boundary.empty:
        raise ValueError("District boundary is empty.")

    if boundary.crs is None:
        raise ValueError("District boundary has no CRS.")

    if boundary.geometry.is_empty.any():
        raise ValueError("Boundary contains empty geometries.")

    if not boundary.geometry.is_valid.all():
        raise ValueError("Boundary contains invalid geometries.")

    if not boundary.geom_type.isin(
        ["Polygon", "MultiPolygon"]
    ).all():
        raise ValueError(
            "Boundary must contain polygon geometries."
        )

    return boundary


def inspect_image(image_path):
    """Inspect one Sentinel-2 image."""

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(
            f"Satellite image not found: {image_path}"
        )

    with rasterio.open(image_path) as src:

        if src.count != 6:
            raise ValueError(
                f"{image_path.name}: expected 6 bands, "
                f"found {src.count}."
            )

        if src.crs is None:
            raise ValueError(
                f"{image_path.name}: missing CRS."
            )

        if src.descriptions != EXPECTED_BANDS:
            raise ValueError(
                f"{image_path.name}: unexpected band order. "
                f"Found {src.descriptions}"
            )

        scl = src.read(6)

        if not np.isfinite(scl).all():
            raise ValueError(
                f"{image_path.name}: SCL contains non-finite values."
            )

        if not np.allclose(scl, np.round(scl)):
            raise ValueError(
                f"{image_path.name}: SCL contains non-integer values."
            )

        return {
            "name": image_path.name,
            "width": src.width,
            "height": src.height,
            "crs": src.crs,
            "transform": src.transform,
            "bounds": src.bounds,
            "pixel_size": src.res,
        }


def validate_image_coverage(image_path, boundary):
    """Check how much of the district is covered by an image."""

    with rasterio.open(image_path) as src:

        projected_boundary = boundary.to_crs(src.crs)
        geometry = projected_boundary.geometry.union_all()

        image_footprint = box(*src.bounds)

        if geometry.area <= 0:
            raise ValueError("District boundary has zero area.")

        coverage = (
            geometry.intersection(image_footprint).area
            / geometry.area
        )

        return float(min(coverage, 1.0))


def validate_inputs(image_paths, boundary_path):
    """Validate three Sentinel-2 images and one district boundary."""

    if len(image_paths) != 3:
        raise ValueError(
            "Exactly three Sentinel-2 images are required."
        )

    boundary = validate_boundary(boundary_path)

    inspections = [
        inspect_image(path)
        for path in image_paths
    ]

    # Confirm that all images use the same spatial grid.
    reference = inspections[0]

    for image in inspections[1:]:

        if image["width"] != reference["width"]:
            raise ValueError("Image widths do not match.")

        if image["height"] != reference["height"]:
            raise ValueError("Image heights do not match.")

        if image["crs"] != reference["crs"]:
            raise ValueError("Image coordinate systems do not match.")

        if image["transform"] != reference["transform"]:
            raise ValueError("Image spatial grids do not match.")

    coverage_results = {}

    for path in image_paths:

        coverage = validate_image_coverage(
            path,
            boundary,
        )

        coverage_results[Path(path).name] = coverage

        if coverage < 0.99:
            raise ValueError(
                f"{Path(path).name} covers only "
                f"{coverage:.2%} of the district."
            )

    return {
        "status": "VALID",
        "image_count": len(image_paths),
        "district_features": len(boundary),
        "crs": str(reference["crs"]),
        "dimensions": (
            reference["width"],
            reference["height"],
        ),
        "coverage": coverage_results,
    }
