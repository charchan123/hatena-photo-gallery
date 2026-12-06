import re
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
import main


def record(i):
    return {"cover_src": f"photo{i}.jpg", "title": f"記事{i}",
            "published": f"2026-09-{20-i:02d}T00:00:00Z", "excerpt": f"本文{i}",
            "url": f"https://example.test/{i}"}


def render(monkeypatch, tmp_path, **kwargs):
    monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
    main.generate_new_top({}, {}, **kwargs)
    return (tmp_path / "new-top.html").read_text(encoding="utf-8")


def test_new_top_counts_follow_build_inputs_and_update(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
    for article_count, names, case_count, entry_count in (
        (4, ["ベニテングタケ", "タマゴタケ"], 12, 3),
        (7, ["ベニテングタケ", "タマゴタケ", "アカヤマドリ"], 1, 6),
    ):
        grouped = {name: ["photo.jpg", "another-photo.jpg"] for name in names}
        grouped["不明"] = ["unknown.jpg"]
        records = [{**record(i), "photo_count": 100} for i in range(article_count)]
        main.generate_new_top(
            grouped, {}, observation_records=records, feature_search_available=True,
            research_summary={"case_count": case_count, "photo_count": 80, "label_count": 50},
            best_shot_summary={"entry_count": entry_count, "year_count": 2},
        )
        soup = BeautifulSoup((tmp_path / "new-top.html").read_text(), "html.parser")
        for selector, text in (
            ("#records-heading", f"観察記録 ({article_count}記事)"),
            ("#explore-heading", f"キノコを探す ({len(names)}種)"),
            (".portal-card--research strong", f"不明キノコ研究室 ({case_count}件)"),
            (".portal-card--best-shots strong", f"ベストショット ({entry_count}枚)"),
        ):
            heading = soup.select_one(selector)
            assert heading.get_text() == text
            assert heading.select_one(".portal-content-count") is not None
        assert len(soup.select(".portal-content-count")) == 4
        for count in soup.select(".portal-content-count"):
            assert count.get_text().startswith("(")
            assert count.previous_sibling.endswith(" ")
            assert count.get_text().endswith(")")
            assert "（" not in count.get_text() and "）" not in count.get_text()
        css = (Path(main.ASSETS_DIR) / "portal.css").read_text(encoding="utf-8")
        count_rule = re.search(r"\.portal-index \.portal-content-count \{([^}]*)\}", css)
        assert count_rule is not None
        declarations = count_rule.group(1)
        assert "font-size:.55em" in declarations
        assert "opacity:1" in declarations
        assert "margin-left" not in declarations
        assert len(soup.select(".record-preview-row")) == 3
        assert soup.select_one(".portal-more-link")["href"] == "https://exsudoporus-ruber.hatenablog.jp/archive/category/%E3%82%AD%E3%83%8E%E3%82%B3%E6%8E%A2%E7%B4%A2%E6%97%A5%E8%A8%98"
        assert soup.select_one(".portal-more-link")["target"] == "_top"
        for modifier, href, description in (
            ("research", "research.html", "正体不明のキノコの写真を見る"),
            ("best-shots", "best-shots.html", "お気に入りのキノコ写真を集めました"),
        ):
            card = soup.select_one(f".portal-card--{modifier}")
            assert card["href"] == href
            assert card.select_one("small").get_text() == description
        assert soup.select_one(".portal-records-heading > p:last-child").get_text() == "キノコ探索の記事を、新しい順に並べています。"
        assert soup.select_one(".portal-section-heading > p:last-child").get_text() == "名前や季節、見た目の特徴からキノコを探せます。"


def test_observation_more_uses_native_hatena_archive_for_sidebar_and_stars(monkeypatch, tmp_path):
    """The archive and each article link keep native Hatena navigation."""
    soup = BeautifulSoup(render(monkeypatch, tmp_path, observation_records=[record(0)]),
                         "html.parser")
    more = soup.select_one(".portal-more-link")
    assert more is not None
    assert more["href"] == "https://exsudoporus-ruber.hatenablog.jp/archive/category/%E3%82%AD%E3%83%8E%E3%82%B3%E6%8E%A2%E7%B4%A2%E6%97%A5%E8%A8%98"
    assert more["target"] == "_top"
    assert more.get_text(" ", strip=True).startswith("観察記録をもっと見る")
    assert not soup.select_one('.portal-more-link[href="records.html"]')
    assert soup.select_one(".record-preview-row a.record-star-permalink")["target"] == "_top"


def test_new_top_guide_count_excludes_only_exact_unknown_and_empty_names(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
    grouped = {"ベニテングタケ": ["a.jpg", "a.jpg"], "タマゴタケ": ["b.jpg"],
               "不明": ["c.jpg"], "": ["d.jpg"], "  ": ["e.jpg"]}
    main.generate_new_top(grouped, {})
    soup = BeautifulSoup((tmp_path / "new-top.html").read_text(), "html.parser")
    assert soup.select_one("#explore-heading").get_text() == "キノコを探す (2種)"
    grouped.update({"不明？": ["f.jpg"], " 不明 ": ["g.jpg"]})
    main.generate_new_top(grouped, {})
    soup = BeautifulSoup((tmp_path / "new-top.html").read_text(), "html.parser")
    assert soup.select_one("#explore-heading").get_text() == "キノコを探す (4種)"


def test_new_top_omits_uncertain_empty_observation_count(monkeypatch, tmp_path):
    for records in (None, []):
        soup = BeautifulSoup(render(monkeypatch, tmp_path, observation_records=records), "html.parser")
        heading = soup.select_one("#records-heading")
        assert heading.get_text() == "観察記録"
        assert heading.select_one(".portal-content-count") is None
        assert " (0記事)" not in soup.get_text()


def test_new_top_optional_counts_keep_presence_policy_without_invented_zero(monkeypatch, tmp_path):
    soup = BeautifulSoup(render(monkeypatch, tmp_path,
                               research_summary={"case_count": 0, "photo_count": 0},
                               best_shot_summary={"entry_count": 0}), "html.parser")
    assert soup.select_one(".portal-card--research strong").get_text() == "不明キノコ研究室 (0件)"
    assert soup.select_one(".portal-card--best-shots") is None
    soup = BeautifulSoup(render(monkeypatch, tmp_path,
                               research_summary={"photo_count": 99}), "html.parser")
    assert soup.select_one(".portal-card--research strong").get_text() == "不明キノコ研究室"
    assert soup.select_one(".portal-card--research .portal-content-count") is None
    absent = BeautifulSoup(render(monkeypatch, tmp_path), "html.parser")
    assert absent.select_one(".portal-card--research") is None
    assert absent.select_one(".portal-card--best-shots") is None



def test_aiuo_pages_use_scoped_pc_portal_visual_language(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
    entries = [
        {"alt": "アカヤマドリ", "src": "photo-a.jpg"},
        {"alt": "イグチ", "src": "photo-i.jpg"},
    ]
    main.generate_gallery(entries, {}, detail_views={})
    page = (tmp_path / "あ行.html").read_text(encoding="utf-8")
    css = (Path(main.ASSETS_DIR) / "aiuo.css").read_text(encoding="utf-8")

    for expected in (
        "<!doctype html>",
        '<body class="aiuo-index">',
        'id="gallery-content-root"',
        'href="assets/aiuo.css"',
        'class="aiuo-hero"',
        "GOJUON INDEX",
        "あ行のキノコ",
        "頭文字から絞り込む",
        'class="kana-btn active" data-kana="all"',
        'class="search-input"',
        'class="aiuo-results-panel"',
        "あ行のキノコ一覧",
        "2種類",
        'href="index.html"',
        "?from=aiuo&kana=あ行",
    ):
        assert expected in page

    assert "◀ トップに戻る" not in page
    assert (tmp_path / "assets" / "aiuo.css").exists()
    assert "body.aiuo-index" in css
    assert "width:min(100%,1180px)" in css
    assert 'url("ai-mushroom-guide-20261102.webp")' in css
    assert ".aiuo-index .aiuo-filter-panel" in css
    assert "grid-template-columns:minmax(0,1.25fr) minmax(280px,.75fr)" in css
    assert ".aiuo-index .mushroom-list" in css
    assert "grid-template-columns:repeat(4,minmax(0,1fr))" in css
    assert "@media (max-width:899px)" in css
    assert "@media (max-width:680px)" in css


def test_guide_index_uses_pc_portal_visual_language(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
    main.generate_index({}, {})
    page = (tmp_path / "index.html").read_text(encoding="utf-8")

    for expected in (
        '<body class="guide-index">',
        'href="assets/guide.css"',
        'class="guide-hero"',
        "MUSHROOM GUIDE",
        "キノコ図鑑",
        "名前から探す",
        "五十音から探す",
        "ほかの探し方",
        "観察ノート",
        'href="new-top.html"',
        'class="index-search-input"',
        'class="index-search-results"',
        'class="index-pagination"',
    ):
        assert expected in page

    for legacy in ("hero-world", "gallery-guide", "全キノコ横断検索", "五十音別分類"):
        assert legacy not in page

    assert '<body class="portal-index">' not in page
    assert "assets/portal.css" not in page
    assert (tmp_path / "assets" / "guide.css").exists()


def test_guide_index_optional_routes_and_css_are_scoped(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
    main.generate_index(
        {},
        {},
        feature_search_available=True,
        research_summary={"case_count": 2},
        best_shot_summary={"entry_count": 1},
    )
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    for href in ("season.html", "features.html", "research.html", "best-shots.html"):
        assert f'href="{href}"' in page

    css = (Path(main.ASSETS_DIR) / "guide.css").read_text()
    assert "body.guide-index" in css
    assert ".guide-index .guide-shell" in css
    assert "width:min(100%,1180px)" in css
    assert 'url("ai-mushroom-guide-20261102.webp")' in css
    assert ".guide-index .guide-hub" in css
    assert ".guide-index .guide-hub-body" in css
    assert "grid-template-columns:minmax(0,2.15fr) 1px minmax(260px,.85fr)" in css
    assert ".guide-index .guide-hub-separator" in css
    assert "background:#d6ddd4" in css
    assert ".guide-index .guide-find-grid" in css
    assert "grid-template-columns:minmax(0,1.08fr) minmax(0,.92fr)" in css
    assert ".guide-index .index-search-results:not(:empty)" in css
    assert "grid-template-columns:repeat(3,minmax(0,1fr))" in css
    assert "@media (max-width:899px)" in css
    assert "@media (max-width:680px)" in css
    assert "@media (prefers-reduced-motion:reduce)" in css



def test_guide_index_unifies_hero_search_and_observation_note(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
    main.generate_index({}, {}, observation_records=[record(0)])
    page = (tmp_path / "index.html").read_text(encoding="utf-8")

    hub_start = page.index('<section class="guide-hub"')
    hub_end = page.index('</section>', page.index('<aside class="guide-note-zone"', hub_start)) + len('</section>')
    hub = page[hub_start:hub_end]

    assert 'class="guide-hero"' in hub
    assert 'class="guide-find-zone"' in hub
    assert 'class="guide-hub-separator"' in hub
    assert 'class="guide-note-zone"' in hub
    assert hub.index("キノコを探す") < hub.index("guide-hub-separator") < hub.index("観察ノート")

    assert "観察記録" not in page
    assert "おすすめキノコ" not in page
    assert "record-list-preview" not in page
    assert "guide-panel--recommend" not in page

def test_records_first_information_architecture(monkeypatch, tmp_path):
    page = render(monkeypatch, tmp_path, observation_records=[record(i) for i in range(4)])
    assert '<body class="portal-index">' in page and 'href="assets/portal.css"' in page
    assert 'class="portal-records-hero"' in page and page.index("観察記録") < page.index("キノコを探す")
    assert 'class="portal-card portal-card--guide" href="index.html"' in page and "キノコの名前から探す" in page
    assert "季節から探す" in page and 'href="https://exsudoporus-ruber.hatenablog.jp/archive/category/%E3%82%AD%E3%83%8E%E3%82%B3%E6%8E%A2%E7%B4%A2%E6%97%A5%E8%A8%98" target="_top"' in page
    for i in range(3):
        assert f"photo{i}.jpg?width=500" in page and f"記事{i}" in page and f"本文{i}" in page
    assert "記事3" not in page
    for forbidden in ("親子", 'id="mushroom-guide"', "キノコを調べる", "全キノコ横断検索", "五十音別分類", "おすすめキノコ", "観察ノート", "portal-card--records"):
        assert forbidden not in page


def test_new_top_observation_notice_is_beside_title_not_on_artwork(monkeypatch, tmp_path):
    from datetime import datetime, timezone
    from bs4 import BeautifulSoup
    latest = record(0)
    latest["published"] = datetime.now(timezone.utc).isoformat()
    latest["title"] = "2026年9月19日静岡県浜松市<&"
    page = render(monkeypatch, tmp_path, observation_records=[latest, record(1)])
    soup = BeautifulSoup(page, "html.parser")
    assert not soup.select(".portal-records-visual .update-badge")
    assert not soup.select(".portal-new-update")
    row = soup.select_one(".record-preview-row")
    assert row.select_one("a.record-star-permalink")["href"] == latest["url"] and row.select_one("a.record-star-permalink")["target"] == "_top"
    heading = row.select_one(".record-preview-heading")
    assert heading.strong.get_text() == "2026年9月19日　静岡県浜松市<&"
    assert heading.select_one(".update-badge").get_text() == "NEW!"
    assert "静岡県浜松市&lt;&amp;" in page
    assert not BeautifulSoup(render(monkeypatch, tmp_path), "html.parser").select(".update-badge")
    assert (tmp_path / "assets" / "update-notices.js").is_file()
    assert (tmp_path / "assets" / "update-notices.css").is_file()


def test_optional_entrances_and_best_shot_condition(monkeypatch, tmp_path):
    page = render(monkeypatch, tmp_path)
    for name in ("特徴から探す", "不明キノコ研究室", "ベストショット"):
        assert name not in page
    page = render(monkeypatch, tmp_path, feature_search_available=True,
                  research_summary={"case_count": 1}, best_shot_summary={"entry_count": 2})
    for modifier in ("features", "research", "best-shots"):
        assert f"portal-card--{modifier}" in page
    explore = page[page.index('<section class="portal-explore"'):page.index('</section>', page.index('<section class="portal-explore"'))]
    assert "季節から探す" in explore and "特徴から探す" in explore
    assert "不明キノコ研究室" not in explore and "ベストショット" not in explore
    independent = page[page.index('<section class="portal-independent-links"'):page.index('</section>', page.index('<section class="portal-independent-links"'))]
    assert "不明キノコ研究室" in independent and "ベストショット" in independent
    for expected in ("FIELD NOTES", "MUSHROOM GUIDE", "RESEARCH LAB", "BEST SHOTS"):
        assert expected in page
    for visual in ("portal-section-visual--explore", "portal-card--research", "portal-card--best-shots"):
        assert visual in page
    assert "portal-card__arrow" not in page and ">→<" not in independent
    assert "portal-guide-list portal-guide-list--3" in page
    assert "3つの視点" not in page
    assert 'class="portal-guide-row"' in page
    assert "名前から探したい場合は" in page
    assert page.count('<svg class="portal-icon"') >= 9
    assert page.count('aria-hidden="true" focusable="false"') >= 9
    for emoji in ("📔", "🍄", "📖", "🗓️", "🔎", "❓", "📸"):
        assert emoji not in page
    assert "ベストショット" not in render(monkeypatch, tmp_path, best_shot_summary={"entry_count": 0})
    assert "portal-independent-links" not in render(monkeypatch, tmp_path)
    without_features = render(monkeypatch, tmp_path)
    assert "portal-guide-list portal-guide-list--2" in without_features
    assert "3つの視点" not in without_features


def test_independent_links_each_stand_alone(monkeypatch, tmp_path):
    research = render(monkeypatch, tmp_path, research_summary={"case_count": 1})
    assert "portal-independent-links" in research and "不明キノコ研究室" in research
    assert "ベストショット" not in research
    best_shot = render(monkeypatch, tmp_path, best_shot_summary={"entry_count": 1})
    assert "portal-independent-links" in best_shot and "ベストショット" in best_shot
    assert "不明キノコ研究室" not in best_shot


def test_blog_about_links_are_last_and_escape_iframe(monkeypatch, tmp_path):
    page = render(monkeypatch, tmp_path, research_summary={"case_count": 1},
                  best_shot_summary={"entry_count": 1})
    assert page.index("観察記録") < page.index("キノコを探す")
    assert page.index("キノコを探す") < page.index("不明キノコ研究室")
    assert page.index("ベストショット") < page.index("このブログについて")
    expected = {
        "自己紹介": "/entry/2025/03/22/032440",
        "日常記録": "/archive/category/%E6%97%A5%E5%B8%B8%E3%81%AE%E8%A8%98%E9%8C%B2",
        "リンク集": "/entry/links",
    }
    about = page[page.index('<footer class="portal-about"'):page.index('</footer>')]
    for label, category in expected.items():
        assert label in about and category in about
    assert about.count('target="_top"') == 3
    assert 'class="portal-about-grid"' in about
    assert 'class="portal-request"' in about
    for notice in (
        "キノコ名は私が見た目で判断しています。",
        "このブログの説明文や画像などの情報を元に天然キノコを食べないでください。",
        "自己判断、自己責任",
        "無断転載はご遠慮ください。",
    ):
        assert notice in about


def test_portal_styles_are_compact_and_scoped(monkeypatch, tmp_path):
    page = render(monkeypatch, tmp_path)
    assert (tmp_path / "assets" / "portal.css").exists()
    css = (Path(main.ASSETS_DIR) / "portal.css").read_text()
    for expected in (".portal-records-visual", ".portal-section-visual", ".record-preview-row", ".record-preview-thumb img", ".portal-guide-list", ".portal-independent-links", ".portal-about", ":focus-visible", "prefers-reduced-motion"):
        assert expected in css
    assert ".portal-card__arrow" not in css and "scale(1.08)" in css
    assert "#f7fcf4" in css
    assert "#f3f0e6" not in css
    assert ".portal-index .portal-shell { width:min(100%,1180px); margin:0 auto; padding:24px 22px 52px;" in css
    desktop = css[css.index("@media (min-width:900px)"):css.index("@media (max-width:680px)")]
    for expected in (
        "grid-template-columns:repeat(2,minmax(0,1fr))",
        "column-gap:20px",
        "row-gap:18px",
        "align-items:stretch",
        ":root:not([data-portal-columns=\"1\"]) .portal-records-visual,:root:not([data-portal-columns=\"1\"]) .portal-section-visual { height:190px; }",
        ".portal-explore { margin-top:0; }",
        ".portal-independent-links { grid-column:1/-1; width:100%; grid-template-columns:repeat(2,minmax(0,1fr)); gap:20px;",
        ".portal-independent-links .portal-card { min-height:155px; }",
        ".portal-about { grid-column:1/-1;",
    ):
        assert expected in desktop
    assert "920px" not in css
    tablet = css[css.index("@media (max-width:899px)"):css.index("@media (max-width:680px)")]
    assert ".portal-independent-links { grid-template-columns:1fr; }" in tablet
    mobile = css[css.index("@media (max-width:680px)"):]
    for expected in (
        ".portal-records-visual,.portal-section-visual { height:150px; }",
        ".portal-guide-list,.portal-independent-links { grid-template-columns:1fr;",
        ".portal-about-grid { grid-template-columns:1fr;",
        ".portal-independent-links .portal-card { min-height:155px; }",
    ):
        assert expected in mobile
    artwork = Path(main.ASSETS_DIR) / "ai-field-notes-20261031.webp"
    assert artwork.is_file()
    deployed_artwork = tmp_path / "assets" / "ai-field-notes-20261031.webp"
    assert deployed_artwork.is_file()
    assert deployed_artwork.read_bytes() == artwork.read_bytes()
    records_visual = css[css.index(".portal-records-visual { "):css.index("}", css.index(".portal-records-visual { "))]
    assert 'background-image:url("ai-field-notes-20261031.webp")' in records_visual
    assert "background-size:cover" in records_visual
    assert "background-position:center center" in records_visual
    assert css.count("ai-field-notes-20261031.webp") == 1
    for placeholder in (
        ".portal-section-visual--explore",
        ".portal-card--research .portal-card__visual",
        ".portal-card--best-shots .portal-card__visual",
    ):
        rule = css[css.index(placeholder):css.index("}", css.index(placeholder))]
        assert "ai-field-notes-20261031.webp" not in rule
    main.generate_index({}, {})
    assert "portal.css" not in (tmp_path / "index.html").read_text()


def test_reference_overlay_and_footer_contract(monkeypatch, tmp_path):
    page = render(monkeypatch, tmp_path, feature_search_available=True,
                  research_summary={"case_count": 1}, best_shot_summary={"entry_count": 1})
    records_visual = page[page.index('<div class="portal-records-visual">'):page.index('</div>', page.index('<div class="portal-records-visual">'))]
    guide_visual = page[page.index('<div class="portal-section-visual'):page.index('</div>', page.index('<div class="portal-section-visual'))]
    assert 'class="portal-records-heading"' in records_visual and "FIELD NOTES" in records_visual
    assert 'class="portal-section-heading"' in guide_visual and "MUSHROOM GUIDE" in guide_visual
    assert records_visual.index("portal-eyebrow") < records_visual.index("観察記録")
    assert guide_visual.index("portal-eyebrow") < guide_visual.index("キノコを探す")
    independent = page[page.index('<section class="portal-independent-links"'):page.index('</section>', page.index('<section class="portal-independent-links"'))]
    assert independent.count('class="portal-card__visual" aria-hidden="true"') == 2
    assert independent.count('class="portal-card__content"') == 2
    for label in ("RESEARCH LAB", "BEST SHOTS"):
        assert label in independent
    assert "portal-lead-card" not in page
    about = page[page.index('<footer class="portal-about"'):page.index('</footer>')]
    for description in ("このブログを書いている人", "田舎での暮らしや日々のこと", "関連サイトやおすすめリンク"):
        assert description in about
    css = (Path(main.ASSETS_DIR) / "portal.css").read_text()
    assert ".portal-about-grid { display:grid; grid-template-columns:280px minmax(0,540px); gap:60px; align-items:start; width:min(100%,880px); margin-inline:auto;" in css
    assert ".portal-about-links { display:grid; grid-template-columns:1fr;" in css
    assert ".portal-request p { margin:0 0 13px;" in css
    assert "blur(" not in css and "sepia(" not in css

def test_hero_banner_assets_are_deployed_verbatim(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
    main.copy_shared_assets()

    assets = Path(main.ASSETS_DIR)
    background = assets / "hero-amanita-background.webp"
    cutout = assets / "hero-amanita-cutout.png"
    deployed_background = tmp_path / "assets" / background.name
    deployed_cutout = tmp_path / "assets" / cutout.name

    for source, deployed in (
        (background, deployed_background),
        (cutout, deployed_cutout),
    ):
        assert source.is_file()
        assert deployed.is_file()
        assert deployed.read_bytes() == source.read_bytes()

    with Image.open(background) as image:
        assert image.format == "WEBP"
        assert image.size == (2048, 408)

    with Image.open(cutout) as image:
        assert image.format == "PNG"
        assert image.size == (725, 1000)
        assert image.mode == "RGBA"
        assert image.getchannel("A").getextrema() == (0, 255)

def test_portal_artwork_assets_are_deployed_verbatim(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
    main.copy_shared_assets()

    assets = Path(main.ASSETS_DIR)
    expected = {
        "ai-mushroom-guide-20261102.webp": (1672, 941),
        "ai-best-shots-20261031.webp": (1916, 821),
        "ai-features-20261031.webp": (1536, 1024),
        "ai-guide-book-20261031.webp": (1536, 1024),
        "ai-research-lab-20261031.webp": (1916, 821),
        "ai-field-notes-20261031.webp": (1916, 821),
        "ai-season-20261031.webp": (1536, 1024),
    }

    for filename, dimensions in expected.items():
        source = assets / filename
        deployed = tmp_path / "assets" / filename
        assert source.is_file()
        assert deployed.is_file()
        assert deployed.read_bytes() == source.read_bytes()
        with Image.open(source) as image:
            assert image.format == "WEBP"
            assert image.size == dimensions

    css = (assets / "portal.css").read_text()
    assert 'background-image:url("ai-mushroom-guide-20261102.webp")' in css
    assert 'background-image:url("ai-best-shots-20261031.webp")' in css
    assert ":root:not([data-portal-columns=\"1\"]) .portal-records-visual,:root:not([data-portal-columns=\"1\"]) .portal-section-visual { height:190px; }" in css

def test_reference_portal_card_proportions_and_lower_artwork_assignment():
    css = (Path(main.ASSETS_DIR) / "portal.css").read_text()

    assert '.portal-card--research .portal-card__visual { background-image:url("ai-research-lab-20261031.webp"); background-position:78% center;' in css
    assert '.portal-index .portal-card--best-shots .portal-card__visual { background-image:url("ai-best-shots-20261031.webp"); background-position:50% 58%;' in css

    desktop = css[css.index("@media (min-width:900px)"):css.index("@media (max-width:680px)")]
    assert ":root:not([data-portal-columns=\"1\"]) .portal-records-visual,:root:not([data-portal-columns=\"1\"]) .portal-section-visual { height:190px; }" in desktop
    assert "column-gap:20px" in desktop
    assert "row-gap:18px" in desktop
    assert "align-items:stretch" in desktop
    assert ".portal-independent-links .portal-card { min-height:155px; }" in desktop

    assert ".portal-guide-list { display:grid; flex:1 1 auto; min-height:0; align-content:start; border-top:1px solid #d9ddcf; }" in css
    assert "grid-template-columns:176px minmax(0,1fr)" in css
    assert ".record-preview-thumb { display:block; height:96px;" in css

def test_guide_rows_use_record_style_separators_and_plain_notes(monkeypatch, tmp_path):
    page = render(monkeypatch, tmp_path, feature_search_available=True,
                  observation_records=[record(i) for i in range(3)])

    assert "図鑑・季節・見た目の特徴。3つの視点からキノコを探せます。" not in page
    assert 'class="portal-guide-list portal-guide-list--3"' in page
    assert page.count('class="portal-guide-row"') == 3
    assert "図鑑を見る" in page
    assert "キノコの名前から探す" in page
    assert "季節ごとに写真を見る" in page
    assert "名前、五十音順からキノコを探す" not in page
    assert "名前や写真、五十音からキノコを探す" not in page
    for phrase in (
        "名前から探したい場合は",
        "名前を検索したり、五十音順の一覧から探せます。",
        "季節ごとに写真を見たい場合は",
        "このブログで撮影したキノコを、季節ごとにまとめています。",
        "名前がわからない場合は",
        "傘やヒダなど、見た目の特徴から絞り込めます。",
    ):
        assert phrase in page

    without_features = render(monkeypatch, tmp_path, feature_search_available=False)
    assert 'class="portal-guide-list portal-guide-list--2"' in without_features
    assert "名前がわからない場合は" not in without_features

    css = (Path(main.ASSETS_DIR) / "portal.css").read_text()
    desktop = css[css.index("@media (min-width:900px)"):css.index("@media (max-width:680px)")]
    assert "align-items:stretch" in desktop
    assert ":root:not([data-portal-columns=\"1\"]) .portal-records-visual,:root:not([data-portal-columns=\"1\"]) .portal-section-visual { height:190px; }" in desktop
    assert ".portal-guide-row { display:grid;" in css
    assert "grid-template-columns:150px minmax(0,1fr)" in css
    assert ".portal-guide-list { display:grid; flex:1 1 auto; min-height:0; align-content:start; border-top:1px solid #d9ddcf; }" in css
    assert ".portal-guide-row { display:grid; grid-template-columns:176px minmax(0,1fr); gap:18px; align-items:center; min-height:96px; padding:8px 0; border-bottom:1px solid #d9ddcf;" in css
    assert ".portal-guide-row .portal-card { width:176px; height:96px; min-height:96px; border-radius:10px; }" in css
    assert ".portal-guide-row .portal-card__copy { width:100%; min-width:0; grid-template-rows:22px calc(.7rem * 1.3); gap:4px; }" in css
    assert ".portal-guide-row .portal-card__copy strong { min-width:0; gap:7px; font-size:.92rem; white-space:nowrap; line-height:1.25; }" in css
    assert ".portal-guide-row .portal-card__copy strong > span { min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }" in css
    assert ".portal-guide-row .portal-card__copy small { display:block; min-width:0; overflow:hidden; text-overflow:ellipsis; font-size:.7rem; line-height:1.3; white-space:nowrap; }" in css
    assert ".portal-guide-note__details { display:grid; grid-template-columns:minmax(0,1fr); grid-template-rows:calc(2 * .88rem * 1.45) 22px; min-width:0; gap:2px; }" in css
    assert ".portal-guide-note__details > small { display:-webkit-box; min-width:0; overflow:hidden; white-space:normal; -webkit-box-orient:vertical; -webkit-line-clamp:2; }" in css
    assert ".portal-index .portal-guide-note { position:relative; top:calc(.638rem + 12px); }" in css
    assert ':root:not([data-portal-columns="2"]) .portal-index .portal-guide-note__details > .portal-update-note:not([hidden]) { position:absolute; top:0; right:0; width:max-content; max-width:34%; margin:0; }' in css
    assert ".portal-guide-note strong { overflow:hidden; color:#24472f; font-size:1rem; font-weight:650;" in css
    assert ".portal-guide-note small { color:#526056; font-size:.88rem; line-height:1.45; }" in css
    assert "background:#eef5ea" not in css
    assert ".portal-guide-help" not in css

def test_guide_action_cards_use_scoped_approved_watercolors():
    assets = Path(main.ASSETS_DIR)
    css = (assets / "portal.css").read_text()
    rules = re.findall(r"([^{}]+)\{([^{}]*)\}", css)
    for modifier, filename in (
        ("guide", "ai-guide-book-20261031.webp"),
        ("season", "ai-season-20261031.webp"),
        ("features", "ai-features-20261031.webp"),
    ):
        matching = [(selector, body) for selector, body in rules if filename in body]
        assert len(matching) == 1
        selector, body = matching[0]
        # Strip the preceding CSS comment before checking the complete scope.
        selector = re.sub(r"/\*.*?\*/", "", selector, flags=re.S).strip()
        assert selector == f".portal-index .portal-guide-row .portal-card--{modifier} .portal-card__visual"
        assert body.strip() == f'background-image:url("{filename}");'

    assert '.portal-index .portal-guide-row .portal-card__visual { background-position:center; background-size:cover; background-repeat:no-repeat; filter:none; }' in css
    for stylesheet, artwork in (
        ("guide.css", "ai-guide-book-20261031.webp"),
        ("season.css", "ai-season-20261031.webp"),
        ("features.css", "ai-features-20261031.webp"),
    ):
        destination_css = (assets / stylesheet).read_text()
        assert f'url("{artwork}")' in destination_css
        # The same approved artwork is now shared by the portal and its destinations.
        assert f'url("{artwork}")' in css


def test_approved_backgrounds_preserve_guide_text_and_links(monkeypatch, tmp_path):
    page = render(monkeypatch, tmp_path, feature_search_available=True)
    soup = BeautifulSoup(page, "html.parser")
    expected = (
        ("guide", "index.html", "図鑑を見る", "キノコの名前から探す", "名前から探したい場合は", "名前を検索したり、五十音順の一覧から探せます。"),
        ("season", "season.html", "季節から探す", "季節ごとに写真を見る", "季節ごとに写真を見たい場合は", "このブログで撮影したキノコを、季節ごとにまとめています。"),
        ("features", "features.html", "特徴から探す", "見た目の特徴から絞り込む", "名前がわからない場合は", "傘やヒダなど、見た目の特徴から絞り込めます。"),
    )
    rows = soup.select(".portal-guide-row")
    assert len(rows) == len(expected)
    for row, (modifier, href, title, description, note_title, note) in zip(rows, expected):
        card = row.select_one(f".portal-card--{modifier}")
        assert card["href"] == href
        assert card.select_one("strong span").get_text() == title
        assert card.select_one("small").get_text() == description
        assert row.select_one(".portal-guide-note strong").get_text() == note_title
        assert row.select_one(".portal-guide-note small").get_text() == note


def test_legacy_guide_and_new_portal_assets_are_copied(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "OUTPUT_DIR", str(tmp_path))
    main.copy_shared_assets()

    assets = Path(main.ASSETS_DIR)
    expected = (
        "guide-action-book.webp",
        "guide-action-season.webp",
        "guide-action-features.webp",
        "research-lab-cabin.webp",
        "new-top-guide-watercolor.webp",
        "new-top-season-watercolor.webp",
        "new-top-features-watercolor.webp",
        "new-top-best-shots-camera-mushrooms.webp",
        "ai-guide-book-20261031.webp",
        "ai-season-20261031.webp",
        "ai-features-20261031.webp",
        "ai-research-lab-20261031.webp",
        "ai-best-shots-20261031.webp",
        "ai-mushroom-guide-20261102.webp",
        "ai-field-notes-20261031.webp",
    )
    for filename in expected:
        source = assets / filename
        deployed = tmp_path / "assets" / filename
        assert source.is_file()
        assert deployed.is_file()
        assert deployed.read_bytes() == source.read_bytes()

    css = (assets / "portal.css").read_text()
    assert 'url("ai-guide-book-20261031.webp")' in css
    assert 'url("ai-season-20261031.webp")' in css
    assert 'url("ai-features-20261031.webp")' in css
    assert 'url("ai-research-lab-20261031.webp")' in css
    assert 'background-position:78% center' in css

def test_portal_artwork_brightness_preserves_text_layers():
    css = (Path(main.ASSETS_DIR) / "portal.css").read_text()

    assert "rgba(10,25,16,.70)" in css
    assert "rgba(10,25,16,.18) 55%" in css
    assert ".portal-index .portal-guide-row .portal-card__content { background:linear-gradient(90deg,rgba(0,0,0,.38),rgba(0,0,0,.20)); }" in css
    assert ".portal-independent-links .portal-card__visual { filter:brightness(1.10) saturate(1.02); }" in css
    assert ".portal-card__content { z-index:1;" in css
    assert "background:linear-gradient(to top,rgba(10,25,16,.82),rgba(10,25,16,.22) 72%,transparent);" in css

def test_typography_overlay_and_independent_card_spacing_polish():
    guide_css = (Path(main.ASSETS_DIR) / "guide.css").read_text()
    portal_css = (Path(main.ASSETS_DIR) / "portal.css").read_text()

    assert ".guide-index .guide-hero h1 {" in guide_css
    assert "font-family:inherit;" in guide_css
    assert '"Hiragino Mincho ProN"' not in guide_css

    assert "linear-gradient(120deg,rgba(0,0,0,.18),rgba(0,0,0,.30))" in guide_css
    assert "linear-gradient(120deg,rgba(24,62,37,.93),rgba(41,83,50,.80))" not in guide_css

    assert ".portal-eyebrow { margin:0 0 6px;" in portal_css
    assert ".portal-independent-links .portal-card__copy { position:relative; min-width:0; grid-template-columns:minmax(0,1fr); gap:0; }" in portal_css
    assert ".portal-independent-links .portal-eyebrow { margin-bottom:6px;" in portal_css
    # Both feature cards keep only their description in flow; notices float above the eyebrow.
    assert ".portal-independent-links .portal-card__details { display:flex;" in portal_css
    assert "min-height:0; margin-top:5px;" in portal_css
    assert ".portal-independent-links .portal-card__copy > .portal-update-note {" in portal_css


def test_new_top_four_titles_share_responsive_sizes_and_keep_count_typography():
    css = (Path(main.ASSETS_DIR) / "portal.css").read_text()
    desktop, mobile = css.split("@media (max-width:680px)", 1)

    def declarations(text, selector):
        match = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", text)
        assert match is not None
        return dict(part.strip().split(":", 1) for part in match.group(1).split(";")
                    if part.strip())

    upper = ".portal-records-heading h1,.portal-zone-title"
    lower = ".portal-independent-links .portal-card__copy strong"
    assert declarations(desktop, lower) == {"font-size": declarations(desktop, upper)["font-size"]}
    assert declarations(desktop, lower)["font-size"] == "clamp(1.4rem,3vw,1.65rem)"
    assert declarations(mobile, f"{upper},{lower}") == {"font-size": "clamp(1.3rem,6vw,1.42rem)"}
    assert declarations(css, ".portal-index .portal-content-count") == {
        "display": "inline-block", "font-size": ".55em", "font-weight": "500",
        "opacity": "1", "white-space": "nowrap",
    }


def test_portal_notice_animation_is_subtle_and_motion_safe():
    from pathlib import Path
    notice = (Path(main.ASSETS_DIR) / "update-notices.css").read_text(encoding="utf-8")
    portal = (Path(main.ASSETS_DIR) / "portal.css").read_text(encoding="utf-8")
    assert "@keyframes update-badge-sheen" in notice
    assert "5.4s linear infinite" in notice
    assert ".update-badge--new::after { animation:none; display:none; }" in notice
    assert "[data-notice-start][hidden] { display:none !important; }" in notice
    assert ".portal-independent-links .portal-card__details" in portal
    assert "grid-template-rows:calc(2 * .88rem * 1.45) 22px" in portal
    assert ".portal-independent-links .portal-card__copy > .portal-update-note" in portal


def test_conditional_notice_description_styles_prevent_header_jump():
    from pathlib import Path
    css = (Path(main.ASSETS_DIR) / "portal.css").read_text(encoding="utf-8")
    assert ".portal-guide-note__details { display:grid;" in css
    assert "grid-template-rows:calc(2 * .88rem * 1.45) 22px;" in css
    assert ".portal-guide-note__details > small { display:-webkit-box;" in css
    assert ".portal-guide-note__details > .portal-update-note { display:inline-flex;" in css
    assert ".portal-guide-note__details .portal-update-summary" in css
    assert ".portal-independent-links .portal-card__copy > .portal-update-note" in css
    assert "position:absolute; bottom:calc(100% + 6px); left:0; right:0;" in css
    assert "padding-top:calc(88px - 1.188rem)" in css
    assert "padding-top:calc(80px - 1.188rem)" in css
    assert "text-overflow:ellipsis; white-space:nowrap;" in css
