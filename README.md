MosquitoWatchAI
AI-Based Mosquito Breeding Site Detection System
1. Project Overview
MosquitoWatchAI is a geospatial satellite-based screening system designed to identify and assess potential mosquito breeding habitats using Earth observation data and environmental information.

The project focuses on Lusaka District, Zambia. It uses satellite-derived environmental indicators to identify potential surface-water features, assess their characteristics and generate candidate screening results.

The system provides a dashboard for viewing candidate locations, examining supporting evidence, understanding uncertainty and exporting assessment results.

2. Study Area
The study area is the entire administrative boundary of Lusaka District, Zambia.

3. Technologies and Data Sources
Programming and data analysis

Python 3.12
NumPy
Pandas
GeoPandas
Geospatial processing

Rasterio
Shapely
PyProj
Xarray and rioxarray
Satellite data

Sentinel-2: Primary source for multispectral imagery and water-related spectral indices.
Sentinel-1: Supporting source for radar-based observations and temporal stability assessment.
Copernicus Data Space Ecosystem: Satellite data access.
Application

Streamlit: Interactive dashboard.
Pandas: Data integration and CSV export.
4. Main System Components
Satellite data acquisition.
Satellite imagery preprocessing.
Spectral index calculation, including NDVI, NDWI and MNDWI.
Potential water-feature identification.
Temporal persistence and coverage assessment.
Land-cover and visual evidence assessment.
Sentinel-1 temporal stability assessment.
Multi-source evidence integration.
Candidate interpretation and prioritisation.
Interactive dashboard and CSV reporting.
5. MosquitoWatchAI Dashboard
The Streamlit dashboard provides:

An interactive map showing candidate locations.
Candidate ranking and coverage status.
Filtering of eligible and investigation-only candidates.
Individual candidate evidence and interpretation.
Sentinel-1 measurement information.
Satellite inspection images.
CSV export of candidate assessment results.
6. Running the Application
From the project root directory, activate the Python virtual environment and run:

streamlit run src/dashboard/app.py
Open the local address displayed in the terminal, normally:

http://localhost:8501

7. Current Screening Results
The current assessment contains six candidate locations:

Five candidates meet the temporal coverage eligibility requirement.
One candidate, C2_00617, is retained for investigation only because its temporal coverage is insufficient for ranking.
All six candidates require field verification.
No mosquito breeding activity has been confirmed.
8. Scientific Limitations
Satellite imagery can identify potential water-related features, but it cannot directly establish whether mosquito larvae are present or whether breeding is occurring.

Sentinel-2 imagery has a spatial resolution limitation of approximately 10 metres for its highest-resolution relevant bands. Consequently, very small water features and puddles may not be detectable.

Radar and spectral observations provide supporting evidence, not definitive confirmation of water presence or mosquito breeding.

Field verification is necessary to establish the actual conditions at candidate locations.

AI implementation status: The current operational application uses satellite-derived indicators, geospatial processing and evidence-based candidate assessment. A trained and validated deep-learning detection model has not yet been implemented in the operational dashboard. This remains a development objective.

9. Project Status
As of 6 December 2026:

Satellite data acquisition completed for the selected study dates.
Multispectral preprocessing and water-related index generation completed.
Multi-date candidate assessment completed.
Sentinel-1 temporal stability assessment integrated.
Multi-source evidence interpretation and quality-control audits completed.
Six candidate locations assessed.
Streamlit dashboard implemented and functionally tested.
Candidate filtering and CSV export operational.
The project is currently at the software integration and final testing stage.