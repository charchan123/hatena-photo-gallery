"""Publishable aggregate only. All joined input records stay in the private work area."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess

from collect import ROOT, DATASETS, PORTAL_SHA, UNLISTED, scope, setup


def load_observations(cache, names):
    raw = {}
    for key in names:
        path = cache / "gbif-v3" / (key + ".json")
        if path.is_file():
            raw[key] = json.loads(path.read_bytes())
    accepted_names = defaultdict(list)
    token_claims = defaultdict(set)
    for species, obj in raw.items():
        if obj.get("accepted"):
            accepted_names[obj["accepted"]].append(species)
        for row in obj["rows"]:
            token_claims[row["token"]].add((species, row["stamp"], row["province"]))
    rows = defaultdict(list)
    copies = Counter()
    for species, obj in raw.items():
        if len(accepted_names[obj.get("accepted")]) > 1:
            copies[species] += len(obj["rows"])
            continue
        seen = set()
        for row in sorted(obj["rows"], key=lambda r: (r["agency"], r["stamp"])):
            token = row["token"]
            if token in seen or len(token_claims[token]) != 1:
                copies[species] += 1
                continue
            seen.add(token)
            rows[species].append(row)
    return raw, rows, copies


def summarize(raw, rows, copies, ids, phase2):
    summary = Counter(target_species=len(ids), queried_species=len(raw.keys() & ids))
    providers = defaultdict(Counter)
    accepted = {"day": defaultdict(set), "month": defaultdict(set)}
    dates = Counter()
    for species in sorted(ids & raw.keys()):
        info = raw[species]
        summary[info["name_match"]] += 1
        summary["duplicates_or_conflicts"] += copies[species]
        for source, query in info["searches"].items():
            summary[source + "_returned"] += query["returned"]
            summary[source + "_capped"] += query["returned"] < query["count"]
            if source == "voucher":
                summary["voucher_over_old_cap_600"] += query["count"] > 600
        for provider, flags in info["source_flags"].items():
            providers[provider].update(flags)
        for row in rows[species]:
            if row["agency"] == "iNaturalist":
                summary["photo_metadata_passed"] += 1
                continue
            precision = "day" if len(row["stamp"]) == 10 else "month"
            province = row["province"]
            region = province if province in {"shizuoka", "yamanashi"} else (
                "adjacent" if province in phase2.NEIGHBORS else "rest_of_japan")
            accepted[precision][species].add((row["stamp"], province))
            summary[precision + "_vouchers"] += 1
            summary[precision + "_" + region] += 1
            summary["explicit_wild_vouchers"] += row["wild_explicit"]
            summary["habitat_field_vouchers"] += row["habitat"]
            summary["related_taxa_field_vouchers"] += row["host"]
            if precision == "day":
                dates[str(int(row["stamp"][:4]) // 10 * 10)] += 1
            providers[row["agency"]]["deduplicated_" + precision] += 1
    for precision, species_days in accepted.items():
        summary[precision + "_species"] = len(species_days)
        summary[precision + "_coarse_units"] = sum(map(len, species_days.values()))
    return {**summary, "providers": dict(providers), "day_decades": dict(sorted(dates.items()))}


def metrics(series, phase2):
    return phase2.track_metrics([(species, scores) for species, scores in series])


def ranking(phase, phase2, events, rows, primary, literature, cache):
    from weather import checked_daily
    weather = {path.stem.removeprefix("archive_"): checked_daily(json.loads(path.read_bytes()))
               for path in cache.glob("archive_*.raw")}
    features = {e: phase.analyze_conditions(e.day, weather.get(e.point, {})) for e in events}
    training = [e for e in events if e.day < phase2.CUTOFF]
    matched = [e for e in training if e.point and "rain_14" in features[e]]
    external = {key: sorted({(date.fromisoformat(row["stamp"]), row["province"]) for row in rows[key]
                            if len(row["stamp"]) == 10 and row["agency"] in DATASETS}) for key in primary}
    external = {key: value for key, value in external.items() if value}
    new_keys = {key for key in UNLISTED if any(row["agency"] in DATASETS and len(row["stamp"]) == 10
                                              for row in rows[key])}
    # Keep a separate feed. It has no confirmed blog observations in the fixed test cohort.
    unseen = {key: sorted({(date.fromisoformat(r["stamp"]), r["province"]) for r in rows[key]
                           if r["agency"] in DATASETS and len(r["stamp"]) == 10}) for key in new_keys}
    results = defaultdict(list)
    for current in events:
        if current.day < phase2.CUTOFF:
            continue
        local = [e for e in matched if current.point and e.point == current.point]
        fixed = "rain_14" in features[current] and len({e.species for e in local}) >= 10
        a, weather_a = phase.score(current.day, features[current], local, features)
        b = Counter(a)
        for prior in training:
            if current.point and prior.point == current.point:
                continue
            same_province = prior.region == current.region and current.region not in ("unknown", "conflict")
            same_mountain = current.region.startswith("fuji") and prior.region.startswith("fuji")
            if same_province or same_mountain:
                b[prior.species] += (0.25 if same_province else 0.12) * phase2.together(current.day, prior.day)
        outside = phase2.external_scores(current.day, current.region, external)
        c = b + Counter(outside)
        d = {key: score for key, score in outside.items() if key not in b}
        e = Counter(d)
        e.update({key: .10 for key, months in literature.items() if current.day.month in months and key not in b})
        f = phase2.external_scores(current.day, current.region, unseen)
        weather_b = dict(b)
        for key in a:
            weather_b[key] += weather_a[key] - a[key]
        record = (current, a, b, c, d, e, f, weather_b)
        results["all_83"].append(record)
        results["main_38" if fixed else "additional_45"].append(record)
        if current.region in {"unknown", "conflict"}:
            results["unknown_region"].append(record)
    output = {}
    for cohort, samples in results.items():
        sets = {name: metrics([(r[0].species, r[i]) for r in samples], phase2)
                for name, i in (("A", 1), ("B", 2), ("C", 3), ("B_weather_research", 7))}
        for name, index in (("D", 4), ("E", 5), ("F", 5)):
            misses = [(r[0].species, r[index]) for r in samples if r[0].species not in r[2]]
            reference = metrics(misses, phase2)
            sizes = [len(r[2]) + len(r[index]) + (len(r[6]) if name == "F" else 0) for r in samples]
            sets[name] = {**sets["B"], "normal_covered": sets["B"]["covered"],
                          "covered": sets["B"]["covered"] + (reference or {}).get("covered", 0),
                          "coverage": round((sets["B"]["covered"] + (reference or {}).get("covered", 0)) / len(samples), 5),
                          "median_candidates": median(sizes), "reference_only_on_normal_misses": reference}
        output[cohort] = {"events": len(samples), "days": len({r[0].day for r in samples}), "models": sets}
    main = output["main_38"]
    if (main["events"], main["days"], main["models"]["A"]["covered"],
        main["models"]["A"]["top_5"], main["models"]["A"]["top_10"]) != (38, 8, 16, 7, 15):
        raise ValueError("Phase 1 evaluation not reproduced")
    if output["additional_45"]["events"] != 45 or output["all_83"]["events"] != 83:
        raise ValueError("Phase 2 cohort not reproduced")
    return output, unseen


def guide_review(prior, latest, phase):
    views = phase.guide_information(latest, ROOT)
    confirmed = set()
    for entry in latest["subjects"]:
        species = entry.get("mushroom_master_id")
        if species not in prior:
            continue
        view = views.get(entry["gallery_name"], {}).get("knowledge") or {}
        eco = next((r["value"] for r in view.get("rows", []) if r["label"] == "生態"), "")
        if eco and eco != "未確認" and (view.get("source_ids") or view.get("sources")):
            confirmed.add(species)
    priority_fields = ["根拠付き生態区分", "共生樹木または基質", "国内の発生期と地域差", "学名・分類範囲"]
    return {"priority_fields": priority_fields, "new_published": sorted(confirmed), "still_unconfirmed": sorted(set(prior) - confirmed)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_work", type=Path)
    parser.add_argument("--published", required=True, help="SHA of latest snapshot used solely for guide review")
    args = parser.parse_args()
    cache = args.private_work.resolve()
    if cache.is_relative_to(ROOT) or any((p / ".git").exists() for p in (cache, *cache.parents)):
        parser.error("Use a private directory outside Git")
    fixed = (cache / "portal.json").read_bytes()
    if sha256(fixed).hexdigest() != PORTAL_SHA:
        parser.error("Fixed portal checksum mismatch")
    if len(args.published) != 40 or any(c not in "0123456789abcdef" for c in args.published):
        parser.error("Expected a full Git commit SHA")
    latest = subprocess.check_output(["git", "show", args.published + ":portal-data.json"], cwd=ROOT)
    portal = json.loads(fixed)
    phase, external = setup(cache)
    import compare as phase2
    phase2.ROOT = ROOT
    events, primary, guide, names = scope(portal, phase, external)
    raw, rows, copies = load_observations(cache, names)
    if len(raw) != len(names):
        parser.error(f"Cache has {len(raw)}/{len(names)} queries. Retry collect.py before comparing")
    literature, _ = phase2.guide(portal, phase, guide)
    ranks, unseen = ranking(phase, phase2, events, rows, primary, literature, cache)
    phase2_result = json.loads((cache / "research/field-observations-phase2/results.json").read_bytes())
    last_year = sum(1 for values in unseen.values() for day, province in values
                    if day.year == 2025 and province in {"shizuoka", "yamanashi"})
    external.save(cache / "phase3-public.json", {
        "fixed_portal_sha256": PORTAL_SHA, "latest_portal_for_guide_review": args.published,
        "integration_source": subprocess.check_output(["git", "rev-parse", "refs/snapshots/r3-main"], cwd=ROOT, text=True).strip(),
        "external_primary": summarize(raw, rows, copies, primary, phase2),
        "external_guide": summarize(raw, rows, copies, guide, phase2),
        "external_unlisted": summarize(raw, rows, copies, set(UNLISTED), phase2),
        "models": ranks, "new_target_evaluation": {"confirmed_blog_2026_test_events": 0,
            "2025_external_holdout_region_cell": "<10" if last_year < 10 else f"{last_year//10*10}–{last_year//10*10+9}"},
        "guide_review": guide_review(phase2_result["ecology_gaps_cohort"], json.loads(latest), phase),
        "weather_input_sha256": {path.name: sha256(path.read_bytes()).hexdigest()
                                 for path in sorted(cache.glob("archive_*.raw"))},
        "retrieved_utc": [min(r["query_at_utc"] for r in raw.values()), max(r["query_at_utc"] for r in raw.values())],
    })
    print("Complete aggregate generated in private work area")


if __name__ == "__main__":
    main()
