import os
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Rectangle

RANKING_PATH = (
    "data/processed/water_candidates/"
    "lusaka_final_coverage_aware_ranking_20261128.csv"
)

BOUNDARY_PATH = "data/raw/lusaka_district_boundary.geojson"

OUTPUT_PATH = (
    "data/processed/water_candidates/"
    "lusaka_coverage_aware_candidate_priority_map_20261128.png"
)

COVERAGE_COLUMNS = [
    "20261106_coverage_percent",
    "20261114_coverage_percent",
    "20261124_coverage_percent",
]


def main():
    print("Loading final coverage-aware ranking...")
    candidates = pd.read_csv(RANKING_PATH)

    required = [
        "candidate_id",
        "longitude",
        "latitude",
        "priority_score",
        "final_rank",
        "coverage_eligible",
        "coverage_status",
        *COVERAGE_COLUMNS,
    ]

    for column in required:
        if column not in candidates.columns:
            raise ValueError(f"Missing column: {column}")

    if len(candidates) != 6:
        raise ValueError("Expected exactly 6 candidates.")

    eligible = candidates[
        candidates["coverage_eligible"] == True
    ].copy()

    investigation = candidates[
        candidates["coverage_eligible"] == False
    ].copy()

    if len(eligible) != 5 or len(investigation) != 1:
        raise ValueError(
            "Expected 5 eligible candidates and 1 requiring investigation."
        )

    if eligible["final_rank"].isna().any():
        raise ValueError("An eligible candidate has no final rank.")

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

    eligible_points = points[
        points["coverage_eligible"] == True
    ]

    investigation_points = points[
        points["coverage_eligible"] == False
    ]

    print("Creating coverage-aware priority map...")

    fig, ax = plt.subplots(figsize=(13, 12))

    boundary.plot(
        ax=ax,
        facecolor="whitesmoke",
        edgecolor="black",
        linewidth=1.5,
        zorder=1,
    )

    # Plot the five eligible candidates.
    norm = Normalize(vmin=1, vmax=5)

    ax.scatter(
        eligible_points.geometry.x,
        eligible_points.geometry.y,
        c=eligible_points["final_rank"].astype(int),
        cmap="RdYlGn_r",
        norm=norm,
        s=180,
        edgecolor="black",
        linewidth=1,
        zorder=3,
        label="Coverage-eligible candidates",
    )

    # Plot the candidate requiring investigation separately.
    ax.scatter(
        investigation_points.geometry.x,
        investigation_points.geometry.y,
        marker="X",
        color="grey",
        s=220,
        edgecolor="black",
        linewidth=1,
        zorder=4,
        label="Requires further investigation",
    )

    # Label positions to reduce overlap.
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

        if row["coverage_eligible"]:
            label = (
                f'{int(row["final_rank"])}: '
                f'{row["candidate_id"]}\n'
                f'Score: {row["priority_score"]:.2f}'
            )
        else:
            label = (
                f'{row["candidate_id"]}\n'
                "Further investigation"
            )

        ax.annotate(
            label,
            xy=(row.geometry.x, row.geometry.y),
            xytext=offset,
            textcoords="offset points",
            fontsize=8,
            fontweight="bold",
            zorder=5,
        )

    # Colour bar for eligible candidate ranks.
    sm = ScalarMappable(norm=norm, cmap="RdYlGn_r")
    sm.set_array([])

    cbar = fig.colorbar(
        sm,
        ax=ax,
        shrink=0.75,
        pad=0.04,
        ticks=range(1, 6),
    )

    cbar.set_label(
        "Final eligible rank (1 = highest priority)",
        fontsize=10,
    )

    # Legend.
    ax.legend(
        loc="lower right",
        fontsize=8,
        framealpha=0.9,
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
        "Lusaka District: Coverage-Aware Candidate Priority Map\n"
        "Observations: 6, 14 and 24 November 2026",
        fontsize=14,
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
        "Note: Five candidates meet the minimum 90% valid-data "
        "coverage requirement on all three dates. C2_00617 "
        "requires further investigation due to incomplete coverage. "
        "Markers represent approximate centroids, not water-body "
        "boundaries. Scores indicate preliminary investigation "
        "priority, not confirmed mosquito breeding sites.",
        ha="center",
        fontsize=8,
        wrap=True,
    )

    plt.tight_layout(rect=[0, 0.07, 1, 1])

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

    print("\nCOVERAGE-AWARE PRIORITY MAP CREATED")
    print("=" * 55)

    print(
        eligible[
            ["final_rank", "candidate_id", "priority_score"]
        ].to_string(index=False)
    )

    print("\nCandidate requiring further investigation:")
    print(investigation["candidate_id"].to_string(index=False))

    print("\nMap saved to:")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()