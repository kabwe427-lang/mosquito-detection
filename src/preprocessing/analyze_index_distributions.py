import os
import numpy as np
import rasterio
import matplotlib.pyplot as plt


# --------------------------------------------------
# 1. Define input and output paths
# --------------------------------------------------

ndwi_file = (
    "data/processed/indices/"
    "lusaka_ndwi_20261114.tif"
)

mndwi_file = (
    "data/processed/indices/"
    "lusaka_mndwi_20261114.tif"
)

output_dir = "data/processed/indices"

os.makedirs(output_dir, exist_ok=True)

output_image = os.path.join(
    output_dir,
    "lusaka_index_distributions_20261114.png"
)


# --------------------------------------------------
# 2. Load spectral indices
# --------------------------------------------------

print("Loading NDWI and MNDWI...")

with rasterio.open(ndwi_file) as src:
    ndwi = src.read(1)
    ndwi_mask = src.dataset_mask() > 0

with rasterio.open(mndwi_file) as src:
    mndwi = src.read(1)
    mndwi_mask = src.dataset_mask() > 0


# --------------------------------------------------
# 3. Identify valid observations
# --------------------------------------------------

valid = (
    ndwi_mask
    & mndwi_mask
    & np.isfinite(ndwi)
    & np.isfinite(mndwi)
)

ndwi_values = ndwi[valid]
mndwi_values = mndwi[valid]

print("Valid pixels:", len(ndwi_values))


# --------------------------------------------------
# 4. Calculate descriptive statistics
# --------------------------------------------------

print("\nNDWI STATISTICS")
print("------------------------------")

for name, values in [
    ("NDWI", ndwi_values),
    ("MNDWI", mndwi_values)
]:

    print(f"\n{name}")
    print("Minimum:", np.min(values))
    print("Maximum:", np.max(values))
    print("Mean:", np.mean(values))
    print("Median:", np.median(values))
    print("25th percentile:", np.percentile(values, 25))
    print("75th percentile:", np.percentile(values, 75))
    print("90th percentile:", np.percentile(values, 90))
    print("95th percentile:", np.percentile(values, 95))


# --------------------------------------------------
# 5. Calculate threshold distributions
# --------------------------------------------------

thresholds = [
    0.00,
    0.05,
    0.10,
    0.15,
    0.20,
    0.25,
    0.30,
    0.35,
    0.40
]

print("\nTHRESHOLD COMPARISON")
print("--------------------------------------------------")
print("Threshold | NDWI positive | MNDWI positive | Both")
print("--------------------------------------------------")

for threshold in thresholds:

    ndwi_positive = ndwi_values > threshold

    mndwi_positive = mndwi_values > threshold

    both_positive = (
        ndwi_positive
        & mndwi_positive
    )

    print(
        f"{threshold:8.2f} | "
        f"{np.count_nonzero(ndwi_positive):13,} | "
        f"{np.count_nonzero(mndwi_positive):14,} | "
        f"{np.count_nonzero(both_positive):,}"
    )


# --------------------------------------------------
# 6. Create distribution histograms
# --------------------------------------------------

print("\nCreating spectral distribution plots...")

fig, axes = plt.subplots(1, 2, figsize=(14, 5))

axes[0].hist(
    ndwi_values,
    bins=100,
    range=(-1, 1)
)

axes[0].set_title("NDWI Distribution")

axes[0].set_xlabel("NDWI Value")

axes[0].set_ylabel("Pixel Frequency")

axes[0].axvline(
    0,
    linestyle="--",
    label="Current threshold"
)

axes[0].legend()


axes[1].hist(
    mndwi_values,
    bins=100,
    range=(-1, 1)
)

axes[1].set_title("MNDWI Distribution")

axes[1].set_xlabel("MNDWI Value")

axes[1].set_ylabel("Pixel Frequency")

axes[1].axvline(
    0,
    linestyle="--",
    label="Current threshold"
)

axes[1].legend()


plt.tight_layout()

plt.savefig(
    output_image,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nSPECTRAL DISTRIBUTION ANALYSIS COMPLETED")

print("Image saved to:", output_image)