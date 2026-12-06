"""Production subject-page presentation. Inputs are the current public view model."""
import hashlib
import json
import re
from datetime import date
from html import escape
from urllib.parse import urlsplit

from article_title import TITLE_DATE, format_article_title
from detail_ui import _format_published

ICONS = {'book': '<path d="M12 6c-3-2-6-2-9-1v14c3-1 6-1 9 1 3-2 6-2 9-1V5c-3-1-6-1-9 1Zm0 0v14"/>', 'images': '<rect x="3" y="3" width="15" height="15" rx="2"/><path d="m3 14 5-5 10 8M21 7v12a2 2 0 0 1-2 2H7"/>', 'search': '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>', 'mushroom': '<path d="M3 12a9 9 0 0 1 18 0c0 2-18 2-18 0ZM10 14l-1 6q3 2 6 0l-1-6"/>', 'tree': '<path d="m12 3-6 8h3l-5 7h16l-5-7h3l-6-8ZM12 18v4"/>', 'calendar': '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4M17 3v4M3 10h18M8 14h2M14 14h2M8 17h2"/>', 'warn': '<path d="M10.3 4 2.5 18a2 2 0 0 0 1.7 3h15.6a2 2 0 0 0 1.7-3L13.7 4a2 2 0 0 0-3.4 0ZM12 9v4M12 17h.01"/>', 'bulb': '<path d="M9 18h6M10 22h4M8 15a6 6 0 1 1 8 0c-1 .8-1 1.4-1 3H9c0-1.6 0-2.2-1-3Z"/>', 'notebook': '<rect x="5" y="3" width="15" height="18" rx="2"/><path d="M9 3v18M2 7h5M2 12h5M2 17h5M12 8h5M12 12h5"/>', 'right': '<path d="m9 18 6-6-6-6"/>', 'down': '<path d="m6 9 6 6 6-6"/>', 'play': '<path d="m8 5 12 7-12 7Z"/>', 'pause': '<path d="M9 5v14M15 5v14"/>'}

ICONS.update({
    "pin": '<path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/>',
    "external": '<path d="M13 5h6v6m0-6-9 9M19 13v6H5V5h6"/>',
})

TAXONOMY = ("学名", "科名", "属名")
FACT_ICONS = {"生態": "mushroom", "特徴": "search", "生育環境": "tree",
              "資料に記載された発生時期": "calendar"}
SAFETY = ("食毒情報", "資料に記載された成分", "食毒資料の補足")
WARNING = ("食べられるかどうかについては、参考にした資料の情報を掲載しています。"
           "このページの情報を、キノコを採ったり、調理したり、食べたりする判断には使わないでください。"
           "毒性についての記載がなくても、安全とは限りません。")


def icon(name):
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            + ICONS[name] + '</svg>')


def http_url(value):
    if not isinstance(value, str):
        return ""
    try:
        parsed = urlsplit(value)
    except ValueError:
        return ""
    return value if parsed.scheme in ("http", "https") and parsed.hostname else ""


ARTICLE_DATE_RANGE = re.compile(r"^\d{4}年\d{1,2}月\d{1,2}[、，,〜～~–-](?:\d{1,2}月)?\d{1,2}日")
ARTICLE_AREA = re.compile(
    r"(?:北海道|東京都|大阪府|京都府|[一-龯々ヶケ]{1,18}(?:市|町|村|郡|県|山|湖|半島|公園))"
    r"(?:[（(](?:北海道|東京都|大阪府|京都府|[一-龯々ヶケ]{1,8}県)[）)])?"
)


def capture_label(observation, *, strict_article_region=False):
    capture = observation.get("capture") or {}
    article = observation.get("article") or {}
    day = capture.get("date")
    try:
        parsed = date.fromisoformat(day) if day else None
    except (TypeError, ValueError):
        parsed = None
    location = capture.get("location")
    if isinstance(location, str) and location.strip():
        region, basis = location.strip(), "撮影場所：観測データ"
    else:
        title = article.get("title") or ""
        match = TITLE_DATE.match(title)
        if strict_article_region:
            match = match or ARTICLE_DATE_RANGE.match(title)
        region = title[match.end():].strip() if match else ""
        region = re.sub(r"\s*[（(]?(?:前編|後編|中編)[）)]?\s*$", "", region).strip()
        basis = "元記事タイトルに記載の地域（個別の撮影地点は未確認）"
        # A dated essay title is not necessarily a location.
        if strict_article_region:
            # Use the whole region label after the date. A locality mentioned
            # in a sentence is insufficient to locate an individual photo.
            parts = re.split(r"[・、,，〜～~→]", region)
            region = region if all(ARTICLE_AREA.fullmatch(part.strip()) for part in parts) else ""
        elif region and re.search(r"都|道|府|県|市|町|村|郡|富士山|山(?:$|[（(])|湖|半島|公園", region):
            region = region.strip()
        else:
            region = ""
    return (parsed.isoformat() if parsed else "",
            f"{parsed.year}年{parsed.month}月{parsed.day}日" if parsed else "撮影日未確認",
            region or "撮影場所未確認", basis if region else "")


def region_note(region, basis):
    """Article regions are not independently confirmed photo locations."""
    if not basis:
        return "観察記事からも地域を特定できません"
    if basis.startswith("元記事") and re.search(r"[・&＆、,，/／〜～~→]|(?:市|町|村|郡|県|府|都|道)\s*(?:と|および|及び)\s*", region):
        return "観察記事に記載された地域"
    return ""


def render_capture_metadata(day, region, basis, article_url, *, show_article_basis=False):
    """Render the shared guide and Best Shot capture line."""
    url = http_url(article_url)
    note = region_note(region, basis)
    if show_article_basis and basis.startswith("元記事") and not note:
        note = "観察記事に記載された地域"
    date_part = (f'<span class="exif-capture-item">{icon("calendar")}'
                 f'{escape(day or "撮影日未確認")}</span>')
    place = f'{icon("pin")}{escape(region)}'
    if url:
        link_text = place if basis else "観察記録を見る"
        place = (f'<a class="exif-region-link" href="{escape(url, quote=True)}" '
                 f'target="_blank" rel="noopener noreferrer" title="観察記事を読む" '
                 f'aria-label="{escape(region + "：観察記事を読む", quote=True)}">'
                 f'{link_text}{icon("external")}</a>')
        if not basis:
            place = f'<span class="exif-capture-item">{icon("pin")}撮影場所未確認</span>{place}'
    divider = '<span class="exif-capture-divider" aria-hidden="true">｜</span>' if date_part else ""
    row = (f'<div class="exif-capture-row">{date_part}{divider}'
                   f'<span class="exif-capture-item" title="{escape(basis, quote=True)}">{place}</span></div>')
    if note:
        row += f'<div class="exif-region-note">{escape(note)}</div>'

    return row


def public_photos(view, registered):
    """Only one-to-one joins to registered occurrences on this page."""
    by_url = {}
    for photo in view.get("photos") or ():
        if photo.get("gallery_name") == view.get("gallery_name") and photo.get("observation_id"):
            by_url.setdefault(photo.get("src"), []).append(photo)
    return [by_url[src][0] for src in dict.fromkeys(registered)
            if registered.count(src) == 1 and len(by_url.get(src, ())) == 1 and http_url(src)]


def _sources(sources):
    if not sources:
        return ""
    items = []
    for source in sorted(sources, key=lambda s: s.get("language") != "ja"):
        title = "：".join(str(x) for x in (source.get("organization"), source.get("title")) if x)
        url = http_url(source.get("url"))
        name = escape(title or "出典")
        if url:
            name = f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{name}</a>'
        items.append(f"<li>{name}</li>")
    return f'<ul>{"".join(items)}</ul>'


def _note(row):
    return f'<small class="knowledge-note">{escape(str(row["note"]))}</small>' if row.get("note") else ""


def safety(view, *, gallery=False):
    knowledge = view.get("knowledge")
    if not knowledge:
        return ""
    poison = view.get("food_safety_status") == "poisonous_confirmed"
    if gallery and not poison:
        return ""
    rows = "".join(f'<p class="fact-value">{escape(row["value"])}{_note(row)}</p>'
                   if row["label"] == "食毒情報" else
                   f'<p class="fact-value">{escape(row["label"])}：{escape(row["value"])}{_note(row)}</p>'
                   for row in knowledge["rows"] if row["label"] in SAFETY)
    sources = _sources(knowledge["sources"]) if poison else ""
    classes = "guide-safety gallery-safety" if gallery else "guide-safety"
    card = "warning-inline" if poison else "mini-card"
    return (f'<section class="{classes}"><div class="{card}"><h3 class="mini-title">'
            f'{icon("warn")} 食毒情報・注意事項</h3>{rows}'
            f'<p class="knowledge-warning desc">{WARNING}</p>{sources}</div></section>')


def _carousel(photos, name):
    if not photos:
        return ""
    thumbs = []
    for i, photo in enumerate(photos, 1):
        ident = escape(photo["observation_id"])
        url = escape(photo["src"])
        day, label, location, basis = map(escape, capture_label(photo))
        thumbs.append(f'<button type="button" class="guide-thumb-btn" aria-label="写真 {i} を表示" '
                      f'aria-pressed="false" data-id="{ident}" data-src="{url}" data-date="{day}" '
                      f'data-label="{label}" data-region="{location}" data-region-basis="{basis}" '
                      f'data-region-note="{escape(region_note(*capture_label(photo)[2:]))}">'
                      f'<img src="{url}?width=300" alt="" loading="lazy"></button>')
    inactive = " hidden" if len(photos) == 1 else ""
    first = photos[0]
    day, label, region, basis = map(escape, capture_label(first))
    return (f'<div class="guide-photo-card"><a class="guide-photo-hero" href="{escape(first["src"])}" '
            'target="_blank" rel="noopener noreferrer" '
            f'aria-label="{escape(name)}の代表写真を拡大"><img src="{escape(first["src"])}" '
            f'alt="{escape(name)}の観察写真"></a><div class="guide-photo-caption"><div class="capture-meta">'
            f'<div class="capture-line">{icon("calendar")}<time datetime="{day}">{label}</time></div>'
            f'<div class="capture-line">{icon("pin")}<span class="capture-region" title="{basis}">{region}</span></div>'
            f'<small class="capture-region-note"{"" if region_note(*capture_label(first)[2:]) else " hidden"}>'
            f'{escape(region_note(*capture_label(first)[2:]))}</small></div>'
            f'<button class="guide-play" type="button"{inactive}>{icon("pause")}'
            f'<span>一時停止</span></button></div>'
            f'<div class="guide-thumb-nav"><button class="guide-thumb-arrow" type="button" data-step="-1" '
            f'aria-label="前の代表写真"{inactive}>{icon("right")}</button>'
            f'<div class="guide-thumb-row" aria-label="写真のサムネイル">{"".join(thumbs)}</div>'
            f'<button class="guide-thumb-arrow" type="button" data-step="1" aria-label="次の代表写真"'
            f'{inactive}>{icon("right")}</button></div>'
            '<p class="guide-source-prefer">写真をクリックすると拡大できます。</p></div>')


def approved_notes(mushroom_id, revision, candidates=(), approvals=None):
    """Integrate only with a separately supplied trusted approval ledger."""
    if not mushroom_id or not revision or not approvals:
        return []
    accepted = []
    for note in candidates:
        if (note.get("mushroom_master_id") != mushroom_id
                or note.get("applies_to_revision_sha256") != revision
                or note.get("status") != "candidate" or note.get("fixture")
                or note.get("approval") != "approved" or not note.get("note_id")):
            continue
        payload = {k: v for k, v in note.items() if k != "revision_sha256"}
        digest = hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True,
                                          separators=(",", ":")).encode()).hexdigest()
        if (note.get("revision_sha256") == digest
                and approvals.get(note["note_id"]) == (mushroom_id, revision, digest)):
            accepted.append(note)
    return accepted


def _render_notes(notes):
    if not notes:
        return "", ""
    topics, research = [], []
    for note in notes:
        title = escape(note["reader_heading"])
        topics.append(f'<article class="topic-card"><h4>{title}</h4>'
                      f'<p>{escape(note["reader_text"])}</p>'
                      f'<p class="knowledge-note">{escape(note.get("scope_and_uncertainty", ""))}</p></article>')
        research.append(f'<h4>{title}</h4><p>{escape(note.get("research_note", ""))}</p>'
                        f'<p>{escape(note.get("source_location", ""))}</p>{_sources(note.get("sources"))}')
    return (f'<section class="notes-flat"><h3 class="mini-title">{icon("bulb")} このキノコの豆知識</h3>'
            f'{"".join(topics)}</section>', "".join(research))


def render_guide(view, photos, *, candidates=(), approvals=None):
    knowledge = view["knowledge"]
    notes = approved_notes(view.get("mushroom_master_id"), view.get("revision_sha256"), candidates, approvals)
    notes_html, research = _render_notes(notes)
    taxonomy, facts = [], []
    for row in knowledge["rows"]:
        label, value = row["label"], escape(row["value"])
        if label in TAXONOMY:
            extra = " scientific" if label == "学名" else ""
            taxonomy.append(f'<div class="taxonomy-item"><dt class="label">{label}</dt>'
                            f'<dd class="value{extra}">{value}{_note(row)}</dd></div>')
        elif label not in SAFETY:
            symbol = icon(FACT_ICONS[label]) if label in FACT_ICONS else ""
            caption = "発生時期" if label == "資料に記載された発生時期" else escape(label)
            context = '<small class="knowledge-note">資料に記載された発生時期</small>' if label != caption and label in FACT_ICONS else ''
            facts.append(f'<div class="fact-item"><dt class="fact-label">{symbol}{caption}</dt>'
                         f'<dd class="fact-value">{value}{context}{_note(row)}</dd></div>')
    sources = _sources(knowledge["sources"]) if view.get("food_safety_status") != "poisonous_confirmed" else ""
    details = ""
    if sources or research:
        title = "詳しい研究情報・出典" if notes else "出典を見る"
        details = (f'<details class="research"><summary>{icon("book")}<span>{title}</span>'
                   f'{icon("down")}</summary><div class="research-content">{sources}{research}</div></details>')
    return (f'<section class="knowledge-panel" id="guide-view" role="tabpanel" aria-labelledby="tab-guide">'
            f'<div class="guide-top-layout{"" if photos else " guide-top-layout--facts"}">'
            f'{_carousel(photos, view["gallery_name"])}<div class="guide-info-stack"><section class="mini-card tint">'
            f'<h3 class="mini-title">{icon("search")} 基本情報</h3><dl class="taxonomy-inline">{"".join(taxonomy)}</dl>'
            f'<dl class="fact-list">{"".join(facts)}</dl></section></div></div>'
            f'{safety(view)}{notes_html}{details}</section>')


def render_records(view):
    articles = (view or {}).get("articles") or []
    if not articles:
        return ""
    def cards(rows):
        items = []
        for row in rows:
            title = escape(format_article_title(str(row.get("title") or "無題")))
            url, thumb = map(escape, (http_url(row.get("url")), http_url(row.get("thumbnail"))))
            picture = f'<img src="{thumb}?width=300" alt="" loading="lazy">' if thumb else ""
            picture = f'<span class="record-thumb">{picture}</span>' if picture else ""
            body = (f'{picture}<span class="record-copy"><span class="subject-record-title">{title}</span>'
                    f'<time class="subject-record-date">{_format_published(row.get("published"))}</time></span>')
            item = f'<a class="record-link" href="{url}" target="_top">{body}{icon("right")}</a>' if url else body
            items.append(f'<li class="subject-record-item">{item}</li>')
        return f'<ul class="subject-record-list">{"".join(items)}</ul>'
    more = (f'<details class="subject-record-more"><summary>{icon("right")} 過去の観察記録をさらに見る'
            f'（{len(articles)-5}件）</summary>{cards(articles[5:])}</details>') if len(articles) > 5 else ""
    return (f'<section class="subject-records"><h2 class="section-title">{icon("notebook")} '
            f'このキノコが登場した観察記録</h2>{cards(articles[:5])}{more}</section>')
