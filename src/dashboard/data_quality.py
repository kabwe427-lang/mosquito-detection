import pandas as pd


def run_data_quality_checks(data):
    """Run automated quality checks on district candidate screening results."""

    results = []

    def record_check(name, passed, details):
        results.append({
            "check": name,
            "status": "PASS" if passed else "FAIL",
            "details": details,
        })

    required_columns = [
        "candidate_id",
        "district_name",
        "pixel_count",
        "area_m2",
        "area_hectares",
        "longitude",
        "latitude",
        "water_observations",
        "valid_observations",
        "persistence_pct",
        "observation_coverage_pct",
        "repeated_detection_pct",
        "screening_category",
    ]

    missing_columns = [
        column for column in required_columns
        if column not in data.columns
    ]

    record_check(
        "Required columns",
        not missing_columns,
        "All required columns are available."
        if not missing_columns
        else f"Missing columns: {missing_columns}",
    )

    if missing_columns:
        return pd.DataFrame(results)

    record_check(
        "Candidate ID completeness",
        data["candidate_id"].notna().all()
        and data["candidate_id"].astype(str).str.strip().ne("").all(),
        "All candidates have an ID."
        if data["candidate_id"].notna().all()
        and data["candidate_id"].astype(str).str.strip().ne("").all()
        else "Missing or empty candidate IDs detected.",
    )

    duplicates = data["candidate_id"].duplicated().sum()

    record_check(
        "Duplicate candidate IDs",
        duplicates == 0,
        f"Duplicate IDs found: {duplicates}.",
    )

    longitude = pd.to_numeric(data["longitude"], errors="coerce")
    latitude = pd.to_numeric(data["latitude"], errors="coerce")

    coordinates_valid = (
        longitude.notna().all()
        and latitude.notna().all()
        and longitude.between(-180, 180).all()
        and latitude.between(-90, 90).all()
    )

    record_check(
        "Coordinate validity",
        coordinates_valid,
        "All coordinates are valid."
        if coordinates_valid
        else "Missing or invalid geographic coordinates detected.",
    )

    numeric_columns = [
        "pixel_count",
        "area_m2",
        "area_hectares",
        "water_observations",
        "valid_observations",
        "persistence_pct",
        "observation_coverage_pct",
        "repeated_detection_pct",
    ]

    numeric_data = {
        column: pd.to_numeric(data[column], errors="coerce")
        for column in numeric_columns
    }

    numeric_complete = all(
        values.notna().all()
        for values in numeric_data.values()
    )

    record_check(
        "Numeric data completeness",
        numeric_complete,
        "All required numeric fields contain valid numbers."
        if numeric_complete
        else "Missing or non-numeric values detected.",
    )

    if numeric_complete:
        positive_area = (
            (numeric_data["pixel_count"] > 0).all()
            and (numeric_data["area_m2"] > 0).all()
            and (numeric_data["area_hectares"] > 0).all()
        )

        record_check(
            "Positive candidate area",
            positive_area,
            "All candidates have positive area."
            if positive_area
            else "Zero or negative candidate area detected.",
        )

        observations_valid = (
            (numeric_data["valid_observations"] > 0).all()
            and (numeric_data["water_observations"] > 0).all()
            and (
                numeric_data["water_observations"]
                <= numeric_data["valid_observations"]
            ).all()
        )

        record_check(
            "Observation count validity",
            observations_valid,
            "Observation counts are within valid ranges."
            if observations_valid
            else "Invalid water or valid observation counts detected.",
        )

        percentages_valid = all(
            numeric_data[column].between(0, 100).all()
            for column in [
                "persistence_pct",
                "observation_coverage_pct",
                "repeated_detection_pct",
            ]
        )

        record_check(
            "Percentage range validity",
            percentages_valid,
            "All percentages are between 0 and 100."
            if percentages_valid
            else "A percentage is outside the valid range.",
        )

    allowed_categories = {
        "Higher screening priority",
        "Further investigation",
        "Limited temporal evidence",
    }

    categories_valid = (
        data["screening_category"].notna().all()
        and data["screening_category"].isin(allowed_categories).all()
    )

    record_check(
        "Screening category validity",
        categories_valid,
        "All screening categories are recognised."
        if categories_valid
        else "Missing or unrecognised screening category detected.",
    )

    district_complete = (
        data["district_name"].notna().all()
        and data["district_name"].astype(str).str.strip().ne("").all()
    )

    record_check(
        "District name completeness",
        district_complete,
        "All candidates have a district name."
        if district_complete
        else "Missing district names detected.",
    )

    return pd.DataFrame(results)
