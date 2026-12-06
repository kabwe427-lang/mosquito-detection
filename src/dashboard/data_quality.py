import pandas as pd


EXPECTED_CANDIDATE_COUNT = 6

VALID_COVERAGE_STATUSES = {
    "eligible",
    "investigation_only",
}


def run_data_quality_checks(data):
    """Run automated quality checks on the combined candidate dataset."""

    results = []

    def record_check(name, passed, details):
        results.append({
            "check": name,
            "status": "PASS" if passed else "FAIL",
            "details": details,
        })

    # 1. Expected candidate count
    count_ok = len(data) == EXPECTED_CANDIDATE_COUNT

    record_check(
        "Candidate count",
        count_ok,
        f"Expected {EXPECTED_CANDIDATE_COUNT}; found {len(data)}.",
    )

    # 2. Required columns
    required_columns = [
        "candidate_id",
        "longitude",
        "latitude",
        "coverage_status",
        "coverage_eligible",
        "field_verification_required",
        "breeding_site_confirmation",
        "spectral_evidence",
        "landcover_context",
        "visual_evidence",
        "radar_temporal_observations",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in data.columns
    ]

    record_check(
        "Required columns",
        len(missing_columns) == 0,
        (
            "All required columns are available."
            if not missing_columns
            else f"Missing columns: {missing_columns}"
        ),
    )

    if missing_columns:
        return pd.DataFrame(results)

    # 3. Candidate ID completeness
    ids_complete = (
        data["candidate_id"].notna().all()
        and data["candidate_id"].astype(str).str.strip().ne("").all()
    )

    record_check(
        "Candidate ID completeness",
        ids_complete,
        "All candidates have an ID."
        if ids_complete
        else "One or more candidate IDs are missing.",
    )

    # 4. Duplicate candidate IDs
    duplicates = data["candidate_id"].duplicated().sum()

    record_check(
        "Duplicate candidate IDs",
        duplicates == 0,
        f"Duplicate IDs found: {duplicates}.",
    )

    # 5. Coordinate completeness and validity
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
        "All coordinates are present and within valid geographic ranges."
        if coordinates_valid
        else "Missing or invalid longitude/latitude values detected.",
    )

    # 6. Coverage classification
    statuses = (
        data["coverage_status"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    coverage_valid = statuses.isin(
        VALID_COVERAGE_STATUSES
    ).all()

    record_check(
        "Coverage classification",
        coverage_valid,
        "All coverage statuses are recognised."
        if coverage_valid
        else "Unrecognised coverage status detected.",
    )

    # 7. Coverage consistency
    eligible_values = (
        data["coverage_eligible"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    eligibility_consistent = (
        (
            (statuses == "eligible")
            & (eligible_values == "true")
        )
        |
        (
            (statuses == "investigation_only")
            & (eligible_values == "false")
        )
    ).all()

    record_check(
        "Coverage consistency",
        eligibility_consistent,
        "Coverage status and eligibility values agree."
        if eligibility_consistent
        else "Coverage status and eligibility values do not agree.",
    )

    # 8. Required field verification
    verification_required = (
        data["field_verification_required"]
        .astype(str)
        .str.strip()
        .str.lower()
        .eq("yes")
        .all()
    )

    record_check(
        "Field verification requirement",
        verification_required,
        "All candidates are correctly flagged for field verification."
        if verification_required
        else "One or more candidates are not flagged for field verification.",
    )

    # 9. Satellite evidence completeness
    evidence_columns = [
        "spectral_evidence",
        "landcover_context",
        "visual_evidence",
        "radar_temporal_observations",
    ]

    evidence_complete = data[evidence_columns].notna().all().all()

    record_check(
        "Evidence completeness",
        evidence_complete,
        "All four evidence categories contain values."
        if evidence_complete
        else "Missing values detected in one or more evidence categories.",
    )

    # 10. Breeding-site confirmation integrity
    confirmation = (
        data["breeding_site_confirmation"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    confirmation_valid = confirmation.eq("not confirmed").all()

    record_check(
        "Breeding-site confirmation integrity",
        confirmation_valid,
        "No candidate is incorrectly marked as a confirmed breeding site."
        if confirmation_valid
        else "Unexpected breeding-site confirmation value detected.",
    )

    return pd.DataFrame(results)