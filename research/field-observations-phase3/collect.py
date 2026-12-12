"""Fetch bounded GBIF material into an external, private cache.

Raw responses are interpreted in memory. Location is restricted to the
stateProvince field. No coordinate, image URL, locality or specimen string is
retained. Pass the pinned Phase 2 and Phase 1 directories in the work area.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from hashlib import sha256
from http.client import IncompleteRead
import json
from pathlib import Path
import re
import secrets
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PAGE = 300
CAP = 1200
PHOTO_CAP = 300
DATASETS = {
    "TNS": "96029706-f762-11e1-a439-00145eb45e9a",
    "KPM": "96001198-f762-11e1-a439-00145eb45e9a",
    "IBA": "81251eee-f762-11e1-a439-00145eb45e9a",
    "GUN": "95f62232-f762-11e1-a439-00145eb45e9a",
    "OSA": "f3bfae2e-ae07-4e06-86e2-3fcb7dea8c4f",
    "SAI": "0ece0e1d-ab8c-48fd-aaff-b2811cb090bc",
    "KAW": "8619a294-f762-11e1-a439-00145eb45e9a",
    "KOM": "e82f2a08-095b-432c-980d-b10e9cd9370f",
    "CBM": "80df7e5c-f762-11e1-a439-00145eb45e9a",
}
PHOTO_DATASET = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
# Reproducible inventory-based pilot. These are snapshot master IDs for
# research linkage only, independently of the guide publication list.
UNLISTED = (
    "erimakitutiguri", "ooicyoutake", "kaigaratake", "kawaratake", "kanzoutake",
    "koganetake", "koganenikawatake", "kofukisarunokosikake", "sakurasimeji",
    "saketubatake", "sasakurehitoyotake", "sanagitake", "simofurisimeji",
    "suehirotake", "sugihiratake", "sugitake", "onifusube", "sankotake",
)
PORTAL_SHA = "ffd112a62cbb03684ba271404cd6b189771d0fbc9d080465dc7cdf085a468249"
LICENSE = re.compile(r"CC_0_1_0|CC_BY_4_0|creativecommons\.org/(?:licenses/by/4\.0|publicdomain/zero/1\.0)", re.I)


def setup(cache):
    sys.path.insert(0, str(cache / "research/field-observations-phase2"))
    from phase1_import import load
    import external
    phase = load(cache)
    return phase, external


def scope(portal, phase, external):
    events, _ = phase.inventory(portal, phase.date(2026, 12, 8))
    primary = {e.species for e in events}
    master = {r["mushroom_id"]: r for k in ("guide_expansion", "mushroom_master")
              for r in portal["reference_data"][k]["entries"]}
    guide = {r["mushroom_master_id"] for r in portal["subjects"]
             if r.get("knowledge_available") and r.get("mushroom_master_id")}
    subjects = {r.get("mushroom_master_id") for r in portal["subjects"]}
    if len(guide) != 105 or not primary <= guide or subjects.intersection(UNLISTED):
        raise ValueError("Fixed guide inventory changed")
    ids = guide | set(UNLISTED)
    names = {k: (master[k].get("scientific_name") or {}).get("value") or "" for k in ids}
    return events, primary, guide, names


def interpret(row, accepted, external, salt, photograph):
    source_keys = {v: k for k, v in DATASETS.items()} | {PHOTO_DATASET: "iNaturalist"}
    agency = source_keys.get(row.get("datasetKey"))
    basis = "HUMAN_OBSERVATION" if photograph else "PRESERVED_SPECIMEN"
    if (not agency or row.get("countryCode") != "JP" or row.get("basisOfRecord") != basis
            or row.get("occurrenceStatus") not in {"PRESENT", "DETECTED"}):
        return "source_basis_country", None
    if (row.get("speciesKey") != accepted or row.get("acceptedTaxonKey") != accepted
            or row.get("taxonRank") != "SPECIES" or row.get("taxonomicStatus") not in {"ACCEPTED", "SYNONYM"}):
        return "taxon_scope", None
    if not LICENSE.search(str(row.get("license", ""))):
        return "license", None
    if set(row.get("issues", [])) & {"TAXON_MATCH_FUZZY", "TAXON_MATCH_HIGHERRANK", "COUNTRY_INVALID", "RECORDED_DATE_INVALID"}:
        return "flagged", None
    context = " ".join(str(row.get(k) or "") for k in ("establishmentMeans", "degreeOfEstablishment", "occurrenceRemarks",
                       "preparations", "habitat", "lifeStage", "sampleSizeUnit"))
    if external.CULTIVATED.search(context) or str(row.get("establishmentMeans", "")).lower() in ("introduced", "managed"):
        return "culture_or_cultivation", None
    province = external.coarse(row.get("stateProvince"))
    if not province:
        return "no_prefecture", None
    stamp = external.exact_day(row)
    if not stamp:
        event = row.get("eventDate") or ""
        if re.fullmatch(r"(?:19[7-9]\d|20[012]\d)-(?:0[1-9]|1[0-2])", event):
            stamp = event
        else:
            # GBIF normalizes some unambiguous month intervals to ISO.
            parts = [re.fullmatch(r"(\d{4}-\d{2})-(\d{2})(?:T00:00(?::00(?:\.000)?)?Z?)?", v)
                     for v in event.split("/")]
            if len(parts) == 2 and all(parts) and parts[0][1] == parts[1][1] and parts[0][2] == "01":
                from calendar import monthrange
                y, m = map(int, parts[0][1].split("-"))
                if 1 <= m <= 12 and int(parts[1][2]) == monthrange(y, m)[1]:
                    stamp = parts[0][1]
    if not stamp or not ("1970" <= stamp < "2026"):
        return "date_precision", None
    identity = [row.get(k) for k in ("institutionCode", "collectionCode", "catalogNumber")]
    if photograph:
        # A StillImage occurrence is not a verification of the image or wild provenance.
        identity = [agency, row.get("occurrenceID")]
    if not all(identity):
        return "no_identifier", None
    token = sha256((salt + "|" + "|".join(str(x).strip().casefold() for x in identity)).encode()).hexdigest()
    return ("day" if len(stamp) == 10 else "month"), {
        "stamp": stamp, "province": province, "token": token, "agency": agency,
        "wild_explicit": bool(re.search(r"\bwild\b|野生", context, re.I)),
        "habitat": bool(row.get("habitat")), "host": bool(row.get("associatedTaxa")),
        "synonym": row.get("taxonomicStatus") == "SYNONYM",
    }


def query_species(pair, external, salt):
    key, scientific = pair
    report = {"name_match": "held", "searches": {}, "rows": [], "source_flags": {}}
    if key in external.HOLD or not re.fullmatch(r"[A-Z][a-zA-Z-]+ [a-z][a-zA-Z-]+", scientific):
        return report
    match = external.request("species/match", name=scientific, kingdom="Fungi", strict="true")
    if (match.get("matchType") != "EXACT" or match.get("rank") != "SPECIES"
            or match.get("canonicalName") != scientific or match.get("confidence", 0) < 95):
        return dict(report, name_match="unverified")
    accepted = match.get("acceptedUsageKey") or match["usageKey"]
    report.update(name_match="exact_synonym" if match.get("acceptedUsageKey") else "exact", accepted=accepted)
    agency_for = {v: k for k,v in DATASETS.items()} | {PHOTO_DATASET: "iNaturalist"}
    by_source = defaultdict(Counter)
    for name, keys, cap, photo in (("voucher", list(DATASETS.values()), CAP, False),
                                   ("photo", [PHOTO_DATASET], PHOTO_CAP, True)):
        search = {"count": 0, "returned": 0}
        for offset in range(0, cap, PAGE):
            params = {"datasetKey": keys, "taxonKey": accepted, "country": "JP",
                      "year": "1970,2025", "limit": PAGE, "offset": offset}
            if photo:
                params["mediaType"] = "StillImage"
            response = external.request("occurrence/search", **params)
            search["count"] = response["count"]
            search["returned"] += len(response["results"])
            for row in response["results"]:
                status, clean = interpret(row, accepted, external, salt, photo)
                by_source[agency_for.get(row.get("datasetKey"), "other")][status] += 1
                if clean:
                    report["rows"].append(clean)
            if response.get("endOfRecords") or not response["results"]:
                break
        report["searches"][name] = search
    report["source_flags"] = dict(by_source)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_work", type=Path)
    args = parser.parse_args()
    cache = args.private_work.resolve()
    if not cache.is_dir() or cache.is_relative_to(ROOT) or any(
            (path / ".git").exists() for path in (cache, *cache.parents)):
        parser.error("Use an existing private work directory outside Git")
    portal = (cache / "portal.json").read_bytes()
    if sha256(portal).hexdigest() != PORTAL_SHA:
        parser.error("Unexpected portal SHA-256")
    phase, external = setup(cache)
    _, _, _, names = scope(json.loads(portal), phase, external)
    folder = cache / "gbif-v3"
    folder.mkdir(mode=0o700, exist_ok=True)
    salt_file = folder / ".salt"
    if not salt_file.exists():
        salt_file.write_text(secrets.token_hex(32), encoding="ascii")
    salt = salt_file.read_text(encoding="ascii")
    todo = [pair for pair in names.items() if not (folder / (pair[0] + ".json")).exists()]
    errors = 0
    with ThreadPoolExecutor(4) as pool:
        futures = {pool.submit(query_species, item, external, salt): item[0] for item in todo}
        for idx, task in enumerate(as_completed(futures), 1):
            try:
                obj = task.result()
                external.save(folder / (futures[task] + ".json"), {
                    "query_at_utc": datetime.now(timezone.utc).isoformat(), **obj})
            except (OSError, ValueError, KeyError, IncompleteRead) as exc:
                print("provider query failed", type(exc).__name__, flush=True)
                errors += 1
            if idx % 15 == 0 or idx == len(todo):
                print(f"completed {idx}/{len(todo)}, errors {errors}", flush=True)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
