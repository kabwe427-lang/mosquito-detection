import os
import geopandas as gpd
import numpy as np
import rasterio

from dotenv import load_dotenv
from sentinelhub import (
    SHConfig,
    SentinelHubRequest,
    DataCollection,
    MimeType,
    CRS,
    BBox,
    bbox_to_dimensions,
)

# --------------------------------------------------
# 1. Load Copernicus credentials
# --------------------------------------------------

load_dotenv()

config = SHConfig()
config.sh_client_id = os.getenv("SH_CLIENT_ID")
config.sh_client_secret = os.getenv("SH_CLIENT_SECRET")
config.sh_token_url = (
    "https://identity.dataspace.copernicus.eu/auth/realms/"
    "CDSE/protocol/openid-connect/token"
)
config.sh_base_url = "https://sh.dataspace.copernicus.eu"
print("Sentinel Hub base URL:", config.sh_base_url)
print("CDSE token URL:", config.sh_token_url)
print("Client ID loaded:", bool(config.sh_client_id))
print("Client secret loaded:", bool(config.sh_client_secret))


# --------------------------------------------------
# 2. Load Lusaka District boundary
# --------------------------------------------------

boundary_file = "data/raw/lusaka_district_boundary.geojson"

gdf = gpd.read_file(boundary_file)

# Reproject to UTM Zone 35S for accurate metre-based measurements
gdf = gdf.to_crs(epsg=32735)

min_x, min_y, max_x, max_y = gdf.total_bounds

lusaka_bbox = BBox(
    (min_x, min_y, max_x, max_y),
    crs=CRS.UTM_35S
)

# --------------------------------------------------
# 3. Define acquisition settings
# --------------------------------------------------

acquisition_date = "2026-11-24"

# Use 10-metre output resolution
resolution = 10

width, height = bbox_to_dimensions(
    lusaka_bbox,
    resolution=resolution
)

print("Preparing Sentinel-2 imagery request...")
print("Acquisition date:", acquisition_date)
print("Output dimensions:", width, "x", height)
print("Coordinate reference system: EPSG:32735")

# --------------------------------------------------
# 4. Define bands to retrieve
# --------------------------------------------------

evalscript = """
//VERSION=3

function setup() {
    return {
        input: [{
            bands: ["B02", "B03", "B04", "B08", "B11", "SCL"],
            units: ["REFLECTANCE", "REFLECTANCE", "REFLECTANCE",
                    "REFLECTANCE", "REFLECTANCE", "DN"]
        }],
        output: {
            bands: 6,
            sampleType: "FLOAT32"
        }
    };
}

function evaluatePixel(sample) {
    return [
        sample.B02,
        sample.B03,
        sample.B04,
        sample.B08,
        sample.B11,
        sample.SCL
    ];
}
"""

# --------------------------------------------------
# 5. Create imagery request
# --------------------------------------------------
cdse_sentinel2 = DataCollection.SENTINEL2_L2A.define_from(
    "SENTINEL2_L2A_CDSE",
    service_url=config.sh_base_url
)
request = SentinelHubRequest(
    evalscript=evalscript,
    input_data=[
        SentinelHubRequest.input_data(
            data_collection=cdse_sentinel2,
            time_interval=(
                "2026-11-24T00:00:00Z",
                "2026-11-24T23:59:59Z"
            ),
            mosaicking_order="leastCC"
        )
    ],
    responses=[
        SentinelHubRequest.output_response(
            "default",
            MimeType.TIFF
        )
    ],
    bbox=lusaka_bbox,
    size=(width, height),
    config=config
)

# --------------------------------------------------
# 6. Download imagery in smaller tiles
# --------------------------------------------------

print("\nDownloading Sentinel-2 imagery in tiles...")

# Create output directory
os.makedirs("data/raw/sentinel2", exist_ok=True)

output_file = (
    "data/raw/sentinel2/"
    "lusaka_sentinel2_20261124.tif"
)

# Calculate pixel dimensions from the full bounding box
pixel_width = (max_x - min_x) / width
pixel_height = (max_y - min_y) / height

# Create an empty array for the complete image
full_data = np.zeros(
    (height, width, 6),
    dtype=np.float32
)

# Divide the image into tiles no larger than 2500 pixels
tile_size = 1000
tile_number = 0

for row_start in range(0, height, tile_size):
    row_end = min(row_start + tile_size, height)

    for col_start in range(0, width, tile_size):
        col_end = min(col_start + tile_size, width)

        tile_number += 1

        # Calculate the geographic bounds of this tile
        tile_min_x = min_x + col_start * pixel_width
        tile_max_x = min_x + col_end * pixel_width

        tile_max_y = max_y - row_start * pixel_height
        tile_min_y = max_y - row_end * pixel_height

        tile_bbox = BBox(
            (
                tile_min_x,
                tile_min_y,
                tile_max_x,
                tile_max_y
            ),
            crs=CRS.UTM_35S
        )

        tile_width = col_end - col_start
        tile_height = row_end - row_start

        print(
            f"\nDownloading tile {tile_number}..."
        )
        print(
            "Tile dimensions:",
            tile_width,
            "x",
            tile_height
        )

        tile_request = SentinelHubRequest(
            evalscript=evalscript,
            input_data=[
                SentinelHubRequest.input_data(
                    data_collection=cdse_sentinel2,
                    time_interval=(
                        "2026-11-24T00:00:00Z",
                        "2026-11-24T23:59:59Z"
                    ),
                    mosaicking_order="leastCC"
                )
            ],
            responses=[
                SentinelHubRequest.output_response(
                    "default",
                    MimeType.TIFF
                )
            ],
            bbox=tile_bbox,
            size=(tile_width, tile_height),
            config=config
        )

        tile_data = tile_request.get_data()[0]

        # Check that the returned tile has the expected dimensions
        if tile_data.shape != (
            tile_height,
            tile_width,
            6
        ):
            raise ValueError(
                f"Unexpected dimensions for tile {tile_number}: "
                f"{tile_data.shape}"
            )

        # Insert the downloaded tile into the full image
        full_data[
            row_start:row_end,
            col_start:col_end,
            :
        ] = tile_data.astype(np.float32)

        print(f"Tile {tile_number} downloaded successfully.")

# --------------------------------------------------
# 7. Save the combined GeoTIFF
# --------------------------------------------------

print("\nCombining and saving the downloaded imagery...")

with rasterio.open(
    output_file,
    "w",
    driver="GTiff",
    height=height,
    width=width,
    count=6,
    dtype="float32",
    crs="EPSG:32735",
    transform=rasterio.transform.from_bounds(
        min_x, min_y, max_x, max_y, width, height
    )
) as dst:

    for band in range(6):
        dst.write(
            full_data[:, :, band],
            band + 1
        )

    dst.set_band_description(1, "B02_Blue")
    dst.set_band_description(2, "B03_Green")
    dst.set_band_description(3, "B04_Red")
    dst.set_band_description(4, "B08_NIR")
    dst.set_band_description(5, "B11_SWIR")
    dst.set_band_description(6, "SCL")

print("\nDownload completed successfully!")
print("Number of tiles downloaded:", tile_number)
print("Saved to:", output_file)


