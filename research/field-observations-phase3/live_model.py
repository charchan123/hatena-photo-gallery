"""Private build only. Reuse Phase 1 eligibility and Phase 2/3 seasonal rules."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from functools import lru_cache
from math import exp
from statistics import fmean
import re

# d34b446 analysis.py, with the same point allowlist. No village inference.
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


# 5190638 compare.py and external.py. No weather adjustment.
HOLD = {"dokutsurutake","amigasatake","naratake","tititake","kikubanaiguchi","anzutake","aragekikurage",
        "kanoshita","shirohatu"}
PUBLIC_SAFE_PROVINCES={"shizuoka","yamanashi"}
NEIGHBORS={"kanagawa","nagano","aichi","saitama","tokyo"}
LABELS={"早春":[2,3],"春":[3,4,5],"初夏":[5,6],"夏":[6,7,8],
        "晩夏":[8,9],"初秋":[9,10],"秋":[9,10,11],"晩秋":[10,11],
        "初冬":[11,12],"冬":[12,1,2]}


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


@lru_cache(maxsize=4096)
def phase(d):
    return date(2000,d.month,d.day).timetuple().tm_yday


def circular(a,b):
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


POINTS = {"hamamatsu":"22130", "shizuoka":"22100", "kakegawa":"22213", "kofu":"19201"}
PREF = {"22":"shizuoka_pref", "19":"yamanashi_pref"}


def inventory(portal, approved, cutoff):
    rows = portal["observations"]
    ids = Counter(r.get("observation_id") for r in rows)
    urls = Counter((r.get("src") or "").split("?")[0] for r in rows)
    quality = Counter()
    photographed, groups = set(), defaultdict(set)
    for row in rows:
        key = row.get("mushroom_master_id")
        name = row.get("gallery_name") or ""
        c = row.get("classification") or {}
        capture = row.get("capture") or {}
        day = civil(capture.get("date"))
        stamp, region = headline((row.get("article") or {}).get("title"))
        identity = row.get("observation_id")
        src = (row.get("src") or "").split("?")[0]
        if row.get("retired") or row.get("deleted"):
            quality["inactive"] += 1
        elif not identity or ids[identity]!=1 or not src or urls[src]!=1 or row.get("multi_subject"):
            quality["ambiguous_photo"] += 1
        elif c.get("status")!="confirmed_named_mushroom":
            quality[c.get("status") or "unconfirmed"] += 1
        elif (c.get("subject_type")!="mushroom" or c.get("subject_state_status")!="accepted_subject"
              or c.get("taxonomy_match_type")!="canonical_exact" or c.get("taxonomy_canonical_name")!=name
              or re.search("[?？]",name) or not key or approved.get(key)!=name):
            quality["unresolved_identity"] += 1
        else:
            photographed.add(key)
            if not day or day>=cutoff or capture.get("date_source")!="exif":
                quality["capture_pending"] += 1
            elif not stamp or stamp!=day:
                quality["title_missing" if not stamp else "title_mismatch"] += 1
            else:
                quality["accepted"] += 1
                groups[key,day].add(region)
    events = []
    for (key,day), places in groups.items():
        regions = {r for r,_ in places}
        region = next(iter(regions)) if len(regions)==1 else "conflict"
        point = POINTS.get(next(iter(places))[1]) if len(places)==1 else None
        events.append((key,day,region,point))
    return sorted(events,key=lambda t:(t[1],t[0])),photographed,quality


def week(day,cutoff):
    return (day-cutoff).days//7


SEASON_RULE = "season-week-v1"


def regional_weight(area, broad, city):
    if area == "all" or city == area:
        return 1
    return .25 if PREF.get(area[:2]) == broad else 0


def seasonal_evidence(day, area, events):
    gaps=defaultdict(list)
    scores=Counter()
    for key, prior, broad, city in events:
        weight=regional_weight(area,broad,city)
        if weight:
            gaps[key].append(circular(day,prior))
            scores[key]+=weight*together(day,prior)
    return gaps,scores


def seasonal_stage(gaps):
    if min(gaps)<=28 and sum(gap<=42 for gap in gaps)>=2:
        return "highlight"
    return "season" if min(gaps)<=56 else "all"


def ranks(day, area, events, external, literature, research):
    region = PREF.get(area[:2])
    gaps,b=seasonal_evidence(day,area,events)
    d = external_scores(day,region,external)
    e = Counter({key:value for key,value in d.items() if key not in b})
    papers = {key for key,months in literature.items() if day.month in months and key not in b}
    e.update({key:.10 for key in sorted(papers)})
    f = external_scores(day,region,research)

    def ordered(scores):
        return sorted(scores,key=lambda k:(-scores[k],k))

    return {"normal":ordered(b),
            "stages":{key:seasonal_stage(gaps[key]) for key in b},
            "reference":[[k, "both" if k in d and k in papers else "external" if k in d else "literature"]
                         for k in ordered(e)] + [[k,"research"] for k in ordered(f)]}


def aggregate(cutoff, events, vouchers, literature, unlisted, detail, *, daily=False):
    scopes = {"all"}
    counts = defaultdict(lambda:defaultdict(Counter))
    for key,day,region,city in events:
        areas = ["all"]
        if detail:
            areas.extend(code for code,value in PREF.items() if value==region or region=="fuji_"+value[:-5])
            if city:
                areas.append(city)
        scopes.update(areas)
        for scope in areas:
            counts[scope]["w"+str(week(day,cutoff))][key]+=1
            counts[scope][day.strftime("%Y-%m")][key]+=1
    # No subnational observations or isolated small bins in the portable edition.
    if not detail:
        counts["all"] = {k:v for k,v in counts["all"].items() if len(v)>=3}
    research = {k:v for k,v in vouchers.items() if k in unlisted}
    external = {k:v for k,v in vouchers.items() if k not in unlisted}
    for key,units in vouchers.items():
        for day,_ in units:
            counts["national"][day.strftime("%Y-%m")][key]+=1
            counts["national"]["w"+str(week(day,cutoff))][key]+=1
    # Historical specimen calendar is nationwide, never apportioned to a municipality.
    forecasts = {scope:[ranks(cutoff+timedelta(days=i*7),scope,events,external,literature,research)
                        for i in range(5)] for scope in sorted(scopes)}
    if daily:
        start=date(2000,1,1)
        # Transfer ranked lists and stages only, never raw observations or a model input calendar.
        profiles={}
        for scope in sorted(scopes):
            profiles[scope]={}
            for n in range(366):
                day=start+timedelta(days=n)
                profiles[scope][day.strftime("%m-%d")]=ranks(day,scope,events,external,literature,research)
        return dict(counts),forecasts,profiles
    return dict(counts),forecasts



def annual_profile(year, events):
    """Fixed climatology, independent of the clock used to display a snapshot."""
    first=date(year,1,1)
    result=[]
    for offset in range(0,(date(year+1,1,1)-first).days,7):
        day=first+timedelta(days=offset)
        gaps,scores=seasonal_evidence(day,"all",events)
        ordered=sorted(scores,key=lambda k:(-scores[k],k))
        stages={key:seasonal_stage(gaps[key]) for key in ordered}
        result.append({"date":str(day),"normal":ordered,"stages":stages})
    return result
