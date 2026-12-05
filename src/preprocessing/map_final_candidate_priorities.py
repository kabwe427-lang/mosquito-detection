
import os
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Rectangle

RANKING_PATH = (
    "data/processed/water_candidates/"
    "lusaka_candidate_priority_ranking_20261114.csv"
)

BOUNDARY_PATH = "data/raw/lusaka_district_boundary.geojson"

OUTPUT_PATH = (
    "data/processed/water_candidates/"
    "lusaka_final_candidate_priority_map_20261114.png"
)


def main():
    print("Loading candidate rankings...")
    candidates = pd.read_csv(RANKING_PATH)

    required = [
        "candidate_id",
        "longitude",
        "latitude",
        "priority_score",
        "priority_rank",
    ]

    for column in required:
        if column not in candidates.columns:
            raise ValueError(
                f"Missing column: {column}"
            )

    if len(candidates) != 6:
        raise ValueError("Expected exactly 6 candidates.")

    print("Loading Lusaka District boundary...")
    boundary = gpd.read_file(BOUNDARY_PATH)

    if boundary.crs is None:
        raise ValueError("Boundary CRS is missing.")

    points = gpd.GeoDataFrame(
        candidates,
        geometry=gpd.points_from_xy(
            candidates["longitude"],
            candidates["latitude"],
        ),
        crs="EPSG:4326",
    )

    boundary = boundary.to_crs("EPSG:32735")
    points = points.to_crs("EPSG:32735")

    print("Creating improved priority map...")

    fig, ax = plt.subplots(figsize=(13, 12))

    boundary.plot(
        ax=ax,
        facecolor="whitesmoke",
        edgecolor="black",
        linewidth=1.5,
        zorder=1,
    )

    norm = Normalize(vmin=1, vmax=6)

    scatter = ax.scatter(
        points.geometry.x,
        points.geometry.y,
        c=points["priority_rank"],
        cmap="RdYlGn_r",
        norm=norm,
        s=180,
        edgecolor="black",
        linewidth=1,
        zorder=3,
    )

    # Individual label positions to avoid overlap.
    label_offsets = {
        "C2_00698": (-75, 12),
        "C2_00047": (8, 10),
        "C2_00730": (10, -15),
        "C2_00191": (8, 10),
        "C2_00374": (8, 10),
        "C2_00617": (8, 10),
    }

    for _, row in points.iterrows():
        offset = label_offsets[row["candidate_id"]]

        label = (
            f'{row["priority_rank"]}: '
            f'{row["candidate_id"]}\n'
            f'Score: {row["priority_score"]:.2f}'
        )

        ax.annotate(
            label,
            xy=(row.geometry.x, row.geometry.y),
            xytext=offset,
            textcoords="offset points",
            fontsize=8,
            fontweight="bold",
            zorder=4,
        )

    # Priority rank colour bar.
    sm = ScalarMappable(norm=norm, cmap="RdYlGn_r")
    sm.set_array([])

    cbar = fig.colorbar(
        sm,
        ax=ax,
        shrink=0.75,
        pad=0.04,
        ticks=range(1, 7),
    )

    cbar.set_label(
        "Priority rank (1 = highest priority)",
        fontsize=10,
    )

    # North arrow.
    ax.annotate(
        "N",
        xy=(0.94, 0.94),
        xytext=(0.94, 0.86),
        xycoords="axes fraction",
        textcoords="axes fraction",
        ha="center",
        va="center",
        fontsize=13,
        fontweight="bold",
        arrowprops=dict(
            facecolor="black",
            edgecolor="black",
            width=3,
            headwidth=12,
        ),
    )

    # Five-kilometre scale bar.
    x_min, x_max = ax.get_xlim()
    y_min, y_max = ax.get_ylim()

    bar_x = x_min + 1500
    bar_y = y_min + 1500
    segment = 2500

    ax.add_patch(
        Rectangle(
            (bar_x, bar_y),
            segment,
            180,
            facecolor="black",
            edgecolor="black",
            zorder=5,
        )
    )

    ax.add_patch(
        Rectangle(
            (bar_x + segment, bar_y),
            segment,
            180,
            facecolor="white",
            edgecolor="black",
            zorder=5,
        )
    )

    ax.text(
        bar_x,
        bar_y + 300,
        "0",
        fontsize=8,
        ha="center",
    )

    ax.text(
        bar_x + segment,
        bar_y + 300,
        "2.5",
        fontsize=8,
        ha="center",
    )

    ax.text(
        bar_x + 2 * segment,
        bar_y + 300,
        "5 km",
        fontsize=8,
        ha="center",
    )

    ax.set_title(
        "Lusaka District: Final Candidate Priority Map\n"
        "14 November 2026",
        fontsize=15,
        fontweight="bold",
        pad=15,
    )

    ax.set_xlabel("Easting (m)")
    ax.set_ylabel("Northing (m)")
    ax.set_aspect("equal")
    ax.grid(True, linestyle="--", alpha=0.3)

    fig.text(
        0.5,
        0.025,
        "Note: Markers represent approximate candidate centroids, "
        "not water-body boundaries. Scores indicate preliminary "
        "investigation priority, not confirmed breeding-site status.",
        ha="center",
        fontsize=8,
        wrap=True,
    )

    plt.tight_layout(rect=[0, 0.06, 1, 1])

    os.makedirs(
        os.path.dirname(OUTPUT_PATH),
        exist_ok=True,
    )

    plt.savefig(
        OUTPUT_PATH,
        dpi=300,
        bbox_inches="tight",
    )

    plt.close()

    print("\nIMPROVED PRIORITY MAP CREATED")
    print("=" * 50)

    print(
        candidates[
            ["priority_rank", "candidate_id", "priority_score"]
        ].to_string(index=False)
    )

    print("\nMap saved to:")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()

