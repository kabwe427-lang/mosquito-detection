import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# --------------------------------------------------
# 1. Load temporal analysis results
# --------------------------------------------------

input_path = (
    "data/processed/water_candidates/"
    "lusaka_temporal_persistence_"
    "20261106_20261114_20261124.csv"
)

output_path = (
    "data/processed/water_candidates/"
    "lusaka_three_date_temporal_persistence_comparison.png"
)

print("Loading three-date temporal results...")

df = pd.read_csv(input_path)


# --------------------------------------------------
# 2. Prepare chart data
# --------------------------------------------------

dates = ["6 Nov", "14 Nov", "24 Nov"]

columns = [
    "20261106_both_above_005_percent",
    "20261114_both_above_005_percent",
    "20261124_both_above_005_percent",
]

candidate_ids = df["candidate_id"].tolist()

values = df[columns].to_numpy(dtype=float)


# --------------------------------------------------
# 3. Create grouped bar chart
# --------------------------------------------------

print("Creating three-date comparison chart...")

x = np.arange(len(candidate_ids))

width = 0.24

fig, ax = plt.subplots(figsize=(13, 7))

offsets = [-width, 0, width]

for i, date in enumerate(dates):

    bars = ax.bar(
        x + offsets[i],
        values[:, i],
        width,
        label=date
    )

    ax.bar_label(
        bars,
        fmt="%.1f",
        padding=3,
        fontsize=8
    )


# --------------------------------------------------
# 4. Format chart
# --------------------------------------------------

ax.set_title(
    "Three-Date Temporal Persistence of Water Candidates",
    fontsize=14,
    fontweight="bold",
    pad=18
)

ax.set_xlabel("Candidate ID", fontsize=11)

ax.set_ylabel(
    "Pixels with Both NDWI and MNDWI > 0.05 (%)",
    fontsize=10
)

ax.set_xticks(x)

ax.set_xticklabels(candidate_ids)

ax.set_ylim(0, 115)

ax.set_yticks(np.arange(0, 101, 10))

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.4
)

ax.set_axisbelow(True)

ax.legend(
    title="Observation date",
    loc="upper left",
    bbox_to_anchor=(1.01, 1)
)


# --------------------------------------------------
# 5. Add explanatory note
# --------------------------------------------------

fig.text(
    0.5,
    0.015,
    "Note: Percentages represent pixels where both NDWI and MNDWI "
    "exceeded 0.05. Results indicate spectral consistency, not "
    "confirmed mosquito breeding sites.",
    ha="center",
    fontsize=8
)

plt.tight_layout(rect=[0, 0.07, 0.85, 1])


# --------------------------------------------------
# 6. Save chart
# --------------------------------------------------

os.makedirs(os.path.dirname(output_path), exist_ok=True)

plt.savefig(
    output_path,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nTHREE-DATE COMPARISON CHART CREATED")
print("=" * 45)

print(f"Candidates displayed: {len(candidate_ids)}")
print(f"Chart saved to: {output_path}")