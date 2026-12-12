"""Local cross-checks from the raw published snapshot, independent of the build functions."""
from collections import defaultdict,Counter
from datetime import date
import json
import math
from pathlib import Path
import re
import subprocess
import sys


def read(folder):
    return json.loads((folder/"demo.js").read_text(encoding="utf8").split(" = ",1)[1].strip()[:-1])


def verify(private,portable):
    data=read(private)
    safe=read(portable)
    assert data["detail"] and not safe["detail"]
    assert set(safe["forecast"])=={"all"} and set(safe["counts"])=={"all","national"}
    assert safe["forecast"]["all"]==data["forecast"]["all"]
    assert safe["counts"]["all"]=={k:v for k,v in data["counts"]["all"].items() if len(v)>=3}
    assert safe["counts"]["national"]==data["counts"]["national"]
    assert not re.search(r'observation_id|https?://|[0-9]{4}-[0-9]{2}-[0-9]{2}',json.dumps([data["counts"],data["forecast"]]))
    src=json.loads(subprocess.check_output(["git","show",data["pages"]+":portal-data.json"]))
    cutoff=date.fromisoformat(data["asOf"])
    approved={r["mushroom_master_id"]:r["gallery_name"] for r in src["subjects"] if r["knowledge_available"]}
    assert approved=={s["id"]:s["name"] for s in data["species"] if s["guide"]}
    rows=src["observations"]
    assert len({r["observation_id"] for r in rows})==len(rows)==len({r["src"].split("?")[0] for r in rows})
    visits=defaultdict(set)
    for r in rows:
        c=r["classification"]
        key=r.get("mushroom_master_id")
        if (not key or c["status"]!="confirmed_named_mushroom" or c.get("subject_type")!="mushroom" or
            c.get("subject_state_status")!="accepted_subject" or c.get("taxonomy_match_type")!="canonical_exact"
            or approved.get(key)!=r["gallery_name"] or c.get("taxonomy_canonical_name")!=r["gallery_name"] or
            any(r.get(k) for k in ["deleted","retired","multi_subject"])): continue
        capture=r.get("capture") or {}
        if capture.get("date_source")!="exif" or not capture.get("date"):continue
        day=date.fromisoformat(capture["date"])
        m=re.match(r"^\s*(\d+)年(\d+)月(\d+)日\s*(.*)",r["article"]["title"])
        if not m or day!=date(*map(int,m.groups()[:3])) or day>=cutoff or re.match(r"[〜～~–、，,-]",m[4]):continue
        visits[key,day].add(re.sub(r"[（(]?[前後中]編[)）]?$","",m[4]).strip())
    text=(private/"boundaries.js").read_text(encoding="utf8")
    areas={r["name"]:r["id"] for r in json.loads(text.split(" = ",1)[1].strip()[:-1]) if r["id"] in data["forecast"]}
    expected=defaultdict(lambda:defaultdict(Counter))
    for (key,day),labels in visits.items():
        city=areas.get(next(iter(labels)).removeprefix("静岡県").removeprefix("山梨県")) if len(labels)==1 else None
        for area in ["all",city]:
            if not area:continue
            expected[area][day.strftime("%Y-%m")][key]+=1
            expected[area]["w"+str((day-cutoff).days//7)][key]+=1
    assert len(expected)>=3
    for area,values in expected.items():
        assert values==data["counts"][area],"source aggregation mismatch"
    for i,f in enumerate(data["forecast"]["all"]):
        season=Counter()
        target=date.fromordinal(cutoff.toordinal()+7*i)
        for k,day in sorted(visits,key=lambda pair:(pair[1],pair[0])):
            delta=abs((target.replace(year=2000)-day.replace(year=2000)).days)
            season[k]+=math.exp(-min(delta,366-delta)**2/(2*35**2))
        assert sorted(season,key=lambda k:(-season[k],k))==f["normal"]
    for frames in data["forecast"].values():
        for frame in frames:
            ids=frame["normal"]+[k for k,_ in frame["reference"]]
            assert len(ids)==len(set(ids))
    print("Independent checks: %d species-days, %d municipal cells (week + month), 5 all-area ranks" %
          (len(visits),sum(len(v) for k,v in expected.items() if k!="all")))


if __name__=="__main__":
    verify(*map(Path,sys.argv[1:]))
