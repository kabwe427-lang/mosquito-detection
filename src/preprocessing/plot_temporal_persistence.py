import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np


# --------------------------------------------------
# 1. Define input and output files
# --------------------------------------------------

input_file = (
    "data/processed/water_candidates/"
    "lusaka_temporal_persistence_20261106_20261114.csv"
)

output_file = (
    "data/processed/water_candidates/"
    "lusaka_temporal_persistence_comparison.png"
)


# --------------------------------------------------
# 2. Load temporal persistence results
# --------------------------------------------------

print("Loading temporal persistence results...")

df = pd.read_csv(input_file)

print("Candidates loaded:", len(df))


# --------------------------------------------------
# 3. Prepare chart data
# --------------------------------------------------

candidates = df["candidate_id"]

date_06 = df[
    "20261106_both_above_005_percent"
]

date_14 = df[
    "20261114_both_above_005_percent"
]

x = np.arange(len(candidates))
width = 0.30


# --------------------------------------------------
# 4. Create comparison chart
# --------------------------------------------------

fig, ax = plt.subplots(figsize=(12, 7))

bars_06 = ax.bar(
    x - 0.25,
    date_06,
    width,
    label="6 November 2026"
)

bars_14 = ax.bar(
    x + 0.25,
    date_14,
    width,
    label="14 November 2026"
)

ax.set_title(
    "Temporal Persistence of Six Water-Like Candidates",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel("Candidate ID", fontsize=11)

ax.set_ylabel(
    "Pixels with both NDWI and MNDWI > 0.05 (%)",
    fontsize=11
)

ax.set_xticks(x)
ax.set_xticklabels(candidates)

ax.set_ylim(0, 110)

ax.legend(
    loc="upper left",
    bbox_to_anchor=(1.01,1)
)

ax.grid(
    axis="y",
    linestyle="--",
    alpha=0.4
)


# --------------------------------------------------
# 5. Add percentage labels
# --------------------------------------------------

ax.bar_label(
    bars_06,
    fmt="%.2f%%",
    padding=3,
    fontsize=8
)

ax.bar_label(
    bars_14,
    fmt="%.2f%%",
    padding=3,
    fontsize=8
)


# --------------------------------------------------
# 6. Add explanatory note
# --------------------------------------------------

fig.text(
    0.5,
    0.02,
    "Comparison uses fixed candidate footprints and a "
    "0.05 threshold for both spectral indices.\n"
    "Two observation dates do not establish long-term "
    "persistence or confirm mosquito breeding sites.",
    ha="center",
    fontsize=9
)

plt.tight_layout(rect=[0, 0.09, 0.84, 1])


# --------------------------------------------------
# 7. Save chart
# --------------------------------------------------

os.makedirs(
    os.path.dirname(output_file),
    exist_ok=True
)

plt.savefig(
    output_file,
    dpi=300,
    bbox_inches="tight"
)

print("\nTEMPORAL COMPARISON CHART CREATED")
print("=" * 50)

print("Chart saved to:")
print(output_file)

plt.show()