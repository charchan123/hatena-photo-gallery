"""Project the two pinned N03 GeoJSON files into screen-space paths."""
from collections import defaultdict
import json
import math
from pathlib import Path
import sys


PREFECTURES = {"静岡県": "22", "山梨県": "19"}
CITY_CODES = {"静岡市": "22100", "浜松市": "22130"}
LABELS = {"22100", "22130", "22207", "22213", "19201", "19202", "19212"}


def build(features):
    points = defaultdict(list)
    metadata = {}
    for f in features:
        p = f["properties"]
        code = p["N03_007"]
        prefecture = PREFECTURES[p["N03_001"]]
        name = p.get("N03_004")
        if not code or not name:
            continue
        if name.endswith("区") and p.get("N03_003") in CITY_CODES:
            name = p["N03_003"]
            code = CITY_CODES[name]
        geo = f["geometry"]
        polygons = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
        points[code].extend(polygons)
        metadata[code] = {"id": code, "name": name, "parent": prefecture}
    # Round only projected screen coordinates. Keep every N03 municipality;
    # tiny offshore parts may collapse at this display scale.
    same_scale = math.cos(math.radians(35.4))
    all_points = [(x * same_scale, y) for polygons in points.values()
                  for rings in polygons for ring in rings for x, y in ring]
    xmin, xmax = min(x for x, _ in all_points), max(x for x, _ in all_points)
    ymin, ymax = min(y for _, y in all_points), max(y for _, y in all_points)
    scale = min(454 / (xmax - xmin), 356 / (ymax - ymin))

    def screen(p):
        x = 23 + (p[0] * same_scale - xmin) * scale
        y = 17 + (ymax - p[1]) * scale
        return round(x, 1), round(y, 1)

    result = []
    for code, polygons in sorted(points.items()):
        entry = metadata[code]
        paths = []
        for rings in polygons:
            for ring in rings:
                projected = [screen(p) for p in ring[:-1]]
                distinct = [p for i, p in enumerate(projected) if i == 0 or p != projected[i - 1]]
                shoelace = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(distinct, distinct[1:] + distinct[:1]))
                if len(set(distinct)) >= 3 and abs(shoelace) > 0.6:
                    paths.append("M" + " ".join(f"{x:g},{y:g}" for x, y in distinct) + "Z")
        assert paths, code
        if code in LABELS:
            ring = max((r for rings in polygons for r in rings), key=len)
            xs, ys = zip(*(screen(p) for p in ring))
            entry["label"] = [round((max(xs)+min(xs))/2, 1), round((max(ys)+min(ys))/2, 1)]
        entry["path"] = "".join(paths)
        result.append(entry)
    return result


if __name__ == "__main__":
    features = [feature for filename in sys.argv[1:] for feature in
                json.loads(Path(filename).read_text(encoding="utf-8"))["features"]]
    rows = build(features)
    print('// N03 2021 administrative boundaries. Screen coordinates only. See README.')
    print("globalThis.NAV_BOUNDARIES = [")
    print(",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows))
    print("];")
