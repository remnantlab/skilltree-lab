"""Rebuild skilltree_gen/data/{snt,asterisms}.lines.json.

Inputs (not kept in the repo):
  western_SnT/index.json and western/index.json from github.com/Stellarium/stellarium-skycultures
  (Sky & Telescope figures and western asterisms, CC BY-SA), and star positions by Hipparcos number
  from d3-celestial data/stars.*.json (BSD-3-Clause).

  python tools/build_figures.py snt.json western.json stars6.json [stars8.json ...]

Lines become d3-style GeoJSON: RA in degrees from -180 to 180, Dec in degrees, one MultiLineString
per figure. A figure with a star no star file knows is left out and named on stderr.
"""
import json
import re
import sys
from pathlib import Path

snt_path, western_path, *star_paths = sys.argv[1:]
pos: dict[int, list[float]] = {}
for p in star_paths:
    for f in json.loads(Path(p).read_text("utf-8"))["features"]:
        pos.setdefault(int(f["id"]), f["geometry"]["coordinates"])


def strokes(lines):
    out = []
    for line in lines:
        hips = [h for h in line if isinstance(h, int)]   # S&T marks some strokes "thin"; the stars stay
        if len(hips) > 1:
            out.append(hips)
    return out


def feature(fid, name, lines, skipped):
    missing = sorted({h for s in lines for h in s if h not in pos})
    if missing:
        skipped.append(f"{fid}: no position for HIP {missing}")
        return None
    return {"type": "Feature", "id": fid, "properties": {"name": name},
            "geometry": {"type": "MultiLineString", "coordinates": [[pos[h] for h in s] for s in lines]}}


skipped: list[str] = []
snt = json.loads(Path(snt_path).read_text("utf-8"))
cons = [feature(c["iau"], c.get("common_name", {}).get("english", c["iau"]), strokes(c["lines"]), skipped)
        for c in snt["constellations"]]
western = json.loads(Path(western_path).read_text("utf-8"))
asts = []
for a in western["asterisms"]:
    name = a.get("common_name", {}).get("english")
    if a.get("is_ray_helper") or not name:
        continue
    slug = re.sub(r"[^a-z0-9]+", "_", re.sub(r"\(.*?\)", "", name).lower()).strip("_")
    asts.append(feature(slug, name, strokes(a["lines"]), skipped))
out = Path(__file__).resolve().parent.parent / "skilltree_gen" / "data"
for fname, feats in (("snt.lines.json", cons), ("asterisms.lines.json", asts)):
    feats = [f for f in feats if f]
    (out / fname).write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")),
                             "utf-8")
    print(f"{fname}: {len(feats)} figures")
for s in skipped:
    print("left out", s, file=sys.stderr)
