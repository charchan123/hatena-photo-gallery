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
PERSONAL = ("boundaries.js", "prefecture-outlines.js", "diary.html", "diary.js", "diary-observations.js")
PRIVATE_SECTION = re.compile(r"(?:// PERSONAL-BEGIN\b.*?// PERSONAL-END\b|<!-- PERSONAL-BEGIN -->.*?<!-- PERSONAL-END -->)", re.S)


def pack_data(document, personal):
    species = []
    for item in document["species"]:
        allow = set(item["disclosure"])
        if not personal and "identity" not in allow:
            continue
        row = {key: item[key] for key in ("id", "name", "tone", "form") if key in item}
        row["months"] = item["months"] if personal or "season" in allow else []
        for key in ("guide", "photographed", "habitat"):
            if key in item and (personal or key in allow):
                row[key] = item[key]
        species.append(row)
    ids = {row["id"]: idx for idx, row in enumerate(species) if row["months"]}
    source = document["personal" if personal else "national"]

    def indices(values):
        return [ids[key] for key in values if key in ids]

    def profiles(values):
        return {area: indices(records) for area, records in values.items()} if personal else {"all": indices(values)}

    return {"edition": "personal" if personal else "public", "source": "synthetic",
            "species": species, "normal": profiles(source["normal"]),
            "external": profiles(source["external"]), "literature": indices(source["literature"])}


def generate(output, fixture=None):
    if output.exists():
        raise ValueError("Choose a new empty output path")
    document = fixture if fixture is not None else json.loads((HERE / "fixture.json").read_text(encoding="utf-8"))
    for edition in ("public", "personal"):
        personal = edition == "personal"
        target = output / edition
        (target / "assets").mkdir(parents=True)
        for name in SHARED + (PERSONAL if personal else ()):
            shutil.copyfile(UI / name, target / name)
        for name in ("index.html", "app.js"):
            body = (UI / name).read_text(encoding="utf-8")
            if not personal:
                body = PRIVATE_SECTION.sub("", body)
            body = body.replace("%%EDITION%%", "個人用詳細版" if personal else "一般公開版の表示例")
            (target / name).write_text(body, encoding="utf-8")
        body = json.dumps(pack_data(document, personal), ensure_ascii=False, separators=(",", ":"))
        (target / "demo.js").write_text("globalThis.NAV_DATA = " + body + ";\n", encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("new_output_directory", type=Path)
    generate(cli.parse_args().new_output_directory)
