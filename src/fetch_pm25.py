"""Download daily PM2.5 for Punjab district centre points from the Open-Meteo
Air Quality API (CAMS global model) and save a tidy CSV.

Usage:
    python src/fetch_pm25.py --start 2026-10-01 --end 2026-12-16

Notes:
- Open-Meteo returns hourly values. We average the 24 hours of each local day
  (Asia/Karachi) to get a daily mean.
- These are model estimates on a ~45 km grid, not ground station readings.
"""
import argparse
import json
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
API = "https://air-quality-api.open-meteo.com/v1/air-quality"


def fetch(lats, lons, start, end):
    url = (
        f"{API}?latitude={','.join(map(str, lats))}&longitude={','.join(map(str, lons))}"
        f"&hourly=pm2_5&start_date={start}&end_date={end}"
        "&timezone=Asia%2FKarachi&domains=cams_global"
    )
    with urllib.request.urlopen(url, timeout=120) as r:
        data = json.load(r)
    return data if isinstance(data, list) else [data]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-10-01")
    ap.add_argument("--end", default="2026-12-16")
    args = ap.parse_args()

    pts = pd.read_csv(ROOT / "data" / "processed" / "district_centroids.csv")
    names = list(pts.district) + ["Islamabad (comparison)"]
    lats = list(pts.lat) + [33.684]
    lons = list(pts.lon) + [73.048]

    rows = []
    for name, qlat, qlon, loc in zip(names, lats, lons, fetch(lats, lons, args.start, args.end)):
        h = pd.DataFrame({"time": loc["hourly"]["time"], "pm25": loc["hourly"]["pm2_5"]})
        h["date"] = h.time.str[:10]
        daily = h.groupby("date").pm25.agg(["mean", "count"]).reset_index()
        for _, d in daily.iterrows():
            rows.append(dict(
                district=name, query_lat=qlat, query_lon=qlon,
                grid_lat=round(loc["latitude"], 2), grid_lon=round(loc["longitude"], 2),
                date=d.date, pm25_daily_mean=round(d["mean"], 1), hours=int(d["count"]),
            ))
    out = pd.DataFrame(rows)
    out = out[out.hours == 24].drop(columns="hours")
    path = ROOT / "data" / "raw" / "pm25_daily_open_meteo_cams.csv"
    out.to_csv(path, index=False)
    print(f"Saved {len(out)} rows to {path}")


if __name__ == "__main__":
    main()
