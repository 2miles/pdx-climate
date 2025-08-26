from collections import defaultdict
from datetime import datetime
import matplotlib.pyplot as plt
import csv
import math


def read_weather_csv(filename):
    records = []
    with open(filename, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(
                {
                    "date": datetime.strptime(row["date"], "%Y-%m-%d"),
                    "tmax": int(row["tmax"]),
                    "tmin": int(row["tmin"]),
                }
            )
    return records


def per_year_counts(records, low, high):
    counts = defaultdict(int)
    for r in records:
        if low <= r["tmax"] <= high:
            counts[r["date"].year] += 1
    return counts


def average_per_year_in_range(counts_by_year, start_year, end_year):
    years = [y for y in counts_by_year if start_year <= y <= end_year]
    if not years:
        return float("nan")
    return sum(counts_by_year[y] for y in years) / len(years)


def plot_hot_days(avg_results, decade_labels, filename="hot_days.png"):
    """
    Create a line plot of average hot days per year by decade
    and save it to a file.

    avg_results: dict with keys (80,89), (90,99), (100,120) → lists of averages
    decade_labels: list of decade labels (e.g., ["1930s", "1940s", ...])
    filename: output file name (default "hot_days.png")
    """
    # Build arrays
    days_80s = avg_results[(80, 89)]
    days_90s = avg_results[(90, 99)]
    days_100s = avg_results[(100, 120)]
    days_ge80 = [a + b + c for a, b, c in zip(days_80s, days_90s, days_100s)]

    # Plot trends
    plt.figure(figsize=(10, 6))
    plt.plot(decade_labels, days_80s, marker="o", label="80–89°F days/year")
    plt.plot(decade_labels, days_90s, marker="o", label="90–99°F days/year")
    plt.plot(decade_labels, days_100s, marker="o", label="100°F+ days/year")
    plt.plot(
        decade_labels,
        days_ge80,
        marker="o",
        linewidth=2.5,
        color="black",
        label="≥80°F days/year (total)",
    )

    plt.title("Average Hot Days per Year in Portland by Decade")
    plt.xlabel("Decade")
    plt.ylabel("Average number of days")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.xticks(rotation=45)
    plt.tight_layout()

    # Save to file
    plt.savefig(filename, dpi=300)
    plt.close()

    print(f"Plot saved to {filename}")


# ------------------ MAIN SCRIPT ------------------


data = read_weather_csv("pdx_temps_1940_start.csv")

# Find min and max years dynamically
years = [r["date"].year for r in data]
min_year, max_year = min(years), max(years)

# Round min_year down to start of its decade, max_year up to end of its decade
base_decade_start = (min_year // 10) * 10
last_decade_end = (max_year // 10) * 10 + 9

# Build list of decades
decade_ranges = [(y, y + 9) for y in range(base_decade_start, last_decade_end + 1, 10)]
decade_labels = [f"{start}s" for (start, _) in decade_ranges]

# Temperature bands
temp_bands = [(80, 89), (90, 99), (100, 120)]
band_labels = [f"{low}-{high}" for (low, high) in temp_bands]

# Precompute per-year counts for each band
per_band_year_counts = {band: per_year_counts(data, *band) for band in temp_bands}

# Compute averages per decade
avg_results = {band: [] for band in temp_bands}
for start, stop in decade_ranges:
    for band in temp_bands:
        avg = average_per_year_in_range(per_band_year_counts[band], start, stop)
        avg_results[band].append(avg)


# --- NEW: ≥80 column as the sum of band averages (ignoring NaNs) ---
def safe_sum(values):
    total, any_valid = 0.0, False
    for v in values:
        if not (isinstance(v, float) and math.isnan(v)):
            total += v
            any_valid = True
    return float("nan") if not any_valid else total


avg_ge80 = []
for i in range(len(decade_ranges)):
    band_vals = [avg_results[band][i] for band in temp_bands]
    avg_ge80.append(safe_sum(band_vals))

# # Print table (now with ≥80 column)
# print(
#     f"{'Decade':<10}"
#     + "".join(f"{label:>12}" for label in band_labels)
#     + f"{'≥80':>12}"
# )
# print("-" * (10 + 12 * (len(temp_bands) + 1)))
# for idx, dec_label in enumerate(decade_labels):
#     row = f"{dec_label:<10}"
#     for band in temp_bands:
#         val = avg_results[band][idx]
#         cell = "-" if (isinstance(val, float) and math.isnan(val)) else f"{val:.2f}"
#         row += f"{cell:>12}"
#     val = avg_ge80[idx]
#     cell = "-" if (isinstance(val, float) and math.isnan(val)) else f"{val:.2f}"
#     row += f"{cell:>12}"
#     print(row)

# ---- Build table as text lines ----
lines = []
header = (
    f"{'Decade':<10}"
    + "".join(f"{label:>12}" for label in band_labels)
    + f"{'≥80':>12}"
)
lines.append(header)
lines.append("-" * (10 + 12 * (len(temp_bands) + 1)))

for idx, dec_label in enumerate(decade_labels):
    row = f"{dec_label:<10}"
    for band in temp_bands:
        val = avg_results[band][idx]
        cell = "-" if (isinstance(val, float) and math.isnan(val)) else f"{val:.2f}"
        row += f"{cell:>12}"
    val = avg_ge80[idx]
    cell = "-" if (isinstance(val, float) and math.isnan(val)) else f"{val:.2f}"
    row += f"{cell:>12}"
    lines.append(row)

# ---- Print to console ----
for line in lines:
    print(line)

# ---- Save to file ----
with open("portland_hot_days.txt", "w") as f:
    f.write("\n".join(lines))

print("Table saved to portland_hot_days.txt")

plot_hot_days(avg_results, decade_labels, filename="portland_hot_days.png")
