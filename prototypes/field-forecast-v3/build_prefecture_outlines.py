"""Build display-only prefecture outlines from the existing rounded municipal SVG paths. Requires shapely."""
from pathlib import Path
import json, re
from collections import defaultdict
from shapely.geometry import Polygon
from shapely.ops import unary_union
out = Path(__file__).resolve().parent
rows=json.loads((out/'boundaries.js').read_text().split('= ',1)[1].strip().rstrip(';'))
by=defaultdict(list)
for row in rows:
 for r in re.findall(r'M([^Z]+)Z',row['path']):
  p=Polygon([tuple(map(float,t.split(','))) for t in r.split()]).buffer(0)
  if not p.is_empty: by[row['parent']].append(p)
# Close only screen-scale rounding gaps. Outline is reference illustration.
def path(g):
 if g.geom_type=='Polygon':
  return ''.join('M'+' '.join(f'{x:.2f},{y:.2f}' for x,y in list(r.coords)[:-1])+'Z' for r in [g.exterior,*g.interiors])
 return ''.join(path(q) for q in g.geoms if q.geom_type in ('Polygon','MultiPolygon'))
outlines=[{'parent':code,'path':path(unary_union(polys).buffer(.18).buffer(-.18))} for code,polys in sorted(by.items())]
(out/'prefecture-outlines.js').write_text('// Derived from rounded N03 municipality screen paths; illustrative, not survey data.\nglobalThis.NAV_PREFECTURE_OUTLINES = '+json.dumps(outlines,ensure_ascii=False,separators=(',',':'))+';\n')
