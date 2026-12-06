"""Build only the local research page from immutable public Git data."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from comments.tools.check_case_67 import bindings, verify_migration
from research_comments import prepare
from research_ui import build_research_cases, generate_research_page


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def verify(output, baseline):
    baseline = git("rev-parse", baseline).decode().strip()
    published = lambda name: git("show", f"{baseline}:{name}")
    portal = json.loads(published("portal-data.json"))
    published_manifest = json.loads(published("research-comment-cases.json"))
    old_registry, registry = bindings()
    case = registry["cases"][-1]
    cases = build_research_cases(portal)
    chosen = next(c for c in cases if c["case_id"] == case["id"])
    assert chosen["article"]["url"] == "https://exsudoporus-ruber.hatenablog.jp/entry/2026/10/15/064155"
    assert ["article_id", chosen["article"]["article_id"]] == case["article_identity"]
    assert chosen["capture_dates"] == ["2026-10-03"]
    assert len(chosen["photos"]) == len(case["observation_ids"]) == 3
    assert {p["observation_id"] for p in chosen["photos"]} == set(case["observation_ids"])

    old = prepare(cases, old_registry)
    new = prepare(cases, registry)
    assert new["bindings"] == {**old["bindings"], case["id"]: case["id"]}
    assert not new["pending"] and not new["archived"]
    assert len(old["bindings"]) == 66 and len(new["bindings"]) == 67
    old_manifest = {"version": 1, "registry_sha256": old["registry_sha256"],
                    "active_ids": old["active_ids"]}
    new_manifest = {"version": 1, "registry_sha256": new["registry_sha256"],
                    "active_ids": new["active_ids"]}
    assert published_manifest in (old_manifest, new_manifest)

    read = lambda name: json.loads((ROOT / "data" / name).read_bytes())
    generate_research_page(portal, output, ROOT / "assets",
                           read("research-identifications.json"), read("mushroom-master.json"))
    assert (output / "research-comments-config.json").read_bytes() == published("research-comments-config.json")
    generated_manifest = json.loads((output / "research-comment-cases.json").read_bytes())
    assert generated_manifest == {"version": 1, "registry_sha256": verify_migration(),
                                  "active_ids": new["active_ids"]}

    def cards(raw, *, expected_title_spacing=False):
        doc = BeautifulSoup(raw.decode("utf-8"), "html.parser")
        if expected_title_spacing:
            for node in doc.select('.research-article > :last-child'):
                title = node.get_text()
                node.string = re.sub(r'^(\d{4}年\d{1,2}月\d{1,2}日)(?!\d)[ \t\u3000]*(?=\S)', r'\1　', title)
        return {thread["data-research-thread"]: str(thread.find_parent("article"))
                for thread in doc.select("article [data-research-thread]")}

    # The existing cards remain byte-identical after the one reviewed title edit.
    v7_titles = git('hash-object', 'research_ui.py').decode().strip() == '68b2001eafcd38aca0d637c063db908e5128a3fd'
    before = cards(published("research.html"), expected_title_spacing=v7_titles)
    after = cards((output / "research.html").read_bytes())
    expected_delta = {case["id"]} if published_manifest == old_manifest else set()
    assert set(after) - set(before) == expected_delta
    assert {key: after[key] for key in before} == before
    report = {
        "baseline": baseline, "old_registry_sha256": old["registry_sha256"],
        "new_registry_sha256": new["registry_sha256"], "unchanged_existing_cards": len(set(before) - {case["id"]}),
        "unchanged_portal_sha256": hashlib.sha256(published("portal-data.json")).hexdigest(),
        "photos": len(portal["observations"]), "research_cases": len(cases), "case": case,
    }
    (output / "binding-verification.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline", default="origin/gh-pages")
    args = parser.parse_args()
    verify(args.output, args.baseline)
