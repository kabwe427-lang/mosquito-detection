from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st
try:
    from src.dashboard.field_verification import (
        init_db,
        add_record,
        get_records,
        update_record,
        delete_record,
        VERIFICATION_STATUSES,
        WATER_PRESENCE_OPTIONS,
    )
    from src.dashboard.data_quality import run_data_quality_checks

except ModuleNotFoundError:
    from field_verification import (
        init_db,
        add_record,
        get_records,
        update_record,
        delete_record,
        VERIFICATION_STATUSES,
        WATER_PRESENCE_OPTIONS,
    )
    from data_quality import run_data_quality_checks

# Project paths
ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed" / "water_candidates"

COORDINATE_FILE = (
    DATA_DIR / "lusaka_candidate_priority_ranking_20261114.csv"
)
REPORT_FILE = (
    DATA_DIR / "lusaka_final_candidate_interpretation_report_20261205.csv"
)
ASSESSMENT_FILE = (
    DATA_DIR / "lusaka_final_assessment_with_sentinel1_stability_20261205.csv"
)


st.set_page_config(
    page_title="Lusaka Mosquito Habitat Screening",
    page_icon="🛰️",
    layout="wide",
)


@st.cache_data
def load_data():
    coordinates = pd.read_csv(COORDINATE_FILE)
    report = pd.read_csv(REPORT_FILE)
    assessment = pd.read_csv(ASSESSMENT_FILE)

    coordinates = coordinates[
        [
            "candidate_id",
            "longitude",
            "latitude",
            "priority_rank",
            "priority_score",
        ]
    ]

    data = coordinates.merge(
        report,
        on="candidate_id",
        how="inner",
        validate="one_to_one",
    )

    extra_columns = [
        column
        for column in assessment.columns
        if column not in data.columns
    ]

    data = data.merge(
        assessment[["candidate_id"] + extra_columns],
        on="candidate_id",
        how="left",
        validate="one_to_one",
    )

    data["final_rank"] = pd.to_numeric(
        data["final_rank"], errors="coerce"
    )

    return data.sort_values(
        "final_rank", na_position="last"
    )

st.title("🛰️ MosquitoWatch")

st.subheader(
    "Satellite-Based Mosquito Habitat Screening"
)

st.caption(
    "Geospatial Mosquito Habitat Screening System | "
    "Lusaka District, Zambia"
)


st.info(
    "This prototype presents potential water-habitat candidates "
    "identified through satellite-based analysis. Satellite evidence "
    "does not confirm mosquito breeding activity. Field verification "
    "is required."
)


# Load project results
try:
    data = load_data()
except Exception as error:
    st.error(f"Could not load project data: {error}")
    st.stop()


# Summary metrics
eligible = data[data["coverage_eligible"].astype(str).str.lower() == "true"]
investigation = data[
    data["coverage_status"].astype(str).str.lower()
    == "investigation_only"
]

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total candidates", len(data))
col2.metric("Coverage eligible", len(eligible))
col3.metric("Investigation only", len(investigation))
col4.metric("Confirmed breeding sites", 0)


st.divider()

# Candidate filtering
st.sidebar.title("MosquitoWatch")
st.sidebar.caption("Lusaka District Screening System")

st.sidebar.markdown("---")

st.sidebar.subheader("Candidate filters")

filter_choice = st.sidebar.radio(
    "Display candidates",
    [
        "All candidates",
        "Coverage eligible",
        "Investigation only",
    ],
)

if filter_choice == "Coverage eligible":
    displayed = eligible
elif filter_choice == "Investigation only":
    displayed = investigation
else:
    displayed = data

st.sidebar.markdown("---")

st.sidebar.subheader("Study information")
st.sidebar.write("**Study area:** Lusaka District, Zambia")
st.sidebar.write("**Primary satellite:** Sentinel-2")
st.sidebar.write("**Supporting satellite:** Sentinel-1")
st.sidebar.write("**Candidates:** 6")

st.sidebar.markdown("---")

st.sidebar.caption(
    "Screening results are preliminary. "
    "Ground verification is required."
)


# Map
st.subheader("Candidate distribution")

map_data = displayed[["latitude", "longitude"]].dropna()

if not map_data.empty:
    st.map(map_data, zoom=10)
else:
    st.warning("No coordinates available for the selected candidates.")


# Candidate summary
st.subheader("Candidate ranking and status")

st.info(
    "Eligibility refers to temporal satellite-data coverage. "
    "It does not confirm the presence of water or mosquito breeding."
)

summary_columns = [
    "candidate_id",
    "final_rank",
    "coverage_status",
    "overall_assessment",
    "uncertainty_status",
    "field_verification_status",
    "breeding_site_confirmation",
]

summary_columns = [
    column for column in summary_columns
    if column in displayed.columns
]

summary_table = displayed[summary_columns].copy()

summary_table = summary_table.rename(
    columns={
        "candidate_id": "Candidate ID",
        "final_rank": "Final Rank",
        "coverage_status": "Coverage Status",
        "overall_assessment": "Overall Assessment",
        "uncertainty_status": "Uncertainty",
        "field_verification_status": "Field Verification",
        "breeding_site_confirmation": "Breeding Site Confirmation",
    }
)

st.dataframe(
    summary_table,
    width="stretch",
    hide_index=True,
)

st.caption(
    "All candidates require field verification. "
    "No mosquito breeding activity has been confirmed."
)

# Individual candidate details
st.divider()
st.header("Candidate investigation")

if not displayed.empty:
    selected_id = st.selectbox(
        "Select a candidate",
        displayed["candidate_id"].tolist(),
    )

    candidate = data[
        data["candidate_id"] == selected_id
    ].iloc[0]

    st.subheader(selected_id)

    a, b, c = st.columns(3)

    a.metric(
        "Final rank",
        int(candidate["final_rank"])
        if pd.notna(candidate["final_rank"])
        else "Not ranked",
    )

    b.metric(
        "Coverage status",
        str(candidate["coverage_status"]),
    )

    c.metric(
        "Priority score (original)",
        round(float(candidate["priority_score"]), 2),
    )

    # Location
    st.markdown("**Geographic location**")
    st.write(
        f"Longitude: {candidate['longitude']}  |  "
        f"Latitude: {candidate['latitude']}"
    )

    # Evidence and interpretation
    evidence_fields = [
        ("Spectral evidence", "spectral_evidence"),
        ("Spectral limitation", "spectral_limitation"),
        ("Land-cover context", "landcover_context"),
        ("Land-cover limitation", "landcover_limitation"),
        ("Visual evidence", "visual_evidence"),
        ("Visual limitation", "visual_limitation"),
        ("Radar temporal evidence", "radar_temporal_evidence"),
        ("Radar limitation", "radar_limitation"),
        ("Overall assessment", "overall_assessment"),
        ("Candidate interpretation", "candidate_interpretation"),
        ("Uncertainty", "uncertainty_status"),
        ("Field verification objective", "field_verification_objective"),
        ("Field verification status", "field_verification_status"),
        ("Breeding-site confirmation", "breeding_site_confirmation"),
        ("Mosquito breeding activity", "mosquito_breeding_activity"),
    ]

    st.markdown("### Evidence and interpretation")

    for label, field in evidence_fields:
        if field in candidate.index:
            st.markdown(f"**{label}**")
            st.write(str(candidate[field]))

    # Sentinel-1 measurements
    radar_fields = [
        "VV_mean_dB",
        "VH_mean_dB",
        "VV_std_dB",
        "VH_std_dB",
        "VV_range_dB",
        "VH_range_dB",
        "number_of_dates",
    ]

    available_radar = [
        field for field in radar_fields
        if field in candidate.index
    ]

    if available_radar:
        st.markdown("### Sentinel-1 measurements")
        radar_data = pd.DataFrame({
            "Measurement": available_radar,
            "Value": [
                candidate[field] for field in available_radar
            ],
        })
        st.dataframe(
            radar_data,
            width="stretch",
            hide_index=True,
        )

    # Existing satellite inspection image
    image_path = (
        DATA_DIR / f"candidate_{selected_id}_satellite_inspection.png"
    )

    if image_path.exists():
        st.markdown("### Satellite inspection image")
        st.image(str(image_path), width="stretch")

else:
    st.warning("No candidates match the selected filter.")


# Export
st.divider()
st.header("Export results")

csv_data = displayed.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download candidate results (CSV)",
    data=csv_data,
    file_name="lusaka_candidate_screening_results.csv",
    mime="text/csv",
)

# Field verification management
st.divider()
st.header("Field Verification Management")

st.info(
    "Record observations collected during field visits. "
    "Field observations are separate from satellite evidence "
    "and do not independently confirm mosquito breeding."
)

# Initialise the database
init_db()

# Candidate selection
candidate_ids = sorted(data["candidate_id"].dropna().unique().tolist())

selected_field_candidate = st.selectbox(
    "Select candidate for field verification",
    candidate_ids,
    key="field_candidate",
)

st.markdown("### Register a field visit")

with st.form("field_verification_form"):

    verification_status = st.selectbox(
        "Verification status",
        VERIFICATION_STATUSES,
    )

    visit_date = st.date_input(
        "Visit date",
        value=None,
    )

    water_presence = st.selectbox(
        "Water presence",
        WATER_PRESENCE_OPTIONS,
    )

    observations = st.text_area(
        "General observations",
        placeholder="Enter observations from the field visit...",
    )

    follow_up_notes = st.text_area(
        "Follow-up notes",
        placeholder="Enter any follow-up actions required...",
    )

    submitted = st.form_submit_button("Save field record")

    if submitted:
        if verification_status == "Visited" and visit_date is None:
            st.error("Please provide a visit date for a completed visit.")
        else:
            saved_date = (
                visit_date.isoformat()
                if visit_date is not None
                else None
            )

            add_record(
                candidate_id=selected_field_candidate,
                district_name="Lusaka District",
                verification_status=verification_status,
                visit_date=saved_date,
                water_presence=water_presence,
                observations=observations,
                follow_up_notes=follow_up_notes,
            )

            st.success("Field verification record saved.")
            st.rerun()


# Display existing records
st.markdown("### Saved field verification records")

records = get_records(selected_field_candidate)

if records:
    records_df = pd.DataFrame(records)

    visible_columns = [
        "id",
        "candidate_id",
        "district_name",
        "verification_status",
        "visit_date",
        "water_presence",
        "observations",
        "follow_up_notes",
    ]

    st.dataframe(
        records_df[visible_columns],
        width="stretch",
        hide_index=True,
    )

    st.markdown("### Update or delete a record")

    record_options = {
        f"Record {record['id']} — {record['verification_status']}": record
        for record in records
    }

    selected_record_label = st.selectbox(
        "Select record",
        list(record_options.keys()),
        key="record_to_manage",
    )

    selected_record = record_options[selected_record_label]

    with st.form("update_field_record_form"):

        updated_status = st.selectbox(
            "Updated verification status",
            VERIFICATION_STATUSES,
            index=VERIFICATION_STATUSES.index(
                selected_record["verification_status"]
            ),
        )

        existing_date = selected_record["visit_date"]

        updated_date = st.date_input(
            "Updated visit date",
            value=(
                datetime.strptime(existing_date, "%Y-%m-%d").date()
                if existing_date
                else None
            ),
        )

        updated_water = st.selectbox(
            "Updated water presence",
            WATER_PRESENCE_OPTIONS,
            index=WATER_PRESENCE_OPTIONS.index(
                selected_record["water_presence"]
            ),
        )

        updated_observations = st.text_area(
            "Updated observations",
            value=selected_record["observations"] or "",
        )

        updated_follow_up = st.text_area(
            "Updated follow-up notes",
            value=selected_record["follow_up_notes"] or "",
        )

        update_submitted = st.form_submit_button("Update record")

        if update_submitted:
            if updated_status == "Visited" and updated_date is None:
                st.error("Please provide a visit date for a completed visit.")
            else:
                update_record(
                    record_id=selected_record["id"],
                    verification_status=updated_status,
                    visit_date=(
                        updated_date.isoformat()
                        if updated_date is not None
                        else None
                    ),
                    water_presence=updated_water,
                    observations=updated_observations,
                    follow_up_notes=updated_follow_up,
                )

                st.success("Field record updated.")
                st.rerun()

    if st.button("Delete selected field record"):
        delete_record(selected_record["id"])
        st.success("Field record deleted.")
        st.rerun()

else:
    st.info("No field verification records have been saved for this candidate yet.")

# Automated data quality checks
st.divider()
st.header("Automated Data Quality Checks")

quality_results = run_data_quality_checks(data)

passed_checks = (quality_results["status"] == "PASS").sum()
failed_checks = (quality_results["status"] == "FAIL").sum()

quality_col1, quality_col2 = st.columns(2)

quality_col1.metric("Checks passed", int(passed_checks))
quality_col2.metric("Checks failed", int(failed_checks))

st.dataframe(
    quality_results,
    width="stretch",
    hide_index=True,
)

if failed_checks == 0:
    st.success("All automated data quality checks passed.")
else:
    st.warning("One or more data quality checks need attention.")

st.caption(
    "Research screening output — candidate locations and satellite "
    "evidence require appropriate ground verification. "
    "Breeding activity has not been confirmed."
)
