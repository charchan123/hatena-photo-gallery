"""Manual, owner-curated Best Shot collection built from fresh portal observations."""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from article_title import format_article_title
import html
import json
import os
import re
import shutil
from urllib.parse import urlparse
from gallery_dependencies import BEST_SHOT_LIGHTGALLERY_TAGS
from guide_v7 import capture_label, render_capture_metadata


SCHEMA_VERSION = 1
MAX_COMMENT_LENGTH = 200
MAX_LOCATION_LENGTH = 100
ENTRY_FIELDS = {"selection_id", "observation_id", "comment", "annual_comment", "location", "order"}
ENTRY_FIELDS |= {"manual_capture_date", "manual_capture_date_origin", "manual_capture_source_ack"}
REQUIRED_ENTRY_FIELDS = {"selection_id", "observation_id", "comment", "order"}


class BestShotConfigError(ValueError):
    """The manually curated Best Shot configuration is invalid."""

    def __init__(self, message, *, field=None, user_message=None):
        super().__init__(message)
        self.field = field
        self.user_message = user_message or "ベストショットの登録内容を確認してください"


def load_best_shot_config(path):
    """Load a version-controlled Best Shot configuration file."""
    with open(path, encoding="utf-8") as stream:
        return json.load(stream)


def _non_empty_string(value, field):
    if not isinstance(value, str) or not value.strip():
        labels = {"comment": "コメント", "annual_comment": "年間コメント",
                  "observation_id": "観察写真", "selection_id": "selection ID"}
        raise BestShotConfigError(f"{field} must be a non-empty string", field=field,
                                  user_message=f"{labels.get(field, field)}を入力してください")
    return value.strip()


def _capture_date(observation, selection_id):
    capture = observation.get("capture")
    raw = capture.get("date") if isinstance(capture, dict) else None
    if not isinstance(raw, str):
        raise BestShotConfigError(f"{selection_id} requires observation.capture.date",
                                  field="observation_id", user_message="撮影日の確認が必要な写真です")
    try:
        parsed = date.fromisoformat(raw)
    except ValueError as error:
        raise BestShotConfigError(f"{selection_id} has invalid observation.capture.date",
                                  field="observation_id", user_message="撮影日の確認が必要な写真です") from error
    if raw != parsed.isoformat():
        raise BestShotConfigError(f"{selection_id} has invalid observation.capture.date",
                                  field="observation_id", user_message="撮影日の確認が必要な写真です")
    return parsed


def source_capture_date(observation):
    """A valid source date is authoritative regardless of EXIF availability."""
    try:
        return _capture_date(observation, observation.get("observation_id", ""))
    except BestShotConfigError:
        return None


def _manual_date(value, field="manual_capture_date"):
    try:
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("date format")
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value or parsed > datetime.now(timezone(timedelta(hours=9))).date():
            raise ValueError("future date")
        return parsed
    except ValueError as error:
        raise BestShotConfigError("invalid manual capture date", field=field,
            user_message="撮影日は実在する日付をYYYY-MM-DDで入力してください。未来の日付は登録できません") from error


def resolve_capture_date(entry, observation):
    """Keep an owner-confirmed date stable if the source date later appears.

    The origin marker is issued only by ChangeSet when the source is undated.
    A later source date is reported, never silently adopted during generation.
    """
    if "manual_capture_date" not in entry:
        if "manual_capture_date_origin" in entry or "manual_capture_source_ack" in entry:
            raise BestShotConfigError("manual provenance requires a date", field="manual_capture_date")
        return _capture_date(observation, entry["selection_id"]), {}
    captured = _manual_date(entry["manual_capture_date"])
    if entry.get("manual_capture_date_origin") != "owner_confirmed_undated_source":
        raise BestShotConfigError("manual date requires confirmed undated-source origin", field="manual_capture_date",
            user_message="手動日付は撮影日未確認の写真を管理室で確認して登録してください")
    source = source_capture_date(observation)
    if "manual_capture_source_ack" in entry:
        _manual_date(entry["manual_capture_source_ack"], "manual_capture_source_ack")
    return captured, {"capture_date_source": "owner_manual",
        "source_capture_date": source.isoformat() if source else None,
        "capture_date_conflict": bool(source and source != captured),
        "capture_date_review_required": bool(source and entry.get("manual_capture_source_ack") != source.isoformat())}


def validate_best_shot_config(config, portal_data):
    """Validate schema v1 and resolve every reference against portal observations."""
    if not isinstance(config, dict):
        raise BestShotConfigError("Best Shot config must be an object")
    if config.get("version") != SCHEMA_VERSION:
        raise BestShotConfigError("Best Shot config version must be exactly 1")
    if "entries" not in config or not isinstance(config["entries"], list):
        raise BestShotConfigError("entries must be a list")
    annual = config.get("annual_best", {})
    if not isinstance(annual, dict):
        raise BestShotConfigError("annual_best must be an object")
    if not isinstance(portal_data, dict) or portal_data.get("version") != 1:
        raise BestShotConfigError("Best Shot requires portal-data schema version 1")

    by_observation = defaultdict(list)
    for observation in portal_data.get("observations", []):
        if isinstance(observation, dict):
            by_observation[observation.get("observation_id")].append(observation)

    resolved = []
    selection_ids = set()
    observation_ids = set()
    month_orders = set()
    for index, entry in enumerate(config["entries"]):
        if not isinstance(entry, dict):
            raise BestShotConfigError(f"entries[{index}] must be an object")
        unknown = set(entry) - ENTRY_FIELDS
        missing = REQUIRED_ENTRY_FIELDS - set(entry)
        if unknown or missing:
            raise BestShotConfigError(f"entries[{index}] has invalid fields")
        selection_id = _non_empty_string(entry.get("selection_id"), "selection_id")
        observation_id = _non_empty_string(entry.get("observation_id"), "observation_id")
        comment = _non_empty_string(entry.get("comment"), "comment")
        if len(comment) > MAX_COMMENT_LENGTH:
            raise BestShotConfigError("comment is longer than 200 characters", field="comment",
                                      user_message="コメントは200文字以内で入力してください")
        annual_comment = entry.get("annual_comment")
        if annual_comment is not None:
            annual_comment = _non_empty_string(annual_comment, "annual_comment")
            if len(annual_comment) > MAX_COMMENT_LENGTH:
                raise BestShotConfigError("annual_comment is longer than 200 characters", field="annual_comment",
                                          user_message="年間コメントは200文字以内で入力してください")
        location = entry.get("location")
        if location is not None and not isinstance(location, str):
            raise BestShotConfigError("location must be a string", field="location",
                                      user_message="場所を文字で入力してください")
        location = location.strip() if isinstance(location, str) else None
        location = location or None
        if location and len(location) > MAX_LOCATION_LENGTH:
            raise BestShotConfigError("location is longer than 100 characters", field="location",
                                      user_message="場所は100文字以内で入力してください")
        order = entry.get("order")
        if isinstance(order, bool) or not isinstance(order, int) or order < 1:
            raise BestShotConfigError("order must be a positive integer", field="order",
                                      user_message="1以上の整数を入力してください")
        if selection_id in selection_ids:
            raise BestShotConfigError(f"duplicate selection_id: {selection_id}", field="selection_id",
                                      user_message="このselection IDはすでに使用されています")
        if observation_id in observation_ids:
            raise BestShotConfigError(f"duplicate observation_id: {observation_id}", field="observation_id",
                                      user_message="この写真はすでにBest Shotに登録されています")
        matches = by_observation.get(observation_id, [])
        if len(matches) != 1:
            raise BestShotConfigError(
                f"observation_id must resolve exactly once: {observation_id}", field="observation_id",
                user_message="観察写真を一意に確認できません。写真を選び直してください"
            )
        observation = matches[0]
        captured, date_details = resolve_capture_date(entry, observation)
        month_key = (captured.year, captured.month)
        order_key = (*month_key, order)
        if order_key in month_orders:
            raise BestShotConfigError("order must be unique within a year and month", field="order",
                                      user_message=f"{captured.year}年{captured.month}月に順序「{order}」の写真が登録されています")
        month_orders.add(order_key)
        selection_ids.add(selection_id)
        observation_ids.add(observation_id)
        article = observation.get("article")
        article = article if isinstance(article, dict) else {}
        resolved.append({
            "selection_id": selection_id,
            "observation_id": observation_id,
            "year": captured.year,
            "month": captured.month,
            "order": order,
            "gallery_name": str(observation.get("gallery_name") or ""),
            "src": str(observation.get("src") or ""),
            "capture_date": captured.isoformat(),
            "location": location,
            "comment": comment,
            "annual_comment": annual_comment,
            "article_title": str(article.get("title") or ""),
            "article_url": str(article.get("url") or ""),
            "is_annual_best": False,
            **date_details,
        })

    resolved_by_selection = {entry["selection_id"]: entry for entry in resolved}
    used_annual_selections = set()
    for year_text, selection_id in annual.items():
        if not isinstance(year_text, str) or not re.fullmatch(r"\d{4}", year_text):
            raise BestShotConfigError("annual_best keys must be YYYY strings")
        selection_id = _non_empty_string(selection_id, "annual_best selection_id")
        if selection_id in used_annual_selections:
            raise BestShotConfigError("an annual selection cannot be reused")
        selected = resolved_by_selection.get(selection_id)
        if selected is None:
            raise BestShotConfigError(f"annual_best selection does not exist: {selection_id}")
        if selected["year"] != int(year_text):
            raise BestShotConfigError("annual_best year must match capture year", field="observation_id",
                                      user_message="年間ベストの撮影年が変わります。同じ年の写真を選ぶか、年間ベスト設定を先に解除してください")
        selected["is_annual_best"] = True
        used_annual_selections.add(selection_id)
    return resolved


def build_best_shot_model(config, portal_data):
    """Build a descending year/month model solely from manually selected entries."""
    resolved = validate_best_shot_config(config, portal_data)
    grouped = defaultdict(lambda: defaultdict(list))
    for entry in resolved:
        grouped[entry["year"]][entry["month"]].append(entry)
    years = []
    for year in sorted(grouped, reverse=True):
        months = [
            {"month": month, "entries": sorted(grouped[year][month], key=lambda row: row["order"])}
            for month in sorted(grouped[year], reverse=True)
        ]
        flat = [entry for month in months for entry in month["entries"]]
        years.append({
            "year": year,
            "entry_count": len(flat),
            "annual_best": next((entry for entry in flat if entry["is_annual_best"]), None),
            "months": months,
        })
    return {
        "entry_count": len(resolved),
        "year_count": len(years),
        "latest_year": years[0]["year"] if years else None,
        "years": years,
    }


def _http_url(value):
    try:
        parsed = urlparse(value)
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
    except (TypeError, ValueError):
        return False


def _card(entry, hero=False, exhibit_number=1, *, observed_locations=None):
    """Render the same curated data as a museum exhibit without changing IDs."""
    esc = lambda value, quote=False: html.escape(str(value), quote=quote)
    src = esc(entry["src"], True)
    name = esc(entry["gallery_name"])
    badge = '<span class="best-shot-badge">🏆 年間ベスト</span>' if entry["is_annual_best"] else ""
    _, day, region, basis = capture_label({
        "capture": {"date": entry["capture_date"], "location": entry["location"] or (observed_locations or {}).get(entry.get("observation_id"))},
        "article": {"title": entry["article_title"]},
    }, strict_article_region=True)
    if entry["location"]:
        basis = "撮影場所：Best Shotの登録情報"
    capture = render_capture_metadata(day, region, basis, entry["article_url"], show_article_basis=True)
    article = ""
    if _http_url(entry["article_url"]):
        title = esc(format_article_title(entry["article_title"]), True)
        article = (f'<a class="best-shot-article" href="{esc(entry["article_url"], True)}" '
                   f'target="_top" title="{title}">この日の観察記録を見る</a>')
    classes = "best-shot-card best-shot-card--hero" if hero else "best-shot-card"
    comment = entry["annual_comment"] if hero and entry.get("annual_comment") else entry["comment"]
    caption = f"<h4>{name}</h4>{capture}<p>{esc(comment)}</p>{badge}"
    photo_badge = badge if not hero else ""
    body_badge = badge if hero else ""
    number = f'{"SPECIAL EXHIBIT" if hero else "EXHIBIT"} · NO. {exhibit_number:02d}'
    return f'''<article class="{classes}" data-selection-id="{esc(entry['selection_id'], True)}">
  <div class="best-shot-stage">
    <a class="best-shot-photo" href="{src}" target="_top" data-sub-html="{esc(caption, True)}">{photo_badge}<img src="{src}" alt="{name}" loading="lazy"></a>
  </div>
  <div class="best-shot-card__body">
    <span class="best-shot-exhibit-number">{number}</span>{body_badge}<h3>{name}</h3>
    <div class="best-shot-capture">{capture}</div>
    <p class="best-shot-comment">{esc(comment)}</p>{article}
  </div>
</article>'''


def _year_content(year_model, observed_locations):
    annual = ""
    if year_model["annual_best"]:
        annual = (f'<section class="annual-best"><h2>✦ {year_model["year"]}年 年間ベストショット ✦</h2>'
                  f'{_card(year_model["annual_best"], hero=True, exhibit_number=1, observed_locations=observed_locations)}</section>')
    months = []
    number = 2 if year_model["annual_best"] else 1
    for month in year_model["months"]:
        cards = "".join(_card(entry, exhibit_number=number + index, observed_locations=observed_locations)
                        for index, entry in enumerate(month["entries"]))
        number += len(month["entries"])
        months.append(f'<section class="best-shot-month"><h2>{month["month"]}月の展示</h2><div class="best-shot-grid">{cards}</div></section>')
    return annual + "".join(months)


def _document(title, body):
    return f'''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="assets/gallery.css">
<link rel="stylesheet" href="assets/guide-v7.css">
<link rel="stylesheet" href="assets/best-shots.css">
{BEST_SHOT_LIGHTGALLERY_TAGS}
<script src="assets/gallery.js" defer></script>
<script src="assets/best-shot-exhibition.js" defer></script>
</head>
<body class="best-shots-index">
<main id="gallery-content-root" class="best-shots-page">{body}</main>
</body>
</html>'''


def _best_shots_hero(title, description="", back_href="index.html", back_label="図鑑へ戻る", *, year=None):
    description_html = f"<p>{html.escape(description)}</p>" if description else ""
    title_html = html.escape(title)
    if year is not None:
        title_html = (f'<span class="best-shots-title-year">{html.escape(str(year))}年の</span>'
                      '<wbr><span class="best-shots-title-subject">ベストショット</span>')
    return f'''<header class="best-shots-hero">
  <a class="best-shots-back-link" href="{html.escape(back_href, quote=True)}">← {html.escape(back_label)}</a>
  <div class="best-shots-hero-copy">
    <span class="best-shots-eyebrow">BEST SHOTS</span>
    <h1>{title_html}</h1>
    {description_html}
  </div>
</header>'''


def render_best_shot_page(model, *, observed_locations=None):
    """Render the landing page with the latest selected capture year, if any."""
    header = _best_shots_hero(
        "ベストショット",
        "これまで撮影したキノコの中から、特に気に入っている写真を選びました。",
    )
    if not model["years"]:
        content = '<section class="best-shots-content"><p class="best-shots-empty">ベストショットは現在選定中です。</p></section>'
    else:
        latest = model["years"][0]
        content = (
            f'<section class="best-shots-content">'
            f'<header class="best-shots-section-heading"><span class="best-shots-eyebrow">PERMANENT EXHIBITION</span>'
            f'<h2 class="best-shots-year-title">キノコの写真展</h2><p>{latest["year"]}年のベストショット</p></header>'
            f'{_year_content(latest, observed_locations)}'
        )
        older = model["years"][1:]
        if older:
            links = "".join(
                f'<li><a href="best-shots-{row["year"]}.html">{row["year"]}年</a></li>'
                for row in older
            )
            content += (
                f'<nav class="best-shots-archive"><span class="best-shots-eyebrow">ARCHIVE</span>'
                f'<h2>過去のベストショット</h2><ul>{links}</ul></nav>'
            )
        content += "</section>"
    return _document(
        "ベストショット｜キノコ図鑑",
        '<section class="best-shots-hub">' + header + '</section>' + content
        + '<footer class="best-shots-footer"><a href="index.html">← キノコ図鑑へ戻る</a></footer>'
    )


def render_best_shot_year_page(year_model, *, observed_locations=None):
    year = year_model["year"]
    header = _best_shots_hero(
        f"{year}年のベストショット",
        f"{year}年に撮影したキノコの中から、ベストショットを月ごとにまとめています。",
        "best-shots.html",
        "ベストショット一覧へ戻る",
        year=year,
    )
    body = (
        '<section class="best-shots-hub">' + header + '</section>'
        + '<section class="best-shots-content">'
        + f'<header class="best-shots-section-heading"><span class="best-shots-eyebrow">PERMANENT EXHIBITION</span><h2 class="best-shots-year-title">キノコの写真展</h2><p>{year}年のベストショット</p></header>'
        + _year_content(year_model, observed_locations)
        + '</section>'
        + '<footer class="best-shots-footer"><a href="best-shots.html">← ベストショット一覧へ戻る</a></footer>'
    )
    return _document(f"{year}年のベストショット｜キノコ図鑑", body)


def generate_best_shot_pages(portal_data, config_path, output_dir, assets_dir):
    """Generate the landing page and a stable archive page for every selected year."""
    model = build_best_shot_model(load_best_shot_config(config_path), portal_data)
    selected = {entry["observation_id"] for year in model["years"]
                for month in year["months"] for entry in month["entries"]}
    observed_locations = {row["observation_id"]: row["capture"].get("location")
                          for row in (portal_data.get("observations") or [])
                          if isinstance(row, dict) and row.get("observation_id") in selected
                          and isinstance(row.get("capture"), dict)}
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(os.path.join(output_dir, "assets"), exist_ok=True)
    with open(os.path.join(output_dir, "best-shots.html"), "w", encoding="utf-8") as stream:
        stream.write(render_best_shot_page(model, observed_locations=observed_locations))
    for year_model in model["years"]:
        with open(os.path.join(output_dir, f'best-shots-{year_model["year"]}.html'), "w", encoding="utf-8") as stream:
            stream.write(render_best_shot_year_page(year_model, observed_locations=observed_locations))
    shutil.copy2(os.path.join(assets_dir, "guide-v7.css"), os.path.join(output_dir, "assets", "guide-v7.css"))
    shutil.copy2(os.path.join(assets_dir, "best-shots.css"), os.path.join(output_dir, "assets", "best-shots.css"))
    shutil.copy2(os.path.join(assets_dir, "best-shot-exhibition.js"), os.path.join(output_dir, "assets", "best-shot-exhibition.js"))
    return model
