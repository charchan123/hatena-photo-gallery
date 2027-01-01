"""Read-only integration gate: latest main plus exact, reviewed PR 137 bytes."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PR137 = '1766b1693ec87a2945b98abc5456f48fc9a13026'
PR135 = '090eac16c25129695452a10a076532c752d8bd27'
REVIEWED = {'.gitignore', 'admin/comments_client.py', 'comments/worker.mjs',
            'comments/package.json', 'comments/package-lock.json'}
CPU_BASE = '582a6c19e136fe5f7f6b2c2448cb0f63f14d1235'
CPU_RUNTIME = {'comments/staging/worker.mjs', 'comments/staging/registry.mjs'}
RELEASE_MAIN = '249bf1845bdd5d3c7a46e7939f0cd54b6eef9792'
RELEASE_FILES = {
    'admin/comments_client.py', 'assets/research-comments.js', 'comments/worker.mjs',
    'requirements.txt', 'research_comments.py', 'research_ui.py', 'comments/tests/api.test.mjs',
}
LINE_MAIN = 'f19541524a989f2ab1979c78a9bff5e5e0274092'
LINE_FILES = {'assets/research-comments.js', 'comments/worker.mjs',
              'comments/wrangler.jsonc', 'research_comments.py'}
LINE_NEW = {'comments/line/0001_outbox.sql', 'comments/line/notify.mjs'}
ACTIVITY_FILES = {'assets/research-comments.js',
                  'comments/worker.mjs', 'comments/tests/api.test.mjs', 'research_ui.py'}
ACTIVITY_MAIN = 'dcd8d072bffa23495f7a1028a4636f3eb1f7ca70'
POST_RECOVERY_MAIN = '5dc43d89b2d8b05afd3985b3d6515c8b7f8de48b'
POST_RECOVERY_FILES = {'assets/research-comments.js', 'comments/worker.mjs', 'comments/tests/api.test.mjs'}
# Independent Best Shot design PR. No comment/Worker file is exempted.
EXHIBITION_BASE = '90fbdeb761abe217db7179e87d0fcf13a44b2b0b'
EXHIBITION_MODIFIED = {'best_shot_ui.py', 'assets/best-shots.css'}
EXHIBITION_NEW = {'assets/best-shot-exhibition.js', 'previews/best-shot-exhibition-20261121.html'}
# Only PR #164's reviewed reader-copy and layout bytes are permitted against
# the frozen pre-copy main. Other protection gates and worker pins are unchanged.
COPY_AUDIT_BASE = 'f791217b192c561a16541be2211758b8ec6ab3d0'
COPY_AUDIT_BLOBS = {
    'main.py': '0ff665f1a7b3cd07ffc25f1ab95f074c0331f478',
    'assets/portal.css': '2d1c41bc5cabfa582aeea7b8e87532c2dedd4e50',
    'assets/research.css': 'b1926a5a16310698377656dfe449e7a39052b8a3',
    'assets/research-comments.js': 'e770b36cadf9ec4f640821d2eb6f4bbb2898a5fe',
    'best_shot_ui.py': '96b7569629bc524a055371fb096fc710065cee4a',
    'detail_ui.py': '85e630501fd622aaafd4a634944498600581f42c',
    'feature_ui.py': 'b7d14185b59a3bb1aae7d90565076726b2ae57cd',
    'records_ui.py': 'cfc82d0a8d22245bfec4cbe66a10de259e3a53c4',
    'research_ui.py': '0eae86e8d2b484b0cb0280cb883796449791cf6b',
    'season_ui.py': '2b5c6465557cb25873ef8b98360a8df2ce30098a',
}
# Follow-up to PR #164: precisely two user-approved portal-source blobs.
# The reviewed base must be the merged PR #164 main, never an arbitrary PR.
PORTAL_FOLLOWUP_BASE = 'd9acaed996ad7bb137e7d28c9c1bdcc77ffac37e'
PORTAL_FOLLOWUP_BLOBS = {
    'main.py': '6ab3f79a1be3cc55ddcaffe4f6381608458f1715',
    'assets/portal.css': '96653f6d85a36ec34db342311bf7d3545bfde761',
}
# This follow-up adjusts only the 3 portal guide cards; keep source checks exact.
RIGHT_NOTE_MAIN = '2af083e7ddf47eb8e374f38b2244e2f71a1729ed'
RIGHT_NOTE_CSS_BLOB = 'd5796f19276dbe6ead3f4d8afddf1ad37b72d07f'
RIGHT_ANCHOR_MAIN = '8971cbb5b9250733270853be50de48a6eec2de9c'
RIGHT_ANCHOR_CSS_BLOB = 'fa4e0476c1e5c18374b310a505a50aed06ab046a'
# Four existing, exact-name subject links. Never authorize classification or source edits.
EXISTING_FOUR_LINK_BASE = '7da1d3e27d351b18ca8c6bc0f25bb3d73f7f7cf3'
# The shared LightGallery historical reviewer uses this older main, whose
# taxonomy differs from the reviewed PR #168 only by these same four links.
HISTORICAL_GALLERY_BASE = '8007a72708aff2dfa14e2e9638f44720bb449b76'
EXISTING_FOUR_LINKS = {
    'ヤマドリタケモドキ': 'yamadoritakemodoki',
    'シイタケ': 'shiitake',
    'ベニテングタケ': 'benitengutake',
    'ドクヤマドリ': 'dokuyamadori',
}
# Copy-only change based on the immutable, reviewed PR #168 main.
# Only the exact approved two source blobs are allowed to differ.
DETAIL_COPY_BASE = 'f41901f452ef0046d8012355236c0dff82e587dc'
DETAIL_COPY_BLOBS = {
    'main.py': '82c60ac39243c22e18b65f90c81273bf27d59e8f',
    'detail_ui.py': 'df4751111a023756bf05c0d59b5df748c5326fe8',
}
# Future and existing published detail pages are regenerated from one reviewed
# presentation-only module. Data masters and comments remain byte-protected.
FOOD_NOTE_COPY_BASE = 'a580a7dd9913645efc290cd9235ea7f994386b8b'
FOOD_NOTE_COPY_BLOBS = {
    'detail_ui.py': '3fe6f66947dfe1d83a99fc7fcca2179e0c606a6e',
}
# 51 reviewed source notes, exact user-facing renderer blob only.
POLITE_51_BASE = '3af0f671a610224c32e61fc1836d895d80c35409'
POLITE_51_BLOBS = {
    'detail_ui.py': 'bac9e7d01f4575fe70a8f3b491def105e9af805e',
}
# Four exact new display links based on current published baseline. Keep other
# protected sources immutable and pin all three modified Python Git blobs.
NEXT_FOUR_LINK_BASE = 'b01b0cbe66afc2ab30bc4ca08d8c9f845fcb868f'
NEXT_FOUR_LINK_BLOBS = {
    'main.py': 'be519f9cc62dcb23ea3766270f40acfcf5960a2a',
    'portal_data.py': '197f501b4d669e9d72688e83267e3644c4f50978',
    'detail_ui.py': 'd58b5f5bc09d2820c908eb57e89fb3aed03299c7',
}
# Next group: only the exact reader-facing note render helper may change.
THIRD_FOUR_LINK_BASE = '7b7f27fd2acc46f92d672320ac680fad4bb237a0'
THIRD_FOUR_LINK_BLOBS = {
    'detail_ui.py': '216984bd6d0c017bb21e6c3874765a5b9397af6b',
    'data/guide-links.json': '772398ae86b28e8f9b78d0846d7eac06277261f5',
}
# Fourth group: the new source note renderer and the exact twelve-entry
# manifest are the only two protected exceptions for this immutable base.
FOURTH_FOUR_LINK_BASE = 'ee64c84509c1115252000a9828fa207c2095cb9b'
FOURTH_FOUR_LINK_BLOBS = {
    'detail_ui.py': '00642a105bc74a1229d82838b1b7acc4f0d5344b',
    'data/guide-links.json': '21489ddcf589456f3a0b564e9ace78b55488f1d0',
}
# Fifth group: only these two exact, human-reviewed Git blobs may differ.
FIFTH_FOUR_LINK_BASE = '2ff647f08f488bb439a6d601ec38efd55924a783'
FIFTH_FOUR_LINK_BLOBS = {
    'detail_ui.py': '7c7fa7c2aa44d0e75136b7c62baa6281b44572b4',
    'data/guide-links.json': 'f0a01bc2dd77bcde1d397b29898c4a59304b822e',
}
# Sixth group: two precisely reviewed source blobs against immutable fifth-group main.
SIXTH_FOUR_LINK_BASE = '019b734725471dba35641b188b30eb0d12e384de'
SIXTH_FOUR_LINK_BLOBS = {
    'detail_ui.py': '4706e139648691fa163f6b2282944bd7f858c8b2',
    'data/guide-links.json': '4b0230719deed0f5f86d17ba960d23eda594ebc3',
}
# Seventh group: protect exactly these two source blobs against PR #176 main.
SEVENTH_FOUR_LINK_BASE = '8de52dfcc1c4d5756ea6e7a87b4fc150df2cdb1f'
SEVENTH_FOUR_LINK_BLOBS = {
    'detail_ui.py': '2b856a1190264c6ba2077f3fbff1c8b817a0f27b',
    'data/guide-links.json': 'e0dd8f241c9114bc99a702336685920bc1e84426',
}
# Eighth group: only exact source blobs reviewed against the #177 main.
EIGHTH_FOUR_LINK_BASE = '27be968fb371d6e7f0a552abe860ec203af04954'
EIGHTH_FOUR_LINK_BLOBS = {
    'detail_ui.py': '09c09d37d658a95bb4b39aaa5a682217b300200b',
    'data/guide-links.json': 'ff00d8d4d03ff829d81e74b4074a87450b8a9a3e',
}
# Ninth group: these two reviewed Git blobs only, against #178 merged main.
NINTH_FOUR_LINK_BASE = 'a27c4e9b3f3b11538c93e4162d383e7a902d5b4e'
NINTH_FOUR_LINK_BLOBS = {
    'detail_ui.py': 'ac815d2705eefac0fdb8e93e785969ccd12f7261',
    'data/guide-links.json': '3eea9ce11b42c8b83ea48a9eae4be1e6cd3bce79',
}
# Tenth group: allow only two exact source blob edits against merged ninth group.
TENTH_TWO_LINK_BASE = 'e4209e784440e13ed6c97adbf62ded256447a108'
TENTH_TWO_LINK_BLOBS = {
    'detail_ui.py': 'c731a249807f30e473ae3a1d74ed31163bd20dca',
    'data/guide-links.json': '417d716ac932c1c71aa5608e968067adb8cd93c1',
}
# Guide audit changes only the exact presentation module and adds a
# separate display data file. Keep all comment and legacy source byte checks.
GUIDE_EXPANSION_BASE = '5befbfa8e037e054e441fe5e664ad5d8971dee2e'
GUIDE_EXPANSION_DATA = "data/guide-expansion.json"
GUIDE_EXPANSION_BLOBS = {
    'main.py': 'ee7ccc74d8d70290d92b16488cc862d0bea1eb28',
    'mushroom_knowledge.py': 'e1d73ff3f261caca2f4054a094ae0d7fd0c9b771',
    'portal_data.py': '14bdd5aab300490677e103d76dd5906ee8dd583b',
    'detail_ui.py': 'd3b468b3665a5be45f22ba9c44b1fa7e23e0bb9a',
    'data/taxonomy-display-ja.json': 'c77626d8024535539ff2dd1109ae1d509c7b1c70',
    'data/guide-expansion.json': '043089edd05de56ae8f7a0030fbe438ac2b74787',
}
GUIDE_ENRICHMENT_BASE = '1c9f76847e6ebd4c28e0c3a2c2a2b22e7b78018a'
GUIDE_ENRICHMENT_BLOBS = {
    'detail_ui.py': '8d522a7c9c299ceacdb22d41bf0d2edd8d23cd18',
    'data/taxonomy-display-ja.json': 'd0422a535fff0ddea8b8bca1ac432d4c744c94d4',
}
GUIDE_105_FOLLOWUP_BASE = '0dfa93d6c4d4eb952bdbd859c3cbd380cd5e1237'
GUIDE_105_FOLLOWUP_BLOB = '3adc376c8591232fba1a7de6edfc7cfd231140b0'
GUIDE_105_ENRICHMENT_BASE = '69b73ec7f2b0df0a151464351dba92e441511e49'
GUIDE_105_ENRICHMENT_BLOB = 'ebb8a3125e3bcf8ce25b60737525508772498918'
GUIDE_DISPLAY_BASE = '1cf063ae2f969c0eb58820c61a1c51c5eea06528'
GUIDE_DISPLAY_BLOB = '2148844d8a3366760dbe2f398608d0d696b9aa35'
GUIDE_DISPLAY_DATA = 'data/taxonomy-display-ja.json'
GUIDE_DISPLAY_DATA_BLOB = 'b1e84cbc158924218cfe968f3b3b9af9217230ef'
CANDIDATE_BASE = 'bc38c1567cb50e5ffa046c2e758a0e1deac67c4d'
CANDIDATE_NEW = {'research_candidates.py', 'data/research-candidate-names.json'}
CANDIDATE_BLOBS = {
    'assets/research.css': '478c8c02f898673fbfe0e3951d4723a73ce46b21',
    'admin/static/admin.js': 'cdaf5fac57a8d4a0f4a3f0b869c000dad5cb63da',
    'admin/sync.py': '6b2eb02bd5dc094c27e262f62b1f6ed2cc25ac75',
    'article_sync.py': 'e71175c1bce494a8f884b3b129c955bd39b4c326',
    'data/research-candidate-names.json': '6f2de50af5700c89bebfac4efc080b4a4708ee36',
    'deletion_review.py': '69ff495aa3c0fc717143185cfce49b57589e3dec',
    'detail_ui.py': '41017b316fdcbd910cc6c9beeb48e10a58458c8d',
    'main.py': '90ed74fba89771c0512fa21f85279ba0e40da324',
    'portal_data.py': 'e910cbde8caf0d17aace88fba2c3ea98b410df52',
    'research_candidates.py': '7e9c724e5c5f09c000b98f8ce54881addf34a0de',
    'sync_adoptions.py': '78d8e2bb51ccfcb63f39364e199f8f14134977fa',
}
COMMENT67_BASE = '312ec8e3e43ba0dc434c9a8710ff319c32709011'
COMMENT67_NEW = ('comments/staging/cases.json', 'comments/tools/check_case_67.py', 'comments/migrations/0004_add_research_1897f747ee31385c.sql')
COMMENT67_BLOBS = {
    'comments/cases.json': '87890864017145009f788fe2c1eb2f1763072ee1',
    'comments/staging/benchmark-registry.mjs': '595e0aadb610eb6aa49be8a61b22e02eb1353d81',
    'comments/staging/build.py': 'f3e22afd135ed58ea9b3a8716599c54c04c2a47d',
    'comments/staging/worker.mjs': 'f637b5e79e71916fa3b998433d843594e094c1ed',
    'comments/staging/wrangler.example.jsonc': '30f4061cbb188bcd176daf2eb38b9caf6a7c3eb3',
    'comments/tools/seed.py': 'bd170064ae81987b95ea2613925a6817c84c6b96',
    'comments/tests/d1.mjs': '72f6213e231c202620538171e2c5645e6de9c11c',
    'comments/tests/api.test.mjs': '79cd49460d20127c315496e8b282aa1770a5cce8',
    'comments/tests/registry.test.mjs': '464bdd23ab8626d9efe5c9c303a9f01ce70710fa',
    'comments/staging/cases.json': 'd9f779af613b879133b2e92099e62920c4d8548d',
    'comments/tools/check_case_67.py': 'b6d04f930f552bd96b0933338ea1e7bc257991ef',
    'comments/migrations/0004_add_research_1897f747ee31385c.sql': '0cba0298f4631efc2f4bb44c01de4ac4d4a89d7a',
}
PUBLIC_CONFIG = 'comments/public-config.json'
PRODUCTION_ORIGIN = 'https://kinoko-research-comments.sasama-bb.workers.dev'
RELEASE_ID = 'research-comments-production-20261120'
DISABLED_CONFIG = {'version': 1, 'enabled': False, 'api_url': '', 'turnstile_site_key': '', 'release_approval': None}

def assert_staging_source(path, content):
    """Only the two explicitly reviewed CPU runtime files may differ in Nov 1.

    Preserve all old frozen checks; use exact SHA pins for the intended update,
    rather than exempting the entire staging directory from byte protection.
    """
    if path in {"comments/staging/worker.mjs", "comments/staging/build.py",
                "comments/staging/wrangler.example.jsonc"}:
        blob = hashlib.sha1(b'blob ' + str(len(content)).encode('ascii') + b'\0' + content).hexdigest()
        if blob == COMMENT67_BLOBS[path]:
            return
    if path not in CPU_RUNTIME:
        assert content == git('show', f'{PR137}:{path}'), path
        return
    pins = json.loads((ROOT/'audit/comments-cpu-options-20261101/runtime-hashes.json').read_text(encoding='utf-8'))
    assert pins['baseline'] == CPU_BASE and set(pins['files']) == CPU_RUNTIME
    assert hashlib.sha256(content).hexdigest() == pins['files'][path], path

def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)

# PR #193: only the exact two reader-facing source blobs against this frozen main.
RESEARCH_COMMENT_COPY_BASE = '807dcb2c98c202e7f9cf8cfaa8e2d11a854625a3'
RESEARCH_COMMENT_COPY_BLOBS = {
    'research_comments.py': '8d13fc90079fbf5f4e2f62efd425b1c96e46c81c',
    'assets/research-comments.js': '6b8130cc33b15cefe613d5d0ec9bf2d032e8caa9',
}

# Only these exact Ver.7 display source revisions are allowed against this main.
GUIDE_V7_BASE = '8b9186663857ebf8fbf9bb1224230e6f57629829'
GUIDE_V7_BLOBS = {
    'assets/best-shots.css': '862f900dc910b9c423eb0fd2313d888b529f994c',
    'main.py': '088ea84ae3bca50e62783fb0ffdc03ebf767c499',
    'best_shot_ui.py': 'a564e471d6d36516b488f21c640018ed7e507a75',
    'detail_ui.py': '3c15a737490f293e3128231458e1031794f47f26',
    'records_ui.py': '4fcfa049def756e0bd9da36ab551ac6124228354',
    'research_ui.py': '68b2001eafcd38aca0d637c063db908e5128a3fd',
    'assets/gallery.js': '2f002e51825ec53138281024871fb14a854902a9',
    'guide_v7.py': '5a101097f389b4aec9853a28bd6574748d0ac2c3',
    'article_title.py': 'fccd8c9443abce28cbdd420c195554f074f34ccd',
    'assets/guide-v7.js': '91e4e385f02d64456a35c3e88a0c38f194a64660',
    # 2026-12-06: exact approved caption-only CSS; previous blob c4eabb9f8c3b29498af3c75693e6a1dea01766f4.
    'assets/guide-v7.css': '85adcde8b8958d1f78142b765844e81922339004',
}


GUIDE_EDITORIAL_BASE = 'f5fee20a836691195b1016810938ccfd405f02cf'
GUIDE_EDITORIAL_BLOBS = {
    'detail_ui.py': 'b883dd358d23bfb1ffd593a887ac52a2bdef260a',
    'guide_editorial.py': 'de57647ad423804aa06f7f803751b245d62b1f0b',
    'data/guide-editorial-overrides.json': 'b32b9f97c3bd886b404e825cdc2b9e3bd74a5e96',
}


GUIDE_EDITORIAL_GROUP2_BASE = '6de379d539bac2cd34e645b61454515a14f55edf'
GUIDE_EDITORIAL_GROUP2_BLOB = '65b4c11a518d4963348a39ad7e448e1cf7af66ba'


GUIDE_EDITORIAL_GROUP3_BASE = 'f24f7ed37079eedeb4ad6949c49b01c563ecb95f'
GUIDE_EDITORIAL_GROUP3_BLOB = '090c23cdcb8de7ca74c82a082fcde17808c48929'


GUIDE_EDITORIAL_GROUP4_BASE = 'cf9dd4da2e3157dace7aafb6c9a46447f99f9332'
GUIDE_EDITORIAL_GROUP4_BLOB = '68120cb833351fae5ec6e518060c5f91c1c8c1e6'


GUIDE_EDITORIAL_GROUP5_BASE = 'dcd8bf2ecfd115005c1bc4358298c873e9c30b27'
GUIDE_EDITORIAL_GROUP5_BLOB = 'a714f7b9780ab0154481ba63fdbe8b0fc8a75cea'


GUIDE_EDITORIAL_GROUP6_BASE = '9fba12dcd2781edcb0c5b9655b6fef9726b69f87'
GUIDE_EDITORIAL_GROUP6_BLOB = '158f6c59fb0a3ba3179983c6ebba03829616cdc4'


GUIDE_EDITORIAL_GROUP7_BASE = 'ce2b7a71c9da1e42cb9dcb8450f645a0136220da'
GUIDE_EDITORIAL_GROUP7_BLOB = 'a16acf2825f36f0e1fcc85dc15df99b8482e3e62'


GUIDE_EDITORIAL_GROUP8_BASE = 'bc04cbf911474967f218209055889df256186a60'
GUIDE_EDITORIAL_GROUP8_BLOB = 'd2cbfac09ade3001411b82dacf291312e92898d5'


GUIDE_EDITORIAL_GROUP9_BASE = '37339d6f56caeff0904e73ed54152662ed25ac45'
GUIDE_EDITORIAL_GROUP9_BLOB = 'f5610ba087655ef7766352ac9b116d7ed3594fac'


GUIDE_EDITORIAL_GROUP10_BASE = '0a66dd0f099b6aa262c9f4ea73e9b5eb7b83e8db'
GUIDE_EDITORIAL_GROUP10_BLOB = 'e3fe0e97d96221e1e61977121b7602890f10e864'


def assert_reviewed_source(base, path, current):
    """Never hide a main change behind the old PR's allowance."""
    original = git('show', f'{base}:{path}')
    if current == original:
        return
    # C-4.3 final render only. Verify an exact insertion against the fixed base.
    if path == 'main.py' and git('rev-parse', base).decode().strip() == 'b75b87c6aa5cf4335cd1b486927ac3682cbc982b':
        anchor = b'    generate_favorite_page(grouped)\n'
        call = (b'    if isinstance(portal_status, dict) and portal_status.get("build_ok"):\n'
                b'        from design43 import decorate\n        decorate(OUTPUT_DIR)\n')
        assert original.count(anchor) == 1
        assert current == original.replace(anchor, anchor + call), path
        return
    if path == 'data/guide-editorial-overrides.json' and git('rev-parse', base).decode().strip() == GUIDE_EDITORIAL_GROUP10_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EDITORIAL_GROUP10_BLOB, path
        return
    if path == 'data/guide-editorial-overrides.json' and git('rev-parse', base).decode().strip() == GUIDE_EDITORIAL_GROUP9_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EDITORIAL_GROUP9_BLOB, path
        return
    if path == 'data/guide-editorial-overrides.json' and git('rev-parse', base).decode().strip() == GUIDE_EDITORIAL_GROUP8_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EDITORIAL_GROUP8_BLOB, path
        return
    if path == 'data/guide-editorial-overrides.json' and git('rev-parse', base).decode().strip() == GUIDE_EDITORIAL_GROUP7_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EDITORIAL_GROUP7_BLOB, path
        return
    if path == 'data/guide-editorial-overrides.json' and git('rev-parse', base).decode().strip() == GUIDE_EDITORIAL_GROUP6_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EDITORIAL_GROUP6_BLOB, path
        return
    if path == 'data/guide-editorial-overrides.json' and git('rev-parse', base).decode().strip() == GUIDE_EDITORIAL_GROUP5_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EDITORIAL_GROUP5_BLOB, path
        return
    if path == 'data/guide-editorial-overrides.json' and git('rev-parse', base).decode().strip() == GUIDE_EDITORIAL_GROUP4_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EDITORIAL_GROUP4_BLOB, path
        return
    if path == 'data/guide-editorial-overrides.json' and git('rev-parse', base).decode().strip() == GUIDE_EDITORIAL_GROUP3_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EDITORIAL_GROUP3_BLOB, path
        return
    if path == 'data/guide-editorial-overrides.json' and git('rev-parse', base).decode().strip() == GUIDE_EDITORIAL_GROUP2_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EDITORIAL_GROUP2_BLOB, path
        return
    if path in GUIDE_EDITORIAL_BLOBS and git('rev-parse', base).decode().strip() == GUIDE_EDITORIAL_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EDITORIAL_BLOBS[path], path
        return
    if path in GUIDE_V7_BLOBS:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        if hashlib.sha1(blob).hexdigest() == GUIDE_V7_BLOBS[path]:
            assert git('rev-parse', base).decode().strip() == GUIDE_V7_BASE, path
            return
    if path in COMMENT67_BLOBS and git('rev-parse', base).decode().strip() == COMMENT67_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == COMMENT67_BLOBS[path], path
        return
    if path in RESEARCH_COMMENT_COPY_BLOBS and git('rev-parse', base).decode().strip() == RESEARCH_COMMENT_COPY_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == RESEARCH_COMMENT_COPY_BLOBS[path], path
        return
    if path in CANDIDATE_BLOBS and git('rev-parse', base).decode().strip() == CANDIDATE_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == CANDIDATE_BLOBS[path], path
        return
    if path in GUIDE_EXPANSION_BLOBS and git('rev-parse', base).decode().strip() == GUIDE_EXPANSION_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EXPANSION_BLOBS[path], path
        return
    if path == GUIDE_DISPLAY_DATA and git('rev-parse', base).decode().strip() == GUIDE_105_FOLLOWUP_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_105_FOLLOWUP_BLOB, path
        return
    if path == GUIDE_DISPLAY_DATA and git('rev-parse', base).decode().strip() == GUIDE_105_ENRICHMENT_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_105_ENRICHMENT_BLOB, path
        return
    if path in GUIDE_ENRICHMENT_BLOBS and git('rev-parse', base).decode().strip() == GUIDE_ENRICHMENT_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_ENRICHMENT_BLOBS[path], path
        return
    if path == 'detail_ui.py' and git('rev-parse', base).decode().strip() == GUIDE_DISPLAY_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == GUIDE_DISPLAY_BLOB, path
        return
    if path in TENTH_TWO_LINK_BLOBS and git('rev-parse', base).decode().strip() == TENTH_TWO_LINK_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == TENTH_TWO_LINK_BLOBS[path], path
        return
    if path in NINTH_FOUR_LINK_BLOBS and git('rev-parse', base).decode().strip() == NINTH_FOUR_LINK_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == NINTH_FOUR_LINK_BLOBS[path], path
        return
    if path in EIGHTH_FOUR_LINK_BLOBS and git('rev-parse', base).decode().strip() == EIGHTH_FOUR_LINK_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == EIGHTH_FOUR_LINK_BLOBS[path], path
        return
    if path in SEVENTH_FOUR_LINK_BLOBS and git('rev-parse', base).decode().strip() == SEVENTH_FOUR_LINK_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == SEVENTH_FOUR_LINK_BLOBS[path], path
        return
    if path in SIXTH_FOUR_LINK_BLOBS and git('rev-parse', base).decode().strip() == SIXTH_FOUR_LINK_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == SIXTH_FOUR_LINK_BLOBS[path], path
        return
    if path in FIFTH_FOUR_LINK_BLOBS and git('rev-parse', base).decode().strip() == FIFTH_FOUR_LINK_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == FIFTH_FOUR_LINK_BLOBS[path], path
        return
    if path in FOURTH_FOUR_LINK_BLOBS and git('rev-parse', base).decode().strip() == FOURTH_FOUR_LINK_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == FOURTH_FOUR_LINK_BLOBS[path], path
        return
    if path in THIRD_FOUR_LINK_BLOBS and git('rev-parse', base).decode().strip() == THIRD_FOUR_LINK_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == THIRD_FOUR_LINK_BLOBS[path], path
        return
    if path in NEXT_FOUR_LINK_BLOBS and git('rev-parse', base).decode().strip() == NEXT_FOUR_LINK_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == NEXT_FOUR_LINK_BLOBS[path], path
        return
    if path in POLITE_51_BLOBS and git('rev-parse', base).decode().strip() == POLITE_51_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == POLITE_51_BLOBS[path], path
        return
    if path in FOOD_NOTE_COPY_BLOBS and git('rev-parse', base).decode().strip() == FOOD_NOTE_COPY_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == FOOD_NOTE_COPY_BLOBS[path], path
        return
    if path in DETAIL_COPY_BLOBS and git('rev-parse', base).decode().strip() == DETAIL_COPY_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == DETAIL_COPY_BLOBS[path], path
        return
    if path == 'data/subject-taxonomy.json' and git('rev-parse', base).decode().strip() in {EXISTING_FOUR_LINK_BASE, HISTORICAL_GALLERY_BASE}:
        expected = json.loads(original)
        linked = set()
        for entry in expected['entries']:
            name = entry['canonical_name']
            if name in EXISTING_FOUR_LINKS:
                assert entry['subject_type'] == 'mushroom' and 'mushroom_master_id' not in entry, name
                entry['mushroom_master_id'] = EXISTING_FOUR_LINKS[name]
                linked.add(name)
        assert linked == EXISTING_FOUR_LINKS.keys(), path
        assert current == (json.dumps(expected, ensure_ascii=False, indent=2) + '\n').encode('utf-8'), path
        return
    if path in COPY_AUDIT_BLOBS and git('rev-parse', base).decode().strip() == COPY_AUDIT_BASE:
        # Hash the exact Git blob bytes. Never exempt a whole directory or
        # relax the existing reviewed Worker/comment/source protections.
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == COPY_AUDIT_BLOBS[path], path
        return
    if path in PORTAL_FOLLOWUP_BLOBS and git('rev-parse', base).decode().strip() == PORTAL_FOLLOWUP_BASE:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == PORTAL_FOLLOWUP_BLOBS[path], path
        return
    if path == 'assets/portal.css' and git('rev-parse', base).decode().strip() == RIGHT_ANCHOR_MAIN:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == RIGHT_ANCHOR_CSS_BLOB, path
        return
    if path == 'assets/portal.css' and git('rev-parse', base).decode().strip() == RIGHT_NOTE_MAIN:
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == RIGHT_NOTE_CSS_BLOB, path
        return
    if path in LINE_FILES:
        pins = line_pins()
        if hashlib.sha256(current).hexdigest() == pins[path]:
            assert original == git('show', f'{LINE_MAIN}:{path}'), f'LINE main advanced: {path}'
            return
    if path in EXHIBITION_MODIFIED:
        # Exception only for this Best Shot draft's exact Git blobs.
        # The baseline must be unchanged and all non-Best-Shot sources stay pinned.
        pins = json.loads((ROOT/'audit/best-shot-exhibition-20261121/files.json').read_text(encoding='utf-8'))
        assert pins['base_main'] == EXHIBITION_BASE
        assert set(pins['files']) == EXHIBITION_MODIFIED | EXHIBITION_NEW
        assert original == git('show', f'{EXHIBITION_BASE}:{path}'), f'Best Shot main advanced: {path}'
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == pins['files'][path], path
        return
    if path in POST_RECOVERY_FILES:
        pins = json.loads((ROOT/'audit/comments-post-recovery-20261120/files.json').read_text(encoding='utf-8'))
        assert pins['main'] == POST_RECOVERY_MAIN and set(pins['files']) == POST_RECOVERY_FILES
        if hashlib.sha256(current).hexdigest() == pins['files'][path]:
            assert_reviewed_source(base, path, git('show', f'{POST_RECOVERY_MAIN}:{path}'))
            return
    if path == PUBLIC_CONFIG:
        config = json.loads(current)
        assert json.loads(original) == DISABLED_CONFIG or config == DISABLED_CONFIG
        if config != DISABLED_CONFIG:
            assert config == {'version': 1, 'enabled': True, 'api_url': PRODUCTION_ORIGIN,
                              'turnstile_site_key': config['turnstile_site_key'], 'release_approval': RELEASE_ID}
            assert re.fullmatch(r'0x[A-Za-z0-9_-]{12,100}', config['turnstile_site_key'])
        return
    if path in ACTIVITY_FILES:
        pins = json.loads((ROOT/'audit/comments-activity-20261118/files.json').read_text(encoding='utf-8'))
        assert pins['main'] == ACTIVITY_MAIN and set(pins['files']) == ACTIVITY_FILES
        assert original == git('show', f'{ACTIVITY_MAIN}:{path}'), f'main advanced: {path}'
        if hashlib.sha256(current).hexdigest() == pins['files'][path]:
            return
    if path in RELEASE_FILES:
        # Keep the original reviewed PR bytes acceptable and pin the new release
        # delta. Never accept a changed version of the same file from main.
        baseline = git('show', f'{RELEASE_MAIN}:{path}')
        assert original == baseline, f'main advanced: {path}'
        if path in REVIEWED and current == git('show', f'{PR137}:{path}'):
            return
        pins = json.loads((ROOT/'audit/comments-release-prep-20261117/files.json').read_text(encoding='utf-8'))
        assert pins['main'] == RELEASE_MAIN and set(pins['files']) == RELEASE_FILES
        assert hashlib.sha256(current).hexdigest() == pins['files'][path], path
        return
    assert path in REVIEWED, path
    # package*.json are newly added in PR137, so not reached by a main file loop.
    assert original == git('show', f'{PR135}:{path}'), f'main advanced: {path}'
    assert current == git('show', f'{PR137}:{path}'), f'PR137 changed: {path}'

def line_pins():
    pins = json.loads((ROOT/'audit/comments-line-20261118/files.json').read_text(encoding='utf-8'))
    assert pins['main'] == LINE_MAIN and set(pins['files']) == LINE_FILES | LINE_NEW
    return pins['files']

def collect(base='origin/main'):
    git('merge-base', '--is-ancestor', base, 'HEAD')
    protected = [p for p in git('ls-tree', '-rz', '--name-only', base).decode().split('\0')
                 if p and not p.startswith(('.github/', 'audit/', 'tests/', 'docs/', 'tools/'))]
    hashes = {}
    for path in protected:
        content = (ROOT / path).read_bytes()
        assert_reviewed_source(base, path, content)
        hashes[path] = hashlib.sha256(content).hexdigest()
    if git('rev-parse', base).decode().strip() == GUIDE_V7_BASE and (ROOT/'guide_v7.py').is_file():
        for path in set(GUIDE_V7_BLOBS) - set(protected):
            content = (ROOT / path).read_bytes()
            blob = b'blob ' + str(len(content)).encode('ascii') + b'\0' + content
            assert hashlib.sha1(blob).hexdigest() == GUIDE_V7_BLOBS[path], path
            hashes[path] = hashlib.sha256(content).hexdigest()
    if git('rev-parse', base).decode().strip() == GUIDE_EDITORIAL_BASE:
        for path in set(GUIDE_EDITORIAL_BLOBS) - set(protected):
            content = (ROOT / path).read_bytes()
            blob = b'blob ' + str(len(content)).encode('ascii') + b'\0' + content
            assert hashlib.sha1(blob).hexdigest() == GUIDE_EDITORIAL_BLOBS[path], path
            hashes[path] = hashlib.sha256(content).hexdigest()
    for path in CANDIDATE_NEW - set(protected):
        if (ROOT / path).is_file():
            assert git('rev-parse', base).decode().strip() == CANDIDATE_BASE
            content = (ROOT / path).read_bytes()
            blob = b'blob ' + str(len(content)).encode('ascii') + b'\0' + content
            assert hashlib.sha1(blob).hexdigest() == CANDIDATE_BLOBS[path], path
            hashes[path] = hashlib.sha256(content).hexdigest()
    for path in set(COMMENT67_NEW) - set(protected):
        if (ROOT / path).is_file():
            assert git('rev-parse', base).decode().strip() == COMMENT67_BASE
            content = (ROOT / path).read_bytes()
            blob = b'blob ' + str(len(content)).encode('ascii') + b'\0' + content
            assert hashlib.sha1(blob).hexdigest() == COMMENT67_BLOBS[path], path
            hashes[path] = hashlib.sha256(content).hexdigest()
    if GUIDE_EXPANSION_DATA not in protected and (ROOT / GUIDE_EXPANSION_DATA).is_file():
        assert git('rev-parse', base).decode().strip() == GUIDE_EXPANSION_BASE
        content = (ROOT / GUIDE_EXPANSION_DATA).read_bytes()
        blob = b'blob ' + str(len(content)).encode('ascii') + b'\0' + content
        assert hashlib.sha1(blob).hexdigest() == GUIDE_EXPANSION_BLOBS[GUIDE_EXPANSION_DATA]
        hashes[GUIDE_EXPANSION_DATA] = hashlib.sha256(content).hexdigest()
    if GUIDE_DISPLAY_DATA not in protected and (ROOT / GUIDE_DISPLAY_DATA).is_file():
        assert git('rev-parse', base).decode().strip() == GUIDE_DISPLAY_BASE
        content = (ROOT / GUIDE_DISPLAY_DATA).read_bytes()
        blob = b'blob ' + str(len(content)).encode('ascii') + b'\0' + content
        assert hashlib.sha1(blob).hexdigest() == GUIDE_DISPLAY_DATA_BLOB, GUIDE_DISPLAY_DATA
        hashes[GUIDE_DISPLAY_DATA] = hashlib.sha256(content).hexdigest()
    if any((ROOT/path).exists() for path in LINE_NEW):
        pins = line_pins()
        for path in LINE_NEW:
            assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest() == pins[path], path
    # Newly added exhibit assets are not in the baseline tree: pin explicitly.
    pins = json.loads((ROOT/'audit/best-shot-exhibition-20261121/files.json').read_text(encoding='utf-8'))
    assert pins['base_main'] == EXHIBITION_BASE
    assert set(pins['files']) == EXHIBITION_MODIFIED | EXHIBITION_NEW
    for path in EXHIBITION_NEW:
        current = (ROOT / path).read_bytes()
        blob = b'blob ' + str(len(current)).encode('ascii') + b'\0' + current
        assert hashlib.sha1(blob).hexdigest() == pins['files'][path], path
    # Original runtime stays byte-for-byte equal except exact reviewed CPU pins.
    runtime = [p for p in git('ls-tree', '-rz', '--name-only', PR137, 'comments/staging').decode().split('\0') if p]
    runtime += ['comments/package.json', 'comments/package-lock.json']
    runtime += ['comments/staging/registry.mjs']
    for path in runtime:
        assert_staging_source(path, (ROOT/path).read_bytes())
    portal = json.loads(git('show', 'origin/gh-pages:portal-data.json'))
    read = lambda name: json.loads((ROOT/name).read_text(encoding='utf-8'))
    config = json.loads(git('show', 'origin/gh-pages:research-comments-config.json'))
    source_config = read(PUBLIC_CONFIG)
    base_config = json.loads(git('show', f'{base}:{PUBLIC_CONFIG}'))
    assert config in (base_config, source_config)
    registry = read('comments/cases.json')
    sys.path.insert(0, str(ROOT))
    from research_comments import registry_digest, prepare
    from research_ui import build_research_cases
    cases = build_research_cases(portal)
    state = prepare(cases, registry)
    # Every preexisting permanent thread must still be bound. A newly
    # published candidate with an exact automatic receipt can await approval.
    assert len(state['bindings']) == len(registry['cases'])
    published_receipts = json.loads(git('show', 'origin/gh-pages:article-sync-snapshot.json'))
    candidate_ids = {r['observation_id'] for r in published_receipts['payload'].get('automatic_additions', [])
                     if r['classification_status'] == 'confirmed_mushroom_candidate_name'
                     and r['reason'] == 'author_candidate_name'}
    cases_by_id = {c['case_id']: c for c in cases}
    for cid in state['pending']:
        case = cases_by_id[cid]
        assert case['status'] == '候補名あり'
        assert all(p['observation_id'] in candidate_ids for p in case['photos'])
    manifest = read('comments/staging/manifest.json')
    published = json.loads(git('show', 'origin/gh-pages:research-comment-cases.json'))
    staged_path = ROOT / 'comments/staging/cases.json'
    staging = read('comments/staging/cases.json') if staged_path.is_file() else registry
    assert manifest == {'version': 1, 'registry_sha256': registry_digest(staging),
                        'active_ids': sorted(r['id'] for r in staging['cases'])}
    from_base = json.loads(git('show', f'{base}:comments/cases.json'))
    old_state = prepare(cases, from_base)
    approved_manifests = [
        {'version': 1, 'registry_sha256': candidate['registry_sha256'],
         'active_ids': candidate['active_ids']} for candidate in (old_state, state)
    ]
    assert published in approved_manifests
    assert sorted(state['active_ids']) == sorted(r['id'] for r in registry['cases'])
    snapshot = json.loads(git('show', 'origin/gh-pages:article-sync-snapshot.json'))
    from bs4 import BeautifulSoup
    selections = set()
    for p in git('ls-tree','-rz','--name-only','origin/gh-pages').decode().split('\0'):
        if p.startswith('best-shots') and p.endswith('.html'):
            selections.update(c['data-selection-id'] for c in BeautifulSoup(git('show',f'origin/gh-pages:{p}'),'html.parser').select('[data-selection-id]'))
    assert selections == {e['selection_id'] for e in read('data/best-shots.json')['entries']}
    for name in ('mushroom-master', 'sources'):
        key = 'mushroom_master' if name == 'mushroom-master' else name
        assert portal['reference_data'][key] == read(f'data/{name}.json')
    artworks = read('audit/ai-image-refresh-20261031/artwork-manifest.json')['assets']
    for row in artworks:
        name = 'assets/'+row['asset']
        assert (ROOT/name).read_bytes() == git('show', f'origin/gh-pages:{name}'), name
    output_names = ['portal-data.json','article-sync-snapshot.json','research-comment-cases.json','research-comments-config.json']
    return {'main':git('rev-parse',base).decode().strip(),
            'published':git('rev-parse','origin/gh-pages').decode().strip(),
            'reviewed_pr137':PR137, 'protected_files':hashes,
            'exact_reviewed_staging_files':runtime, 'registry_sha256':registry_digest(registry),
            'cpu_runtime_review':CPU_BASE,
            'counts':{'photos':len(portal['observations']), 'best_shots':len(selections),
                      'notices':len(read('data/update-notices.json')['events']),
                      'research':len(cases), 'retired':snapshot['payload']['retirement']['retired_count'],
                      'master':len(read('data/mushroom-master.json')['entries']),
                      'sources':len(read('data/sources.json')['sources']), 'webp':len(artworks)},
            'published_hashes':{p:hashlib.sha256(git('show',f'origin/gh-pages:{p}')).hexdigest() for p in output_names},
            'comments_enabled':config['enabled'], 'pending':state['pending'], 'remote_mutations':[]}

if __name__ == '__main__':
    result = collect(sys.argv[2] if len(sys.argv)>2 else 'origin/main')
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='protected_files'},ensure_ascii=False))
