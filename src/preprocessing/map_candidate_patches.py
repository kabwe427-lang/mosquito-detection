import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt

CSV_PATH = (
    "data/processed/water_candidates/"
    "lusaka_candidate_patches_20261114.csv"
)

BOUNDARY_PATH = "data/raw/lusaka_district_boundary.geojson"

OUTPUT_PATH = (
    "data/processed/water_candidates/"
    "lusaka_candidate_patch_locations_20261114.png"
)

print("Loading candidate patch data...")
df = pd.read_csv(CSV_PATH)

print("Loading Lusaka District boundary...")
boundary = gpd.read_file(BOUNDARY_PATH)

points = gpd.GeoDataFrame(
    df,
    geometry=gpd.points_from_xy(
        df["longitude"],
        df["latitude"]
    ),
    crs="EPSG:4326"
)

print("Creating candidate-location map...")

fig, ax = plt.subplots(figsize=(12, 10))

boundary.boundary.plot(
    ax=ax,
    color="black",
    linewidth=1.2
)

orange = points[
    points["class_code"] == 1
]

blue = points[
    points["class_code"] == 2
]

ax.scatter(
    orange.geometry.x,
    orange.geometry.y,
    color="orange",
    s=5,
    alpha=0.45,
    label="Positive in one index only",
    rasterized=True
)

ax.scatter(
    blue.geometry.x,
    blue.geometry.y,
    color="blue",
    s=7,
    alpha=0.65,
    label="Positive in both indices",
    rasterized=True
)

ax.set_title(
    "Potential Water Candidate Patch Locations\n"
    "Lusaka District - 14 November 2026"
)

ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")

ax.legend(loc="best")
ax.grid(alpha=0.2)

plt.tight_layout()
plt.savefig(
    OUTPUT_PATH,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nMap created successfully!")
print(f"Total patches mapped: {len(points):,}")
print(f"Map saved to: {OUTPUT_PATH}")