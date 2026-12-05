import rasterio
import numpy as np
import pandas as pd
from scipy import ndimage
from pyproj import Transformer

INPUT_RASTER = (
    "data/processed/water_candidates/"
    "lusaka_water_candidates_20261114.tif"
)

OUTPUT_CSV = (
    "data/processed/water_candidates/"
    "lusaka_candidate_patches_20261114.csv"
)

CLASSES = {
    1: "Positive in one index only (orange)",
    2: "Positive in both indices (blue)"
}

structure = np.ones((3, 3), dtype=np.uint8)

records = []

with rasterio.open(INPUT_RASTER) as src:

    data = src.read(1)
    valid_mask = src.read_masks(1) > 0

    pixel_area = abs(
        src.transform.a * src.transform.e
        - src.transform.b * src.transform.d
    )

    transformer = Transformer.from_crs(
        src.crs,
        "EPSG:4326",
        always_xy=True
    )

    for class_value, class_name in CLASSES.items():

        candidate_mask = (
            (data == class_value) & valid_mask
        )

        labels, number_of_patches = ndimage.label(
            candidate_mask,
            structure=structure
        )

        if number_of_patches == 0:
            continue

        patch_sizes = np.bincount(labels.ravel())[1:]

        centres = ndimage.center_of_mass(
            candidate_mask,
            labels,
            np.arange(1, number_of_patches + 1)
        )

        for i, (size, centre) in enumerate(
            zip(patch_sizes, centres),
            start=1
        ):

            row, col = centre

            easting, northing = rasterio.transform.xy(
                src.transform,
                row,
                col,
                offset="center"
            )

            longitude, latitude = transformer.transform(
                easting,
                northing
            )

            area_m2 = size * pixel_area

            records.append({
                "patch_id": f"C{class_value}_{i:05d}",
                "class_code": class_value,
                "candidate_type": class_name,
                "pixel_count": int(size),
                "area_m2": round(area_m2, 2),
                "area_hectares": round(area_m2 / 10000, 5),
                "easting_m": round(easting, 2),
                "northing_m": round(northing, 2),
                "longitude": round(longitude, 7),
                "latitude": round(latitude, 7)
            })

df = pd.DataFrame(records)

df = df.sort_values(
    ["class_code", "pixel_count"],
    ascending=[True, False]
)

df.to_csv(OUTPUT_CSV, index=False)

print("\nCANDIDATE PATCH EXPORT COMPLETED")
print("=" * 50)
print(f"Total patches exported: {len(df):,}")
print(f"CSV saved to: {OUTPUT_CSV}")

print("\nLargest 10 candidate patches:")
print(
    df[
        ["patch_id", "candidate_type",
         "pixel_count", "area_hectares"]
    ].head(10).to_string(index=False)
)