import hashlib
import json

from article_title import format_article_title
from guide_v7 import approved_notes, capture_label, public_photos, render_guide, render_records, safety, region_note


def test_title_display_and_capture_are_distinct():
    normal = "2026年10月3日　富士山(山梨県)"
    for separator in ("", "  ", "　", " 　"):
        assert format_article_title("2026年10月3日" + separator + "富士山(山梨県)") == normal
    assert format_article_title("撮影メモ 2026年10月3日") == "撮影メモ 2026年10月3日"
    assert format_article_title("2026年10月3日") == "2026年10月3日"
    photo = {"capture": {"date": "2026-03-31"}, "article": {
        "title": "2026年10月3日 浜松市・磐田市（前編）", "published": "2026-10-08"}}
    assert capture_label(photo)[:3] == ("2026-03-31", "2026年3月31日", "浜松市・磐田市")
    assert region_note(*capture_label(photo)[2:]) == "観察記事に記載された地域"
    photo["capture"] = {"location": "浜松市"}
    assert capture_label(photo)[:3] == ("", "撮影日未確認", "浜松市")
    assert capture_label({"article": {"title": "2026年3月31日 春の散策"}})[2] == "撮影場所未確認"


def test_photos_require_public_registration_and_unique_observation():
    photo = {"src": "https://example.org/photo.jpg", "gallery_name": "試験種", "observation_id": "obs-1"}
    view = {"gallery_name": "試験種", "photos": [photo]}
    assert public_photos(view, [photo["src"]]) == [photo]
    assert public_photos(view, []) == []
    assert public_photos(view, [photo["src"]] * 2) == []
    assert public_photos({**view, "photos": [photo] * 2}, [photo["src"]]) == []
    assert public_photos({**view, "gallery_name": "別種"}, [photo["src"]]) == []


def test_poison_warning_and_source_are_visible_in_both_tabs():
    view = {"gallery_name": "試験種", "food_safety_status": "poisonous_confirmed",
            "knowledge": {"rows": [{"label": "食毒情報", "value": "公的・専門資料には毒性の記載があります"}],
                          "sources": [{"title": "既存出典", "url": "https://example.org/source"}]}}
    for page in (render_guide(view, []), safety(view, gallery=True)):
        assert "公的・専門資料には毒性の記載があります" in page
        assert "このページの情報を、キノコを採ったり" in page
        assert "https://example.org/source" in page
        assert "<details" not in page
    assert "このキノコの豆知識" not in render_guide(view, [])


def test_note_fails_closed_until_bound_approval():
    record = {"mushroom_master_id": "test", "applies_to_revision_sha256": "base",
              "status": "candidate", "approval": "approved", "note_id": "n1",
              "reader_heading": "<試験>", "reader_text": "架空の豆知識"}
    signature = hashlib.sha256(json.dumps(record, ensure_ascii=False, sort_keys=True,
                                           separators=(",", ":")).encode()).hexdigest()
    record["revision_sha256"] = signature
    ledger = {"n1": ("test", "base", signature)}
    assert approved_notes("test", "base", [record], ledger) == [record]
    assert not approved_notes("test", "base", [record])
    for changed in ({"status": "scope_hold"}, {"approval": "human_review_pending"},
                    {"fixture": True}, {"reader_text": "変更"}, {"applies_to_revision_sha256": "old"}):
        assert not approved_notes("test", "base", [{**record, **changed}], ledger)
    view = {"gallery_name": "試験種", "mushroom_master_id": "test", "revision_sha256": "base",
            "knowledge": {"rows": [], "sources": []}}
    assert "架空の豆知識" not in render_guide(view, [], candidates=[record])
    assert "&lt;試験&gt;" in render_guide(view, [], candidates=[record], approvals=ledger)


def test_article_links_survive_missing_images_and_history():
    rows = [{"title": f"2026年10月3日記事{i}<", "url": f"https://example.org/{i}"} for i in range(7)]
    rows[1]["thumbnail"] = "https://example.org/target.jpg"
    output = render_records({"articles": rows})
    assert output.count('class="subject-record-item"') == 7
    assert "2026年10月3日　記事1&lt;" in output
    assert 'href="https://example.org/0"' in output
    assert 'src="https://example.org/target.jpg?width=300"' in output
    assert "さらに見る（2件）" in output


def test_capture_caption_compact_and_linked():
    from html import unescape
    from main import build_caption_html
    photo = {"capture": {"date": "2025-10-05"}, "article": {
        "title": "2025年10月5日富士山(山梨県)", "url": "https://example.org/article"}}
    caption = unescape(build_caption_html("ドクツルタケ", {"focal": "17mm", "date": "2025年10月5日"}, photo))
    assert caption.count("2025年10月5日") == 1
    assert "exif-capture-row" in caption and "exif-region-link" in caption
    assert "富士山(山梨県)" in caption and "記事の地域：" not in caption
    assert 'href="https://example.org/article"' in caption
    assert "観察記事に記載された地域" not in caption
    photo["article"]["title"] = "2025年10月5日静岡県浜松市"
    assert not region_note(*capture_label(photo)[2:])
    photo["article"]["title"] = "2025年10月5日浜松市と磐田市"
    assert region_note(*capture_label(photo)[2:]) == "観察記事に記載された地域"
    photo["article"]["title"] = "2025年10月5日浜松市・磐田市"
    assert "観察記事に記載された地域" in unescape(build_caption_html("試験", {}, photo))
    photo["article"]["title"] = "散策"
    caption = unescape(build_caption_html("試験", {}, photo))
    assert "撮影場所未確認" in caption and "観察記録を見る" in caption
    assert 'href="https://example.org/article"' in caption
    photo["article"]["url"] = "javascript:alert(1)"
    assert "javascript:" not in unescape(build_caption_html("試験", {}, photo))


def test_carousel_region_note_tracks_each_observation():
    from guide_v7 import _carousel
    base = {"src": "https://example.org/p.jpg", "capture": {"date": "2025-10-05"}}
    photos = [{**base, "observation_id": "one", "article": {"title": "2025年10月5日富士山(山梨県)"}},
              {**base, "observation_id": "two", "article": {"title": "2025年10月5日浜松市・磐田市"}}]
    rendered = _carousel(photos, "試験")
    assert "記事の地域：" not in rendered
    assert 'data-region-note="観察記事に記載された地域"' in rendered
    assert 'class="capture-region-note" hidden' in rendered
