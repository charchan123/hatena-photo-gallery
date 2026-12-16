"""Match Phase 2 private CSV to the pinned public portal. No approval or master edits."""
import argparse
from collections import Counter, defaultdict
from datetime import date
import csv
import io
import json
from pathlib import Path
from zipfile import ZipFile

from build_live import PAGES, catalogs, git, private
from live_model import inventory, headline, civil


def review(path, cutoff):
    portal=json.loads(git("show",PAGES+":portal-data.json"))
    _, guides=catalogs(portal)
    accepted,_,_=inventory(portal,guides,cutoff)
    events={(k,d) for k,d,_,_ in accepted}
    photos={r["observation_id"]:r for r in portal["observations"]}
    with ZipFile(path) as bundle:
        old={r["観測ID"] for r in csv.DictReader(io.StringIO(bundle.read("photo-review.csv").decode("utf-8-sig")))}
    counts=Counter()
    groups=defaultdict(list)
    for ident in sorted(old):
        row=photos.get(ident)
        if not row:
            counts["no_longer_in_portal"]+=1
            continue
        k=row.get("mushroom_master_id")
        capture=row.get("capture") or {}
        shot=civil(capture.get("date"))
        title,(region,_)=headline((row.get("article") or {}).get("title"))
        reason=row["classification"]["status"]
        candidates=[d for d in {shot,title} if d and d<cutoff]
        if inventory({"observations":[row]},guides,cutoff)[0]:
            counts["already_accepted"]+=1
            continue
        if (k not in guides or guides[k]!=row["gallery_name"] or not candidates
                or any(row.get(f) for f in ("deleted","retired","multi_subject"))):
            counts["hold_identity_or_date"]+=1
            continue
        if shot and shot==title and capture.get("date_source")=="exif" and reason in {"legacy_review","legacy_undetected"}:
            kind="batch_identity_review"
        else:
            kind="individual_review"
        counts[kind]+=1
        groups[k,tuple(sorted(candidates)),kind].append(dict(observation=ident,region=region,reason=reason))
    ranked=[]
    for (k,days,kind),rows in groups.items():
        gain=sum((k,d) not in events for d in days)
        ranked.append(dict(kind=kind,species=k,possible_days=[str(d) for d in days],upper_bound=min(gain,len(rows)),photos=rows))
    ranked.sort(key=lambda r:(r["kind"],-r["upper_bound"],-len(r["photos"]),r["species"],r["possible_days"]))
    unique={kind:len({(r["species"],d) for r in ranked if r["kind"]==kind and r["upper_bound"]
                           for d in r["possible_days"] if (r["species"],date.fromisoformat(d)) not in events})
            for kind in ("batch_identity_review","individual_review")}
    return dict(previous=len(old),photos=dict(counts),groups=dict(Counter(r["kind"] for r in ranked)),
                possible_species_day_upper_bounds={kind:min(n,sum(r["upper_bound"] for r in ranked if r["kind"]==kind)) for kind,n in unique.items()}),ranked


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("phase2_zip",type=Path)
    cli.add_argument("private_output",type=Path)
    args=cli.parse_args()
    summary,queue=review(private(args.phase2_zip),date(2026,12,13))
    with private(args.private_output).open("x",encoding="utf-8") as target:
        json.dump(queue,target,ensure_ascii=False,indent=2)
    print(json.dumps(summary,ensure_ascii=False))
