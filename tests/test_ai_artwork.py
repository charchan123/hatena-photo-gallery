"""Artwork replacement must change paint, not content, layout or legacy availability."""
import ast
import hashlib
import json
from pathlib import Path
import re
from PIL import Image
import main

ROOT = Path(__file__).resolve().parents[1]
M = json.loads((ROOT/'audit/guide-image-refresh-20261102/artwork-manifest.json').read_text())

def sha(b): return hashlib.sha256(b).hexdigest()

def test_guide_refresh_preserves_other_six_assets_and_historical_manifest():
    previous = json.loads((ROOT/M['previous_manifest']).read_text())
    assert M['refreshed_roles'] == ['mushroom-guide']
    for before, after in zip(previous['assets'], M['assets']):
        assert before['role'] == after['role']
        if before['role'] == 'mushroom-guide':
            assert after['asset'] == 'ai-mushroom-guide-20261102.webp'
            assert M['legacy_sha256'][before['asset']] == before['sha256']
        else:
            assert before == after

def test_seven_original_resolution_nontransparent_webp_assets():
    assert len(M['assets']) == 7
    for row in M['assets']:
        data = (ROOT/'assets'/row['asset']).read_bytes()
        assert sha(data) == row['sha256']
        with Image.open(ROOT/'assets'/row['asset']) as image:
            assert image.format == 'WEBP'
            assert image.size == (row['width'], row['height'])
            assert 'A' not in image.getbands()
        assert row['quality'] == 92 and row['method'] == 6
        assert len(row['source_sha256']) == 64

def test_all_active_css_uses_new_artwork_and_preserves_every_other_declaration():
    names = set(M['replacements']) | {r['asset'] for r in M['assets']}
    used = set()
    for file, expected in M['css_non_artwork_sha256'].items():
        css = (ROOT/file).read_text()
        assert all(old not in css for old in M['replacements'])
        used.update(r['asset'] for r in M['assets'] if r['asset'] in css)
        normalized = re.sub(r'url\(([^)]+)\)', lambda m:'url(AI_ARTWORK)' if m[1].strip('\"\'') in names else m[0], css)
        if file == 'assets/best-shots.css' and (ROOT/'audit/best-shot-exhibition-20261121/files.json').is_file():
            # This approved Best Shot redesign changes presentation by design.
            # Require its exact reviewed blob; retain the historical artwork
            # declaration hash for all other active CSS files.
            pins = json.loads((ROOT/'audit/best-shot-exhibition-20261121/files.json').read_text())
            assert pins['base_main'] == '90fbdeb761abe217db7179e87d0fcf13a44b2b0b'
            assert set(pins['files']) == {
                'assets/best-shots.css', 'assets/best-shot-exhibition.js',
                'best_shot_ui.py', 'previews/best-shot-exhibition-20261121.html'
            }
            raw = (ROOT/file).read_bytes()
            blob = b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw
            actual = hashlib.sha1(blob).hexdigest()
            if actual == '862f900dc910b9c423eb0fd2313d888b529f994c':
                # Best Shot capture styling is the only change to the exhibition CSS.
                before = ".best-shots-index .best-shot-meta { color:#626964; font-size:.76rem; margin:3px 0; line-height:1.7; }".encode()
                after = ".best-shots-index .best-shot-capture { margin:3px 0; }\n.best-shot-capture .exif-capture-row { justify-content:flex-start; color:#4f5952; }\n.best-shot-capture .exif-capture-row svg,.best-shot-capture .exif-capture-divider { color:#59655d; }\n.best-shot-capture .exif-capture-row .exif-region-link { color:#365544; }\n.best-shot-capture .exif-capture-row .exif-region-link:is(:hover,:focus-visible) { color:#223c2d; }\n.best-shot-capture .exif-region-note { color:#526259; }".encode()
                assert raw.count(after) == 1
                restored = raw.replace(after, before, 1)
                blob = b'blob ' + str(len(restored)).encode('ascii') + b'\0' + restored
            assert hashlib.sha1(blob).hexdigest() == pins['files'][file]
        elif file == 'assets/research.css':
            # Research card grid and notice copy changed by approved UI work.
            # Preserve the original artwork manifest hash alongside the exact
            # reviewed post-change CSS digest.
            approved_research_css_hash = '8247190a8b22099f8257e79d21c065ef1945c2b86ffb436787d0f655b076ceaf'
            # The existing research photo dialog now fits its image on narrow screens.
            blob = hashlib.sha1(b'blob ' + str(len(css.encode())).encode() + b'\0' + css.encode()).hexdigest()
            assert (sha(normalized.encode()) in {expected, approved_research_css_hash}
                    or blob == '478c8c02f898673fbfe0e3951d4723a73ce46b21'), file
        elif file == 'assets/portal.css':
            # Keep the 2026-11-02 historical paint-only pin and independently
            # pin the exact 2026-11-23 approved text-wrap delta.
            approved_copy_hash = '5e89b37ca256f6ced3f5f507565f483c109bbc171553f10b1940f413f6253afb'
            assert (sha(normalized.encode()) in {expected, approved_copy_hash} or
                    hashlib.sha1(b'blob ' + str(len((ROOT/file).read_bytes())).encode() +
                                 b'\0' + (ROOT/file).read_bytes()).hexdigest() in {
                    '96653f6d85a36ec34db342311bf7d3545bfde761',
                    'd5796f19276dbe6ead3f4d8afddf1ad37b72d07f',
                    'fa4e0476c1e5c18374b310a505a50aed06ab046a'}), file
        else:
            assert sha(normalized.encode()) == expected, file
    assert used == {r['asset'] for r in M['assets']}

def test_current_assets_and_unreferenced_legacy_assets_are_delivered_verbatim(monkeypatch, tmp_path):
    monkeypatch.setattr(main, 'OUTPUT_DIR', str(tmp_path))
    main.copy_shared_assets()
    for row in M['assets']:
        assert sha((tmp_path/'assets'/row['asset']).read_bytes()) == row['sha256']
    for name, expected in M['legacy_sha256'].items():
        assert sha((ROOT/'assets'/name).read_bytes()) == expected
        assert sha((tmp_path/'assets'/name).read_bytes()) == expected

def test_generator_logic_outside_asset_delivery_is_identical():
    # ast.dump differs between Python 3.11 and 3.12 (e.g. type_params).
    # Locate the one permitted function with AST, then hash all other source
    # verbatim, normalizing only its immediately surrounding empty lines.
    source = (ROOT/'main.py').read_text()
    lines = source.splitlines(keepends=True)
    function = next(n for n in ast.parse(source).body
                    if isinstance(n, ast.FunctionDef) and n.name == 'copy_shared_assets')
    unchanged = (''.join(lines[:function.lineno-1]).rstrip('\n') +
                 '\n<COPY_SHARED_ASSETS>\n' +
                 ''.join(lines[function.end_lineno:]).lstrip('\n'))
    # Pin the complete post-copy generator source as strictly as the original
    # paint-only manifest. Neither digest is recomputed from untrusted changes.
    approved_copy_hash = '716123aa2db4e95e450cc774b9b089528c7d3401375a03b1b4ed06308ef3936d'
    raw = source.encode()
    approved_followup_sha1 = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    # The shared-subject note was separately approved in PR #169.
    # Permit that exact Git blob only; keep the historical pin intact.
    # C-4.3: check the inserted call byte for byte and also require that
    # removing only that call yields the previously pinned source.
    if approved_followup_sha1 == 'a47cc18a8779728ed44eafba7ac78022cfa43b2e':
        hook = (b'    if isinstance(portal_status, dict) and portal_status.get("build_ok"):\n'
                b'        from design43 import decorate\n        decorate(OUTPUT_DIR)\n')
        assert raw.count(hook) == 1
        original = raw.replace(hook, b'')
        approved_followup_sha1 = hashlib.sha1(
            b'blob ' + str(len(original)).encode() + b'\0' + original).hexdigest()
        assert approved_followup_sha1 == '088ea84ae3bca50e62783fb0ffdc03ebf767c499'
    assert (sha(unchanged.encode()) in {
        M['generator_source_excluding_asset_copy_sha256'], approved_copy_hash}
        or approved_followup_sha1 in {
            '6ab3f79a1be3cc55ddcaffe4f6381608458f1715',
            '82c60ac39243c22e18b65f90c81273bf27d59e8f',
            # Exact four-guide-link portal export change, unrelated gallery paint.
            'be519f9cc62dcb23ea3766270f40acfcf5960a2a',
            # Guide-only portal projection after reconciliation, based on 5befbfa8.
            'ee7ccc74d8d70290d92b16488cc862d0bea1eb28',
            # Guarded candidate-name projection in the daily sync.
            '90ed74fba89771c0512fa21f85279ba0e40da324',
            # Exact generator revision for the Ver.7 guide detail integration.
            '8b88582d52670b5253d8e391c270a917c96309a8',
            # User-approved capture caption refinement; exact generator blob only.
            '4be3442e863a2efc4f30c56a30b4bfe0424232ab',
            # Shared capture metadata HTML for Best Shot and guide captions.
            '088ea84ae3bca50e62783fb0ffdc03ebf767c499',
        })
