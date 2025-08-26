#!/usr/bin/env python3
import csv
import os
from datetime import date, timedelta
from dateutil.parser import isoparse
import requests

# ---- Config ----
CSV_PATH = "pdx_temps_new.csv"  # your existing CSV
LAT, LON = 45.5958, -122.6092  # near PDX (NOAA station location)
TZ = "America/Los_Angeles"
START_DEFAULT = "2024-01-01"  # used if file has no rows yet


def last_date_in_csv(path: str) -> date | None:
    if not os.path.exists(path):
        return None
    last = None
    with open(path, newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            last = isoparse(row["date"]).date()
    return last


def fetch_open_meteo(lat, lon, start_date: date, end_date: date, tz: str):
    """Fetch daily max/min temps in °F for a lat/lon & date range."""
    url = (
        "https://archive-api.open-meteo.com/v1/archive"
        f"?latitude={lat}&longitude={lon}"
        f"&start_date={start_date.isoformat()}&end_date={end_date.isoformat()}"
        "&daily=temperature_2m_max,temperature_2m_min"
        "&temperature_unit=fahrenheit"
        f"&timezone={tz}"
    )
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    data = resp.json()

    # Expect parallel arrays: time, temperature_2m_max, temperature_2m_min
    daily = data.get("daily", {})
    times = daily.get("time", [])
    tmaxs = daily.get("temperature_2m_max", [])
    tmins = daily.get("temperature_2m_min", [])

    rows = []
    for d, tmax, tmin in zip(times, tmaxs, tmins):
        if tmax is None or tmin is None:
            continue
        rows.append({"date": d, "tmax": round(tmax), "tmin": round(tmin)})
    return rows


def append_rows(path: str, rows: list[dict]):
    """Append rows (date,tmax,tmin) to CSV."""
    file_exists = os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "tmax", "tmin"])
        if not file_exists:
            w.writeheader()
        for r in rows:
            w.writerow(r)


def main():
    # figure out date range to fetch
    last = last_date_in_csv(CSV_PATH)
    start = (last + timedelta(days=1)) if last else isoparse(START_DEFAULT).date()
    end = date.today() - timedelta(days=1)  # “yesterday” to avoid partial today

    if start > end:
        print("CSV already up to date.")
        return

    print(f"Fetching Portland highs/lows from {start} to {end} via Open-Meteo…")
    rows = fetch_open_meteo(LAT, LON, start, end, TZ)
    if not rows:
        print("No rows returned (source may be lagging for the most recent days).")
        return

    append_rows(CSV_PATH, rows)
    print(f"Appended {len(rows)} rows. Last date now: {rows[-1]['date']}")
    print(f"CSV: {CSV_PATH}")


if __name__ == "__main__":
    main()
