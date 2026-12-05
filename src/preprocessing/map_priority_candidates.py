import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt

CSV_PATH = (
    "data/processed/water_candidates/"
    "lusaka_top_50_blue_candidates_20261114.csv"
)

BOUNDARY_PATH = "data/raw/lusaka_district_boundary.geojson"

OUTPUT_PATH = (
    "data/processed/water_candidates/"
    "lusaka_top_50_priority_candidates_20261114.png"
)

print("Loading priority candidates...")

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

print("Creating priority candidate map...")

fig, ax = plt.subplots(figsize=(12, 10))

boundary.boundary.plot(
    ax=ax,
    color="black",
    linewidth=1.3
)

sizes = 20 + points["pixel_count"] * 0.08

scatter = ax.scatter(
    points.geometry.x,
    points.geometry.y,
    s=sizes,
    color="blue",
    alpha=0.65,
    edgecolors="black",
    linewidths=0.4
)

# Label the ten highest-ranked candidates.
for _, point in points.head(10).iterrows():
    ax.annotate(
        str(point["priority_rank"]),
        (point.geometry.x, point.geometry.y),
        xytext=(4, 4),
        textcoords="offset points",
        fontsize=8
    )

ax.set_title(
    "Top 50 Potential Surface Water Candidates\n"
    "Lusaka District - 14 November 2026"
)

ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")

ax.grid(alpha=0.2)

ax.scatter(
    [],
    [],
    s=50,
    color="blue",
    label="Priority candidate patches"
)

ax.legend(loc="best")

plt.tight_layout()

plt.savefig(
    OUTPUT_PATH,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nPriority candidate map created successfully!")
print(f"Candidates mapped: {len(points)}")
print(f"Map saved to: {OUTPUT_PATH}")