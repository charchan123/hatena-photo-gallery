"""Generate independent files for two offline, synthetic-only previews."""
import argparse
import json
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent
UI = HERE / "ui"
SHARED = ("style.css", "model.js", "favorites.js", "representative-photos.js",
          "assets/ai-mushroom-guide-20261102.webp")
PERSONAL = ("boundaries.js", "prefecture-outlines.js", "diary.html", "diary.js", "diary-observations.js", "diary-records.js",
            "publication.html", "publication.js")
DEFAULT = json.loads((HERE / "publication.defaults.json").read_text(encoding="utf-8"))
OUTLINES = json.loads((HERE / "selection-outlines.json").read_text(encoding="utf-8"))
REGIONS = json.loads((HERE / "public-regions.json").read_text(encoding="utf-8"))
PRIVATE_SECTION = re.compile(r"(?:// PERSONAL-BEGIN\b.*?// PERSONAL-END\b|<!-- PERSONAL-BEGIN -->.*?<!-- PERSONAL-END -->)", re.S)


def settings(value):
    if not isinstance(value, dict) or set(value) - set(DEFAULT):
        raise ValueError("Unknown publication setting")
    merged = {**DEFAULT, **value}
    if any(type(merged[key]) is not bool for key in DEFAULT if key != "species"):
        raise ValueError("Publication switches must be booleans")
    restrictions = merged["species"]
    if not isinstance(restrictions, dict) or any(
            not re.fullmatch(r"[a-z0-9_-]+", key) or not isinstance(flags, dict) or
            set(flags) - {"season", "region"} or any(type(flag) is not bool for flag in flags.values())
            for key, flags in restrictions.items()):
        raise ValueError("Invalid species restrictions")
    return merged


def pack_data(document, personal, policy=None):
    policy = settings(policy or {})
    species = []
    for item in document["species"]:
        allow = set(item["disclosure"])
        if not personal and "identity" not in allow:
            continue
        row = {key: item[key] for key in ("id", "name", "tone", "form") if key in item}
        row["months"] = item["months"] if personal or ("season" in allow and policy["species"].get(item["id"], {}).get("season", True)) else []
        for key in ("guide", "photographed", "habitat"):
            if key in item and (personal or key in allow):
                row[key] = item[key]
        species.append(row)
    ids = {row["id"]: idx for idx, row in enumerate(species) if row["months"]}
    source = document["personal" if personal else "national"]

    def indices(values):
        return [ids[key] for key in values if key in ids]

    def profiles(key):
        if personal:
            return {area: indices(records) for area, records in source[key].items()}
        public = {"all": indices(source[key])}
        for area, groups in REGIONS.items():
            if policy["prefecture" if len(area) == 2 else "municipality"]:
                public[area] = indices(key_id for key_id in groups[key]
                                       if policy["species"].get(key_id, {}).get("region", True))
        return public

    return {"edition": "personal" if personal else "public", "source": "synthetic",
            "species": species, "normal": profiles("normal"),
            "external": profiles("external"), "prefecture": policy["prefecture"], "literature": indices(source["literature"])}


def strip_section(body, name):
    return re.sub(rf"(?:// {name}-BEGIN\b.*?// {name}-END\b|<!-- {name}-BEGIN -->.*?<!-- {name}-END -->)",
                  "", body, flags=re.S)


def public_boundaries(target, policy):
    approved = {area for area in REGIONS if len(area) == 5 and policy["municipality"]}
    source = (UI / "boundaries.js").read_text(encoding="utf-8")
    rows = json.loads(source.split(" = ",1)[1].rstrip().removesuffix(";"))
    selected = [row for row in rows if row["id"] in approved]
    (target / "boundaries.js").write_text("globalThis.NAV_BOUNDARIES = " +
                                         json.dumps(selected, ensure_ascii=False) + ";\n", encoding="utf-8")
    if policy["municipal_map"] and approved:
        shutil.copyfile(UI / "prefecture-outlines.js", target / "prefecture-outlines.js")
    else:
        (target / "prefecture-outlines.js").write_text("globalThis.NAV_PREFECTURE_OUTLINES = [];\n", encoding="utf-8")


def generate(output, fixture=None, policy=None):
    policy = settings(policy or {})
    regional = policy["prefecture"] or policy["municipality"]
    map_enabled = policy["municipality"] and policy["municipal_map"]
    if output.exists():
        raise ValueError("Choose a new empty output path")
    document = fixture if fixture is not None else json.loads((HERE / "fixture.json").read_text(encoding="utf-8"))
    for edition in ("public", "personal"):
        personal = edition == "personal"
        target = output / edition
        (target / "assets").mkdir(parents=True)
        for name in SHARED + (PERSONAL if personal else ()):
            shutil.copyfile(UI / name, target / name)
        if not personal and regional:
            public_boundaries(target, policy)
        for name in ("index.html", "app.js"):
            body = (UI / name).read_text(encoding="utf-8")
            if not personal:
                body = PRIVATE_SECTION.sub("", body)
                if not regional:
                    body = strip_section(body, "REGIONAL")
                if not map_enabled:
                    body = strip_section(body, "MAP")
            body = body.replace("%%EDITION%%", "個人用詳細版" if personal else "一般公開版の表示例")
            (target / name).write_text(body, encoding="utf-8")
        data = pack_data(document, personal, policy)
        if personal or map_enabled:
            data["outlines"] = {key:path for key,path in OUTLINES.items() if personal or key in REGIONS}
        body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        (target / "demo.js").write_text("globalThis.NAV_DATA = " + body + ";\n", encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("new_output_directory", type=Path)
    cli.add_argument("--settings", type=Path)
    args = cli.parse_args()
    policy = json.loads(args.settings.read_text(encoding="utf-8")) if args.settings else None
    generate(args.new_output_directory, policy=policy)
