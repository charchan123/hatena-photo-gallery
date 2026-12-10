"""Bounded GBIF pilot. Only tokenized specimen keys and coarse attributes enter the local cache."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DATASETS = {"TNS":"96029706-f762-11e1-a439-00145eb45e9a",
            "KPM":"96001198-f762-11e1-a439-00145eb45e9a"}
# Broad or revised species concepts held by guide research, plus ambiguous substrain records.
HOLD = {"dokutsurutake","amigasatake","naratake","tititake","kikubanaiguchi","anzutake","aragekikurage",
        "kanoshita","shirohatu"}
PROVINCE = {label:key for key,a,b in (
    ("shizuoka","Shizuoka","静岡"),("yamanashi","Yamanashi","山梨"),
    ("kanagawa","Kanagawa","神奈川"),("nagano","Nagano","長野"),
    ("aichi","Aichi","愛知"),("saitama","Saitama","埼玉"),("tokyo","Tokyo","東京"),
    ) for label in (a.lower(),b)}
OTHER_PREFECTURES = set("""
hokkaido aomori iwate miyagi akita yamagata fukushima ibaraki tochigi gunma
chiba niigata toyama ishikawa fukui gifu mie shiga kyoto osaka hyogo nara
wakayama tottori shimane okayama hiroshima yamaguchi tokushima kagawa
ehime kochi fukuoka saga nagasaki kumamoto oita miyazaki kagoshima okinawa
北海道 青森 岩手 宮城 秋田 山形 福島 茨城 栃木 群馬 千葉 新潟 富山 石川 福井 岐阜 三重 滋賀 京都 大阪
兵庫 奈良 和歌山 鳥取 島根 岡山 広島 山口 徳島 香川 愛媛 高知 福岡 佐賀 長崎 熊本 大分 宮崎 鹿児島 沖縄
""".split())
WILD = re.compile(r"native|wild|自然林|野生", re.I)
CULTIVATED = re.compile(r"cultivat|cultured|culture collection|lab strain|isolated strain|菌株|培養|栽培|温室", re.I)
SUBSTRATE = {"wood":r"\bwood\b|倒木|朽木|枯木|枯枝|腐朽木",
             "litter":r"\blitter\b|落葉","soil":r"\bsoil\b|土壌|地上"}
ALLOWED_CACHE_FIELDS = {"day","province","token","agency","wild","substrate","habitat","host","synonym"}


def coarse(value):
    text = re.sub(r"(?:\s+(?:prefecture|pref\.?|to|fu)|[県都府])$", "", (value or "").strip().lower())
    if not text:
        return None
    return PROVINCE.get(text) or ("japan_other" if text in OTHER_PREFECTURES else None)


def exact_day(row):
    if any(type(row.get(k)) is not int for k in ("year","month","day")):
        return None
    try:
        value = date(row["year"],row["month"],row["day"]).isoformat()
    except ValueError:
        return None
    raw = row.get("eventDate","")
    return value if raw == value or re.fullmatch(re.escape(value)+r"T00:00:00(?:\.000)?(?:Z)?",raw) else None


def interpret(row, accepted):
    if row.get("datasetKey") not in DATASETS.values() or row.get("countryCode")!="JP":
        return "dataset_or_country", None
    if row.get("basisOfRecord")!="PRESERVED_SPECIMEN" or row.get("occurrenceStatus") not in {"PRESENT","DETECTED"}:
        return "not_present_voucher", None
    if (row.get("speciesKey") != accepted or row.get("taxonRank") != "SPECIES"
            or row.get("acceptedTaxonKey") != accepted
            or row.get("taxonomicStatus") not in {"ACCEPTED","SYNONYM"}):
        return "taxon_scope", None
    if not re.search(r"CC_0_1_0|CC_BY_4_0|creativecommons.org/(?:licenses/by/4.0|publicdomain/zero/1.0)",row.get("license","")):
        return "license", None
    if set(row.get("issues",[])) & {"TAXON_MATCH_FUZZY","TAXON_MATCH_HIGHERRANK","COUNTRY_INVALID","RECORDED_DATE_INVALID"}:
        return "flagged", None
    context=" ".join(str(row.get(k) or "") for k in ("establishmentMeans","degreeOfEstablishment",
                       "occurrenceRemarks","preparations","habitat","lifeStage","sampleSizeUnit"))
    if CULTIVATED.search(context) or str(row.get("establishmentMeans","")).lower() in ("introduced","managed"):
        return "cultivation_or_culture", None
    stamp=exact_day(row)
    if not stamp or not ("1970" <= stamp < "2026"):
        return "no_exact_day", None
    place=coarse(row.get("stateProvince"))
    if place is None:
        return "no_prefecture", None
    institution=row.get("institutionCode")
    collection=row.get("collectionCode")
    catalog=row.get("catalogNumber")
    if not all((institution,collection,catalog)):
        return "no_voucher_identifier", None
    key="|".join(str(p).strip().casefold() for p in (institution,collection,catalog))
    agency=next(k for k,v in DATASETS.items() if v==row["datasetKey"])
    habitat=str(row.get("habitat") or "")
    return "usable", {"day":stamp,"province":place,"token":sha256(key.encode()).hexdigest(),
        "agency":agency,"wild":bool(WILD.search(context)),
        "substrate":[k for k,p in SUBSTRATE.items() if re.search(p,habitat,re.I)],
        "habitat":bool(habitat.strip()),"host":bool(row.get("associatedTaxa")),
        "synonym":row["taxonomicStatus"]=="SYNONYM"}


def request(endpoint, **params):
    url="https://api.gbif.org/v1/"+endpoint+"?"+urlencode(params,doseq=True)
    with urlopen(Request(url,headers={"User-Agent":"kinoko-field-research/2 contact: github.com/charchan123/hatena-photo-gallery"}),timeout=26) as res:
        return json.load(res)


def get_species(item):
    key, scientific=item
    result={"match":"held_scope","total":0,"returned":0,"flags":{},"rows":[]}
    if key in HOLD or not re.fullmatch(r"[A-Z][a-zA-Z-]+ [a-z][a-zA-Z-]+",scientific):
        return result
    match=request("species/match",name=scientific,kingdom="Fungi",strict="true")
    if (match.get("matchType")!="EXACT" or match.get("rank")!="SPECIES"
            or match.get("canonicalName")!=scientific or match.get("confidence",0)<95):
        result["match"]="unverified_name"
        return result
    accepted=match.get("acceptedUsageKey") or match.get("usageKey")
    result.update(match="exact_synonym" if match.get("acceptedUsageKey") else "exact_name",accepted=accepted)
    flags=Counter()
    for offset in (0,300):
        response=request("occurrence/search",datasetKey=list(DATASETS.values()),taxonKey=accepted,
                         country="JP",year="1970,2025",limit=300,offset=offset)
        result["total"]=response["count"]
        for row in response["results"]:
            result["returned"]+=1
            status, encoded=interpret(row,accepted)
            flags[status]+=1
            if encoded:
                result["rows"].append(encoded)
        if response.get("endOfRecords") or not response["results"]:
            break
        time.sleep(.25)
    result["flags"]=dict(flags)
    return result


def load_inventory(portal, phase1, observed_only):
    events,_=phase1.inventory(portal,date(2026,12,8))
    priority={e.species for e in events}
    reference=portal["reference_data"]
    master={r["mushroom_id"]:r for k in ("guide_expansion","mushroom_master") for r in reference[k]["entries"]}
    public={r["mushroom_master_id"] for r in portal["subjects"] if r.get("knowledge_available") and r.get("mushroom_master_id")}
    ids=priority if observed_only else priority|public
    return [(k,master[k].get("scientific_name",{}).get("value") or "")
            for k in sorted(ids,key=lambda k:(k not in priority,k))]


def save(path,obj):
    tmp=path.with_suffix(".part")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    tmp.replace(path)


def fetch(args, phase1):
    track=load_inventory(json.loads(args.portal.read_text()),phase1,args.observed_only)
    folder=args.cache/"gbif-v2"
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    todo=[pair for pair in track if not (folder/(pair[0]+".json")).exists()]
    with ThreadPoolExecutor(3) as pool:
        jobs=[(species,pool.submit(get_species,pair)) for pair in todo for species in [pair[0]]]
        for idx,(species,task) in enumerate(jobs,1):
            try:
                obj=task.result()
                save(folder/(species+".json"),{"query_at_utc":datetime.now(timezone.utc).isoformat(),**obj})
            except (ValueError,OSError,KeyError) as err:
                print("query_failed",type(err).__name__,flush=True)
            if idx%15==0 or idx==len(jobs):
                print(f"processed {idx}/{len(jobs)} new requests",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("portal",type=Path)
    parser.add_argument("cache",type=Path)
    parser.add_argument("--observed-only",action="store_true")
    args=parser.parse_args()
    from phase1_import import ROOT,load
    args.cache=args.cache.resolve()
    if args.cache.is_relative_to(ROOT):
        parser.error("Use a private cache outside the repository")
    phase1=load(args.cache)
    fetch(args,phase1)


if __name__=="__main__":
    main()
