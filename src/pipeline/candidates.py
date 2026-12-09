from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from scipy import ndimage
from pyproj import CRS, Transformer


def extract_candidates(
    persistence_path,
    output_csv,
    district_slug,
):
    """
    Extract connected potential-water candidate areas
    and calculate their temporal persistence statistics.
    """

    if not district_slug or not district_slug.strip():
        raise ValueError("A district identifier is required.")

    district_slug = district_slug.strip().upper()

    with rasterio.open(persistence_path) as src:
        if src.count != 3:
            raise ValueError(
                "Persistence raster must contain exactly 3 bands."
            )

        if src.descriptions != (
            "Water_Observation_Count",
            "Valid_Observation_Count",
            "Persistence_Percentage",
        ):
            raise ValueError("Unexpected persistence band descriptions.")

        crs = CRS.from_user_input(src.crs)

        if not crs.is_projected:
            raise ValueError(
                "Candidate area calculations require a projected CRS."
            )

        units = [
            axis.unit_name.lower()
            for axis in crs.axis_info[:2]
        ]

        if not all("metre" in unit or "meter" in unit for unit in units):
            raise ValueError(
                "Candidate area calculations require metre-based units."
            )

        water_count = src.read(1)
        valid_count = src.read(2)
        persistence = src.read(3)
        valid_mask = src.dataset_mask() > 0

        if not np.all(water_count[valid_mask] <= valid_count[valid_mask]):
            raise ValueError("Water counts exceed valid observation counts.")

        if not np.all((valid_count[valid_mask] >= 1) &
                      (valid_count[valid_mask] <= 3)):
            raise ValueError("Invalid observation counts detected.")

        candidate_mask = valid_mask & (water_count > 0)

        structure = np.ones((3, 3), dtype=np.uint8)

        labels, number_of_candidates = ndimage.label(
            candidate_mask,
            structure=structure,
        )

        if number_of_candidates == 0:
            raise ValueError(
                "No potential-water candidate areas were identified."
            )

        pixel_area = abs(
            src.transform.a * src.transform.e
            - src.transform.b * src.transform.d
        )

        transformer = Transformer.from_crs(
            src.crs,
            "EPSG:4326",
            always_xy=True,
        )

        records = []

        for label_id in range(1, number_of_candidates + 1):
            component = labels == label_id

            rows, cols = np.where(component)
            pixel_count = len(rows)

            row_centre = rows.mean()
            col_centre = cols.mean()

            easting, northing = rasterio.transform.xy(
                src.transform,
                row_centre,
                col_centre,
                offset="center",
            )

            longitude, latitude = transformer.transform(
                easting,
                northing,
            )

            component_water = water_count[component]
            component_valid = valid_count[component]

            total_water_observations = int(
                component_water.sum()
            )

            total_valid_observations = int(
                component_valid.sum()
            )

            persistence_pct = (
                total_water_observations
                / total_valid_observations
            ) * 100.0

            observation_coverage_pct = (
                total_valid_observations
                / (pixel_count * 3)
            ) * 100.0

            repeated_detection_pixels = int(
                np.count_nonzero(component_water >= 2)
            )

            repeated_detection_pct = (
                repeated_detection_pixels / pixel_count
            ) * 100.0

            all_three_dates_pixels = int(
                np.count_nonzero(component_water == 3)
            )

            all_three_dates_pct = (
                all_three_dates_pixels / pixel_count
            ) * 100.0

            area_m2 = pixel_count * pixel_area

            if (
                repeated_detection_pct >= 50
                and observation_coverage_pct >= 90
                and (area_m2 / 10000) >= 0.10
            ):
                screening_category = "Higher screening priority"

            elif repeated_detection_pct > 0:
                screening_category = "Further investigation"

            else:
                screening_category = "Limited temporal evidence"                                                            records.append({
                "pixel_count": pixel_count,
                "area_m2": round(area_m2, 2),
                "area_hectares": round(area_m2 / 10000, 5),
                "easting_m": round(easting, 2),
                "northing_m": round(northing, 2),
                "longitude": round(longitude, 7),
                "latitude": round(latitude, 7),
                "water_observations": total_water_observations,
                "valid_observations": total_valid_observations,
                "persistence_pct": round(persistence_pct, 2),
                "observation_coverage_pct": round(
                    observation_coverage_pct, 2
                ),
                "repeated_detection_pixels": repeated_detection_pixels,
                "repeated_detection_pct": round(
                    repeated_detection_pct, 2
                ),
                "all_three_dates_pixels": all_three_dates_pixels,
                "all_three_dates_pct": round(
                    all_three_dates_pct, 2
                ),
                "screening_category": screening_category,
                "pixels_detected_once": int(
                    np.count_nonzero(component_water == 1)
                ),
                "pixels_detected_twice": int(
                    np.count_nonzero(component_water == 2)
                ),
                "pixels_detected_three_times": int(
                    np.count_nonzero(component_water == 3)
                ),
                "_first_row": int(rows.min()),
                "_first_col": int(cols.min()),
            })

    df = pd.DataFrame(records)

    df = df.sort_values(
        ["pixel_count", "_first_row", "_first_col"],
        ascending=[False, True, True],
    ).reset_index(drop=True)

    df.insert(
        0,
        "candidate_id",
        [
            f"{district_slug}_{i:05d}"
            for i in range(1, len(df) + 1)
        ],
    )

    df.insert(1, "district_name", district_slug.title())

    df = df.drop(columns=["_first_row", "_first_col"])

    output_csv = Path(output_csv)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_csv, index=False)

    return {
        "district": district_slug,
        "candidate_count": len(df),
        "output": str(output_csv),
        "total_candidate_area_hectares": round(
            float(df["area_hectares"].sum()), 5
        ),
    }
