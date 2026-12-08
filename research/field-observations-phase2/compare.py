"""Same-date ranking comparison against immutable Phase 1 input and model."""
import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
from hashlib import sha256
import json
from math import exp
from pathlib import Path
import re
from statistics import fmean, median
import subprocess
import sys
from tempfile import TemporaryDirectory

from external import HOLD, load_inventory, save
from phase1_import import ROOT,load

PUBLIC_SAFE_PROVINCES={"shizuoka","yamanashi"}
NEIGHBORS={"kanagawa","nagano","aichi","saitama","tokyo"}
AS_OF=date(2026,12,8)
CUTOFF=date(2026,1,1)
LABELS={"早春":[2,3],"春":[3,4,5],"初夏":[5,6],"夏":[6,7,8],
        "晩夏":[8,9],"初秋":[9,10],"秋":[9,10,11],"晩秋":[10,11],
        "初冬":[11,12],"冬":[12,1,2]}


def band(n):
    return "<10" if n<10 else f"{n//10*10}–{n//10*10+9}"


def season_words(text):
    # Use only unambiguous published labels, not regional narrative or calendar inference.
    text=text.strip().removesuffix("。")
    if text in ("通年","一年中","ほぼ通年"):
        return set(range(1,13))
    if text in LABELS:
        return set(LABELS[text])
    tokens=re.split("から|〜|～|－|-",text)
    if len(tokens)!=2 or any(k not in LABELS for k in tokens):
        return set()
    start,end=LABELS[tokens[0]][0],LABELS[tokens[-1]][-1]
    return set(range(start,end+1) if start<=end else [*range(start,13),*range(1,end+1)])


def guide(portal, phase1, target):
    # Keep the literature prior constant when production editorial text changes.
    sys.path.insert(0,str(ROOT))
    with TemporaryDirectory(prefix="field2-guide-") as private:
        directory=Path(private)
        (directory/"data").mkdir()
        for name in ("taxonomy-display-ja.json","guide-editorial-overrides.json"):
            path=f"data/{name}"
            raw=subprocess.check_output(["git","show",f"{phase1.MAIN}:{path}"],cwd=ROOT)
            (directory/path).write_bytes(raw)
        views=phase1.guide_information(portal,directory)
    months={}
    gaps=[]
    for subject in portal["subjects"]:
        key=subject.get("mushroom_master_id")
        if key not in target:
            continue
        k=views.get(subject["gallery_name"],{}).get("knowledge") or {}
        if not k.get("source_ids") and not k.get("sources"):
            continue
        body={x["label"]:x["value"] for x in k["rows"]}
        good=season_words(body.get("資料に記載された発生時期",""))
        if good and key not in HOLD:
            months[key]=good
        if body.get("生態") in (None,"未確認"):
            gaps.append(key)
    return months,sorted(set(gaps))


def archive(cache):
    """Daily weather approximated from fixed one-day-lead GFS hourly predictions."""
    from weather import POINTS
    output={}
    stats={}
    for point in POINTS:
        path=cache/f"previous_eval_{point}.raw"
        if not path.exists():
            continue
        doc=json.loads(path.read_bytes())
        if doc.get("utc_offset_seconds")!=32400:
            raise ValueError("expected Japan civil dates")
        source=doc["hourly"]
        days=defaultdict(dict)
        for stamp,temp,rain in zip(source["time"],source["temperature_2m_previous_day1"],
                                   source["precipitation_previous_day1"],strict=True):
            hour=int(stamp[11:13])
            day=date.fromisoformat(stamp[:10])
            if hour in days[day]:
                raise ValueError("duplicate hour")
            days[day][hour]=(temp,rain)
        accepted={}
        for day,samples in days.items():
            if len(samples)!=24 or any(None in v for v in samples.values()):
                continue
            temp=[v[0] for v in samples.values()]
            # Hourly precipitation describes the preceding hour. Sum hours 01–24
            # for the civil day, using the next timestamp only for the elapsed last hour.
            end=days.get(day+timedelta(days=1),{}).get(0)
            if end is None or end[1] is None:
                continue
            rain=sum(samples[h][1] for h in range(1,24))+end[1]
            accepted[day]=(fmean(temp),max(temp),min(temp),rain)
        output[point]=accepted
        meta=json.loads((cache/f"previous_eval_{point}.json").read_bytes())
        assert sha256(path.read_bytes()).hexdigest()==meta["sha256"]
        stats[point]={"from_jst":min(days).isoformat(),"through_jst":max(days).isoformat(),
                      "complete_daily_windows":len(accepted),"raw_hours":len(source["time"]),**meta}
    return output,stats


def assemble_external(cache, keys):
    statuses=Counter()
    flags=Counter()
    counts=Counter()
    periods=Counter()
    agencies=Counter()
    by_region=defaultdict(set)
    data={}
    query_log=[]
    raw={}
    token_info=defaultdict(set)
    for species in sorted(keys):
        if species in HOLD:
            statuses["held_scope"]+=1
            continue
        path=cache/"gbif-v2"/(species+".json")
        if not path.exists():
            statuses["not_retrieved"]+=1
            continue
        obj=json.loads(path.read_text())
        raw[species]=obj
        if "accepted" in obj:
            token_info[obj["accepted"]].add(species)
        assert all(r["agency"] in ("TNS","KPM") and date.fromisoformat(r["day"]) < CUTOFF for r in obj["rows"])
        query_log.append(obj["query_at_utc"])
    by_token=defaultdict(set)
    for species,obj in raw.items():
        if len(token_info.get(obj.get("accepted"),()))>1:
            statuses["ambiguous_id"]+=1
        else:
            statuses[obj["match"]]+=1
            for row in obj["rows"]:
                by_token[row["token"]].add((species,row["day"],row["province"]))
        flags.update(obj["flags"])
        counts["returned"]+=obj["returned"]
        counts["total_matches_queries"]+=obj["total"]
        counts["truncated_queries"]+=obj["total"]>obj["returned"]
    counts["conflicting_specimen_tokens"]=sum(len(v)>1 for v in by_token.values())
    for species,obj in raw.items():
        if len(token_info.get(obj.get("accepted"),()))>1:
            continue
        unique={}
        for row in obj["rows"]:
            if len(by_token[row["token"]])!=1:
                continue
            if row["token"] in unique:
                counts["duplicate_or_mirrored_vouchers"]+=1
                continue
            unique[row["token"]]=row
        events=set()
        for row in unique.values():
            day=date.fromisoformat(row["day"])
            events.add((day,row["province"],row["wild"]))
            region=row["province"] if row["province"] in PUBLIC_SAFE_PROVINCES else (
                "adjacent" if row["province"] in NEIGHBORS else "japan_other")
            by_region[region].add(species)
            counts["dedup_"+region]+=1
            counts["wild_explicit"]+=row["wild"]
            counts["habitat_present"]+=row["habitat"]
            counts["substrate_tag_available"]+=bool(row["substrate"])
            counts["associated_taxa_field"]+=row["host"]
            counts["accepted_via_synonym"]+=row["synonym"]
            periods[str((day.year//10)*10)]+=1
            agencies[row["agency"]]+=1
        if events:
            data[species]=sorted({(day,p) for day,p,_ in events})
            counts["vouchers_after_identity_dedup"]+=len(unique)
    summary={"species_with_usable_records":len(data),"species_and_collection_days":sum(map(len,data.values())),
             "species_per_region":{k:band(len(v)) for k,v in sorted(by_region.items())},
             "filters":dict(flags),"screen":dict(statuses),"counts":dict(counts),"decades":dict(sorted(periods.items())),
             "providers":dict(agencies),"query_interval_utc":[min(query_log),max(query_log)] if query_log else []}
    return data,summary


def rescue(portal,phase,events,cache):
    counts=defaultdict(Counter)
    eligible=defaultdict(set)
    existing={(e.species,e.day) for e in events}
    points={e.point for e in events if e.point}
    table=[]
    for row in portal["observations"]:
        status=row["classification"].get("status")
        captured=phase.civil(row["capture"].get("date"))
        titled,(region,point)=phase.headline(row["article"].get("title"))
        differs=captured and titled and captured!=titled
        pending=status in {"legacy_review","legacy_undetected"}
        if not pending and not differs:
            continue
        key=row.get("mushroom_master_id")
        groups=([status] if pending else [])+(["date_conflict"] if differs else [])
        for group in groups:
            counts[group]["photos"]+=1
            counts[group]["linked_master_photos"]+=bool(key)
            trial_days=({d for d in (captured,titled) if d and date(2024,1,1)<=d<=AS_OF}
                        if group=="date_conflict" else {captured} if captured and captured==titled else set())
            accepted_date=(status=="confirmed_named_mushroom"
                           and row["classification"].get("taxonomy_match_type")=="canonical_exact")
            if key and trial_days and (group!="date_conflict" or accepted_date):
                counts[group]["photos_prechecked"]+=1
                valid={(key,d) for d in trial_days}-existing
                # One conflicting photo can have only one date. Distinct union is an optimistic pair bound.
                eligible[group].update(valid)
                counts[group]["photos_with_city_proxy"]+=point in points
        table.append({"observation_id":row["observation_id"],"gallery_name":row["gallery_name"],
                      "review":groups,"photo_date":str(captured or ""),"title_date":str(titled or ""),
                      "master_link_present":bool(key)})
    save(cache/"private-review-observations.json",table)
    for group,s in eligible.items():
        counts[group]["possible_new_species_day_pairs_upper_bound"]=min(len(s),counts[group]["photos_prechecked"])
    return counts


def circular(a,b):
    def phase(d):
        return date(2000,d.month,d.day).timetuple().tm_yday
    gap=abs(phase(a)-phase(b))
    return min(gap,366-gap)


def together(a,b):
    return exp(-.5*(circular(a,b)/35)**2)


def external_scores(day,region,records):
    focus="yamanashi" if region in {"yamanashi_pref","fuji_yamanashi"} else (
        "shizuoka" if region in {"shizuoka_pref","fuji_shizuoka"} else None)
    out={}
    for name, values in records.items():
        levels=defaultdict(list)
        for d,p in values:
            level=0 if p==focus else 1 if p in NEIGHBORS or p in PUBLIC_SAFE_PROVINCES else 2
            levels[level].append(d)
        for level in (0,1,2):
            options=levels[level]
            if not options:
                continue
            close=sorted((together(day,d) for d in options),reverse=True)[:4]
            quality=min(1,len(options)/3)
            out[name]=(0.9,0.5,0.25)[level]*quality*fmean(close)
            break
    return out


def track_metrics(records):
    if not records:
        return None
    output=Counter()
    candidate_sizes=[]
    for observed, scores in records:
        ranked={species:idx for idx,species in enumerate(sorted(scores,key=lambda k:(-scores[k],k)),1)}
        rank=ranked.get(observed,0)
        output["covered"]+=rank>0
        output["top_5"]+=0<rank<=5
        output["top_10"]+=0<rank<=10
        output["reciprocal"]+=1/rank if rank else 0
        candidate_sizes.append(len(ranked))
    n=len(records)
    return {**{k:output[k] for k in ("covered","top_5","top_10")},
            "mrr":round(output["reciprocal"]/n,5),"coverage":round(output["covered"]/n,5),
            "median_candidates":median(candidate_sizes),"no_candidate_events":sum(v==0 for v in candidate_sizes)}


def compare(portal,phase,cache,events,external,months):
    from weather import checked_daily
    blobs={file.stem.removeprefix("archive_"):checked_daily(json.loads(file.read_bytes()))
           for file in cache.glob("archive_*.raw")}
    forecasts, archives=archive(cache)
    weather_hashes={p.stem:sha256(p.read_bytes()).hexdigest() for p in sorted(cache.glob("archive_*.raw"))}
    features={e:phase.analyze_conditions(e.day,blobs.get(e.point,{})) for e in events}
    forecast_features={e:phase.analyze_conditions(e.day,forecasts.get(e.point,{})) for e in events}
    training=[e for e in events if e.day<CUTOFF]
    weather_training=[e for e in training if e.point and "rain_14" in features[e]]
    evaluation=[e for e in events if e.day>=CUTOFF]
    outputs=defaultdict(lambda:defaultdict(list))
    date_sets=defaultdict(set)
    for event in evaluation:
        area=event.point
        local=[r for r in weather_training if area and r.point==area]
        known=len({r.species for r in local})
        is_phase1="rain_14" in features[event] and known>=10
        a,_=phase.score(event.day,features[event],local,features)
        # Preserve separate provenance; no prefectural label is assigned to an unknown title.
        broader=Counter()
        wider=[r for r in training if r.point!=area or area is None]
        for prior in wider:
            proxy=0.0
            if prior.region==event.region and event.region not in ("unknown","conflict"):
                proxy=.25
            elif event.region.startswith("fuji") and prior.region.startswith("fuji"):
                proxy=.12
            if proxy:
                broader[prior.species]+=proxy*together(event.day,prior.day)
        b=Counter(a)
        b.update(broader)
        ext=external_scores(event.day,event.region,external)
        c=Counter(b)
        c.update(ext)
        d=Counter(c)
        d.update({species:.10 for species,m in months.items() if event.day.month in m})
        _,weather=phase.score(event.day,features[event],local,features)
        e=Counter(c)
        e.update({k:weather[k]-a[k] for k in a})
        models={"A":a,"B":b,"C":c,"D":d,"E":e}
        if is_phase1 and "rain_14" in forecast_features[event] and "mean_7" in forecast_features[event]:
            _,rerank=phase.score(event.day,forecast_features[event],local,features)
            f=Counter(c)
            f.update({k:rerank[k]-a[k] for k in a})
            for key,value in (("C",c),("E_realized",e),("E_fixed_lead",f)):
                outputs["forecast_matched"][key].append((event.species,value))
            date_sets["forecast_matched"].add(event.day)
        cohorts=["all_2026","phase1_fixed" if is_phase1 else "previously_outside"]
        if event.region in {"unknown","conflict"}:
            cohorts.append("region_unknown")
        for bucket in cohorts:
            date_sets[bucket].add(event.day)
            for model,scores in models.items():
                outputs[bucket][model].append((event.species,scores))
    result={name:{"events":len(next(iter(records.values()))),"days":len(date_sets[name]),
                  "models":{k:track_metrics(v) for k,v in records.items()}}
            for name,records in outputs.items()}
    fixed=result["phase1_fixed"]
    assert (fixed["events"],fixed["days"],fixed["models"]["A"]["covered"],fixed["models"]["A"]["top_5"],
            fixed["models"]["A"]["top_10"])==(38,8,16,7,15)
    return result,archives,weather_hashes


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("portal",type=Path)
    p.add_argument("cache",type=Path)
    args=p.parse_args()
    cache=args.cache.resolve()
    if cache.is_relative_to(ROOT):
        p.error("Use a private cache outside the repository")
    phase=load(cache)
    if sha256(args.portal.read_bytes()).hexdigest()!=phase.PORTAL_SHA256:
        p.error("Expected the Phase 1 published snapshot")
    portal=json.loads(args.portal.read_bytes())
    events,_=phase.inventory(portal,AS_OF)
    primary={e.species for e in events}
    inventory={k for k,_ in load_inventory(portal,phase,False)}
    models_data,main_report=assemble_external(cache,primary)
    _,extended_report=assemble_external(cache,inventory)
    months,gaps=guide(portal,phase,inventory)
    scores,archives,weather_hashes=compare(portal,phase,cache,events,models_data,months)
    save(cache/"phase2-public.json",{"external_primary":main_report,"external_extension_105":extended_report,
         "forecast_inputs":archives,"era5_sha256":weather_hashes,"models":scores,"review":rescue(portal,phase,events,cache),
         "published_season_parsed":len(months),"ecology_gaps_cohort":sorted(primary&set(gaps))})
    print("aggregate comparisons ready")


if __name__=="__main__":
    main()
