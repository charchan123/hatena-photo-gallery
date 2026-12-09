"""Regenerate both revisions from immutable published inputs, without daily sync."""
from pathlib import Path
import contextlib
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
import types
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import requests
from bs4 import BeautifulSoup
import main
from comments_integration_protection import (
    CANDIDATE_BASE, COMMENT67_BASE, GUIDE_DISPLAY_BASE, GUIDE_ENRICHMENT_BASE,
    GUIDE_EXPANSION_BASE, GUIDE_105_FOLLOWUP_BASE, RESEARCH_COMMENT_COPY_BASE,
    assert_reviewed_source, GUIDE_V7_BASE, GUIDE_V7_BLOBS, GUIDE_EDITORIAL_BASE,
    GUIDE_EDITORIAL_GROUP2_BASE, GUIDE_EDITORIAL_GROUP3_BASE, GUIDE_EDITORIAL_GROUP4_BASE, GUIDE_EDITORIAL_GROUP5_BASE, GUIDE_EDITORIAL_GROUP6_BASE, GUIDE_EDITORIAL_GROUP7_BASE, GUIDE_EDITORIAL_GROUP8_BASE, GUIDE_EDITORIAL_GROUP9_BASE, GUIDE_EDITORIAL_GROUP10_BASE, GUIDE_EDITORIAL_GROUP11_BASE,
)
from best_shot_ui import generate_best_shot_pages
from detail_ui import build_detail_views
from guide_v7 import public_photos, render_guide, safety
from records_ui import build_observation_records, generate_records_page
from research_ui import generate_research_page
from season_ui import generate_season_page
from lightgallery_css_guard import verify_gallery_css

root = Path(sys.argv[1]).resolve()
root.mkdir(parents=True, exist_ok=True)
base = sys.argv[2] if len(sys.argv) > 2 else 'origin/main'
published = sys.argv[3] if len(sys.argv) > 3 else 'origin/gh-pages'
repo = Path(__file__).resolve().parents[2]
git = lambda *args: subprocess.check_output(['git', *args], cwd=repo)
with tarfile.open(fileobj=io.BytesIO(git('archive', published))) as archive:
    archive.extractall(root / 'published', filter='data')
portal = json.loads((root / 'published/portal-data.json').read_text())
records = build_observation_records(portal)
entries = [{'alt': o['gallery_name'], 'src': o['src']} for o in portal['observations']]
exif = {o['src']: dict((o.get('capture') or {}).get('camera') or {},
                       date=((o.get('capture') or {}).get('date') or '').replace('-', '/'))
        for o in portal['observations']}
# Preserve HTML-only cross-subject references from the published pages as well.
base_grouped = defaultdict(set)
for e in entries: base_grouped[e['alt']].add(e['src'])
overlays = {}
for p in (root / 'published').glob('*.html'):
    soup = BeautifulSoup(p.read_text(), 'html.parser')
    title = soup.select_one('.detail-hero h2')
    if title:
        extra = [a['href'] for a in soup.select('.gallery a.gallery-item[href]')
                 if a['href'] not in base_grouped[title.text]]
        if extra: overlays[title.text] = extra
views = build_detail_views(portal)
feature = main.validate_feature_production_state()
assert feature['mushroom_master'] == portal['reference_data']['mushroom_master']
manifest = json.loads((repo / 'audit/guide-image-refresh-20261102/artwork-manifest.json').read_text())
before = types.ModuleType('artwork_baseline_main')
before.__file__ = main.__file__
sys.modules[before.__name__] = before
exec(compile(git('show', f'{base}:main.py'), main.__file__, 'exec'), before.__dict__)
base_sha = git('rev-parse', base).decode().strip()
editorial_revision = base_sha in {GUIDE_EDITORIAL_BASE, GUIDE_EDITORIAL_GROUP2_BASE, GUIDE_EDITORIAL_GROUP3_BASE, GUIDE_EDITORIAL_GROUP4_BASE, GUIDE_EDITORIAL_GROUP5_BASE, GUIDE_EDITORIAL_GROUP6_BASE, GUIDE_EDITORIAL_GROUP7_BASE, GUIDE_EDITORIAL_GROUP8_BASE, GUIDE_EDITORIAL_GROUP9_BASE, GUIDE_EDITORIAL_GROUP10_BASE, GUIDE_EDITORIAL_GROUP11_BASE} and (repo / 'guide_editorial.py').is_file()
baseline_views = views
approved_guide_panels = {}
approved_gallery_sources = {}
if editorial_revision:
    import runpy
    editorial_group2 = base_sha == GUIDE_EDITORIAL_GROUP2_BASE
    editorial_group3 = base_sha == GUIDE_EDITORIAL_GROUP3_BASE
    editorial_group4 = base_sha == GUIDE_EDITORIAL_GROUP4_BASE
    editorial_group5 = base_sha == GUIDE_EDITORIAL_GROUP5_BASE
    editorial_group6 = base_sha == GUIDE_EDITORIAL_GROUP6_BASE
    editorial_group7 = base_sha == GUIDE_EDITORIAL_GROUP7_BASE
    editorial_group8 = base_sha == GUIDE_EDITORIAL_GROUP8_BASE
    editorial_group11 = base_sha == GUIDE_EDITORIAL_GROUP11_BASE
    editorial_group10 = base_sha == GUIDE_EDITORIAL_GROUP10_BASE
    editorial_group9 = base_sha == GUIDE_EDITORIAL_GROUP9_BASE
    editorial_tests = runpy.run_path(str(repo / ('tests/test_guide_editorial_group11.py' if editorial_group11
                                                 else 'tests/test_guide_editorial_group10.py' if editorial_group10
                                                 else 'tests/test_guide_editorial_group9.py' if editorial_group9
                                                 else 'tests/test_guide_editorial_group8.py' if editorial_group8
                                                 else 'tests/test_guide_editorial_group7.py' if editorial_group7
                                                 else 'tests/test_guide_editorial_group6.py' if editorial_group6
                                                 else 'tests/test_guide_editorial_group5.py' if editorial_group5
                                                 else 'tests/test_guide_editorial_group4.py' if editorial_group4
                                                 else 'tests/test_guide_editorial_group3.py' if editorial_group3
                                                 else 'tests/test_guide_editorial_group2.py' if editorial_group2
                                                 else 'tests/test_guide_editorial.py')))
    pinned_portal = json.loads(git('show', f'{editorial_tests["PUBLISHED"]}:portal-data.json'))
    editorial_tests['test_fixed_published_guide_models_and_html'](root, pinned_portal)
    if editorial_group2:
        editorial_tests['test_group2_ledger_retains_first_release']()
    if editorial_group11:
        editorial_tests['test_group11_ledger_retains_previous_releases']()
    if editorial_group10:
        editorial_tests['test_group10_ledger_retains_previous_releases']()
    if editorial_group9:
        editorial_tests['test_group9_ledger_retains_previous_releases']()
    if editorial_group8:
        editorial_tests['test_group8_ledger_retains_previous_releases']()
    if editorial_group7:
        editorial_tests['test_group7_ledger_retains_previous_releases']()
    if editorial_group6:
        editorial_tests['test_group6_ledger_retains_previous_releases']()
    if editorial_group5:
        editorial_tests['test_group5_ledger_retains_previous_releases']()
    if editorial_group4:
        editorial_tests['test_group4_ledger_retains_previous_releases']()
    if editorial_group3:
        editorial_tests['test_group3_ledger_retains_previous_releases']()
    original_tests = runpy.run_path(str(repo / 'tests/test_guide_editorial.py'))
    original_tests['test_reader_note_remains_outside_public_approval'](pinned_portal)
    for problem in ('classification', 'old_text', 'forbidden_field', 'missing_source',
                    'invalid_url', 'duplicate_source', 'pending', 'revised_after_approval'):
        original_tests['test_requires_review_on_stale_or_invalid_input'](problem, pinned_portal)
    baseline_views = editorial_tests['baseline_views'](portal, root)
    changed = {name for name in views if views[name] != baseline_views[name]}
    assert changed == editorial_tests['EDITS'].keys()
    for name in changed:
        # Use the same public observation order as the real gallery generator.
        photos = public_photos(baseline_views[name], [e['src'] for e in entries if e['alt'] == name])
        approved_guide_panels[main.safe_filename(name) + '.html'] = (
            render_guide(baseline_views[name], photos), render_guide(views[name], photos))
        # Poisonous guides also render the same verified source list in the
        # observation tab. Permit only the source list change, not warning text,
        # classification, photos or any other HTML.
        if ((editorial_group2 and name in {"ウスタケ", "カエンタケ"})
                or (editorial_group6 and name in {"ベニテングタケ", "ドクヤマドリ"})
                or (editorial_group8 and name == "ドクヤマドリ")):
            from copy import deepcopy
            original = baseline_views[name]
            candidate = views[name]
            assert original["food_safety_status"] == candidate["food_safety_status"] == "poisonous_confirmed"
            source_only = deepcopy(original)
            source_only["knowledge"]["sources"] = candidate["knowledge"]["sources"]
            old_safety = safety(original, gallery=True)
            new_safety = safety(source_only, gallery=True)
            assert old_safety and old_safety != new_safety
            assert new_safety == safety(candidate, gallery=True)
            approved_gallery_sources[main.safe_filename(name) + '.html'] = (old_safety, new_safety)
guide_v7_revision = base_sha == GUIDE_V7_BASE and (repo / 'guide_v7.py').is_file()
if guide_v7_revision:
    for filename, digest in GUIDE_V7_BLOBS.items():
        assert git('hash-object', filename).decode().strip() == digest, filename
for variant, module in [('before', before), ('after', main)]:
    out = root / variant
    shutil.copytree(root / 'published', out, dirs_exist_ok=True)
    module.OUTPUT_DIR = str(out)
    with contextlib.redirect_stdout(io.StringIO()):
        current_views = baseline_views if variant == "before" else views
        grouped = module.generate_gallery(entries, exif, detail_views=current_views, multi_subject_overlays=overlays)
        generate_season_page(portal, out, repo / 'assets', module.safe_filename)
        generate_records_page(portal, out, repo / 'assets')
        module._write_feature_page(portal, feature['feature_facets'], out, repo / 'assets', module.safe_filename)
        research = generate_research_page(portal, out, repo / 'assets')
        best = generate_best_shot_pages(portal, repo / 'data/best-shots.json', out, repo / 'assets')
        module.generate_index(grouped, exif, observation_records=records, feature_search_available=True,
                              research_summary=research, best_shot_summary=best, detail_views=current_views)
        module.generate_new_top(grouped, exif, observation_records=records, feature_search_available=True,
                                research_summary=research, best_shot_summary=best)
        module.generate_favorite_page(grouped)
    if variant == 'before':
        for asset in git('ls-tree', '-r', '--name-only', base, 'assets').decode().splitlines():
            if asset.endswith('.css'):
                (out / asset).write_bytes(git('show', f'{base}:{asset}'))
        for record in manifest['assets']:
            asset = 'assets/' + record['asset']
            # Preserve artwork already tracked by the comparison baseline.
            # Only the new date-versioned asset is absent from this baseline.
            if subprocess.run(['git', 'cat-file', '-e', f'{base}:{asset}'], cwd=repo,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
                (out / asset).unlink(missing_ok=True)
# Compare unrelated HTML byte-for-byte and cover intentional layout changes
# with retained-content checks against the same published inputs.
html_files = sorted((root / 'after').glob('*.html'))
assert html_files
exhibition = (repo / 'audit/best-shot-exhibition-20261121/files.json').is_file()


def retained_guide_data(soup):
    articles = []
    for item in soup.select('.subject-record-item'):
        link, title, date = item.select_one('a[href]'), item.select_one('.subject-record-title'), item.select_one('time')
        articles.append((link['href'] if link else None, title.get_text(), date.get_text()))
    return {
        'header': str(soup.select_one('.detail-hero')),
        'photos': [(a['href'], a['data-exthumbimage'], a.img['src'], a.img.get('alt'),
                    a.get('data-favorite-eligible'), bool(a.select_one('.thumb-fav')),
                    bool(a.select_one('.shared-subject-indicator')))
                   for a in soup.select('.gallery .gallery-item')],
        'articles': articles,
        'sources': {a['href'] for a in soup.select('.knowledge-sources a, #guide-view .research a, #guide-view .guide-safety a')},
        'warning': {p.get_text() for p in soup.select('.knowledge-warning')},
        'pending': str(soup.select_one('.knowledge-pending')),
        'footer': str(soup.select_one('footer')),
    }


def retained_best_shot_data(path):
    soup = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
    cards = []
    for card in soup.select('.best-shot-card'):
        photo = card.select_one('a.best-shot-photo')
        image = photo.select_one('img')
        article = card.select_one('a.best-shot-article')
        assert photo and image and card.select_one('h3')
        cards.append({
            'id': card['data-selection-id'],
            'image': (photo['href'], image['src'], image['alt']),
            'caption': BeautifulSoup(photo.get('data-sub-html', ''), 'html.parser').get_text(),
            'name': card.select_one('h3').get_text(),
            'meta': [n.get_text() for n in card.select('.best-shot-meta')],
            'comment': card.select_one('.best-shot-comment').get_text(),
            'article': (article['href'], article.get('title'), article.get_text()) if article else None,
            'badge': bool(card.select_one('.best-shot-badge'))
        })
    return {
        'cards': cards,
        'annual': [x['data-selection-id'] for x in soup.select('.annual-best .best-shot-card')],
        'months': [(section.select_one('h2').get_text().split('月')[0] + '月',
                    [x['data-selection-id'] for x in section.select('.best-shot-card')])
                   for section in soup.select('.best-shot-month')],
        'archives': [(a.get('href'), a.get_text()) for a in soup.select('.best-shots-archive a')]
    }
# Only these exact approved reader-facing strings may differ. The generated
# source, photography, URLs, attributes and markup must otherwise be byte-equal
# to the immutable baseline after accounting for the reviewed copy edit.
# This baseline already generates the approved portal copy. Compare it verbatim.
CURRENT_GUIDE_BASE = '69b73ec7f2b0df0a151464351dba92e441511e49'
approved_page_copy = [
    ('このブログで出会った写真と、確認できた図鑑情報をまとめています。',
     '撮影したキノコの写真と、資料をもとに調べた情報をまとめています。'),
    ('名前や五十音順から、ブログで出会ったキノコを探せます。',
     'ブログに登場したキノコを、名前や五十音順から探せます。'),
    ('名前が分かるときは検索、分からないときは五十音からたどれます。',
     '名前を入力して検索するか、五十音順の一覧から探せます。'),
    ('撮影時期や見た目の特徴など、別の手がかりから探せます。',
     '季節や特徴など、名前以外の方法でもキノコを探せます。調査中のキノコやベストショットも掲載しています。'),
    ('写真の撮影月から探せます', '撮影した月からキノコを探せます。'),
    ('資料に記載された見た目の特徴から探す', 'キノコを見た目の特徴から探せます。'),
    ('気になった写真を★で保存して、あとからまとめて見返せます。',
     '★をつけた写真を、撮影時期ごとにまとめています。'),
    ('気になった写真を★で保存して、あとから季節ごとに見返せます。',
     '★をつけた写真を、撮影時期ごとにまとめています。'),
    ('観察中の写真', '気になったキノコ'),
    ('まだ、ここは静かです。', '★をつけた写真はまだありません'),
    ('気になった写真に ★ をつけると、少しずつ並びはじめます。',
     '気になった写真に★をつけると、ここに表示されます。'),
    ('キノコ探索のブログ記事を、新しい順に紹介します。',
     'キノコ探索の記事を、新しい順に並べています。'),
    ('<span>図鑑を見る</span>', '<span>キノコの名前から探す</span>'),
    ('<small>名前、五十音順から探す</small>', '<small></small>'),
    ('名前がわかる場合は', '名前から探したい場合は'),
    ('図鑑から名前や五十音順で探せます。',
     '名前を検索したり、五十音順の一覧から探せます。'),
    ('<small>撮影された季節からたどる</small>', '<small></small>'),
    ('撮影した時期がわかる場合は', '季節ごとに写真を見たいときは'),
    ('季節から候補をたどれます。',
     'このブログで撮影したキノコを、季節ごとにまとめています。'),
    ('正体を調べているキノコを見る', '正体不明のキノコの写真を見る'),
    ('とっておきの一枚を集めた写真館', 'お気に入りのキノコ写真を集めました'),
    # Approved 2026-11-23 follow-up, comparing against merged PR #164.
    ('<span>キノコの名前から探す</span></strong><small></small>',
     '<span>図鑑を見る</span></strong><small>キノコの名前から探す</small>'),
    ('<span>季節から探す</span></strong><small></small>',
     '<span>季節から探す</span></strong><small>季節ごとに写真を見る</small>'),
    ('季節ごとに写真を見たいときは', '季節ごとに写真を見たい場合は'),
]
for p in html_files:
    baseline = root / 'before' / p.name
    if guide_v7_revision and p.name in {main.safe_filename(name) + '.html' for name in grouped}:
        old = BeautifulSoup(baseline.read_text(encoding='utf-8'), 'html.parser')
        new_guide = BeautifulSoup(p.read_text(encoding='utf-8'), 'html.parser')
        old_data, new_data = retained_guide_data(old), retained_guide_data(new_guide)
        for field in old_data:
            assert old_data[field] == new_data[field], (p.name, field)
        assert not new_guide.select('.notes-flat'), p.name
        assert bool(old.select_one('.knowledge-panel')) == bool(new_guide.select_one('#tab-guide')), p.name
        if new_guide.select_one('[data-food-safety="poisonous_confirmed"]'):
            assert new_guide.select_one('#guide-view .warning-inline'), p.name
            assert new_guide.select_one('#gallery-view .warning-inline'), p.name
    elif exhibition and (p.name == 'best-shots.html' or
                       p.name.startswith('best-shots-') and p.name.endswith('.html')):
        assert retained_best_shot_data(p) == retained_best_shot_data(baseline), p.name
        if p.name.startswith('best-shots-'):
            year = p.stem.removeprefix('best-shots-')
            assert (f'{year}年に撮影したキノコの中から、ベストショットを月ごとにまとめています。'
                    in p.read_text(encoding='utf-8')), p.name
    else:
        normalized = baseline.read_text(encoding='utf-8')
        # For the CSS-only PR #166, the base already contains all PR #164/#165
        # wording. Comparing its generated HTML byte-for-byte is stricter than
        # reapplying historical substitutions that would corrupt the baseline.
        # A link-only taxonomy update leaves the generated HTML byte-for-byte
        # unchanged when using the immutable published portal-data fixture.
        # The exact four source links are separately validated below.
        css_only_baselines = {'2af083e7ddf47eb8e374f38b2244e2f71a1729ed', '8971cbb5b9250733270853be50de48a6eec2de9c',
                              '7da1d3e27d351b18ca8c6bc0f25bb3d73f7f7cf3',
                              'f41901f452ef0046d8012355236c0dff82e587dc',
                              'a580a7dd9913645efc290cd9235ea7f994386b8b',
                              '3af0f671a610224c32e61fc1836d895d80c35409',
                              'b01b0cbe66afc2ab30bc4ca08d8c9f845fcb868f',
                              '7b7f27fd2acc46f92d672320ac680fad4bb237a0',
                              'ee64c84509c1115252000a9828fa207c2095cb9b',
                              '2ff647f08f488bb439a6d601ec38efd55924a783',
                               '019b734725471dba35641b188b30eb0d12e384de',
                               '8de52dfcc1c4d5756ea6e7a87b4fc150df2cdb1f',
                               '27be968fb371d6e7f0a552abe860ec203af04954',
                               'a27c4e9b3f3b11538c93e4162d383e7a902d5b4e',
                               'e4209e784440e13ed6c97adbf62ded256447a108', GUIDE_DISPLAY_BASE, GUIDE_ENRICHMENT_BASE, GUIDE_EXPANSION_BASE, CURRENT_GUIDE_BASE,
                               GUIDE_105_FOLLOWUP_BASE, CANDIDATE_BASE, COMMENT67_BASE, RESEARCH_COMMENT_COPY_BASE, GUIDE_EDITORIAL_BASE, GUIDE_EDITORIAL_GROUP2_BASE, GUIDE_EDITORIAL_GROUP3_BASE, GUIDE_EDITORIAL_GROUP4_BASE, GUIDE_EDITORIAL_GROUP5_BASE, GUIDE_EDITORIAL_GROUP6_BASE, GUIDE_EDITORIAL_GROUP7_BASE, GUIDE_EDITORIAL_GROUP8_BASE, GUIDE_EDITORIAL_GROUP9_BASE, GUIDE_EDITORIAL_GROUP10_BASE, GUIDE_EDITORIAL_GROUP11_BASE}
        if base_sha not in css_only_baselines and not guide_v7_revision:
            for original, approved in approved_page_copy:
                normalized = normalized.replace(original, approved)
        # Approved 2026-11-23 shared-photo prose is the only main.py HTML
        # difference from the immutable PR #168 baseline.
        if git('rev-parse', base).decode().strip() == 'f41901f452ef0046d8012355236c0dff82e587dc':
            old_shared = ('「複数種が写る写真」は元記事の記載に基づく参照表示です。'
                          '図鑑トップ・観察記録の登録件数には加算しません。未登録の参照写真にはお気に入りの星を表示しません。')
            new_shared = ('1枚の写真に複数の種類が写っている場合は、元の記事の記載をもとに、'
                          'それぞれの図鑑ページにも写真を掲載しています。'
                          'こうした写真は図鑑トップや観察記録の登録件数には含めず、'
                          '未登録の写真にはお気に入りの星も表示していません。')
            normalized = normalized.replace(old_shared, new_shared)
        if git('rev-parse', base).decode().strip() == 'a580a7dd9913645efc290cd9235ea7f994386b8b':
            # Review only exact changes in the source-specific knowledge note.
            # Preserve the warning, source links, images and every other HTML byte.
            import re
            shiitake_previous = (
                '食用可否の自己判断には使用しない。'
                '毒性の記録がないことは安全を意味しない。 '
                '農林水産省が食用きのこと明記した利用記録。'
                '野生個体の判定には使用しない。'
            )
            shiitake_approved = (
                '農林水産省の資料では、シイタケを食用のキノコとして紹介しています。'
                'ただし、この情報だけで野生のキノコの種類や安全性を判断することはできません。'
            )

            def approved_food_note_display(match):
                note = match.group(1)
                if note == shiitake_previous:
                    note = shiitake_approved
                else:
                    note = note.replace('食用可否の自己判断には使用しない。', '')
                    note = note.replace('毒性の記録がないことは安全を意味しない。', '')
                    note = ' '.join(note.split())
                return f'<div class="knowledge-note">{note}</div>' if note else ''

            normalized = re.sub(
                r'<div class="knowledge-note">([^<]*)</div>',
                approved_food_note_display, normalized
            )
        if p.name in approved_guide_panels:
            old_panel, new_panel = approved_guide_panels[p.name]
            assert normalized.count(old_panel) == 1, p.name
            normalized = normalized.replace(old_panel, new_panel, 1)
        if p.name in approved_gallery_sources:
            old_safety, new_safety = approved_gallery_sources[p.name]
            assert normalized.count(old_safety) == 1, p.name
            normalized = normalized.replace(old_safety, new_safety, 1)
        # Historical before/after generators receive the same freshly built detail
        # views from the pinned source module. Unlike historical main.py copy
        # edits, knowledge prose already matches on both sides. Any further
        # normalization would hide a real regression or introduce false diffs.
        actual = p.read_text(encoding='utf-8')
        if normalized != actual:
            from difflib import unified_diff
            report = ''.join(list(unified_diff(normalized.splitlines(True),
                                               actual.splitlines(True),
                                               fromfile='approved-copy-baseline',
                                               tofile='actual'))[:35])
            raise AssertionError(f'{p.name}: unapproved HTML difference:\\n{report}')
old = set(manifest['replacements'])
new = {a['asset'] for a in manifest['assets']}
remaining = []
for p in (root / 'after').rglob('*'):
    if p.suffix in ('.html', '.css', '.js', '.json'):
        content = p.read_text()
        remaining.extend((str(p.relative_to(root / 'after')), name) for name in old if name in content)
assert not remaining, remaining
coverage = {}
for p in html_files:
    soup = BeautifulSoup(p.read_text(), 'html.parser')
    names = set()
    for link in soup.select('link[rel=stylesheet][href]'):
        css = root / 'after' / link['href']
        if css.is_file(): names.update(name for name in new if name in css.read_text())
    if names: coverage[p.name] = sorted(names)
assert len(coverage) > 300
for asset in new:
    assert any(asset in names for names in coverage.values()), asset
changed_styles = set(manifest['css_non_artwork_sha256'])
protected = [p for p in git('ls-tree','-rz','--name-only',base).decode().split('\0') if p and
             p != 'main.py' and p not in changed_styles and
             not p.startswith(('.github/','audit/','tests/','docs/','tools/'))]
# This artwork-only audit also runs against the approved copy/UI PR.
# The comments/worker and all unrelated sources retain their original strict
# review gates. Only the seven exact reviewed Git blobs below may deviate.
approved_copy_source_blobs = {
    'best_shot_ui.py': '96b7569629bc524a055371fb096fc710065cee4a',
    'detail_ui.py': '85e630501fd622aaafd4a634944498600581f42c',
    'feature_ui.py': 'b7d14185b59a3bb1aae7d90565076726b2ae57cd',
    'records_ui.py': 'cfc82d0a8d22245bfec4cbe66a10de259e3a53c4',
    'research_ui.py': '0eae86e8d2b484b0cb0280cb883796449791cf6b',
    'season_ui.py': '2b5c6465557cb25873ef8b98360a8df2ce30098a',
    'assets/research-comments.js': 'e770b36cadf9ec4f640821d2eb6f4bbb2898a5fe',
}
assert set(approved_copy_source_blobs) <= set(protected)
hashes = {}
gallery_viewer_rules_added = False
for p in protected:
    before_bytes = git('show', f'{base}:{p}')
    after_bytes = (repo / p).read_bytes()
    if (p in approved_copy_source_blobs and not guide_v7_revision
            and git('rev-parse', base).decode().strip() not in {GUIDE_DISPLAY_BASE, GUIDE_ENRICHMENT_BASE, GUIDE_EXPANSION_BASE, CURRENT_GUIDE_BASE,
                               GUIDE_105_FOLLOWUP_BASE, CANDIDATE_BASE, COMMENT67_BASE, RESEARCH_COMMENT_COPY_BASE, GUIDE_EDITORIAL_BASE, GUIDE_EDITORIAL_GROUP2_BASE, GUIDE_EDITORIAL_GROUP3_BASE, GUIDE_EDITORIAL_GROUP4_BASE, GUIDE_EDITORIAL_GROUP5_BASE, GUIDE_EDITORIAL_GROUP6_BASE, GUIDE_EDITORIAL_GROUP7_BASE, GUIDE_EDITORIAL_GROUP8_BASE, GUIDE_EDITORIAL_GROUP9_BASE, GUIDE_EDITORIAL_GROUP10_BASE, GUIDE_EDITORIAL_GROUP11_BASE}):
        # PR #164 is now the comparison base, so these approved bytes can
        # legitimately match the previous revision. The exact Git blob stays pinned.
        expected_blob = (
            'c731a249807f30e473ae3a1d74ed31163bd20dca'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == 'e4209e784440e13ed6c97adbf62ded256447a108'
            else             'ac815d2705eefac0fdb8e93e785969ccd12f7261'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == 'a27c4e9b3f3b11538c93e4162d383e7a902d5b4e'
            else             '09c09d37d658a95bb4b39aaa5a682217b300200b'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == '27be968fb371d6e7f0a552abe860ec203af04954'
            else             '2b856a1190264c6ba2077f3fbff1c8b817a0f27b'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == '8de52dfcc1c4d5756ea6e7a87b4fc150df2cdb1f'
            else             '4706e139648691fa163f6b2282944bd7f858c8b2'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == '019b734725471dba35641b188b30eb0d12e384de'
            else             '7c7fa7c2aa44d0e75136b7c62baa6281b44572b4'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == '2ff647f08f488bb439a6d601ec38efd55924a783'
            else '00642a105bc74a1229d82838b1b7acc4f0d5344b'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == 'ee64c84509c1115252000a9828fa207c2095cb9b'
            else '216984bd6d0c017bb21e6c3874765a5b9397af6b'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == '7b7f27fd2acc46f92d672320ac680fad4bb237a0'
            else 'd58b5f5bc09d2820c908eb57e89fb3aed03299c7'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == 'b01b0cbe66afc2ab30bc4ca08d8c9f845fcb868f'
            else 'bac9e7d01f4575fe70a8f3b491def105e9af805e'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == '3af0f671a610224c32e61fc1836d895d80c35409'
            else '3fe6f66947dfe1d83a99fc7fcca2179e0c606a6e'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == 'a580a7dd9913645efc290cd9235ea7f994386b8b'
            else 'df4751111a023756bf05c0d59b5df748c5326fe8'
            if p == 'detail_ui.py' and git('rev-parse', base).decode().strip() == 'f41901f452ef0046d8012355236c0dff82e587dc'
            else approved_copy_source_blobs[p]
        )
        assert git('rev-parse', f'HEAD:{p}').decode().strip() == expected_blob, p
    elif p == 'assets/gallery.css':
        gallery_viewer_rules_added = verify_gallery_css(before_bytes, after_bytes)
    else:
        assert_reviewed_source(base, p, after_bytes)
    hashes[p] = hashlib.sha256(before_bytes).hexdigest()
for p in ('portal-data.json','article-sync-snapshot.json'):
    assert (root/'published'/p).read_bytes() == (root/'after'/p).read_bytes(), p
comment_manifest = 'research-comment-cases.json'
if git('rev-parse', base).decode().strip() == COMMENT67_BASE:
    # Keep the immutable before/after visual comparison separate from the
    # single reviewed digest transition in the generated manifest.
    subprocess.run([sys.executable, str(repo/'audit/research-comment-case-67-20261129/verify.py'),
                    str(root/'case-67-review')], cwd=repo, check=True)
    assert (root/'case-67-review'/comment_manifest).read_bytes() == (root/'after'/comment_manifest).read_bytes()
else:
    assert (root/'published'/comment_manifest).read_bytes() == (root/'after'/comment_manifest).read_bytes()
config = json.loads((root/'after/research-comments-config.json').read_text())
assert config == json.loads((repo/'comments/public-config.json').read_bytes())
assert json.loads((root/'published/research-comments-config.json').read_bytes()) in (
    json.loads(git('show', f'{base}:comments/public-config.json')), config)
(root/'screenshots').mkdir(exist_ok=True)
(root/'vendor').mkdir(exist_ok=True)
for p in (repo/'lightgallery').rglob('*'):
    if p.is_file(): shutil.copy2(p, root/'vendor'/p.name)
r=requests.get('https://unpkg.com/imagesloaded@5/imagesloaded.pkgd.min.js',timeout=30)
r.raise_for_status();assert len(r.content)>1000
(root/'vendor/imagesloaded.pkgd.min.js').write_bytes(r.content)
result = {'base_main':git('rev-parse',base).decode().strip(), 'published':git('rev-parse',published).decode().strip(),
          'generated_html_count':len(html_files),'identical_html_before_after': not exhibition and not guide_v7_revision and not editorial_revision,
          'best_shot_curated_data_identical': True, 'non_best_shot_html_identical': not guide_v7_revision and not editorial_revision,
          'independent_editorial_guide_changes': sorted(approved_guide_panels),
          'guide_v7_retained_content_checked': guide_v7_revision, 'old_display_references':remaining,
          'pages_with_new_artwork':len(coverage),'coverage':coverage,'protected_source_files':len(protected),
          'gallery_viewer_rules_added':gallery_viewer_rules_added,
          'protected_sha256':hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest(),
          'published_portal_sha256':hashlib.sha256((root/'after/portal-data.json').read_bytes()).hexdigest(),
          'counts':{'photos':len(portal['observations']),'best_shots':best['entry_count'],'research':research['case_count'],
                    'notices':len(json.loads((repo/'data/update-notices.json').read_text())['events']),
                    'master':len(portal['reference_data']['mushroom_master']['entries']),
                    'sources':len(portal['reference_data']['sources']['sources'])}}
(root/'artwork-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
(root/'reference-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='coverage'},ensure_ascii=False))
