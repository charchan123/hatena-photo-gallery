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
        self.opener = build_opener(NoRedirect())

    def get(self, row):
        identity = row["observation_id"]
        if not PHOTO_ID.fullmatch(identity):
            return None
        cached = self.cache / (identity + ".jpg")
        if cached.is_file() and not cached.is_symlink() and cached.stat().st_size <= MAX_BYTES:
            return cached.read_bytes()
        url = row["src"]
        parsed = urlsplit(url)
        if not self.fetch or self.failures >= 3 or parsed.scheme != "https" or parsed.netloc != CDN:
            return None
        try:
            with self.opener.open(url, timeout=5) as response:
                content = response.read(MAX_BYTES + 1)
            self.failures = 0
            if len(content) <= MAX_BYTES:
                return content
        except OSError:
            self.failures += 1
        return None


def make_preview(row, output, media):
    from PIL import Image, ImageOps, UnidentifiedImageError
    raw = media.get(row)
    if not raw:
        return False
    try:
        with Image.open(BytesIO(raw), formats=["JPEG","PNG","WEBP"]) as original:
            if original.width * original.height > 30_000_000:
                return False
            image = ImageOps.exif_transpose(original).convert("RGB")
            if min(image.size) < 240:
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
        if key in PHOTO or counts[row["observation_id"]]!=1 or urls[row["src"].split("?")[0]]!=1:
            continue
        if key in inventory({"observations":[row]},guides,date(2026,12,13))[1]:
            pool[key].append(row)
    return {k:sorted(rows,key=lambda r:(r["src"]!=covers.get(k),r["observation_id"])) for k,rows in pool.items()}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path)
    cli.add_argument("cache",type=Path,help="Local folder containing obs-<id>.jpg photos")
    cli.add_argument("--fetch",action="store_true",help="Fetch published images unavailable in the local cache")
    cli.add_argument("--phase2-zip",type=Path,help="Include the first five grouped observation checks")
    args=cli.parse_args()
    import PIL
    output,cache=private(args.output),private(args.cache)
    output.mkdir()
    portal=json.loads(git("show",PAGES+":portal-data.json"))
    _,guides=catalogs(portal)
    rows={r["observation_id"]:r for r in portal["observations"]}
    media=Media(cache,args.fetch)
    sections=["<h2>追加の代表写真候補</h2><p>掲載前に被写体と背景を確認してください。</p>"]
    pool=representative_rows(portal,guides)
    prepared=0
    for key,options in sorted(pool.items()):
        # Prefer the published cover. Look for any matching cache entry before trying the CDN.
        local=next((r for r in options if (cache/(r["observation_id"]+".jpg")).is_file()),None)
        selected=options[0] if args.fetch else local
        file=key+".jpg"
        if selected and make_preview(selected,output/file,media) or local and local is not selected and make_preview(local,output/file,media):
            prepared+=1
            sections.append(f'<figure><img src="{file}" loading="lazy"><figcaption>{escape(guides[key])}</figcaption></figure>')
    print(f"Eligible missing species {len(pool)}; prepared {prepared}; image failures {media.failures}")
    if args.phase2_zip:
        _,queue=review(private(args.phase2_zip),date(2026,12,13))
        groups=[g for g in queue if g["kind"]=="batch_identity_review" and len(g["photos"])>1 and g["upper_bound"]>0][:5]
        sections.append("<h2>優先する観察確認</h2><p>同定・分類を確認する候補です。既存の承認状態は変わりません。</p>")
        photos=0
        for i,group in enumerate(groups,1):
            sections.append(f"<details><summary>{i}. {escape(guides[group['species']])} ・ {escape(group['possible_days'][0])} ・ {len(group['photos'])}枚</summary>")
            for item in group["photos"]:
                photos+=1
                identity=item["observation"]
                file=f"review-{photos}.jpg"
                if make_preview(rows[identity],output/file,media):
                    sections.append(f'<figure><img src="{file}" loading="lazy" alt="確認候補"></figure>')
                else:
                    sections.append("<p>確認用画像なし</p>")
                sections.append("<p>照合ID "+escape(identity)+"</p>")
            sections.append("</details>")
        print(f"Observation review: {len(groups)} groups / {photos} photos")
    html='''<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="robots" content="noindex,nofollow"><title>写真の確認・端末内用</title>
<style>body{font:1rem system-ui;margin:2rem;color:#243c31}figure{display:inline-block;margin:8px}img{width:200px;max-width:100%;height:155px;object-fit:contain}details{padding:.6rem;border:1px solid #abc;margin:.4rem 0}p{overflow-wrap:anywhere}</style>
<h1>写真の確認・端末内用</h1><p>このフォルダは個人確認用です。</p>'''
    (output/"index.html").write_text(html+"".join(sections)+"</html>",encoding="utf-8")


if __name__=="__main__":
    main()
