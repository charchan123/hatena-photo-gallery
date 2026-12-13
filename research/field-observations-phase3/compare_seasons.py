"""Evaluate on pinned observational cohorts without writing species/date rows."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

from build_live import FIXED, PORTAL_SHA, DATASETS, catalogs, git, private
from analyze import load_observations
from live_model import season_words, seasonal_stage, together, circular, external_scores


def phase_one(folder):
    source="research/field-weather-phase1"
    for name in ("analysis","weather","weather_report"):
        (folder/(name+".py")).write_bytes(git("show","d34b446:"+source+"/"+name+".py"))
    sys.path.insert(0,str(folder))
    import analysis
    return analysis


def compare(phase, portal):
    events,_=phase.inventory(portal,date(2026,12,8))
    master,_=catalogs(portal)
    train=[e for e in events if e.day.year<2026]
    test=[e for e in events if e.day.year==2026]
    # Fixed archive extent. With an optional archived download, coverage is verified directly.
    def archive_range(event):
        return event.point and date(2024,9,15)<=event.day<=date(2026,11,30)
    return train,test,master,archive_range


def evaluate(train,test,master,covered,vouchers,guide_months=None):
    counts=defaultdict(Counter)
    sizes=defaultdict(list)
    by_area=defaultdict(Counter)
    for current in test:
        local=[e for e in train if current.point and current.point==e.point and covered(e)]
        main=covered(current) and len({e.species for e in local})>=10
        scores=Counter()
        distances=defaultdict(list)
        for e in train:
            weight=0
            if e in local:
                weight=1
            elif not (current.point and current.point==e.point):
                if current.region==e.region and e.region not in ("unknown","conflict"):
                    weight=.25
                elif current.region.startswith("fuji") and e.region.startswith("fuji"):
                    weight=.12
            if weight:
                scores[e.species]+=weight*together(current.day,e.day)
                distances[e.species].append(circular(current.day,e.day))
        order=sorted(scores,key=lambda k:(-scores[k],k))
        region="同じ市の学習あり" if local else "同じ市の学習なし"
        by_area[region].update(samples=1,with_model_candidates=bool(order),
            all_covered=int(current.species in order),season_covered=int(current.species in distances and seasonal_stage(distances[current.species])!="all"))
        top=max(scores.values(),default=0)
        def literature(key):
            if guide_months is not None:
                return current.day.month in guide_months.get(key,set())
            body=master[key].get("season") or {}
            return isinstance(body,dict) and bool(body.get("source_ids")) and current.day.month in season_words(body.get("summary") or "")
        methods={
            "all":lambda k:True,
            "within_42":lambda k:min(distances[k])<=42,
            "multiple_records":lambda k:len(distances[k])>=2,
            "absolute_025":lambda k:scores[k]>=.25,
            "relative_025":lambda k:scores[k]>=.25*top,
            "within_42_or_guide":lambda k:min(distances[k])<=42 or literature(k),
            "season":lambda k:seasonal_stage(distances[k])!="all",
            "highlight":lambda k:seasonal_stage(distances[k])=="highlight",
        }
        outside=external_scores(current.day,current.region,vouchers)
        reference=[k for k in sorted(outside,key=lambda k:(-outside[k],k)) if k not in scores]
        nearby=[k for k in reference if min(circular(current.day,day) for day,_ in vouchers[k])<=56]
        for cohort in ["all83", "main38" if main else "other45"]:
            for name,ids in [("external_full",reference),("external_within_56",nearby)]:
                counts[cohort,name].update(observations=1, covered=int(current.species in ids),
                    top5=int(current.species in ids[:5]), top10=int(current.species in ids[:10]))
                sizes[cohort,name].append(len(ids))
            for name,keep in methods.items():
                ids=[k for k in order if keep(k)]
                row=counts[cohort,name]
                key=current.species
                row.update(observations=1, covered=int(key in ids), top5=int(key in ids[:5]), top10=int(key in ids[:10]),
                           removed=int(key in order and key not in ids),
                           sparse_removed=int(len(distances.get(key,()))==1 and key not in ids))
                sizes[cohort,name].append(len(ids))
    return {cohort:{name:dict(row, median=median(sizes[cohort,name]))
                    for (c,name),row in counts.items() if c==cohort} for cohort in ("all83","main38","other45")},dict(by_area)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--cache",type=Path,required=True)
    cli.add_argument("--published-guide",action="store_true",help="Separate retrospective comparison with current deployed guide")
    cli.add_argument("--weather-cache",type=Path, help="Optional existing Phase 1 archive, no fetching")
    args=cli.parse_args()
    raw=git("show",FIXED+":portal-data.json")
    if sha256(raw).hexdigest()!=PORTAL_SHA:
        raise SystemExit("Fixed portal mismatch")
    with TemporaryDirectory() as folder:
        phase=phase_one(Path(folder))
        train,test,master,covered=compare(phase,json.loads(raw))
        if args.weather_cache:
            from weather import checked_daily
            from weather_report import checked_bytes
            weather={point:checked_daily(json.loads(checked_bytes(args.weather_cache,"archive_"+point))) for point in phase.POINTS}
            def covered(event):
                return "rain_14" in phase.analyze_conditions(event.day,weather.get(event.point,{}))
        _, guides=catalogs(json.loads(raw))
        _, rows,_=load_observations(private(args.cache),set(guides))
        vouchers={key:sorted({(date.fromisoformat(r["stamp"]),r["province"]) for r in records
                             if r["agency"] in DATASETS and len(r["stamp"])==10 and r["stamp"]<"2026"})
                  for key,records in rows.items()}
        months=None
        research={}
        if args.published_guide:
            from build_live import published,identity
            from live_model import HOLD
            pages=git("rev-parse","origin/gh-pages").decode().strip()
            latest,approved=catalogs(json.loads(git("show",pages+":portal-data.json")))
            months={}
            for k,name in sorted(approved.items()):
                if k not in master or k in HOLD or identity(master[k])!=identity(latest[k]):
                    continue
                fields=published(pages,name)
                if fields["sources"] and fields["scientific"]==identity(latest[k])[1]:
                    window=season_words(fields["season"])
                    if window:
                        months[k]=window
            earliest=git("log","--reverse","--first-parent","--format=%cI",pages).decode().splitlines()[0][:10]
            research={"published":pages,"scope":"Latest guide used retrospectively (no historical applicability assumed)",
                      "eligibleGuideSpecies":len(months),"earliestAvailableFirstParentDate":earliest,
                      "evalDaysWithoutPriorArchivalDeployment":sum(not git("rev-list","-1","--first-parent",
                           "--before="+day.isoformat()+"T00:00:00+09:00",pages).strip() for day in sorted({e.day for e in test})),
                      "distinctEvalDays":len({e.day for e in test})}
        result,areas=evaluate(train,test,master,covered,{k:v for k,v in vouchers.items() if v},months)
        for cohort,expected in (("all83",83),("main38",38),("other45",45)):
            if result[cohort]["all"]["observations"]!=expected:
                raise SystemExit("Cohort mismatch")
        print(json.dumps({"cohortCoverage":"verified archive" if args.weather_cache else "archive extent proxy", "areas":areas,"results":result,**({"guideResearch":research} if research else {})},indent=2))
