"""Classify title geography without publishing titles, identifiers or event cells."""
from collections import Counter
import json
from pathlib import Path
import re
import sys


DATE = re.compile(r"^\s*\d{4}年\d{1,2}月\d{1,2}日(?:\s*[〜～–~-]\s*(?:\d{1,2}月)?\d{1,2}日)?\s*")
PREF = re.compile(r"^(北海道|東京都|京都府|大阪府|[一-龯]{2,4}県)")
AREA = re.compile(r"^(?:富士山|南アルプス|八ヶ岳|伊豆半島|[一-龯々]{1,12}(?:周辺|地方|東部|西部|中部|北部|南部))$")
MUNI = re.compile(r"^[一-龯々ヶケ]{1,16}(?:市|町|村|区|郡)$")
PAREN = re.compile(r"\((北海道|東京都|京都府|大阪府|[一-龯]{2,4}県)\)$")


def classify(title, catalog):
    match = DATE.match(title or "")
    if not match:
        return "unknown"
    label = title[match.end():].strip().replace("（", "(").replace("）", ")")
    label = re.sub(r"\s*\(?(?:前編|後編|中編)\)?$", "", label).strip()
    tokens = re.split(r"[・、,，/／→〜～]", label)
    if len(tokens) > 1:
        # All components must themselves be place labels.
        outcomes = [classify("2000年1月1日 " + token, catalog) for token in tokens]
        return "multiple" if all(k != "unknown" for k in outcomes) else "unknown"
    tail_pref = PAREN.search(label)
    if tail_pref:
        label = label[:tail_pref.start()].strip()
        if AREA.fullmatch(label):
            return "mountain" if label == "富士山" else "wider"
        return "unknown"
    if AREA.fullmatch(label):
        return "mountain" if label == "富士山" else "wider"
    match = PREF.match(label)
    prefecture = match.group() if match else ""
    name = label[match.end():] if match else label
    if prefecture and not name:
        return "prefecture_only"
    if name == "富士山":
        return "mountain"
    if AREA.fullmatch(name):
        return "wider"
    matched = catalog.get(name, set())
    if (prefecture and prefecture in matched) or (not prefecture and len(matched) == 1):
        return "mapped_municipality"
    if prefecture and prefecture not in {"静岡県", "山梨県"} and MUNI.fullmatch(name):
        return "municipality_outside_unverified"
    return "unknown"


def public_summary(portal, boundaries):
    catalog = {}
    for row in boundaries:
        catalog.setdefault(row["name"], set()).add({"19": "山梨県", "22": "静岡県"}[row["parent"]])
    unique = {}
    for photo in portal["observations"]:
        article = photo.get("article") or {}
        if article.get("article_id"):
            unique[article["article_id"]] = article.get("title") or ""
    category_counts = Counter(classify(title, catalog) for title in unique.values())
    bands = {category: "<10" if category_counts[category] < 10 else
             f"{category_counts[category]//10*10}–{category_counts[category]//10*10+9}"
             for category in ("mapped_municipality", "prefecture_only", "mountain", "wider",
                              "multiple", "municipality_outside_unverified", "unknown")}
    return {"public_photos": len(portal["observations"]), "linked_articles": len(unique),
            "article_title_category_bands": bands}


if __name__ == "__main__":
    metadata = (Path(__file__).parent / "boundaries.js").read_text(encoding="utf-8")
    print(json.dumps(public_summary(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")),
                                    json.loads(metadata.split(" = ", 1)[1].rstrip().removesuffix(";"))),
                     ensure_ascii=False, indent=2))
