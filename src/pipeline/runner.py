from datetime import datetime
from pathlib import Path
import re

from src.pipeline.validation import validate_inputs
from src.pipeline.preprocessing import preprocess_image
from src.pipeline.indices import calculate_indices
from src.pipeline.water import identify_water_pixels
from src.pipeline.persistence import calculate_temporal_persistence
from src.pipeline.candidates import extract_candidates


def run_district_pipeline(
    district_name,
    boundary_path,
    image_paths,
    output_root="data/processed/districts",
    run_id=None,
):
    """
    Run the complete three-date Sentinel-2 screening workflow
    for one district.
    """

    if not district_name or not district_name.strip():
        raise ValueError("A district name is required.")

    image_paths = [Path(path) for path in image_paths]
    boundary_path = Path(boundary_path)

    if len(image_paths) != 3:
        raise ValueError("Exactly three Sentinel-2 images are required.")

    if len({path.stem for path in image_paths}) != 3:
        raise ValueError("The three images must have different filenames.")

    # Create a filesystem-safe district folder name.
    district_slug = re.sub(
        r"[^a-zA-Z0-9]+",
        "_",
        district_name.strip(),
    ).strip("_").lower()

    if not district_slug:
        raise ValueError("The district name is not a valid folder name.")

    # Generate a unique run identifier.
    if run_id is None:
        run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise ValueError("The run ID contains invalid characters.")

    # Validate all input data before processing.
    validate_inputs(
        [str(path) for path in image_paths],
        str(boundary_path),
    )

    # Create a separate output folder for this run.
    run_dir = (
        Path(output_root)
        / district_slug
        / "runs"
        / run_id
    )

    run_dir.mkdir(parents=True, exist_ok=False)

    preprocessed_dir = run_dir / "preprocessed"
    indices_dir = run_dir / "indices"
    water_dir = run_dir / "water"
    persistence_dir = run_dir / "persistence"
    candidates_dir = run_dir / "candidates"

    preprocessed_paths = []
    index_paths = []
    water_paths = []

    # Stage 1: Preprocess all three satellite images.
    for image_path in image_paths:
        output_path = (
            preprocessed_dir
            / f"{image_path.stem}_preprocessed.tif"
        )

        preprocess_image(
            image_path,
            boundary_path,
            output_path,
        )

        preprocessed_paths.append(output_path)

    # Stage 2: Calculate NDVI, NDWI and MNDWI.
    for image_path in preprocessed_paths:
        output_path = (
            indices_dir
            / f"{image_path.stem.replace('_preprocessed', '')}_indices.tif"
        )

        calculate_indices(
            image_path,
            output_path,
        )

        index_paths.append(output_path)

    # Stage 3: Identify potential water pixels.
    for image_path in index_paths:
        output_path = (
            water_dir
            / f"{image_path.stem.replace('_indices', '')}_water.tif"
        )

        identify_water_pixels(
            image_path,
            output_path,
        )

        water_paths.append(output_path)

    # Stage 4: Calculate temporal persistence.
    persistence_path = (
        persistence_dir
        / f"{district_slug}_temporal_persistence.tif"
    )

    calculate_temporal_persistence(
        water_paths,
        persistence_path,
    )

    # Stage 5: Extract and classify potential habitat candidates.
    candidates_path = (
        candidates_dir
        / f"{district_slug}_candidates.csv"
    )

    extract_candidates(
        persistence_path,
        candidates_path,
        district_slug,
    )

    return {
        "district": district_name,
        "district_slug": district_slug,
        "run_id": run_id,
        "run_directory": str(run_dir),
        "preprocessed_images": [str(path) for path in preprocessed_paths],
        "index_images": [str(path) for path in index_paths],
        "water_masks": [str(path) for path in water_paths],
        "persistence_raster": str(persistence_path),
        "candidates_csv": str(candidates_path),
    }