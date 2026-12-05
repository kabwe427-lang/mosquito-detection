import os
from datetime import date, timedelta

from dotenv import load_dotenv
from sentinelhub import (
    SHConfig,
    SentinelHubCatalog,
    BBox,
    CRS,
    DataCollection,
)

# Load credentials from .env
load_dotenv()

# Configure Copernicus Sentinel Hub
config = SHConfig()
config.sh_client_id = os.getenv("SH_CLIENT_ID")
config.sh_client_secret = os.getenv("SH_CLIENT_SECRET")
config.sh_token_url = (
    "https://identity.dataspace.copernicus.eu/auth/realms/"
    "CDSE/protocol/openid-connect/token"
)
config.sh_base_url = "https://sh.dataspace.copernicus.eu"

# Lusaka District bounding box
lusaka_bbox = BBox(
    (
        28.2021497567765,
        -15.5490960070742,
        28.489509996857,
        -15.3039685946668,
    ),
    crs=CRS.WGS84,
)

# Search period: previous 12 months
end_date = date.today()
start_date = end_date - timedelta(days=365)

print("Searching Sentinel-2 imagery for Lusaka District...")
print(f"Start date: {start_date}")
print(f"End date: {end_date}")
print("Maximum cloud cover: 30%")

# Connect to the catalogue
catalog = SentinelHubCatalog(config=config)

# Search for Sentinel-2 Level-2A imagery
results = catalog.search(
    DataCollection.SENTINEL2_L2A,
    bbox=lusaka_bbox,
    time=(str(start_date), str(end_date)),
    filter="eo:cloud_cover < 30",
    fields={
        "include": [
            "id",
            "properties.datetime",
            "properties.eo:cloud_cover",
        ],
        "exclude": [],
    },
)

# Collect and display results
items = list(results)

print("\nSearch completed.")
print(f"Number of matching images: {len(items)}")

for index, item in enumerate(items, start=1):
    properties = item["properties"]

    print(f"\nImage {index}")
    print("ID:", item["id"])
    print("Date:", properties.get("datetime"))
    print("Cloud cover:", properties.get("eo:cloud_cover"), "%")