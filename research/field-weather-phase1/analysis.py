"""Private observation join; export only pre-defined aggregates to the public report."""
import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
from hashlib import sha256
from itertools import groupby
import json
from math import exp, log1p
from pathlib import Path
from random import Random
import re
from statistics import fmean, median
import sys
from typing import NamedTuple

from weather import POINTS, checked_daily, load_json, outside_repo, write_json
from weather_report import checked_bytes

MAIN = "cf9dd4da2e3157dace7aafb6c9a46447f99f9332"
PAGES = "2cf2d8889a8f160bd62a022e2556938be1379ac2"
PORTAL_SHA256 = "ffd112a62cbb03684ba271404cd6b189771d0fbc9d080465dc7cdf085a468249"
DATE = re.compile(r"^\s*(\d{4})年(\d{1,2})月(\d{1,2})日\s*(.*)$")
EDITION = re.compile(r"\s*\(?(?:前編|後編|中編)\)?\s*$")
REGIONS = {
    "浜松市": ("shizuoka_pref", "hamamatsu"), "掛川市": ("shizuoka_pref", "kakegawa"),
    "静岡市": ("shizuoka_pref", "shizuoka"), "磐田市": ("shizuoka_pref", None),
    "袋井市": ("shizuoka_pref", None), "甲府市": ("yamanashi_pref", "kofu"),
    "北杜市": ("yamanashi_pref", None), "富士吉田市": ("yamanashi_pref", None),
    "鳴沢村": ("yamanashi_pref", None), "富士河口湖町": ("yamanashi_pref", None),
    "山中湖村": ("yamanashi_pref", None), "静岡県": ("shizuoka_pref", None),
    "山梨県": ("yamanashi_pref", None),
    "富士山": ("fuji_unallocated", None), "富士山(静岡県)": ("fuji_shizuoka", None),
    "富士山(山梨県)": ("fuji_yamanashi", None),
}
WINDOWS = (1, 3, 7, 14, 21, 30)


class Event(NamedTuple):
    species: str
    day: date
    region: str
    point: str | None


def civil(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def headline(title):
    match = DATE.match(title or "")
    if not match:
        return None, ("unknown", None)
    try:
        day = date(*map(int, match.groups()[:3]))
    except ValueError:
        return None, ("unknown", None)
    token = EDITION.sub("", match[4].strip()).strip().translate(str.maketrans("（）", "()"))
    if re.match(r"^[〜～~–\-、，,]", token):
        return None, ("unknown", None)
    if token in REGIONS:
        return day, REGIONS[token]
    for prefix, expected in (("静岡県","shizuoka_pref"), ("山梨県","yamanashi_pref")):
        if token.startswith(prefix):
            value = REGIONS.get(token[len(prefix):].strip())
            if value and value[0] == expected:
                return day, value
    return day, ("unknown", None)


def inventory(portal, as_of):
    rows = portal["observations"]
    masters = {m["mushroom_id"] for container in ("mushroom_master","guide_expansion")
               for m in portal["reference_data"][container]["entries"]}
    subjects = {s["gallery_name"]: s for s in portal["subjects"]}
    quality = Counter()
    identification = Counter()
    by_named_day = set()
    by_article = set()
    resolved = set()
    raw_years = Counter()
    event_regions = defaultdict(set)
    exact_date_sources = Counter()
    for row in rows:
        capture = row.get("capture") or {}
        captured = civil(capture.get("date"))
        article = row.get("article") or {}
        dated, region = headline(article.get("title"))
        quality["date_present"] += captured is not None
        quality["title_date_present"] += dated is not None
        quality["compared"] += captured is not None and dated is not None
        quality["date_mismatch"] += captured is not None and dated is not None and captured != dated
        quality["headline_only"] += captured is None and dated is not None
        quality["region_mapped"] += region[0] != "unknown"
        if captured:
            raw_years[captured.year] += 1
            exact_date_sources[capture.get("date_source") or "unspecified"] += 1
        classification = row.get("classification") or {}
        status = classification.get("status") or "unknown"
        identification[status] += 1
        species, name = row.get("mushroom_master_id"), row.get("gallery_name") or ""
        if (status != "confirmed_named_mushroom" or classification.get("subject_type") != "mushroom"
                or classification.get("subject_state_status") != "accepted_subject"
                or classification.get("taxonomy_match_type") != "canonical_exact"
                or classification.get("taxonomy_canonical_name") != name
                or re.search("[?？]", name) or species not in masters
                or subjects.get(name, {}).get("mushroom_master_id") != species or row.get("retired")
                or row.get("deleted") or row.get("multi_subject")):
            continue
        quality["identified_master_linked"] += 1
        if not captured or captured > as_of:
            continue
        quality["eligible_dated_photos"] += 1
        by_named_day.add((species, captured))
        if article.get("article_id"):
            by_article.add((species, captured, article["article_id"]))
        if captured != dated:
            continue
        quality["date_agreed_photos"] += 1
        event_regions[species, captured].add(region)
    for (species, day), regions in event_regions.items():
        # A group with either contradictory or missing provenance stays unknown.
        broad = {r for r, _ in regions}
        points = {p for _, p in regions}
        region = next(iter(broad)) if len(broad) == 1 else "conflict"
        point = next(iter(points)) if len(points) == 1 and region != "conflict" else None
        resolved.add(Event(species, day, region, point))
    return sorted(resolved, key=lambda e:(e.day,e.species)), {
        "photos":len(rows), "distinct_observation_ids":len({row["observation_id"] for row in rows if row.get("observation_id")}),
        "photo_subject_labels":len(subjects), "master_entries": len(portal["reference_data"]["mushroom_master"]["entries"]),
        "guide_expansion_entries":len(portal["reference_data"]["guide_expansion"]["entries"]),
        "sources":len(portal["reference_data"]["sources"]["sources"]), "linked_articles":portal["summary"]["article_count"],
        "identification":dict(identification), "date_quality":dict(quality), "capture_sources":dict(exact_date_sources),
        "raw_capture_years":dict(raw_years), "species_day_dated":len(by_named_day),
        "species_day_article_dated":len(by_article),
    }


def guide_information(portal, repo):
    # Reuse the actual guide's approved rendering and its identity checks.
    sys.path.insert(0, str(repo))
    from detail_ui import build_detail_views
    views = build_detail_views(portal, taxonomy_display_path=repo/"data/taxonomy-display-ja.json",
                               editorial_path=repo/"data/guide-editorial-overrides.json")
    return views


def analyze_conditions(track, weather):
    values = [weather.get(track-timedelta(days=i)) for i in range(1, max(WINDOWS)+1)]
    prior = {}
    for n in WINDOWS:
        period = values[:n]
        if any(row is None or any(v is None for v in row) for row in period):
            continue
        mean, high, low, rain = zip(*period)
        prior[f"rain_{n}"] = sum(rain)
        prior[f"mean_{n}"] = fmean(mean)
        prior[f"max_{n}"] = max(high)
        prior[f"min_{n}"] = min(low)
        prior[f"range_{n}"] = fmean(h-l for h,l in zip(high,low))
        prior[f"wet_days_{n}"] = sum(v >= 1 for v in rain)
    if "rain_30" in prior:
        rain = [row[3] for row in values]
        prior["days_since_5mm"] = next((i for i,v in enumerate(rain,1) if v>=5),None)
        prior["dry_streak"] = len(list(next(groupby(rain, lambda v: v<1))[1])) if rain[0] <1 else 0
        prior["wet_streak"] = len(list(next(groupby(rain, lambda v: v>=1))[1])) if rain[0] >=1 else 0
        prior["temp_trend_week"] = prior["mean_7"] - fmean(row[0] for row in values[7:14])
    return prior


def phase(day):
    return date(2000, day.month, day.day).timetuple().tm_yday


def score(day, target_features, pool, features, rain="rain_14", temperature="mean_7"):
    season, hybrid = Counter(), Counter()
    active_features = temperature in target_features and rain in target_features
    for event in pool:
        difference = abs(phase(day)-phase(event.day))
        kernel = exp(-0.5*(min(difference,366-difference)/35)**2)
        weight = 1.0
        old = features[event]
        if active_features and rain in old and temperature in old:
            gap = abs(target_features[temperature]-old[temperature])/5
            gap += abs(log1p(target_features[rain])-log1p(old[rain]))
            weight = .75 + .50*exp(-gap)
        season[event.species] += kernel
        hybrid[event.species] += kernel*weight
    return season, hybrid


def compare(events, features, year, rain="rain_14", temperature="mean_7"):
    training = defaultdict(list)
    for event in events:
        if event.day.year < year and event.point and temperature in features[event] and rain in features[event]:
            training[event.point].append(event)
    test = [e for e in events if e.day.year == year and e.point and temperature in features[e] and rain in features[e]]
    scores = [Counter(), Counter()]
    eligible = seen = 0
    candidates = []
    evaluation_days = set()
    paired_by_day = defaultdict(lambda:[0,0])
    for visit, rows in groupby(sorted(test,key=lambda e:e.day), key=lambda e:e.day):
        groups = defaultdict(list)
        for e in rows:
            groups[e.point].append(e)
        for point, observations in groups.items():
            pool = training[point]
            seen += len(observations)
            # A place with too few known species is not a fair top-five task.
            if len({row.species for row in pool}) < 10:
                continue
            expectations = {row.species for row in observations}
            eligible += len(expectations)
            evaluation_days.add(visit)
            outputs = score(visit,features[observations[0]],pool,features,rain,temperature)
            candidates.append(len(outputs[0]))
            for target,out in zip(scores,outputs):
                ranking = sorted(out,key=lambda item:(-out[item],item))
                ranks = {key:i for i,key in enumerate(ranking,1)}
                for item in expectations:
                    rank = ranks.get(item)
                    target["known"] += rank is not None
                    target["top_5"] += rank is not None and rank<=5
                    target["top_10"] += rank is not None and rank<=10
                    target["rr"] += 1/rank if rank else 0
                    if rank is not None and rank <= 5:
                        paired_by_day[visit][0] += -1 if target is scores[0] else 1
            paired_by_day[visit][1] += len(expectations)
    result = {"available_weather_events":seen, "evaluated_events":eligible, "evaluated_days":len(evaluation_days),
              "training_events":sum(len(pool) for pool in training.values()),
              "median_candidate_count":median(candidates) if candidates else None}
    for key,rating in zip(("season","weather"),scores):
        result[key] = ({**{m:rating[m] for m in ("known","top_5","top_10")},
                        **{m+"_fraction":round(rating[m]/eligible,4) for m in ("top_5","top_10")},
                        "mrr":round(rating["rr"]/eligible,4)} if eligible else None)
    if paired_by_day:
        blocks = list(paired_by_day.values())
        draw = Random(20261208)
        estimates = []
        for _ in range(2000):
            group = draw.choices(blocks,k=len(blocks))
            estimates.append(sum(score for score,_ in group)/sum(n for _,n in group))
        estimates.sort()
        result["top_5_difference_day_bootstrap_95_descriptive"] = [round(estimates[i],4) for i in (49,1949)]
    return result


def band(count):
    return "<10" if count < 10 else f"{count//10*10}–{count//10*10+9}"


def distribution(rows):
    out = {"n":len(rows)}
    for key in ("mean_7","rain_7","rain_14","rain_30","days_since_5mm"):
        values = sorted(r[key] for r in rows if r.get(key) is not None)
        if values:
            edge = (len(values)-1)//4
            out[key] = {"n":len(values),"median": round(median(values),2),
                        "middle_range": [round(values[edge],2),round(values[-1-edge],2)]}
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("snapshot", type=outside_repo)
    cli.add_argument("cache", type=outside_repo)
    cli.add_argument("--as-of", type=date.fromisoformat, required=True)
    params = cli.parse_args()
    if sha256(params.snapshot.read_bytes()).hexdigest() != PORTAL_SHA256:
        cli.error("Snapshot differs from the pinned analysis baseline")
    portal = load_json(params.snapshot)
    events, quality = inventory(portal,params.as_of)
    weather = {point:checked_daily(json.loads(checked_bytes(params.cache,f"archive_{point}"))) for point in POINTS
               if (params.cache/f"archive_{point}.raw").is_file()}
    features = {e:analyze_conditions(e.day,weather.get(e.point,{})) for e in events}
    joined = [e for e in events if "rain_30" in features[e]]
    species_groups = defaultdict(list)
    for event in events:
        species_groups[event.species].append(event)
    guilds = defaultdict(list)
    guide = guide_facts(portal)
    for event in joined:
        guild = guide.get(event.species,{}).get("guild")
        if guild:
            guilds[guild].append(features[event])
    # Distinct observed city-days for pooled and between-season summaries.
    visits = {(e.point,e.day):features[e] for e in joined}
    public = {
        "main":MAIN,"gh_pages":PAGES,"observations":quality,"verified_events":len(events),
        "verified_days_with_photos":len({e.day for e in events}),"verified_species":len(species_groups),
        "verified_calendar_years":len({e.day.year for e in events}),
        "species_count_bins":{"1–2":sum(len(s)<=2 for s in species_groups.values()),
                              "3–9":sum(3<=len(s)<=9 for s in species_groups.values()),
                              "10+":sum(len(s)>=10 for s in species_groups.values())},
        "multi_year_species":sum(len({e.day.year for e in s})>=2 for s in species_groups.values()),
        "years":{str(y):band(sum(e.day.year==y for e in events)) for y in sorted({e.day.year for e in events})},
        "months":{m:band(sum(e.day.month==m for e in events)) for m in range(1,13)},
        "iso_weeks":{w:band(sum(e.day.isocalendar().week==w for e in events)) for w in range(1,54)},
        "broad_regions":{r:band(sum(e.region==r for e in events)) for r in sorted({e.region for e in events})},
        "joined_public": {"events":len(joined),"city_days":len(visits),"species":len({e.species for e in joined}),
                          "guilds":{k:band(len(v)) for k,v in sorted(guilds.items())},
                          "all_city_days": distribution(list(visits.values()))},
        "guide_availability":{"cohort_species":len(species_groups), **{
            field:sum(bool(guide.get(species,{}).get(field)) for species in species_groups)
            for field in ("ecology","season","habitat")}},
        "comparison_2025":compare(events,features,2025),
        "comparison_2026":compare(events,features,2026),
        "sensitivity_2026_30d":compare(events,features,2026,"rain_30","mean_14"),
    }
    # Audit exceptions are retained locally as marginals. No photo IDs, article IDs, or URLs are output.
    private = {
        "capture_years":quality["raw_capture_years"],
        "city_events":dict(Counter(e.point or "unassigned" for e in events)),
        "city_year_events":dict(Counter(f"{e.point or e.region}|{e.day.year}" for e in events)),
        "species_events":{k:len(v) for k,v in species_groups.items()},
        "separate_year_month":dict(Counter(f"{e.day.year}-{e.day.month:02}" for e in events)),
        "guide_priority":[{"species_id":k,"n":len(v),"years":len({e.day.year for e in v}),
                           "gap":[field for field in ("ecology","season","habitat") if not guide.get(k,{}).get(field)]}
                          for k,v in sorted(species_groups.items(),key=lambda pair:(-len(pair[1]),pair[0]))
                          if any(not guide.get(k,{}).get(field) for field in ("ecology","season","habitat"))],
        "species_conditions":{k:distribution([features[e] for e in v if "rain_30" in features[e]])
                              for k,v in species_groups.items() if sum("rain_30" in features[e] for e in v)>=3},
        "guild_conditions":{k:distribution(v) for k,v in guilds.items() if len(v)>=3},
        "city_season_conditions":{f"{q}:{s}":distribution([value for (p,d),value in visits.items()
                                                           if p==q and (d.month%12)//3==s])
                                  for q in weather for s in range(4)},
        "species_city_month":dict(Counter(f"{e.species}|{e.point or e.region}|{e.day.month:02}" for e in events)),
    }
    public["observations"].pop("raw_capture_years")
    write_json(params.cache/"public-aggregates.json",public)
    write_json(params.cache/"private-aggregates.json",private)
    print(f"{len(events)} events; {len(joined)} weather-linked; outputs saved to the local cache")


def guide_facts(portal):
    views = guide_information(portal,Path(__file__).resolve().parents[2])
    facts = {}
    for subject in portal["subjects"]:
        view = views.get(subject["gallery_name"], {})
        identified = subject.get("mushroom_master_id")
        if not identified or not view.get("knowledge"):
            continue
        rows = {row["label"]:row["value"] for row in view["knowledge"]["rows"]}
        eco = rows.get("生態")
        facts[identified] = {"ecology": eco not in {None,"未確認"},
                            "season": bool(rows.get("資料に記載された発生時期")),
                            "habitat": bool(rows.get("生育環境")),
                            "guild":{"外生菌根菌":"ectomycorrhizal","木材腐朽菌":"wood_decay",
                                     "腐生菌":"saprotrophic_unspecified"}.get(eco)}
    return facts


if __name__ == "__main__":
    main()
