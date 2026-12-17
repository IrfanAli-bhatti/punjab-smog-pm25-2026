"""Build Punjab district boundaries and centre points.

Source: pakdata/gisdata (district level = adm3), which is derived from GADM 4.1.
GADM data are free for academic and non-commercial use but may not be
redistributed, so this repository does NOT store the boundary file. Run this
script to download it.

Usage:
    python src/boundaries.py
"""
import json
import re
import urllib.request
from pathlib import Path

import geopandas as gpd
from shapely.geometry import MultiPolygon, Polygon
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parents[1]
URL = "https://raw.githubusercontent.com/pakdata/gisdata/master/PAK-GeoJSON/PAK_adm3.json"
CACHE = ROOT / "data" / "external" / "PAK_adm3.json"

# Fix spelling differences and parts of districts that GADM stores separately
RENAME = {
    "Gujarat": "Gujrat",
    "Dera Ghazi Kha": "Dera Ghazi Khan",
    "Attok": "Attock",
    "Rahimyar Khan": "Rahim Yar Khan",
    "Rajan Pur": "Rajanpur",
}


def _clean(geom):
    parts = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    polys = []
    for p in parts:
        rings = [r for r in p if len(r) >= 4]  # drop broken rings in the simplified file
        if rings:
            polys.append(Polygon(rings[0], rings[1:]))
    return make_valid(MultiPolygon(polys) if len(polys) > 1 else polys[0])


def load_punjab_districts(path=CACHE):
    if not Path(path).exists():
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, path)
    data = json.load(open(path))
    rows = []
    for f in data["features"]:
        p = f["properties"]
        if p["NAME_1"] != "Punjab":
            continue
        name = re.sub(r"\s+\d+$", "", p["NAME_3"]).strip()
        rows.append({"district": RENAME.get(name, name), "geometry": _clean(f["geometry"])})
    g = gpd.GeoDataFrame(rows, crs=4326).dissolve(by="district").reset_index()
    utm = g.to_crs(32643)
    g["area_km2"] = (utm.area / 1e6).round(0)
    c = utm.centroid.to_crs(4326)
    g["lat"], g["lon"] = c.y.round(3), c.x.round(3)
    return g


if __name__ == "__main__":
    g = load_punjab_districts()
    out = ROOT / "data" / "processed" / "district_centroids.csv"
    g[["district", "lat", "lon", "area_km2"]].to_csv(out, index=False)
    print(f"{len(g)} districts saved to {out}")
