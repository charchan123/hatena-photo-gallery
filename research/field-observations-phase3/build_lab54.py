"""Create a loopback-only, synthetic laboratory. No real-data input path."""
from base64 import b64encode
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import zlib

from build_preview import HERE, UI, OUTLINES, generate
from lab54.release import prepare
from live_model import PREF, SEASON_RULE, aggregate

LAB = HERE / 'lab54'


def synthetic(revision):
    fixture = json.loads((HERE/'fixture.json').read_text(encoding='utf8'))
    species = {s['id']:dict(s, hasEvents=s['photographed'], hasVouchers=False)
               for s in fixture['species'] if 'identity' in s['disclosure']}
    events = []
    for i,(area, ids) in enumerate(fixture['personal']['normal'].items()):
        for key in ids:
            for month in species[key]['months']:
                events.append((key,date(2025,month,4+i),PREF[area[:2]],area if len(area)==5 else None))
    if revision == 2:
        events.append(('kikurage',date(2025,12,22),PREF['19'],'19201'))
    vouchers = {'demo-new':[(date(2024,m,10),'other') for m in [1,4,7,10,12]]}
    species['demo-new']['hasVouchers'] = True
    counts,forecast,daily = aggregate(date(2026,12,13),events,vouchers,
        {'demo-literature':[1,6,12]},set(),True,daily=True)
    return dict(pages=f'fixture-{revision}',edition='personal',source='lab54',model='B-DE-F/5.0',filterVersion=SEASON_RULE,
                generatedAt='2026-12-13T00:00:00+09:00',sourceDate='2026-12-12',asOf='2026-12-13',
                sampleImage={"enokitake":"data:image/png;base64,"+b64encode(icon(192)).decode("ascii")},
                detail=True,species=list(species.values()),outlines=OUTLINES,
                counts=counts,forecast=forecast,daily=daily,revision=revision)


def icon(n):
    def chunk(key,body):
        return struct.pack('>I',len(body))+key+body+struct.pack('>I',zlib.crc32(key+body))
    pixels=bytearray()
    for y in range(n):
        pixels.append(0)
        for x in range(n):
            u,v=x/n-.5,y/n-.5
            cap=v<.025 and (u/.32)**2+((v-.025)/.31)**2<1
            stem=.055<v<.28 and abs(u)<.08+.13*v
            spot=any((u-a)**2+(v-b)**2<.0015 for a,b in [(-.14,-.09),(.01,-.19),(.16,-.06)])
            pixels.extend((255,248,218) if spot or stem else (238,172,94) if cap else (32,79,61))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+
            chunk(b'IDAT',zlib.compress(pixels))+chunk(b'IEND',b''))


def page(html):
    html=re.sub(r'<meta http-equiv="Content-Security-Policy".*?>|<script.*?</script>', '',html)
    html=html.replace('Ver.5.3','Ver.5.4').replace('Ver.4.3','Ver.5.4')
    html=html.replace('<a class="pill" href="publication.html">公開範囲の設定（試作）</a>','')
    html=html.replace('<p id="favorite-status"','<input id="local-portal" hidden disabled><p id="favorite-status"')
    html=html.replace('模擬候補を保存','この週の候補を保存')
    html=html.replace('フォームの地域と日付でこの週の候補を保存します。','ナビから引き継いだ合成の候補を固定します。')
    html=html.replace('その他の広域','全地域・その他')
    html=html.replace("合成データ限定。個人の記録を入力しないでください。","")
    html=html.replace("写真は種類の参考です。合成記録の地域・週とは結び付いていません。","画像は通信試験用のアイコンと模式図です。実際の写真は含まれません。")
    extra='<link rel="manifest" href="/app.webmanifest"><meta name="theme-color" content="#204f3d"><link rel="stylesheet" href="/lab.css">'
    html=html.replace('<section class="panel history-tools" aria-labelledby="gps-heading">',
                      (LAB/'replica.html').read_text(encoding='utf8')+'<section class="panel history-tools" aria-labelledby="gps-heading">')
    html=html.replace('<button id="gps-delete"', '<div class="actions"><button class="secondary" id="erase-start">開始だけ削除</button><button class="secondary" id="erase-end">終了だけ削除</button></div><button id="gps-delete"')
    gate=(LAB/'gate.html').read_text(encoding='utf8')
    return (html.replace('</head>',extra+'</head>').replace('<body>','<body>'+gate+'<template id="content">')
        .replace('</body>','</template><script src="/boot.js"></script></body>'))


def build(root):
    generate(root)
    landing=root/"public"/"index.html"
    landing.write_text(landing.read_text(encoding="utf8").replace("Ver.5.3","Ver.5.4"),encoding="utf8")
    shell=root/'personal'
    for name in ['demo.js','publication.html','publication.js','representative-photos.js']:
        (shell/name).unlink()
    for name in ['index.html','diary.html']:
        p=shell/name
        p.write_text(page(p.read_text(encoding='utf8')),encoding='utf8')
    shutil.copy(UI/'live.js',shell)
    for p in shell.glob('*.js'):
        if p.name in ('app.js','diary.js','diary-observations.js'):
            body=p.read_text(encoding='utf8')
            body=body.replace('localStorage','Lab.store').replace('sessionStorage','Lab.session')
            body=body.replace('NAV_DATA.source==="real"','NAV_DATA.source==="lab54"')
            body=body.replace('"personal_v5"','"synthetic_lab54_"+Lab.user').replace('"kinoko-diary-real-5.0"','"lab54-"+Lab.user')
            body=body.replace('"DOMContentLoaded"','"lab:ready"')
            body=body.replace('event.key===','Lab.key(event.key)===').replace('event.key ===','Lab.key(event.key) ===') if p.name=="diary.js" else body.replace("event.key===", "Lab.key(event.key)===")
            body=body.replace('if (!kind.guide || (live && !NAV_REPRESENTATIVE_PHOTOS[kind.id]))','if (!kind.guide)')
            body=body.replace('if (!live) specimen.classList','if (kind.guide) specimen.classList')
            body=body.replace(r"/^representative-photos\/[a-z0-9-]+\.jpg$/.test(", "Lab.image(")
            body=body.replace("の代表写真","の試験用アイコン")
            body=body.replace("撮影日と記事の観察日が一致した記録です。","試験用に作成した観察記録です。")
            body=body.replace("選択週の合成候補・複数年の記録がある種数","選択週の合成候補・表示中の種数")
            body=body.replace('if (Lab.store.getItem(KEY)!==encoded) throw Error("write verification");',
                              'if (Lab.store.getItem(KEY)!==encoded) throw Error("write verification"); dispatchEvent(new Event("lab:saved"));')
            p.write_text(body,encoding='utf8')
    for n in (192,512):
        (shell/f'icon-{n}.png').write_bytes(icon(n))
    for name in ['boot.js','replica.js','lab.css','app.webmanifest']:
        shutil.copy(LAB/name,shell)
    assets={'/'+p.relative_to(shell).as_posix():sha256(p.read_bytes()).hexdigest()
            for p in sorted(shell.rglob('*')) if p.is_file()}
    sw=(LAB/'worker.js').read_text(encoding='utf8').replace('/*FILES*/',json.dumps(assets))
    (shell/'sw.js').write_text(sw.replace('BUILD_ID',sha256(sw.encode()).hexdigest()[:16]),encoding='utf8')
    data=[synthetic(1),synthetic(2)]
    summary=prepare(dict(result="success",published="fixture-2"),*data,"fixture-2")
    summary["digests"]=[]
    for rev in (1,2):
        (root/f'synthetic{rev}.json').write_text(json.dumps(data[rev-1],ensure_ascii=False,separators=(',',':')),encoding='utf8')
        summary['digests'].append(sha256((root/f'synthetic{rev}.json').read_bytes()).hexdigest())
    (root/'report.json').write_text(json.dumps(summary),encoding='utf8')
    for name in ['serve.py','start.bat','release.py','office.html','office.js']:
        shutil.copy(LAB/name,root)


if __name__=='__main__':
    build(Path(sys.argv[1]))
