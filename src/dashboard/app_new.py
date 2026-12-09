from pathlib import Path
from datetime import date, datetime
import re
import sys

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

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
    from src.dashboard.results import discover_runs, load_candidates
    from src.pipeline.runner import run_district_pipeline
    from src.dashboard.auth import require_login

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
    from results import discover_runs, load_candidates
    from pipeline.runner import run_district_pipeline
    from auth import require_login


st.set_page_config(
    page_title="MosquitoWatch",
    page_icon="🛰️",
    layout="wide",
)
# Require login before accessing the dashboard
require_login()

# --------------------------------------------------
# Application heading
# --------------------------------------------------

st.title("🛰️ MosquitoWatch")

st.subheader("Geospatial Mosquito Habitat Screening System")

st.caption(
    "District-based satellite screening using three Sentinel-2 dates"
)

st.info(
    "MosquitoWatch screens for potential mosquito habitat candidates "
    "using satellite-derived environmental evidence. Screening results "
    "do not confirm mosquito breeding activity. Field verification is required."
)


# --------------------------------------------------
# District image and boundary upload
# --------------------------------------------------

st.header("Process a new district")

st.write(
    "Upload a district boundary and exactly three Sentinel-2 "
    "GeoTIFF images from different acquisition dates."
)

with st.form("district_processing_form"):
    district_name = st.text_input(
        "District name",
        placeholder="e.g. Lusaka",
    )

    boundary_file = st.file_uploader(
        "District boundary (GeoJSON)",
        type=["geojson", "json"],
        accept_multiple_files=False,
    )

    image_files = st.file_uploader(
        "Three Sentinel-2 images (GeoTIFF)",
        type=["tif", "tiff"],
        accept_multiple_files=True,
    )

    process_submitted = st.form_submit_button(
        "Process district"
    )

if process_submitted:
    if not district_name.strip():
        st.error("Please enter a district name.")

    elif boundary_file is None:
        st.error("Please upload the district boundary.")

    elif image_files is None or len(image_files) != 3:
        st.error("Please upload exactly three Sentinel-2 images.")

    else:
        image_dates = []

        for uploaded_file in image_files:
            match = re.search(
                r"(?<!\d)(20\d{6})(?!\d)",
                Path(uploaded_file.name).name,
            )

            if not match:
                st.error(
                    f"Could not identify an acquisition date "
                    f"in {uploaded_file.name}. "
                    "Use filenames containing a YYYYMMDD date."
                )
                st.stop()

            try:
                datetime.strptime(match.group(1), "%Y%m%d")
            except ValueError:
                st.error(
                    f"Invalid acquisition date in {uploaded_file.name}."
                )
                st.stop()

            image_dates.append(match.group(1))

        if len(set(image_dates)) != 3:
            st.error(
                "The three Sentinel-2 images must have "
                "three different acquisition dates."
            )
            st.stop()

        safe_district = re.sub(
            r"[^a-zA-Z0-9_-]+",
            "_",
            district_name.strip().lower(),
        ).strip("_")

        upload_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        upload_dir = (
            Path("data/raw/uploads")
            / safe_district
            / upload_id
        )

        upload_dir.mkdir(parents=True, exist_ok=False)

        boundary_path = upload_dir / "district_boundary.geojson"
        boundary_path.write_bytes(boundary_file.getvalue())

        image_paths = []

        for index, uploaded_file in enumerate(image_files, start=1):
            image_name = Path(uploaded_file.name).name

            if not image_name.lower().endswith((".tif", ".tiff")):
                st.error("One of the uploaded files is not a GeoTIFF.")
                st.stop()

            image_path = upload_dir / f"{index}_{image_name}"
            image_path.write_bytes(uploaded_file.getvalue())
            image_paths.append(str(image_path))

        try:
            with st.spinner("Processing district satellite imagery..."):
                result = run_district_pipeline(
                    district_name=district_name.strip(),
                    boundary_path=str(boundary_path),
                    image_paths=image_paths,
                )

            st.success("District processing completed successfully.")

            st.write("Generated processing outputs:")
            for name, path in result.items():
                st.write(f"**{name}:** `{path}`")

            st.rerun()

        except Exception as error:
            st.error(f"District processing failed: {error}")

# --------------------------------------------------
# Discover district processing runs
# --------------------------------------------------

runs = discover_runs()

if not runs:
    st.warning(
        "No completed district processing runs were found. "
        "Process a district and its three Sentinel-2 images first."
    )
    st.stop()


district_options = sorted(
    {
        run["district_name"]
        for run in runs
    }
)

st.sidebar.title("MosquitoWatch")
st.sidebar.subheader("Study area")

selected_district = st.sidebar.selectbox(
    "Select district",
    district_options,
)

district_runs = [
    run for run in runs
    if run["district_name"] == selected_district
]

selected_run_id = st.sidebar.selectbox(
    "Select processing run",
    [run["run_id"] for run in district_runs],
)

selected_run = next(
    run for run in district_runs
    if run["run_id"] == selected_run_id
)


# --------------------------------------------------
# Load selected candidate results
# --------------------------------------------------

@st.cache_data
def cached_load_candidates(csv_path):
    return load_candidates(csv_path)


try:
    data = cached_load_candidates(
        str(selected_run["csv_path"])
    )

except Exception as error:
    st.error(f"Could not load candidate results: {error}")
    st.stop()


district_name = str(data["district_name"].iloc[0])


st.sidebar.markdown("---")
st.sidebar.subheader("Processing information")
st.sidebar.write(f"**District:** {district_name}")
st.sidebar.write(f"**Run ID:** {selected_run_id}")
st.sidebar.write(f"**Candidates:** {len(data)}")

st.sidebar.caption(
    "Results represent potential habitat candidates, not confirmed breeding sites."
)


# --------------------------------------------------
# Candidate filters
# --------------------------------------------------

st.sidebar.markdown("---")
st.sidebar.subheader("Candidate filters")

categories = [
    "All categories",
    "Higher screening priority",
    "Further investigation",
    "Limited temporal evidence",
]

selected_category = st.sidebar.selectbox(
    "Screening category",
    categories,
)

if selected_category == "All categories":
    displayed = data.copy()
else:
    displayed = data[
        data["screening_category"] == selected_category
    ].copy()


# --------------------------------------------------
# Summary metrics
# --------------------------------------------------

st.subheader(f"{district_name} screening overview")

higher = (
    data["screening_category"] == "Higher screening priority"
).sum()

further = (
    data["screening_category"] == "Further investigation"
).sum()

limited = (
    data["screening_category"] == "Limited temporal evidence"
).sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total candidates", len(data))
col2.metric("Higher screening priority", int(higher))
col3.metric("Further investigation", int(further))
col4.metric("Limited temporal evidence", int(limited))


st.divider()


# --------------------------------------------------
# Candidate map
# --------------------------------------------------

st.subheader("Candidate distribution map")

map_data = displayed[
    ["latitude", "longitude"]
].dropna()

if not map_data.empty:
    st.map(map_data, zoom=9)
else:
    st.info("No candidates with valid coordinates in this filter.")


# --------------------------------------------------
# Candidate results table
# --------------------------------------------------

st.subheader("Candidate screening results")

table_columns = [
    "candidate_id",
    "screening_category",
    "pixel_count",
    "area_hectares",
    "persistence_pct",
    "observation_coverage_pct",
    "repeated_detection_pct",
    "all_three_dates_pct",
]

st.dataframe(
    displayed[table_columns],
    use_container_width=True,
    hide_index=True,
)


# --------------------------------------------------
# Candidate details
# --------------------------------------------------

st.divider()
st.subheader("Candidate details")

if displayed.empty:
    st.info("No candidates match the selected filter.")

else:
    candidate_ids = displayed["candidate_id"].tolist()

    selected_candidate_id = st.selectbox(
        "Select candidate",
        candidate_ids,
    )

    candidate = displayed[
        displayed["candidate_id"] == selected_candidate_id
    ].iloc[0]

    st.markdown(f"### {selected_candidate_id}")

    st.write(
        f"**Screening category:** "
        f"{candidate['screening_category']}"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Candidate area",
        f"{candidate['area_hectares']:.3f} ha",
    )

    col2.metric(
        "Persistence",
        f"{candidate['persistence_pct']:.2f}%",
    )

    col3.metric(
        "Repeated detection",
        f"{candidate['repeated_detection_pct']:.2f}%",
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Pixels",
        int(candidate["pixel_count"]),
    )

    col2.metric(
        "Water observations",
        int(candidate["water_observations"]),
    )

    col3.metric(
        "Valid observations",
        int(candidate["valid_observations"]),
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Observation coverage",
        f"{candidate['observation_coverage_pct']:.2f}%",
    )

    col2.metric(
        "Detected on all three dates",
        f"{candidate['all_three_dates_pct']:.2f}%",
    )

    st.write(
        f"**Coordinates:** "
        f"{candidate['latitude']:.6f}, "
        f"{candidate['longitude']:.6f}"
    )

    st.caption(
        "These measurements describe satellite screening evidence. "
        "They do not establish mosquito presence or breeding activity."
    )


# --------------------------------------------------
# CSV export
# --------------------------------------------------

st.divider()
st.subheader("Export screening results")

csv_data = displayed.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download filtered candidates (CSV)",
    data=csv_data,
    file_name=(
        f"{selected_district.lower().replace(' ', '_')}_"
        f"{selected_run_id}_screening_results.csv"
    ),
    mime="text/csv",
)


# --------------------------------------------------
# Field verification management
# --------------------------------------------------

st.divider()
st.header("Field Verification Management")

st.info(
    "Record observations collected during field visits. "
    "Field observations are separate from satellite evidence "
    "and must be interpreted independently."
)

init_db()

if displayed.empty:
    st.warning(
        "Select a category containing candidates before recording verification."
    )

else:
    field_candidate_id = st.selectbox(
        "Candidate for field verification",
        displayed["candidate_id"].tolist(),
        key="field_candidate",
    )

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
            "Field observations",
        )

        follow_up_notes = st.text_area(
            "Follow-up notes",
        )

        submitted = st.form_submit_button(
            "Save field verification"
        )

        if submitted:
            add_record(
                candidate_id=field_candidate_id,
                district_name=district_name,
                verification_status=verification_status,
                visit_date=(
                    visit_date.isoformat()
                    if visit_date else None
                ),
                water_presence=water_presence,
                observations=observations,
                follow_up_notes=follow_up_notes,
            )

            st.success("Field verification record saved.")
            st.rerun()


    st.subheader("Existing field verification records")

    records = get_records(
        candidate_id=field_candidate_id,
        district_name=district_name,
    )

    if records:
        records_df = pd.DataFrame(records)

        st.dataframe(
            records_df,
            use_container_width=True,
            hide_index=True,
        )

        record_options = {
            f"Record {record['id']} — {record['verification_status']}":
                record
            for record in records
        }

        selected_record_label = st.selectbox(
            "Select record to update or delete",
            list(record_options.keys()),
        )

        selected_record = record_options[
            selected_record_label
        ]

        with st.form("update_verification_form"):

            updated_status = st.selectbox(
                "Verification status",
                VERIFICATION_STATUSES,
                index=VERIFICATION_STATUSES.index(
                    selected_record["verification_status"]
                ),
            )

            existing_date = selected_record["visit_date"]

            updated_date = st.date_input(
                "Visit date",
                value=(
                    date.fromisoformat(existing_date)
                    if existing_date else None
                ),
            )

            updated_water = st.selectbox(
                "Water presence",
                WATER_PRESENCE_OPTIONS,
                index=WATER_PRESENCE_OPTIONS.index(
                    selected_record["water_presence"]
                ),
            )

            updated_observations = st.text_area(
                "Field observations",
                value=selected_record["observations"] or "",
            )

            updated_notes = st.text_area(
                "Follow-up notes",
                value=selected_record["follow_up_notes"] or "",
            )

            update_submitted = st.form_submit_button(
                "Update record"
            )

            if update_submitted:
                update_record(
                    record_id=selected_record["id"],
                    verification_status=updated_status,
                    visit_date=(
                        updated_date.isoformat()
                        if updated_date else None
                    ),
                    water_presence=updated_water,
                    observations=updated_observations,
                    follow_up_notes=updated_notes,
                )

                st.success("Field verification record updated.")
                st.rerun()

        if st.button("Delete selected record"):
            delete_record(selected_record["id"])
            st.success("Field verification record deleted.")
            st.rerun()

    else:
        st.info("No field verification records for this candidate.")


# --------------------------------------------------
# Automated data quality checks
# --------------------------------------------------

st.divider()
st.header("Automated Data Quality Checks")

quality_results = run_data_quality_checks(data)

passed = (
    quality_results["status"] == "PASS"
).sum()

failed = (
    quality_results["status"] == "FAIL"
).sum()

col1, col2 = st.columns(2)

col1.metric("Checks passed", int(passed))
col2.metric("Checks failed", int(failed))

st.dataframe(
    quality_results,
    use_container_width=True,
    hide_index=True,
)

if failed == 0:
    st.success("All automated data quality checks passed.")
else:
    st.warning(
        "Some data quality checks failed. Review the results above."
    )


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()

st.caption(
    "MosquitoWatch | Geospatial Mosquito Habitat Screening System"
)
