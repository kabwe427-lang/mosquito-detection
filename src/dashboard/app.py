from pathlib import Path

import pandas as pd
import streamlit as st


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

st.title("🛰️ MosquitoWatchAI")

st.subheader(
    "Satellite-Based Mosquito Habitat Screening"
)

st.caption(
    "AI-Based Mosquito Breeding Site Detection System | "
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
col4.metric("Breeding sites confirmed", 0)


st.divider()

# Candidate filtering
st.sidebar.title("MosquitoWatchAI")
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

st.caption(
    "Research screening output — candidate locations and satellite "
    "evidence require appropriate ground verification. "
    "Breeding activity has not been confirmed."
)
