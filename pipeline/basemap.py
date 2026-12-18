#!/usr/bin/env python3
"""Offline base map (app/data/basemap.json): land, lakes and big rivers for the map's area, from Natural Earth
(public domain), simplified. Shown under the tiles, and alone when there is no internet.

  python3 pipeline/basemap.py --ne corpora/natural-earth-vector/geojson
"""
import argparse, json
from pathlib import Path
from shapely.geometry import shape, box, mapping

# Spain to China, and the eastern United States (the Latter-day Saint scriptures)
BOXES = [(-22.0, -6.0, 128.0, 62.0), (-100.0, 24.0, -66.0, 50.0)]
OUT = Path(__file__).resolve().parent.parent / "app" / "data" / "basemap.json"

def layer(ne, name, tol, keep=lambda pr: True):
    out = []
    feats = json.load(open(ne / f"{name}.geojson", encoding="utf-8"))["features"]
    for b in BOXES:
        clip = box(*b)
        for f in feats:
            if not keep(f.get("properties") or {}):
                continue
            s = shape(f["geometry"])
            if not s.intersects(clip):
                continue
            s = s.intersection(clip).simplify(tol, preserve_topology=True)
            if not s.is_empty:
                out.append(json.loads(json.dumps(mapping(s)), parse_float=lambda x: round(float(x), 3)))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ne", required=True)
    ne = Path(ap.parse_args().ne)
    data = {"land": layer(ne, "ne_50m_land", 0.015),
            "lake": layer(ne, "ne_50m_lakes", 0.005),
            "river": layer(ne, "ne_50m_rivers_lake_centerlines", 0.01, lambda pr: (pr.get("scalerank") or 9) <= 6),
            "src": "Natural Earth (public domain), naturalearthdata.com"}
    OUT.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT}: {OUT.stat().st_size // 1024} KB")

if __name__ == "__main__":
    main()
