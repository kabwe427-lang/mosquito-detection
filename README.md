MosquitoWatch
Geospatial Mosquito Habitat Screening System
1. Project Overview
MosquitoWatch is a geospatial decision-support application designed to identify, map and assess potential mosquito habitats using satellite imagery and environmental evidence.

The system supports mosquito surveillance by screening potential surface-water habitats and presenting candidate locations for further investigation. It does not independently confirm mosquito breeding activity.

2. Study Area
The current pilot study covers the entire administrative boundary of Lusaka District, Zambia.

Chongwe and Kafue districts are potential areas for future expansion. They are not included in the current analysed study area.

3. Technologies Used
Python
Pandas and NumPy
GeoPandas
Rasterio
Shapely and PyProj
Xarray and rioxarray
Sentinel-2 satellite imagery
Sentinel-1 satellite imagery
Copernicus Data Space Ecosystem
Streamlit
SQLite (field verification data management)
4. Main System Components
Satellite data acquisition
Satellite image preprocessing
Spectral index calculation, including NDVI, NDWI and MNDWI
Potential surface-water candidate identification
Multi-date temporal persistence assessment
Land-cover and visual evidence assessment
Sentinel-1 radar stability assessment
Multi-source evidence integration
Candidate interpretation and prioritisation
Interactive dashboard
Field verification management
Automated data quality checks
5. Dashboard Features
The MosquitoWatch dashboard provides:

Interactive mapping of potential habitat candidates.
Candidate prioritisation and ranking.
Temporal coverage information.
Candidate filtering.
Satellite and environmental evidence summaries.
Sentinel-1 stability information.
Satellite inspection images where available.
CSV export of candidate screening results.
Field verification record management.
Data quality check results.
6. Current Screening Results
The current pilot assessment contains six potential habitat candidates:

Five candidates meet the temporal coverage eligibility requirement.
One candidate, C2_00617, is flagged for further investigation because of insufficient temporal coverage.
All six candidates require field verification.
No mosquito breeding sites have been confirmed.
7. Running the Dashboard
Activate the project's Python virtual environment, then run:

streamlit run src/dashboard/app.py
Open the local address displayed in the terminal, normally:

http://localhost:8501

8. System Limitations
Satellite imagery provides indirect evidence and cannot independently confirm mosquito breeding.
Sentinel-2 imagery has approximately 10-metre spatial resolution for the relevant bands, limiting the visibility of very small water features.
Cloud cover and temporal data availability can affect candidate assessment.
Field verification is necessary to establish actual site conditions.
Chongwe and Kafue have not yet been included in the current pilot analysis.
The current implementation uses geospatial processing and satellite-derived evidence; it does not include a trained and validated deep-learning detection model.
9. Project Status
The Lusaka District satellite data processing, multi-date assessment, Sentinel-1 analysis, evidence integration, candidate interpretation and initial interactive dashboard have been completed.

The current development focus is completing field verification management, automated data quality checks, software integration, testing and documentation.