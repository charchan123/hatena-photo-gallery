"""Derive exterior selection strokes from the bundled display paths.

Run with Shapely 2.1.2. Coordinates are SVG display units; the original
administrative paths, fills and labels remain the map's source.
"""
import json
from pathlib import Path

from shapely import make_valid, union_all
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent


def dissolved_outline(path):
    rings = [segment.rstrip("Z").split() for segment in path.split("M")[1:]]
    parts = [make_valid(Polygon([tuple(map(float, pair.split(","))) for pair in ring]))
             for ring in rings]
    # Dissolve shared ward edges while preserving disconnected islands.
    union = union_all(parts)
    def exterior_polygons(geometry):
        if geometry.geom_type == "Polygon":
            yield geometry
        elif hasattr(geometry, "geoms"):
            for part in geometry.geoms:
                yield from exterior_polygons(part)

    polygons = exterior_polygons(union)
    output = []
    for polygon in polygons:
        points = list(polygon.exterior.coords)[:-1]
        output.append("M" + " ".join(f"{x:.2f},{y:.2f}" for x,y in points) + "Z")
    return "".join(output)


def main():
    js = (HERE / "ui/boundaries.js").read_text(encoding="utf-8")
    boundaries = json.loads(js.split(" = ", 1)[1].rstrip().removesuffix(";"))
    repaired = {row["id"]: dissolved_outline(row["path"]) for row in boundaries
                if row["path"].count("M") > 1}
    (HERE / "selection-outlines.json").write_text(json.dumps(repaired,indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    main()
