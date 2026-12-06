import copy
import json
from pathlib import Path

import pytest

import best_shot_ui
import main


def observation(oid="obs-1", captured="2025-09-17", name="タマゴタケ", src="photo.jpg", article=None):
    return {
        "observation_id": oid,
        "gallery_name": name,
        "src": src,
        "capture": {"date": captured, "month": 9},
        "article": article,
        "published": "2099-01-01",
        "updated": "2099-01-02",
    }


def portal(*rows):
    return {"version": 1, "observations": list(rows or (observation(),))}


def entry(sid="best-1", oid="obs-1", order=1, comment="本人が選んだ一枚", **extra):
    return {"selection_id": sid, "observation_id": oid, "comment": comment, "order": order, **extra}


def config(entries=None, annual=None):
    return {"version": 1, "entries": [entry()] if entries is None else entries,
            "annual_best": {} if annual is None else annual}


def test_schema_version_empty_and_safe_missing_annual_default():
    model = best_shot_ui.build_best_shot_model({"version": 1, "entries": []}, portal())
    assert model == {"entry_count": 0, "year_count": 0, "latest_year": None, "years": []}
    with pytest.raises(best_shot_ui.BestShotConfigError):
        best_shot_ui.build_best_shot_model({"version": 2, "entries": []}, portal())
    with pytest.raises(best_shot_ui.BestShotConfigError):
        best_shot_ui.build_best_shot_model({"version": 1}, portal())


@pytest.mark.parametrize("entries", [
    [entry(), entry("best-1", "obs-2")],
    [entry(), entry("best-2", "obs-1")],
])
def test_duplicate_stable_references_rejected(entries):
    with pytest.raises(best_shot_ui.BestShotConfigError):
        best_shot_ui.build_best_shot_model(config(entries), portal(observation(), observation("obs-2")))


@pytest.mark.parametrize("bad", [0, -1, 1.5, True, "1"])
def test_order_must_be_positive_integer(bad):
    with pytest.raises(best_shot_ui.BestShotConfigError):
        best_shot_ui.build_best_shot_model(config([entry(order=bad)]), portal())


def test_comment_contract():
    for comment in ("", "   ", "x" * 201):
        with pytest.raises(best_shot_ui.BestShotConfigError):
            best_shot_ui.build_best_shot_model(config([entry(comment=comment)]), portal())
    for annual_comment in ("", "   ", "x" * 201):
        with pytest.raises(best_shot_ui.BestShotConfigError):
            best_shot_ui.build_best_shot_model(
                config([entry(annual_comment=annual_comment)]), portal()
            )


def test_resolution_uses_portal_fields_and_capture_date_only():
    row = observation(article={"title": "2039年 富士山", "url": "https://example.com/day"})
    cfg = config([entry(location="明示した場所", year=1999)])
    with pytest.raises(best_shot_ui.BestShotConfigError):  # duplicated derived fields are forbidden
        best_shot_ui.build_best_shot_model(cfg, portal(row))
    resolved = best_shot_ui.build_best_shot_model(config([entry(location="明示した場所")]), portal(row))["years"][0]["months"][0]["entries"][0]
    assert (resolved["year"], resolved["month"], resolved["gallery_name"], resolved["src"]) == (2025, 9, "タマゴタケ", "photo.jpg")
    assert resolved["article_title"] == "2039年 富士山"
    assert resolved["location"] == "明示した場所"


def test_missing_or_nonunique_observation_and_capture_date_rejected():
    with pytest.raises(best_shot_ui.BestShotConfigError):
        best_shot_ui.build_best_shot_model(config(), portal(observation("other")))
    with pytest.raises(best_shot_ui.BestShotConfigError):
        best_shot_ui.build_best_shot_model(config(), portal(observation(), observation()))
    with pytest.raises(best_shot_ui.BestShotConfigError):
        best_shot_ui.build_best_shot_model(config(), portal(observation(captured=None)))


@pytest.mark.parametrize("count", [1, 3, 4, 10, 30, 35])
def test_unlimited_monthly_entries_render_in_manual_order(count):
    from bs4 import BeautifulSoup
    rows = [observation(f"obs-{i}") for i in range(1, count + 1)]
    entries = [entry(f"best-{i}", f"obs-{i}", i) for i in range(1, count + 1)]
    cfg = config(list(reversed(entries)), annual={"2025": f"best-{count}"})
    original = copy.deepcopy(cfg)
    model = best_shot_ui.build_best_shot_model(cfg, portal(*rows))
    assert cfg == original and model["entry_count"] == count
    assert len(model["years"][0]["months"]) == 1
    assert model["years"][0]["annual_best"]["selection_id"] == f"best-{count}"
    page = BeautifulSoup(best_shot_ui.render_best_shot_page(model), "html.parser")
    assert [c["data-selection-id"] for c in page.select(".best-shot-month .best-shot-card")] == [e["selection_id"] for e in entries]
    assert len(page.select(".annual-best .best-shot-card")) == 1


def test_duplicate_order_remains_rejected_without_monthly_limit():
    rows = [observation(f"obs-{i}") for i in range(1, 36)]
    entries = [entry(f"best-{i}", f"obs-{i}", i) for i in range(1, 36)]
    entries[-1]["order"] = 30
    with pytest.raises(best_shot_ui.BestShotConfigError, match="order must be unique within a year and month"):
        best_shot_ui.build_best_shot_model(config(entries), portal(*rows))


def test_descending_year_month_and_ascending_manual_order_without_zero_months():
    rows = [observation("a", "2024-01-02"), observation("b", "2025-06-02"),
            observation("c", "2025-06-03"), observation("d", "2025-09-01")]
    entries = [entry("a", "a", 1), entry("b", "b", 2), entry("c", "c", 1), entry("d", "d", 1)]
    model = best_shot_ui.build_best_shot_model(config(entries), portal(*rows))
    assert [y["year"] for y in model["years"]] == [2025, 2024]
    assert [m["month"] for m in model["years"][0]["months"]] == [9, 6]
    assert [e["selection_id"] for e in model["years"][0]["months"][1]["entries"]] == ["c", "b"]
    assert "2月" not in best_shot_ui.render_best_shot_page(model)


def test_annual_best_validation_and_monthly_card_remains():
    model = best_shot_ui.build_best_shot_model(
        config([entry(annual_comment="年間だけのコメント")], annual={"2025": "best-1"}),
        portal(),
    )
    page = best_shot_ui.render_best_shot_page(model)
    assert "2025年 年間ベストショット" in page
    assert page.count('data-selection-id="best-1"') == 2
    assert "🏆 年間ベスト" in page
    from bs4 import BeautifulSoup
    cards = BeautifulSoup(page, "html.parser").select(".best-shot-card")
    assert [c.select_one(".best-shot-comment").text for c in cards] == ["年間だけのコメント", "本人が選んだ一枚"]
    for card in cards:
        caption = BeautifulSoup(card.select_one(".best-shot-photo")["data-sub-html"], "html.parser")
        assert card.select_one(".best-shot-comment").text in caption.get_text()
    for annual in ({"2025": "missing"}, {"2024": "best-1"}, {"2025": "best-1", "2026": "best-1"}):
        with pytest.raises(best_shot_ui.BestShotConfigError):
            best_shot_ui.build_best_shot_model(config(annual=annual), portal())
    assert "年間ベストショット" not in best_shot_ui.render_best_shot_page(
        best_shot_ui.build_best_shot_model(config(), portal()))


def test_html_is_escaped_location_is_explicit_and_only_http_article_links():
    row = observation(name='<b>名</b>', src='x&quot; onerror="bad',
                      article={"title": '記事" onclick="bad', "url": 'javascript:alert(1)'})
    model = best_shot_ui.build_best_shot_model(
        config([entry(comment="<script>bad</script>", location="<山>")]), portal(row))
    page = best_shot_ui.render_best_shot_page(model)
    assert "<script>bad</script>" not in page and "&lt;script&gt;bad&lt;/script&gt;" in page
    assert "&lt;b&gt;名&lt;/b&gt;" in page and "&lt;山&gt;" in page
    assert "この日の観察記録を見る" not in page
    no_location = best_shot_ui.render_best_shot_page(
        best_shot_ui.build_best_shot_model(config([entry()]), portal(observation())))
    assert "撮影場所未確認" in no_location


def test_best_shot_document_loads_shared_gallery_js_for_visibility_and_iframe_height():
    page = best_shot_ui.render_best_shot_page(
        best_shot_ui.build_best_shot_model(config(), portal())
    )
    assert '<link rel="stylesheet" href="assets/gallery.css">' in page
    assert '<script src="assets/gallery.js" defer></script>' in page



def test_best_shot_pc_visual_contract():
    page = best_shot_ui.render_best_shot_page(
        best_shot_ui.build_best_shot_model(config(), portal())
    )
    css = (Path("assets") / "best-shots.css").read_text(encoding="utf-8")
    js = (Path("assets") / "best-shot-exhibition.js").read_text(encoding="utf-8")
    assert 'class="best-shots-index"' in page
    assert 'class="best-shots-hub"' in page
    assert 'class="best-shots-hero"' in page
    assert "BEST SHOTS" in page
    assert "← 図鑑へ戻る" in page
    assert 'id="gallery-content-root"' in page
    assert 'キノコの写真展' in page
    assert 'これまで撮影したキノコの中から、特に気に入っている写真を選びました。' in page
    assert 'class="best-shot-stage"' in page
    assert 'class="best-shot-exhibit-number"' in page
    assert "body.best-shots-index" in css
    assert "width:min(100%,1180px)" in css
    assert 'url("ai-best-shots-20261031.webp")' in css
    assert 'url("ai-research-lab-20261031.webp")' not in css
    assert (Path("assets") / "ai-best-shots-20261031.webp").is_file()
    assert "grid-template-columns:repeat(2,minmax(0,1fr))" in css
    assert ".best-shots-index .annual-best" in css
    assert ".best-shots-index .annual-best > h2" in css
    assert ".best-shots-index .best-shot-card--hero" in css
    assert "background:#f7f4ee" in css
    assert "#292e2c" in css
    assert "font-size:16px" in css
    assert "font-size:14px" in css
    assert "object-fit:contain" in css
    assert "object-fit:cover" not in css
    assert "mix-blend-mode:" not in css
    assert "filter:" not in css.replace("backdrop-filter:", "") and "opacity:" not in css
    assert "transform:scale" not in css
    assert "--exhibit-row-height" in css and "--exhibit-row-height" in js
    assert "naturalWidth" in js and "naturalHeight" in js
    assert "ResizeObserver" in js and 'addEventListener("load"' in js
    assert "@media (max-width:700px)" in css


def test_best_shot_exhibition_numbers_still_reference_unchanged_selections():
    from bs4 import BeautifulSoup
    model = best_shot_ui.build_best_shot_model(
        config([
            entry("best-1", "obs-1", 1, comment="最初の作品"),
            entry("best-2", "obs-2", 2, comment="次の作品"),
        ], annual={"2025": "best-2"}),
        portal(observation("obs-1"), observation("obs-2")),
    )
    page = BeautifulSoup(best_shot_ui.render_best_shot_page(model), "html.parser")
    cards = page.select(".best-shot-card")
    assert [card["data-selection-id"] for card in cards] == ["best-2", "best-1", "best-2"]
    assert [card.select_one(".best-shot-exhibit-number").text.strip()
            for card in cards] == [
                "SPECIAL EXHIBIT · NO. 01",
                "EXHIBIT · NO. 02",
                "EXHIBIT · NO. 03",
            ]
    assert all(card.select_one(".best-shot-stage > a.best-shot-photo > img") for card in cards)
    assert page.select_one(".annual-best > h2").text == "✦ 2025年 年間ベストショット ✦"
    assert len(page.select('script[src="assets/best-shot-exhibition.js"]')) == 1


def test_archive_latest_capture_year_and_all_year_pages(tmp_path):
    rows = [observation("old", "2024-04-01"), observation("new", "2026-06-01")]
    cfg = config([entry("old", "old", 1), entry("new", "new", 1)])
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps(cfg), encoding="utf-8")
    assets = tmp_path / "source-assets"; assets.mkdir()
    (assets / "guide-v7.css").write_text("body{}", encoding="utf-8")
    (assets / "best-shots.css").write_text("body{}", encoding="utf-8")
    (assets / "best-shot-exhibition.js").write_text("/* fixture */", encoding="utf-8")
    output = tmp_path / "output"
    model = best_shot_ui.generate_best_shot_pages(portal(*rows), config_path, output, assets)
    assert model["latest_year"] == 2026
    assert (output / "best-shots-2026.html").exists() and (output / "best-shots-2024.html").exists()
    landing = (output / "best-shots.html").read_text(encoding="utf-8")
    assert "2026年のベストショット" in landing and 'best-shots-2024.html' in landing
    assert 'best-shots-2026.html' not in landing


def test_empty_model_and_index_entrance_behavior(tmp_path, monkeypatch):
    production = best_shot_ui.load_best_shot_config(Path("data/best-shots.json"))
    assert production["version"] == 1
    assert isinstance(production["entries"], list)
    model = best_shot_ui.build_best_shot_model(
        {"version": 1, "entries": [], "annual_best": {}}, portal()
    )
    assert "ベストショットは現在選定中です" in best_shot_ui.render_best_shot_page(model)
    monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(main, "copy_shared_assets", lambda: None)
    monkeypatch.setattr(main, "render_record_cards", lambda *args, **kwargs: "record")
    main.generate_index({}, {}, best_shot_summary={"entry_count": 0})
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "ベストショット" not in page
    main.generate_index({}, {}, observation_records=[{"x": 1}], research_summary={"case_count": 1},
                        best_shot_summary={"entry_count": 2})
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert page.index('class="guide-way guide-way--research"') < page.index('class="guide-way guide-way--best"')
    assert "観察記録" not in page
    assert "おすすめキノコ" not in page


def test_fresh_gate_and_failure_isolation(monkeypatch):
    called = []
    monkeypatch.setattr(main, "load_fresh_portal_data", lambda path: called.append(path) or portal())
    monkeypatch.setattr(main, "generate_best_shot_pages", lambda *args: (_ for _ in ()).throw(ValueError("bad")))
    assert main.generate_best_shot_pages_if_fresh({"build_ok": False}) is None
    assert called == []
    assert main.generate_best_shot_pages_if_fresh({"build_ok": True}) is None
    assert called == [main.PORTAL_DATA_FILE]


def test_config_contract_contains_only_manual_metadata_and_reference():
    allowed = {"selection_id", "observation_id", "comment", "annual_comment", "location", "order", "manual_capture_date", "manual_capture_date_origin", "manual_capture_source_ack"}
    assert best_shot_ui.ENTRY_FIELDS == allowed
    assert config(annual={"2025": "best-1"})["annual_best"]["2025"] == "best-1"


def test_shared_gallery_dependencies_and_caption_match_native_card():
    from bs4 import BeautifulSoup
    from gallery_dependencies import BEST_SHOT_LIGHTGALLERY_TAGS

    model = best_shot_ui.build_best_shot_model(
        config([entry(comment='<script>unsafe</script>', location='山 & 林')]),
        portal(observation(name='名前 " & <tag>')),
    )
    for document in [best_shot_ui.render_best_shot_page(model),
                     best_shot_ui.render_best_shot_year_page(model['years'][0])]:
        assert document.count(BEST_SHOT_LIGHTGALLERY_TAGS) == 1
        soup = BeautifulSoup(document, 'html.parser')
        sources = [script.get('src') for script in soup.select('script[src]')]
        assert len(sources) == len(set(sources))
        for card in soup.select('.best-shot-card'):
            caption = BeautifulSoup(card.select_one('.best-shot-photo')['data-sub-html'], 'html.parser')
            assert caption.h4.text == card.h3.text == '名前 " & <tag>'
            assert not caption.select('script, tag')
            assert '<script>unsafe</script>' in caption.get_text()
            assert '山 & 林' in caption.get_text()
            assert card.select_one('.exif-capture-row') == caption.select_one('.exif-capture-row')
            assert len(caption.select('.exif-capture-row svg')) == 2
            assert caption.get_text().count('2025年') == 1
            assert 'ISO' not in caption.get_text()


def test_best_shot_deferred_local_dependencies_match_existing_vendor_and_leave_guide_unchanged():
    from bs4 import BeautifulSoup
    from gallery_dependencies import BEST_SHOT_LIGHTGALLERY_TAGS, LIGHTGALLERY_TAGS
    model = best_shot_ui.build_best_shot_model(config(), portal())
    soup = BeautifulSoup(best_shot_ui.render_best_shot_page(model), 'html.parser')
    scripts = soup.select('script[src]')
    assert all(script.has_attr('defer') for script in scripts)
    assert not any('imagesloaded' in script['src'] for script in scripts)
    vendor_scripts = [script['src'] for script in scripts if script['src'].startswith('lightgallery/')]
    assert len(vendor_scripts) == 5 and len(set(vendor_scripts)) == 5
    for src in vendor_scripts:
        assert '2.8.3' in (Path(__file__).resolve().parents[1] / src).read_text()[:200]
    assert soup.select_one('link[data-lightgallery-style]')['href'] == 'lightgallery/lightgallery-bundle.min.css'
    assert main.LIGHTGALLERY_TAGS == LIGHTGALLERY_TAGS
    assert 'https://cdn.jsdelivr.net/npm/lightgallery@2.8.3/' in LIGHTGALLERY_TAGS
    assert 'https://' not in BEST_SHOT_LIGHTGALLERY_TAGS


@pytest.mark.parametrize(("registered", "observed", "title", "expected", "basis"), [
    ("手動登録", "観測地点", "2025年9月28日 静岡県浜松市", "手動登録", "Best Shotの登録情報"),
    (None, "観測地点", "2025年9月28日 静岡県浜松市", "観測地点", "観測データ"),
    (None, None, "2025年9月27、28日　静岡県浜松市", "静岡県浜松市", "元記事タイトル"),
    (None, None, "2025年10月20〜25日　静岡県掛川市", "静岡県掛川市", "元記事タイトル"),
    (None, None, "2025年10月12日　富士山(山梨県)", "富士山(山梨県)", "元記事タイトル"),
    (None, None, "2025年9月28日 森の小道で見つけたキノコ", "撮影場所未確認", ""),
    (None, None, "2025年9月28日 静岡県浜松市から届いた便り", "撮影場所未確認", ""),
])
def test_capture_location_precedence_and_source_links(registered, observed, title, expected, basis):
    from copy import deepcopy
    from bs4 import BeautifulSoup

    url = "https://example.org/entry/1"
    cfg = config([entry(location=registered)])
    row = observation(article={"title": title, "url": url})
    row["capture"]["location"] = observed
    data = portal(row)
    previous = deepcopy((cfg, data))
    model = best_shot_ui.build_best_shot_model(cfg, data)
    copy = deepcopy(model)
    page = best_shot_ui.render_best_shot_page(model, observed_locations={row["observation_id"]: observed})
    soup = BeautifulSoup(page, "html.parser")
    card = soup.select_one(".best-shot-card")
    meta = card.select_one(".exif-capture-row")
    assert expected in meta.get_text()
    assert basis in meta.select_one("[title]")["title"]
    link = meta.select_one("a")
    assert link["href"] == url and link["target"] == "_blank"
    assert {"noopener", "noreferrer"} <= set(link["rel"])
    assert card.select_one(".best-shot-article").get_text() == "この日の観察記録を見る"
    assert (cfg, data) == previous and model == copy
