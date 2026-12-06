"""Read a protected public snapshot and emit marginal counts only.

Run against a local snapshot. Do not write the observation or grouping keys to
outputs. Article headings are inspected transiently. No image download, photo metadata,
coordinates, article body or elevation are used.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
import re


ARTICLE_DAY = re.compile(r"^(\d{4})年(\d{1,2})月(\d{1,2})日")
# Explicit coarse buckets. Ambiguous prefecture or article prose is unknown.
AREA_TOKEN = re.compile(r"[一-龯々ヶケ]{1,18}(?:都|道|府|県|市|町|村|郡|山|湖|半島|公園)")
PREFECTURE = re.compile(r"(?:静岡県|山梨県|北海道|東京都|大阪府|京都府|[一-龯]{2,4}県)")
SMALL_CELL = 10


def civil_date(value):
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        return None


def article_context(title):
    match = ARTICLE_DAY.match(title or "")
    if not match:
        return None, None
    tail = title[match.end():].strip()
    try:
        day = date(*map(int, match.groups()))
    except ValueError:
        day = None
    if re.match(r"^[〜～~–-]", tail):
        return None, None
    if not tail:
        return day, None
    tail = tail.replace("（", "(").replace("）", ")")
    tokens = re.split(r"[・、，,／/]", tail)
    if not all(AREA_TOKEN.fullmatch(re.sub(r"\([一-龯]+県\)$", "", token.strip()))
               for token in tokens):
        return day, None
    labels = {p for token in tokens for p in PREFECTURE.findall(token)}
    if len(labels) != 1:
        return day, None
    prefecture = next(iter(labels))
    return day, prefecture if prefecture in {"静岡県", "山梨県"} else "その他の都道府県"


def audit(portal, reference_day):
    rows = portal["observations"]
    accepted = set()
    by_area = defaultdict(set)
    notes = Counter()
    diagnosis = Counter()
    cohort = Counter()
    capture_years = Counter()
    for row in rows:
        capture = row.get("capture") or {}
        article = row.get("article") or {}
        day = civil_date(capture.get("date"))
        article_day, area = article_context(article.get("title"))
        if day:
            capture_years[day.year] += 1
        if day and article_day:
            notes["compared_article_dates"] += 1
            notes["different_article_dates"] += day != article_day
        if day is None:
            notes["missing_capture_date"] += 1
            notes["headline_date_only"] += article_day is not None
        if area is None:
            notes["unknown_broad_area"] += 1
        diagnosis[(row.get("classification") or {}).get("status") or "unknown"] += 1
        master = row.get("mushroom_master_id")
        classification = row.get("classification") or {}
        if (not master or classification.get("status") != "confirmed_named_mushroom"
                or classification.get("subject_state_status") != "accepted_subject"
                or classification.get("taxonomy_match_type") != "canonical_exact"
                or re.search("[?？]", row.get("gallery_name") or "")):
            continue
        if day is None or day > reference_day:
            continue
        cohort["eligible_photos"] += 1
        key = (master, day)
        accepted.add(key)
        by_area[key].add(area)

    # Transient marginals only. Duplicate photos/articles/regions cannot add
    # observations for same species and day. Conflicting areas are unknown.
    years = Counter(day.year for _, day in accepted)
    months = Counter(day.month for _, day in accepted)
    weeks = Counter(day.isocalendar().week for _, day in accepted)
    species_counts = Counter(master for master, _ in accepted)
    species_years = defaultdict(set)
    windows = defaultdict(set)
    area_counts = Counter()
    for master, day in accepted:
        regions = by_area[master, day]
        agreed = next(iter(regions)) if len(regions) == 1 else None
        area_counts[agreed or "地域未確認"] += 1
        species_years[master].add(day.year)
        windows[master, day.month, (day.day - 1) // 14].add(day.year)

    return {
        "published_photos": len(rows),
        "distinct_observation_ids": len({row.get("observation_id") for row in rows if row.get("observation_id")}),
        "photos_with_https_source": sum(str(row.get("src") or "").startswith("https://") for row in rows),
        "photo_capture_year": {str(y): band(count) for y, count in sorted(capture_years.items())},
        "diagnosis": dict(sorted(diagnosis.items())),
        **dict(sorted(notes.items())),
        "eligible_photos": cohort["eligible_photos"],
        "species_day_observations": len(accepted),
        "eligible_species": len(species_counts),
        "multi_year_species": sum(len(seen) >= 2 for seen in species_years.values()),
        "species_with_repeated_fortnight": len({master for (master, _, _), seen in windows.items() if len(seen) >= 2}),
        "year": {str(y): band(count) for y, count in sorted(years.items())},
        "month": {str(m): band(months[m]) for m in range(1, 13)},
        "season": {
            label: band(sum(months[m] for m in period))
            for label, period in (("春", [3, 4, 5]), ("夏", [6, 7, 8]),
                                  ("秋", [9, 10, 11]), ("冬", [12, 1, 2]))
        },
        "week": {str(w): band(weeks[w]) for w in range(1, 54)},
        "region": {key: band(count) for key, count in sorted(area_counts.items())},
        "species_observation_count_bands": dict(Counter(band(count) for count in species_counts.values())),
    }


def band(count):
    return f"<{SMALL_CELL}" if count < SMALL_CELL else f"{count // 10 * 10}–{count // 10 * 10 + 9}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(json.loads(args.snapshot.read_text(encoding="utf-8")), args.as_of),
                     ensure_ascii=False, indent=2))
