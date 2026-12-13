"""Prepare private photo contact sheets from the pinned portal and an existing cache.

Optional network access only downloads exact, published image URLs from Hatena's CDN.
No dates, taxonomy or approvals are written to the portal. Never distribute the output.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date
from html import escape
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

from build_live import PAGES, PHOTO, catalogs, git, private
from live_model import inventory
from review_queue import review

CDN = "cdn-ak.f.st-hatena.com"
MAX_BYTES = 16 * 1024 * 1024
PHOTO_ID = re.compile(r"obs-[a-f0-9]{64}")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Media:
    def __init__(self, cache, fetch):
        self.cache = cache
        self.fetch = fetch
        self.failures = 0
        self.requests = 0
        self.opener = build_opener(NoRedirect())

        self.previous = {}
        page = cache / "index.html"
        if page.is_file() and not page.is_symlink() and page.stat().st_size < 1000000:
            # Accept only exact photo/ID pairs emitted together by the previous local sheet.
            links = re.findall(r'<figure><img src="(review-\d+\.jpg)" loading="lazy" alt="確認候補"></figure><p>[^<]*照合ID (obs-[a-f0-9]{64})</p>',
                               page.read_text(encoding="utf8"))
            files=Counter(f for f,k in links)
            ids=Counter(k for f,k in links)
            self.previous = {k:f for f,k in links if ids[k]==1 and files[f]==1}

    def get(self, row):
        identity = row["observation_id"]
        if not PHOTO_ID.fullmatch(identity):
            return None
        cached = self.cache / (identity + ".jpg")
        if cached.is_file() and not cached.is_symlink() and cached.stat().st_size <= MAX_BYTES:
            return cached.read_bytes()
        if identity in self.previous:
            old=self.cache/self.previous[identity]
            if old.is_file() and not old.is_symlink() and old.stat().st_size <= MAX_BYTES:
                return old.read_bytes()
        url = row["src"]
        parsed = urlsplit(url)
        if not self.fetch or self.failures >= 3 or self.requests >= 120 or parsed.scheme != "https" or parsed.netloc != CDN:
            return None
        self.requests += 1
        try:
            with self.opener.open(url, timeout=5) as response:
                content = response.read(MAX_BYTES + 1)
            self.failures = 0
            if len(content) <= MAX_BYTES:
                return content
        except OSError:
            self.failures += 1
        return None


def make_preview(row, output, media, minimum=240):
    from PIL import Image, ImageOps, UnidentifiedImageError
    raw = media.get(row)
    if not raw:
        return False
    try:
        with Image.open(BytesIO(raw), formats=["JPEG","PNG","WEBP"]) as original:
            if original.width * original.height > 30_000_000:
                return False
            image = ImageOps.exif_transpose(original).convert("RGB")
            if min(image.size) < minimum:
                return False
            image.thumbnail((720,720))
            clean = Image.new("RGB",image.size)
            clean.paste(image)
            clean.save(output,quality=83,optimize=True)
        return True
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError):
        return False


def representative_rows(portal, guides):
    counts=Counter(r["observation_id"] for r in portal["observations"])
    urls=Counter(r["src"].split("?")[0] for r in portal["observations"])
    covers={r.get("mushroom_master_id"):r.get("cover_src") for r in portal["subjects"] if r.get("knowledge_available")}
    pool=defaultdict(list)
    for row in portal["observations"]:
        key=row.get("mushroom_master_id")
        if key in PHOTO or key=="matutake" or counts[row["observation_id"]]!=1 or urls[row["src"].split("?")[0]]!=1:
            continue
        if key in inventory({"observations":[row]},guides,date(2026,12,13))[1]:
            pool[key].append(row)
    return {k:sorted(rows,key=lambda r:(r["src"]!=covers.get(k),r["observation_id"])) for k,rows in pool.items()}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path)
    cli.add_argument("cache",type=Path,help="Local folder containing obs-<id>.jpg photos")
    cli.add_argument("--fetch",action="store_true",help="Fetch published images unavailable in the local cache")
    cli.add_argument("--review-only",action="store_true",help="Prepare only the grouped review page")
    cli.add_argument("--phase2-zip",type=Path,help="Include the first five grouped observation checks")
    args=cli.parse_args()
    import PIL
    output,cache=private(args.output),private(args.cache)
    if args.review_only and git("rev-parse","origin/gh-pages").decode().strip()!=PAGES:
        raise ValueError("Published version changed. Recheck the queue before preparing images.")
    output.mkdir()
    portal=json.loads(git("show",PAGES+":portal-data.json"))
    _,guides=catalogs(portal)
    rows={r["observation_id"]:r for r in portal["observations"]}
    media=Media(cache,args.fetch)
    sections=["<h2>追加の代表写真候補</h2><p>掲載前に被写体と背景を確認してください。</p>"]
    pool={} if args.review_only else representative_rows(portal,guides)
    prepared=0
    for key,options in sorted(pool.items()):
        local=[r for r in options if (cache/(r["observation_id"]+".jpg")).is_file()]
        ordered=(options[:1] if args.fetch else [])+local+(options[1:3] if args.fetch else [])
        rows_to_try={r["observation_id"]:r for r in ordered}
        file=key+".jpg"
        if any(make_preview(row,output/file,media) for row in rows_to_try.values()):
            prepared+=1
            sections.append(f'<figure><img src="{file}" loading="lazy"><figcaption>{escape(guides[key])}</figcaption></figure>')
    print(f"Eligible missing species {len(pool)}; prepared {prepared}; image failures {media.failures}")
    if args.phase2_zip:
        _,queue=review(private(args.phase2_zip),date(2026,12,13))
        groups=[g for g in queue if g["kind"]=="batch_identity_review" and len(g["photos"])>1 and g["upper_bound"]>0][:5]
        sections.append("<h2>優先する観察確認</h2><p>同定・分類を確認する候補です。既存の承認状態は変わりません。</p>")
        photos=0
        prepared_reviews=0
        sections=["<h2>優先5組の照合</h2><p>個人用・外部共有禁止。撮影日と記事日が一致した組のみ。画像なし、別種、日付の疑義は個別確認へ。ここでは承認できません。</p>"] if args.review_only else sections
        sections.append(f"<p>計 {sum(len(g['photos']) for g in groups)} 枚　追加の上限 {sum(g['upper_bound'] for g in groups)} 種日</p>")
        for i,group in enumerate(groups,1):
            start=prepared_reviews
            sections.append(f"<details><summary>{i}. {escape(guides[group['species']])} ・ {escape(group['possible_days'][0])} ・ {len(group['photos'])}枚</summary>")
            day=escape(group["possible_days"][0])
            sections.append(f"<p>撮影日・記事日とも {day}。種ID・名称の候補と日付が一致した組です。"
                            f"写真ごとの同定の確認後に、最大 {group['upper_bound']} 種日を追加できます。</p>")
            for item in group["photos"]:
                photos+=1
                identity=item["observation"]
                file=f"review-{photos}.jpg"
                if make_preview(rows[identity],output/file,media,minimum=120):
                    prepared_reviews+=1
                    sections.append(f'<figure><img src="{file}" loading="lazy" alt="確認候補"></figure>')
                else:
                    sections.append("<p>確認用画像なし</p>")
                reason={"legacy_review":"旧ルール確認待ち","legacy_undetected":"旧ルール未検出"}.get(item["reason"],"確認が必要")
                sections.append("<p>現状："+reason+"。同じ種で登録できるか写真ごとに確認。照合ID "+escape(identity)+"</p>")
            missing=len(group["photos"])-(prepared_reviews-start)
            sections.append(f"<b>画像未照合 {missing} 枚を個別確認へ。組全体の判断は保留。</b>" if missing else "<b>全画像あり。全て同じ種か目視確認してください。</b>")
            sections.append("</details>")
        print(f"Observation review: {len(groups)} groups / {photos} photos; images {prepared_reviews}; requests: {media.requests}")
    html='''<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'">
<meta name="robots" content="noindex,nofollow"><title>写真の確認・端末内用</title>
<style>body{font:1rem system-ui;margin:2rem;color:#243c31}figure{display:inline-block;margin:8px}img{width:200px;max-width:100%;height:155px;object-fit:contain}summary{cursor:pointer;font-weight:bold;min-height:44px}b{display:block;color:#874512}details{border-radius:12px;padding:.6rem;border:1px solid #abc;margin:.4rem 0}p{overflow-wrap:anywhere}</style>
<h1>写真の確認・端末内用</h1><p>このフォルダは個人確認用です。</p>'''
    (output/"index.html").write_text(html+"".join(sections)+"</html>",encoding="utf-8")


if __name__=="__main__":
    main()
