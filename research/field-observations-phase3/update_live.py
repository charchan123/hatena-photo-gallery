"""Compare a previous private build with the current approved upstream publication.

Build into a new directory only after validation. Reports stay outside Git.
"""
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime, timezone, timedelta, date
from hashlib import sha256
import json
from pathlib import Path

from build_live import build, catalogs, git, private, snapshot, encode
from live_model import inventory
from verify_live import read

JST=timezone(timedelta(hours=9))


def observations(pages, cutoff):
    raw=git("show",pages+":portal-data.json")
    portal=json.loads(raw)
    _,guides=catalogs(portal)
    events,_,_=inventory(portal,guides,cutoff)
    if not portal["observations"] or not guides:
        raise ValueError("Empty upstream data")
    rows={r["observation_id"]:r for r in portal["observations"]}
    if len(rows)!=len(portal["observations"]):
        raise ValueError("Duplicate upstream observation IDs")
    urls=Counter(row["src"].split("?")[0] for row in rows.values())
    accepted={key for key,row in rows.items()
              if urls[row["src"].split("?")[0]]==1 and inventory({"observations":[row]},guides,cutoff)[2]["accepted"]}
    return rows,accepted,{(key,day) for key,day,_,_ in events},raw


def changes(old,new,old_photos,new_photos,old_obs,new_obs):
    prior={s["id"]:s for s in old["species"]}
    current={s["id"]:s for s in new["species"]}
    shared=prior.keys()&current.keys()
    changed_identity=sorted(k for k in shared if any(prior[k].get(f)!=current[k].get(f) for f in ("name","scientific")))
    dropped=sorted(prior.keys()-current.keys())
    changed_fields={f:sorted(k for k in shared if prior[k].get(f)!=current[k].get(f))
                    for f in ("season","habitat","ecology")}
    def sample(book):
        daily=book.get("daily",{})
        if daily:
            return daily.get("all",{})
        cutoff=date.fromisoformat(book["asOf"])
        return {(cutoff+timedelta(days=7*i)).strftime("%m-%d"):row for i,row in enumerate(book["forecast"]["all"])}
    before,after=sample(old),sample(new)
    overlap=before.keys()&after.keys()
    def season_count(profile):
        return sum(stage!="all" for stage in profile["stages"].values())
    earlier,previous,old_events,_=old_obs
    later,accepted,events,_=new_obs
    return dict(
        upstream={"before":old["pages"],"after":new["pages"]},
        photos=dict(new=len(later.keys()-earlier.keys()),removed=len(earlier.keys()-later.keys()),
                     no_longer_accepted=len(previous-accepted),newly_accepted=len(accepted-previous),
                     retired_or_deleted=sum(bool(r.get("deleted") or r.get("retired")) and
                         not any(earlier.get(k,{}).get(f) for f in ("deleted","retired")) for k,r in later.items())),
        events=dict(new=len(events-old_events),removed=len(old_events-events)),
        guides=dict(added=sorted(k for k,s in current.items() if s["guide"] and not prior.get(k,{}).get("guide")),
                    changed_fields=changed_fields),
        representative=dict(added=sorted(new_photos.keys()-old_photos.keys()),
                            removed=sorted(old_photos.keys()-new_photos.keys()),
                            changed=sorted(k for k in new_photos.keys()&old_photos.keys() if new_photos[k]!=old_photos[k])),
        ranks=dict(compared=len(overlap),normal_changed=sum(before[d]["normal"]!=after[d]["normal"] for d in overlap),
                   reference_changed=sum(before[d]["reference"]!=after[d]["reference"] for d in overlap),
                   seasonal_count_changed=sum(season_count(before[d])!=season_count(after[d]) for d in overlap)),
        needs_review=dict(removed_ids=dropped,identity_changed=changed_identity),
    )


def photo_hashes(folder):
    return {p.stem:sha256(p.read_bytes()).hexdigest() for p in folder.glob("*.jpg")
            if not p.is_symlink()}


def update(previous,output,report,cache,at,pages):
    previous,output,report=map(private,(previous,output,report))
    if output.exists() or report.exists():
        raise ValueError("Output and report must be new")
    old=read(previous)
    if old.get("source")!="real":
        raise ValueError("Expected previous approved real build")
    new,_=snapshot(private(cache),pages,at,old["detail"])
    old_obs=observations(old["pages"],date.fromisoformat(old["asOf"]))
    if sha256(old_obs[3]).hexdigest()!=old["portalHash"]:
        raise ValueError("Previous portal does not match pinned build")
    new_obs=observations(pages,date.fromisoformat(new["asOf"]))
    photo_dir=previous/"representative-photos"
    from build_live import PHOTO,PAGES
    prior=photo_hashes(photo_dir)
    eligible={row["id"] for row in new["species"] if row["guide"] and row["photographed"]}
    approved={k:v for k,v in prior.items() if pages==PAGES and k in eligible and PHOTO.get(k)==v}
    delta=changes(old,new,prior,approved,old_obs,new_obs)
    report.write_text(encode(delta)+"\n",encoding="utf8")
    if any(delta["needs_review"].values()):
        raise ValueError("Species identity or ID changed. Keep the old build and review the local report.")
    if len(new_obs[0])<.8*len(old_obs[0]):
        raise ValueError("Unexpected upstream inventory reduction. Review before rebuilding.")
    build(output,cache,photo_dir,pages,at,old["detail"])


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("previous","output","report","cache"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--pages",help="Approved deploy SHA. Defaults to the locally fetched origin/gh-pages.")
    cli.add_argument("--at",type=datetime.fromisoformat,default=datetime.now(JST).replace(microsecond=0))
    args=cli.parse_args()
    update(args.previous,args.output,args.report,args.cache,args.at,args.pages or git("rev-parse","origin/gh-pages").decode().strip())
