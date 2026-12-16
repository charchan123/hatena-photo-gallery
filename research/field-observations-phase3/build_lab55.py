"""Generate a separate synthetic-only PWA. Fail on drift of critical v5.4 hooks."""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

from build_lab54 import build as base, LAB
SRC = LAB.with_name('lab55')


def transform(p, pairs):
    s = p.read_text(encoding='utf8')
    for a, b in pairs:
        if s.count(a) != 1:
            raise ValueError(f'{p.name} hook {a[:48]}')
        s = s.replace(a, b)
    p.write_text(s, encoding='utf8')


def build(root):
    if root.exists():
        raise FileExistsError(root)
    base(root)
    shell = root/'personal'
    for name in ['serve.py','start.bat','release.py','office.html','office.js',
                 'personal/boot.js','personal/replica.js','personal/sw.js']:
        (root/name).unlink()
    (shell/'index.html').rename(shell/'nav.html')
    for name, scripts in [('nav', ['prefecture-outlines','favorites','app']),
                          ('diary',['diary','diary-observations','diary-records','records'])]:
        p = shell/(name+'.html')
        s = p.read_text(encoding='utf8').replace('Ver.5.4','Ver.5.5')
        s = re.sub(r'<body>.*?<template id="content">','<body>',s,flags=re.S)
        s = re.sub(r'<details [^>]*id="replica">.*?</details>','',s,flags=re.S)
        s = re.sub(r'<details id="backups">.*?</details>',
                   '<button id="secure" class="secondary">暗号化バックアップ・復元</button>',s,flags=re.S)
        tags = ''.join(f'<script src="/{n}.js"></script>' for n in ['child','boundaries','model','live']+scripts)
        s = s.replace('</template><script src="/boot.js"></script>',tags)
        if 'template id="content"' in s or 'boot.js' in s or tags not in s or 'id="export"' in s:
            raise ValueError(name)
        p.write_text(s,encoding='utf8')
    transform(shell/'app.js', [('link.href=frame.start<=frame.end ? "diary.html#"+args : "diary.html";',
        'Lab.handoff=frame.start<=frame.end ? args.toString() : "";')])
    diary = shell/'diary.js'
    s = diary.read_text(encoding='utf8')
    transform(diary,[
        (s[s.index('get("export").addEventListener'):s.index('window.addEventListener("storage"')],''),
        ('get("start").addEventListener("click", () =>','get("start").addEventListener("click", async () =>'),
        ('// Commit before returning to the browser event loop, even if navigation follows this click.',
         '// Verify encrypted persistence before activating the stopwatch.'),
        ('Lab.store.setItem(ACTIVE,encoded);','await Lab.commit(ACTIVE,encoded);'),
        ('Lab.store.setItem(KEY,encoded);','await Lab.commit(KEY,encoded,kind==="visit"?[...(active?[ACTIVE]:[]),editing?EDIT_DRAFT:DRAFT]:[]);'),
        ('get("stop").addEventListener("click", () => timerAction(() =>','get("stop").addEventListener("click", () => timerAction(async () =>'),
        ('writeActive({...active,end,clockSuspect:active.clockSuspect || end < active.start});',
         '''const stopped={...active,end,clockSuspect:active.clockSuspect || end < active.start};
  try { await Lab.commit(ACTIVE,JSON.stringify(stopped));active=stopped; }
  catch { tell("終了を保存できません。計時を続けます。");return; }'''),
        ('if (active) writeActive(null);\n    clearStoredDraft(editing ? EDIT_DRAFT : DRAFT);',
         'if (active) active=null;'),
        ('showReceipt(saved);','await Lab.flush(); showReceipt(saved);'),
        ('if (document.hidden && active','if (!pending && !actionsInProgress.size && document.hidden && active')
    ])
    obs = shell/'diary-observations.js'
    s = obs.read_text(encoding='utf8')
    transform(obs,[
        (s[s.index('get("export-draft").addEventListener'):],''),
        ('location.hash.slice(1)','Lab.handoff'),
        ('function draftStatus(state,extra="") {','let ticket=0; function draftStatus(state,extra="") { ticket++;'),
        ('empty:"未入力"','working:"保存中",empty:"未入力"'),
        ('draftStatus(editing || active || draftHasWork(draft) ? "saved" : "empty");',
         '''draftStatus("working");
    const turn=ticket, status=editing || active || draftHasWork(draft) ? "saved" : "empty";
    Lab.flush().then(()=>turn===ticket&&draftStatus(status),()=>turn===ticket&&draftStatus("error"));''')
    ])
    for name in ['child.js','records.js','index.html','vault.js','panel.css','host.js']:
        shutil.copy(SRC/name,shell)
    for name in ['serve.mjs','start.bat']:
        shutil.copy(SRC/name,root)
    assets = {'/'+p.relative_to(shell).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(shell.rglob('*')) if p.is_file()}
    sw = (LAB/'worker.js').read_text(encoding='utf8').replace('/*FILES*/',json.dumps(assets))
    sw = sw.replace('kinoko-shell-','kinoko-55-')
    (shell/'sw.js').write_text(sw.replace('BUILD_ID',hashlib.sha256(sw.encode()).hexdigest()[:16]),encoding='utf8')


if __name__ == '__main__':
    build(Path(sys.argv[1]))
