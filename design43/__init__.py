"""Final presentation stage. Uses only current public output, never authoring data."""
from html import escape
import json
from pathlib import Path
import re
from shutil import copyfile
from bs4 import BeautifulSoup

HERE = Path(__file__).parent
BLOG = "https://exsudoporus-ruber.hatenablog.jp"
PAGES = "https://charchan123.github.io/hatena-photo-gallery/"
DIARY = BLOG + "/archive/category/キノコ探索日記"
NAV = (("diary", "探索日記", DIARY), ("guide", "キノコ図鑑", "index.html"),
       ("best", "Best Shot", "best-shots.html"), ("lab", "不明キノコ研究室", "research.html"))
PATHS = {
    "diary": "M4 4h12v5M4 4v16h9M8 4v16M12 16l1-4 7-8 2 2-7 9z",
    "guide": "M2 12a10 9 0 0 1 20 0zM10 12l-1 8q3 2 6 0l-1-8",
    "best": "M2 7h5l2-3h6l2 3h5v13H2zM16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0",
    "lab": "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6M7 10q3-5 6 0M10 9v3",
    "find": "M16 10a6.5 6.5 0 1 1-13 0 6.5 6.5 0 1 1 13 0M14 15l6 6",
    "menu": "M2 5h20M2 12h20M2 19h20",
}


def icon(key):
    return (f'<svg class="k-icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" '
            f'stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" '
            f'stroke-width="1.65"><path d="{PATHS[key]}"/></svg>')


def header(cover, active="", counts=None, host=False):
    base = PAGES if host else ""
    home = BLOG + "/" if host else "new-top.html"
    links = []
    for i, (key, title, url) in enumerate(NAV):
        current = ' aria-current="page"' if key == active else ''
        count = f'<small>{counts[i]}</small>' if counts else ''
        dest = f'target="_top" href="{url}"' if i == 0 else f'href="{base}{url}"'
        links.append(f'<a {dest}{current}>{icon(key)}{title}{count}</a>')
    pic = f'<img src="{escape(cover)}" alt="" fetchpriority="high">' if cover else ''
    return f"""<header class="k-head">
<div class="k-tools">
<details class="k-search" open><summary aria-label="ブログ内検索">{icon('find')}</summary>
<form role="search" action="{BLOG}/search" target="_top" method="get"><input type="search" name="q" placeholder="ブログ内検索" aria-label="ブログ内検索" required><button aria-label="検索">{icon('find')}</button></form></details>
<details class="k-menu"><summary>{icon('menu')}メニュー</summary>
<nav aria-label="メニュー"><a href="{home}">キノコと田舎遊び</a><a href="{base}favorite.html">観察ノート</a>
<a href="{base}records.html">観察記録</a><a href="{base}season.html">季節から探す</a><a href="{base}features.html">特徴から探す</a>
<a target="_top" href="{BLOG}/archive">記事一覧</a><a target="_top" href="{BLOG}/entry/2025/03/22/032440">自己紹介</a><a target="_top" href="{BLOG}/archive/category/日常の記録">日常の記録</a><a target="_top" href="{BLOG}/entry/links">リンク集</a></nav></details>
</div>
<a href="{home}" class="k-banner">{pic}<span>キノコと田舎遊び</span></a>
<nav class="k-nav" aria-label="主要コンテンツ">{''.join(links)}</nav></header>"""


def current_photos(root, data):
    ids = json.loads((HERE / "picks.json").read_text())
    photos = {o['observation_id']: o['src'] for o in data['observations']}
    def sources(pattern, selector):
        return {a['href'] for f in root.glob(pattern)
                for a in BeautifulSoup(f.read_text(encoding='utf8'), 'lxml').select(selector)}
    eligible = {'cover': sources('best-shots-*.html', '.annual-best .best-shot-photo'),
                'best': sources('best-shots*.html', '.best-shot-photo'),
                'lab': sources('research.html', '#research-open-cases .research-photo')}
    # Always take the first configured ID. Never silently substitute another photo.
    return {k: src if src and src in eligible.get(k, {src}) and
            src.startswith('https://cdn-ak.f.st-hatena.com/images/fotolife/') else ''
            for k, choices in ids.items() for src in [photos.get(choices[0]) if choices else None]}


def decorate(out):
    root = Path(out)
    if not (root/'portal-data.json').is_file() or not (root/'new-top.html').is_file():
        return
    data = json.loads((root/'portal-data.json').read_text(encoding='utf8'))
    pics = current_photos(root, data)
    assets = root/'assets'
    assets.mkdir(exist_ok=True)
    for name in ('forest.css', 'forest.js'):
        copyfile(HERE/name, assets/name)
    years = sorted((p.stem[-4:] for p in root.glob('best-shots-????.html')
                    if p.stem[-4:].isdigit()), reverse=True)
    for f in root.glob('*.html'):
        src = f.read_text(encoding='utf8')
        if 'data-k43' in src or '<main ' not in src:
            continue
        active = {'new-top':'', 'research':'lab', 'records':'diary'}.get(f.stem,'guide')
        if f.stem.startswith('best-shots'):
            active = 'best'
        counts = None
        if f.stem == 'new-top':
            src, counts = cover_page(src, pics)
        if f.stem == 'index':
            src = src.replace('class="guide-search-feedback"', 'class="guide-search-feedback section" aria-live="polite"')
            src = re.sub(r'<h2 id="guide-find-title">キノコを探す</h2>\s*'
                         r'<p>名前を入力して検索するか、五十音順の一覧から探せます。</p>', '', src)
            src = src.replace('aria-labelledby="guide-find-title"', 'id="guide-find-title" aria-labelledby="guide-title"')
            for way, key in [('season','season'),('features','features'),('research','lab'),('best','best')]:
                if pics[key]:
                    src = re.sub(f'(<a class="guide-way guide-way--{way}"[^>]*>)',
                                 lambda m:m[1]+f'<img loading="lazy" alt="" src="{escape(pics[key])}">',src)
        if active == 'best':
            archive = ''.join(f'<a href="best-shots-{y}.html"'
                              + (' aria-current="page"' if f.stem.endswith(y) else '')
                              + f'>{y}年</a>' for y in years)
            src = src.replace('<section class="best-shots-content">',
                              f'<nav class="k-years" aria-label="年度別">{archive}</nav><section class="best-shots-content">')
        src = re.sub(r'<link rel="stylesheet" href="assets/(?:portal|guide|aiuo|best-shots|records)\.css">', '', src)
        src = src.replace('</head>', '<link data-k43 rel="stylesheet" href="assets/forest.css">\n'
                          '<script defer src="assets/forest.js"></script></head>', 1)
        src = re.sub(r'<main [^>]+>', lambda m:m[0]+header(pics['cover'],active,counts),src,count=1)
        src = src.replace('<body class="','<body class="k43 ',1)
        f.write_text(src,encoding='utf8')


def cover_page(src, pics):
    counts = [re.search(r'\(([0-9]+'+unit+r')\)',src) for unit in ('記事','種','枚','件')]
    counts = [(m[1] if m else '') for m in counts]
    links = []
    for i,(key,title,url) in enumerate(NAV[1:],1):
        if f'href="{url}"' not in src:
            continue
        photo = f'<img src="{escape(pics[key])}" alt="" loading="lazy">' if pics[key] else ''
        links.append(f'<a href="{url}">{photo}<b>{icon(key)}{title}</b><small>{counts[i]}</small><span>→</span></a>')
    section = '<nav class="k-doors" aria-label="特集">'+''.join(links)+'</nav>'
    src = src.replace('<section class="portal-explore"',section+'<details class="k-directory">'
                      '<summary>キノコを探す</summary><section class="portal-explore"',1)
    src = src.replace('<footer class="portal-about"', '</details><footer class="portal-about"',1)
    src = src.replace('?width=500"', '"',1).replace('loading="lazy"', 'loading="eager"',1)
    anchor = re.search(r'<a class="record-preview-heading [^>]+>',src)
    if anchor:
        read = re.sub(r'class="[^"]+"','class="k-read record-external-link"',anchor[0])+'記事を読む　→</a>'
        src = src.replace('</div></article>', read+'</div></article>',1)
    return src,counts
