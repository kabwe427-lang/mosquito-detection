
import os
import numpy as np
import pandas as pd
import rasterio
from scipy import ndimage

NDWI_PATH = "data/processed/indices/lusaka_ndwi_20261114.tif"
MNDWI_PATH = "data/processed/indices/lusaka_mndwi_20261114.tif"
NDVI_PATH = "data/processed/indices/lusaka_ndvi_20261114.tif"

SHORTLIST_PATH = (
    "data/processed/water_candidates/"
    "lusaka_stable_candidate_shortlist_20261114.csv"
)

OUTPUT_PATH = (
    "data/processed/water_candidates/"
    "lusaka_candidate_assessment_20261114.csv"
)

THRESHOLD = 0.05

# Preliminary visual interpretations based on the six-panel inspection.
VISUAL_ASSESSMENTS = {
    "C2_00698": {
        "visual_interpretation": (
            "Large dark feature in a densely developed area; "
            "possible water, but artificial surfaces and shadows "
            "remain alternative explanations."
        ),
        "visual_confidence": "Low to moderate",
        "field_priority": "High"
    },
    "C2_00047": {
        "visual_interpretation": (
            "Dark rectangular feature among similar geometric "
            "basins; possible managed pond or water-storage feature."
        ),
        "visual_confidence": "Moderate",
        "field_priority": "High"
    },
    "C2_00730": {
        "visual_interpretation": (
            "Compact dark feature in a built-up setting; "
            "possible water, shadow or artificial surface."
        ),
        "visual_confidence": "Low to moderate",
        "field_priority": "Medium"
    },
    "C2_00374": {
        "visual_interpretation": (
            "Elongated feature among buildings and artificial "
            "surfaces; identity remains uncertain."
        ),
        "visual_confidence": "Low",
        "field_priority": "Medium"
    },
    "C2_00191": {
        "visual_interpretation": (
            "Very small dark feature; surrounding surfaces make "
            "its identity uncertain."
        ),
        "visual_confidence": "Low",
        "field_priority": "Low"
    },
    "C2_00617": {
        "visual_interpretation": (
            "Very small feature with ambiguous surrounding "
            "imagery; requires further examination."
        ),
        "visual_confidence": "Low",
        "field_priority": "Low"
    }
}


def main():

    print("Loading candidate shortlist...")

    shortlist = pd.read_csv(SHORTLIST_PATH)

    required_columns = {
        "candidate_id",
        "original_pixels",
        "B_retained_pixels",
        "B_retention_percent",
        "B_resulting_patches",
        "longitude",
        "latitude",
        "area_hectares"
    }

    missing = required_columns - set(shortlist.columns)

    if missing:
        raise ValueError(
            f"Missing shortlist columns: {sorted(missing)}"
        )

    print("Loading spectral index rasters...")

    with rasterio.open(NDVI_PATH) as ndvi_src, \
            rasterio.open(NDWI_PATH) as ndwi_src, \
            rasterio.open(MNDWI_PATH) as mndwi_src:

        rasters = [ndvi_src, ndwi_src, mndwi_src]

        for src in rasters[1:]:
            if (
                src.shape != ndvi_src.shape
                or src.transform != ndvi_src.transform
                or src.crs != ndvi_src.crs
            ):
                raise ValueError(
                    "Spectral index rasters do not match."
                )

        ndvi = ndvi_src.read(1)
        ndwi = ndwi_src.read(1)
        mndwi = mndwi_src.read(1)

        valid = (
            (ndvi_src.read_masks(1) > 0)
            & (ndwi_src.read_masks(1) > 0)
            & (mndwi_src.read_masks(1) > 0)
            & np.isfinite(ndvi)
            & np.isfinite(ndwi)
            & np.isfinite(mndwi)
        )

    print("Reconstructing Scenario A and B candidates...")

    scenario_a = (
        valid
        & (ndwi > 0.00)
        & (mndwi > 0.00)
    )

    labels_a, _ = ndimage.label(
        scenario_a,
        structure=np.ones((3, 3), dtype=np.uint8)
    )

    scenario_b = (
        valid
        & (ndwi > THRESHOLD)
        & (mndwi > THRESHOLD)
    )

    results = []

    print("Calculating candidate statistics...")

    for _, candidate in shortlist.iterrows():

        candidate_id = str(candidate["candidate_id"])

        patch_number = int(candidate_id.split("_")[1])

        original_patch = labels_a == patch_number
        retained = original_patch & scenario_b

        if not np.any(retained):
            print(f"WARNING: No retained pixels for {candidate_id}")
            continue

        mean_ndvi = float(np.mean(ndvi[retained]))
        mean_ndwi = float(np.mean(ndwi[retained]))
        mean_mndwi = float(np.mean(mndwi[retained]))

        assessment = VISUAL_ASSESSMENTS[candidate_id]

        results.append({
            "candidate_id": candidate_id,
            "longitude": candidate["longitude"],
            "latitude": candidate["latitude"],
            "original_pixels": int(candidate["original_pixels"]),
            "retained_pixels": int(retained.sum()),
            "retention_percent": candidate["B_retention_percent"],
            "resulting_components": int(
                candidate["B_resulting_patches"]
            ),
            "area_hectares": candidate["area_hectares"],
            "mean_ndvi": mean_ndvi,
            "mean_ndwi": mean_ndwi,
            "mean_mndwi": mean_mndwi,
            "visual_interpretation": (
                assessment["visual_interpretation"]
            ),
            "visual_confidence": (
                assessment["visual_confidence"]
            ),
            "field_validation_priority": (
                assessment["field_priority"]
            )
        })

        print(
            f"{candidate_id}: "
            f"NDVI={mean_ndvi:.4f}, "
            f"NDWI={mean_ndwi:.4f}, "
            f"MNDWI={mean_mndwi:.4f}"
        )

    if len(results) != len(shortlist):
        raise ValueError(
            "Not all shortlisted candidates were assessed."
        )

    assessment_df = pd.DataFrame(results)

    os.makedirs(
        os.path.dirname(OUTPUT_PATH),
        exist_ok=True
    )

    assessment_df.to_csv(
        OUTPUT_PATH,
        index=False
    )

    print("\nCANDIDATE ASSESSMENT COMPLETED")
    print("Candidates assessed:", len(assessment_df))
    print("Output saved to:", OUTPUT_PATH)

    print("\nFIELD VALIDATION PRIORITIES")

    print(
        assessment_df[
            ["candidate_id", "visual_confidence",
             "field_validation_priority"]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()

