"""Offline private snapshot. Reads deployed Git blobs and a locked, local Phase 3 cache."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from analyze import load_observations
from collect import HERE, ROOT, DATASETS, PORTAL_SHA, UNLISTED
from build_preview import generate, OUTLINES
from live_model import inventory, aggregate, season_words, HOLD, civil, annual_profile, SEASON_RULE

PAGES = "c3ab91e28de627120eddaeaec46116559ed16b28"
FIXED = "2cf2d8889a8f160bd62a022e2556938be1379ac2"
CACHE = "2d6dcd420ba2a350ebeab1fd77aa95f08435ad3f85923671951cfc5e18d23b9e"
PHOTO = {
    "aitake":"7488c61faf77b4b6bfae59f26429fcf92bd20ed85393ba0b023f0d63fbe7319b",
    "akayamadori":"454c5e4bba09b152cb2d1414904f4a6601bf56796857b7ff8749aec40b29069d",
    "aragekikurage":"d26648a845c0cf98bf1e2f45e3d21e31a8369952d1f37b41cd7de5131022ce89",
    "benitengutake":"276f876e04388fa6be1e4434d15ffe8b875c422cecc69c048d32e6fea5dbd45f",
    "chaamigasatake":"05397b9201bdda104d436705cd30d17b8e0aba7c6cdf10dca7f223f4510e1702",
    "dokuyamadori":"51fab1d67057631ab9dcce2afd63e6c108133053e8819a5cb0b8f87c6cdc762c",
    "hanaiguchi":"abc58aff5776aee3969050810aa3afd743c627589059fcc752ba0fc157c33cf6",
    "hiromenotogariamigasatake":"1a552344f4b46b78074edc85b6aeb4ee82b20018f87c0e8468f818e38e61cce7",
    "kaentake":"2c09478d69965b9707912def4bf3c0c7b95ee69a5a6296db532d93efbbeb05b7",
    "kiamiashiiguchi":"db5794d3ef8ab19828bc64f0b61c21add5296d0e47ecc0693c554544cdad48c8",
    "kiiroiguti":"7780c556ed426506746bf79b0b6bf807b7f7c3d416a32fff60676dda54bd03f4",
    "kikubanaiguchi":"602a4865fbac65f4048d5ff9c7cd7200c7319b33c958ff169af7debec5f1dc54",
    "kinigaiguchi":"b2aa106bc86013580766b6b39db51f82d2b5eb8ec599c79c474016c87c623294",
    "kotengutakemodoki":"5026e47d0f5016f236b8b7fc4c1706a5db5342377db5a40b3edf2b05faf82041",
    "kurokawa":"9798d0a42a0399237cb0540095cc72ae95a5c6cc742aecf98ee88591275dc149",
    "midorinigaiguchi":"eb3c5761eac5d26743f628095f6926c620850fbf77361d66f44a64ed5e28b9b3",
    "murasakiyamadoritake":"c88721a4ac64ddb095d34a60a8abb20a1eaad5f0cd6d8f5ecd0920cbfb609ca3",
    "mureoofusentake":"4832e26d251af5c81b4e304e3a401bf27acc43a7b359cca8c011511e5ba90051",
    "noutake":"93a7fa99232f793b2eb511951de49d819761f3933bb9a27ba9345a5bddbeb194",
    "ookitunetake":"6e26472a0684d48ba6debcb7b4c6e31331631f44af5d67ebd230d2c830de057a",
    "ooshirokarakasatake":"b0d5eba80163a374b1abf894074c83b798a7205983deb5532f912e01dfa2722f",
    "siroonitake":"671e60b812be93820b37bed73c9ddff85da772d7b62dea9cf44251685ba3fb5a",
    "tamachoreitake":"02b9285fb034a15e7d87c7e68914c68878d7215cb7f5781ebea505a9a31a9ac5",
    "tamagotengutakemodoki":"48bee7cb7465e0c1f9ef5682a014cf05bb8281a35fde871f8ff2b7b4b1f8767b",
    "tititake":"8c99e76befb5ac938e3c5bf9a5facf5543b06e6e4266d8135eadc3e6faa8be02",
    "tsubaaburashimeji":"5b825fb3979e6f01196ed742bdda4c9a0833157241804d06a6cb736acdb60232",
    "urabenigasa":"8ca16b221c5dc23b65c0b5add8c961bb3fd8b58d8ca0faf563ad7c53bdbac7ef",
    "usuhiratake":"cb5a6a35e65ba7c572645c9c83fec247e59c2232795bcfeea84a007d276978af",
    "usutake":"e8cd9db1bf69b7bab8bfe880d0bde3872d02bf37c111e7ec5796b2d97dd9e1c7",
    "yamadoritakemodoki":"2683dd2e10cbae124071a90e81919141285731c73561baa92fad92d2a3c4359b",
    "yanagimatsutake":"46cf2bcbc19ad287ce0b7e4a523aebddc863f3a76dffb9ac190aabc487fa8383",
    "akajikou":"62eccd4140c468b449bae219f9b132fd17d0eccc51a72cf977af579b9d86d2c0",
    "aorouji":"f0c158aa034151ee57e0542be8315a8829f026465cc1f40abd5a56d5588ec9e7",
    "asinagaiguti":"4f51262cfd7741183e12a1778c7a1d49907ca72b468eff9bf38acc8c8d59f99c",
    "beniiguti":"fd3b304caca0a514238cb89db0225488371875267ff793090676a3832b03a639",
    "budounigaiguchi":"2ce7178344dc76cb73f3b95fc7cd8f7603bb862053a76fef8a4f28a7b601a0ef",
    "chichiawatake":"dea7049a603d8b52c73a4d9eaf9a76736f277d5c28f0ca04e0a767938e2e27a0",
    "hebikinokomodoki":"0957007f9a2ea22c49ef47fcd65940e5840f7052065ca841de7c6e94e0766086",
    "hoteishimeji":"0934370960ff229b9a41dba27e3c3ad82bb783618be4b72aff99b30968dd2b42",
    "karakasatake":"b12ac3e62a3fb1342c915c32fff35bbef1d6f53a32f7b3b07898c3cbbd3dbfae",
    "kihoukitake":"99db7891a0aec77b504f5e33394a4dfb0b4bb40bdd138526d2f21aa96f13815a",
    "kiirosuppontake":"0444ba88813f5d44228380d202db44aa86dcef39a07a8233df4df092dd7f8215",
    "kinchawantake":"cd4460264a78601a6cf1f76334bca69619d90d0a705af60f72ca5a1b6e557397",
    "kitamagotake":"595ced6825c96368b7afa1d2e8ce7c75090c15de977c88d3adaeded9cdf8fa25",
    "kurifuusentake":"f8d4f86bd9db4c2d8f19c5b5503a9492415c05fdedbab0d150848736cf972d5c",
    "matsuouji":"f32485fc07fe8855b44b758d36bddd436b09b80f51d2cd746c6501435b93d6bd",
    "miyamatamagotake":"3ffc4ca96cbae592290d6424d97853f8ff8cf4697510493d794da6b956abbb05",
    "nakaguromorinokasa":"241d19b582d22131bc45436cb63082ba004d561e2ba23e486878a2b75c280986",
    "oonoutake":"f97c2548407d49405fb9b11fdb57489ed77457bc26d665b18a7057694d4ca6ea",
    "oowaraitake":"37df19c15ebc21459c936911b220a61206c5254a251d33619baf1a547f3485c8",
    "sakurasimejimodoki":"01fcd0d63742c7c00f682eb985bd119d4191846e9594f233b16725061f1d986d",
    "seitakaiguchi":"ac23288fcb79e8fa27f642dca5d3b49136ecf8680a232f4ea5e5272bb2d7bd99",
    "syougenji":"da2067a911c619bcf7336e9b40e8b325102c4079b71f596a3b76995bf9d5826a",
    "tamagotake":"26ff7f31a2472b92a11bdfc6e4aab5ed6794454003588590c8e8e0b9fe262c21",
    "tengutakedamasi":"cc869b02c062aaa9ab6988096f3ed496e006f497a27eeee60d794296dada516a",
    "togariamigasatake":"d1c6d9f3b199367f5a022aeec1e37f4141e155a9dc99489fe0faa94cb5b6ac83",
    "ukonhatsu":"28536f79758314e889e4065ff8ea158a0da8fc5ab7226c0e810ce5c743c3d0c6",
    "uraguronigaiguchi":"6ba094a5f949ed2930899d2b4c871b95a9877166a7eaf063c47dd671c08088f2",
    "usumurasakishimeji":"df58564028c5f50dbcd8ef3ff8349c53eb690107ad84f49f6790114a96687d1c",
    "yamadoritake":"cc57cc9a6041707afbec758d274d26c2149d8e0c1fa3beb622a00ce9d9b82f95",
    "yamaiguchi":"f9773bfa51edf735765d7fff409c3d571eab2bffa394c1056e24f5f491e55e51",
    "yashaiguchi":"608cc97f3d704ccc9cecf3e0e0a4968bd2c6f032e6838b0c513f949bc3830c01",
    "makukinugasatake":"14961b749064ce32f4a29e87c71362c08d0ac6097290e9077d559ce300d2f6f5",
    "dokutsurutake":"15cc2faba5b944934c56aa89b66975c5f8a60a2d2d7df9bfeb353c1496d69936",
    "amigasatake":"b4220ff7b3c5a6d47d271008190feb15786715efe6d3b96b59e0ac9562c63e7b",
    "enokitake":"78e402f237161dfa40f269b0bda97a76d16858c6b6ea8acdd4d21e88caf1f412",
    "hiratake":"19cf9f2a8a6dc0185c1c1421df5f88cacb22556f1efd0ee408c99771c2d00fe9",
    "kikurage":"ef196e9be498de39a9dc696023b802a0fda8772ca0a358959700f2727fe7e705",
    "shiitake":"713ee68b9c13c2407b14394f45a879505e91fab009590e9cf44e4b7ad5b9e393",
}


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def private(path):
    absolute=path.resolve()
    if any((p/".git").exists() for p in (absolute,*absolute.parents)) or absolute.is_relative_to(ROOT):
        raise ValueError("Keep private inputs and outputs outside Git")
    return absolute


def encode(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))


def catalogs(doc):
    masters = {r["mushroom_id"]:r for k in ("guide_expansion","mushroom_master")
               for r in doc["reference_data"][k]["entries"]}
    guides = {}
    for subject in doc["subjects"]:
        if not subject.get("knowledge_available"):
            continue
        k = subject["mushroom_master_id"]
        name = subject["gallery_name"]
        if not re.fullmatch("[a-z0-9_-]+",k) or k in guides or masters[k]["canonical_name_ja"]!=name or "/" in name:
            raise ValueError("Guide mapping changed")
        guides[k]=name
    return masters,guides


def published(pages, name):
    # Only bounded, already-rendered guide fields. Never output the source page, photo or article URLs.
    html=git("show",pages+":"+name+".html").decode()
    facts=dict(re.findall(r'(生態|生育環境|発生時期)</dt><dd class="fact-value">([^<]*)',html))
    refs=re.search(r'出典を見る</span>.*?<ul>(.*?)</ul>',html,re.S)
    scientific=re.search(r'<dd class="value scientific">([^<]+)',html)
    if not facts or not scientific:
        raise ValueError("Unknown public guide markup")
    return dict(scientific=unescape(scientific[1]).strip(),sources=refs[1].count("<li") if refs else 0,
                **{field:unescape(facts.get(label,"")).strip() for label,field in
                   [("生態","ecology"),("生育環境","habitat"),("発生時期","season")]})


def identity(master):
    return (master.get("canonical_name_ja"),(master.get("scientific_name") or {}).get("value"))


def snapshot(cache,pages,at,detail):
    if not re.fullmatch("[0-9a-f]{40}",pages) or not at.tzinfo:
        raise ValueError("Expected pinned pages SHA and timezone")
    git("merge-base","--is-ancestor",pages,"origin/gh-pages")
    deployment=git("log","-1","--format=%s",pages).decode().strip()
    main=re.search(r"hatena-photo-gallery@([a-f0-9]{40})",deployment)
    if not main:
        raise ValueError("Unrecognized deploy")
    git("merge-base","--is-ancestor",main[1],"origin/main")
    cutoff=at.astimezone(timezone(timedelta(hours=9))).date()
    fixed=git("show",FIXED+":portal-data.json")
    if sha256(fixed).hexdigest()!=PORTAL_SHA:
        raise ValueError("Unexpected fixed source")
    old,prior=catalogs(json.loads(fixed))
    deployed=datetime.fromisoformat(git("log","-1","--format=%cI",pages).decode().strip())
    source_date=deployed.astimezone(timezone(timedelta(hours=9))).date()
    if deployed>at:
        raise ValueError("Build date predates the deployment")
    source=git("show",pages+":portal-data.json")
    doc=json.loads(source)
    if not doc["production"]["cutover_active"] or doc["version"]!=1:
        raise ValueError("Invalid portal")
    master,guide=catalogs(doc)
    events,taken,quality=inventory(doc,guide,cutoff)
    keys=set(prior)|set(UNLISTED)
    if sha256(b"".join((cache/"gbif-v3"/(k+".json")).read_bytes() for k in sorted(keys))).hexdigest()!=CACHE:
        raise ValueError("Expected the original Phase 3 cache")
    _,rows,_=load_observations(cache,keys)
    subjects={s.get("mushroom_master_id") for s in doc["subjects"]}
    research=set(UNLISTED)-subjects
    catalog={}
    literature={}
    eligible=set()
    for k in sorted(guide.keys()|research):
        if k not in master:
            continue
        name,latin=identity(master[k])
        aligned=k in old and identity(old[k])==(name,latin) and bool(latin)
        if k in guide:
            fields=published(pages,name)
            aligned=aligned and latin==fields["scientific"]
            months=season_words(fields["season"])
            if aligned and fields["sources"] and k not in HOLD and months:
                literature[k]=months
        elif aligned:
            fields={"scientific":latin}
        else:
            continue
        if aligned:
            eligible.add(k)
        catalog[k]=dict(id=k,name=name,guide=k in guide,photographed=k in taken,**fields)
    vouchers={}
    audit=Counter()
    for k in sorted(eligible):
        units=set()
        for row in rows[k]:
            if row["agency"] not in DATASETS:
                continue
            day=civil(row["stamp"])
            if not day:
                audit["month_only_unused"]+=1
            elif day<cutoff and 1970<=day.year<=2025:
                audit["guide_days" if k in guide else "research_days"]+=1
                units.add((day,row["province"]))
        if units:
            vouchers[k]=sorted(units)
    event_keys={e[0] for e in events}
    for key,item in catalog.items():
        item["hasEvents"]=key in event_keys
        item["hasVouchers"]=key in vouchers
    for k in research-vouchers.keys():
        catalog.pop(k,None)
    # Never republish dated case examples or local place names in the text of the cards.
    for item in catalog.values():
        for field in ("habitat","season","ecology"):
            if re.search(r"\d+月\d+日|\d+年|市|郡|町|村|標高|https?://",item.get(field,"")):
                item[field]="詳細は図鑑でご確認ください"
    counts,forecast,daily=aggregate(cutoff,events,vouchers,literature,research,detail,daily=True)
    # Aggregated specimen periods only, within the archive control range.
    counts["national"]={k:v for k,v in counts["national"].items() if len(v)>=3}
    data=dict(annual=annual_profile(cutoff.year,events),filterVersion=SEASON_RULE,edition="personal",source="real",model="B-DE-F/5.0",generatedAt=at.isoformat(),
              asOf=str(cutoff),sourceDate=str(source_date),pages=pages,main=main[1],portalHash=sha256(source).hexdigest(),cache=CACHE,detail=detail,
              species=sorted(catalog.values(),key=lambda r:r["name"]),counts=counts,forecast=forecast,daily=daily)
    data["version"]=sha256(encode(data).encode()).hexdigest()
    if detail:
        data["outlines"]=OUTLINES
    totals=dict(photos=len(doc["observations"]),quality=dict(quality),events=len(events),
                eventSpecies=len({e[0] for e in events}),days=len({e[1] for e in events}),pictured=len(taken),
                city=sum(bool(e[3]) for e in events),unassigned=sum(e[2] in ("unknown","conflict") for e in events),
                guides=len(guide),external=len(vouchers.keys()&guide.keys()),research=len(vouchers.keys()&research),
                literature=len(literature),**audit,
                **{field:sum(bool(catalog[k][field]) and catalog[k][field]!="未確認" for k in guide)
                   for field in ("ecology","season","habitat","sources")})
    return data,totals


def build(output,cache,photo_dir,pages,at,detail,previous=None):
    output,cache=private(output),private(cache)
    if output.exists():
        raise ValueError("Use a new output directory")
    data,totals=snapshot(cache,pages,at,detail)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        temp=Path(tmp)/"build"
        generate(temp)
        site=temp/"personal"
        # A separate copy for opening synthetic test backups, never read by real mode.
        legacy=Path(tmp)/"legacy"
        shutil.copytree(site,legacy)
        shutil.move(legacy,site/"legacy")
        for unused in ("publication.html","publication.js"):
            (site/unused).unlink()
        if not detail:
            for filename,var in [("boundaries.js","NAV_BOUNDARIES"),("prefecture-outlines.js","NAV_PREFECTURE_OUTLINES")]:
                (site/filename).write_bytes(("globalThis."+var+" = [];\n").encode())
        (site/"demo.js").write_text("globalThis.NAV_DATA = "+encode(data)+";\n",encoding="utf-8")
        shutil.copyfile(HERE/"ui/live.js",site/"live.js")
        shutil.copyfile(HERE/"SOURCES.md",site/"SOURCES.md")
        for name in ("index.html","diary.html"):
            html=(site/name).read_text(encoding="utf-8")
            (site/name).write_text(adapt(html,data),encoding="utf-8")
        photos={}
        if photo_dir and pages==PAGES:
            for k,digest in PHOTO.items():
                image=private(photo_dir)/(k+".jpg")
                if not image.is_file():
                    continue
                raw=image.read_bytes()
                if sha256(raw).hexdigest()!=digest or b"Exif" in raw or b"http://ns.adobe.com" in raw:
                    raise ValueError("Unverified representative image")
                if not any(r["id"]==k and r["guide"] and r["photographed"] for r in data["species"]):
                    continue
                photos[k]="representative-photos/"+k+".jpg"
                (site/photos[k]).parent.mkdir(exist_ok=True)
                (site/photos[k]).write_bytes(raw)
            (site/"representative-photos.js").write_text("globalThis.NAV_REPRESENTATIVE_PHOTOS = "+encode(photos)+";\n",encoding="utf-8")
        report=dict(version=data["version"],pages=pages,main=data["main"],totals=totals,photos=len(photos))
        if previous:
            old=json.loads(private(previous).read_bytes())["totals"]
            report["changed"]=[k for k in sorted(totals.keys()|old.keys()) if totals.get(k)!=old.get(k)]
            old_file=previous.parent/"demo.js"
            if old_file.exists():
                prior=json.loads(old_file.read_text(encoding="utf-8").split(" = ",1)[1].strip().removesuffix(";"))
                report["changeFlags"]={k:prior.get(k)!=data[k] for k in ("species","counts","forecast","pages","cache")}
        (site/"build.json").write_text(encode(report)+"\n",encoding="utf-8")
        shutil.move(site,output)
    print(encode(report))


def adapt(html,data):
    scope="市域集計あり・端末内限定" if data["detail"] else "持ち出し用・地域内訳なし"
    html=html.replace("Ver.4.3","Ver.5.3").replace("その他の広域","全地域・その他")
    html=html.replace("</style>", "#candidate-entries{max-height:65vh;overflow:auto;padding:0 5px} .entries li{overflow-wrap:anywhere}</style>")
    html=html.replace('<p id="favorite-status"', '<label class="photo-note">写真の★を照合する場合のみ、この版の portal-data.json を選択（端末内のみ）<input id="local-portal" type="file" accept=".json"></label><p id="favorite-status"')
    html=html.replace('<script defer src="app.js">','<script defer src="live.js"></script><script defer src="app.js">')
    html=html.replace('<script src="diary.js">','<script src="boundaries.js"></script><script src="model.js"></script><script src="live.js"></script><script src="diary.js">')
    html=re.sub(r'<p class="preview-notice">.*?</p>',
        f'<p class="preview-notice"><strong>Ver.5.3 個人確認用 · 実資料</strong>｜{scope}　資料の基準日 {data["sourceDate"]}・生成 {data["generatedAt"][:16].replace("T"," ")} JST</p>',html)
    html=re.sub(r'<p>記録・候補はすべて合成.*?</p>',
        '<p>ブログは同じ種・同日を1件とします。標本は3種以上ある週・月だけを表示します。探索の偏りがあるため、未記録でも発生していないとは限りません。'
        '過去は基準日に揃えた7日区切り。注目は28日以内かつ42日以内に2観察日以上。季節は56日以内。別の年の同じ時期も含めます。'
        '図鑑の出典は各図鑑ページで確認できます。外部資料は国内9標本コレクション（1970～2025年、種・日・広域で集約）。'
        '出典・利用条件は同梱の SOURCES.md を参照してください。未撮影は採用可能な撮影記録がない状態です。'
        '発生確率や食用の判断には使えません。</p>',html)
    html=html.replace("合成記録の地域・週","選択した地域・週").replace("実データで利用を検討する場合も、","")
    html=html.replace("週の開始日","週に含まれる日")
    html=html.replace('<a class="pill" href="publication.html">公開範囲の設定（試作）</a>',
                      '<a class="pill" href="legacy/diary.html">旧版の合成履歴</a>')
    html=re.sub(r'<p class="demo">.*?</p>',
        '<p class="demo">実資料版・個人用。旧版の試験履歴とは別にこのブラウザに保存します。自動収録・外部送信はありません。</p>',html)
    if not data["detail"]:
        html=html.replace('<a class="pill" href="legacy/diary.html">','<a class="pill" href="legacy/index.html">地図の操作例（合成）</a> <a class="pill" href="legacy/diary.html">')
    return html.replace("フォームの地域と日付で模擬候補を保存します。","発生ナビから引き継いだ週の順位を固定します。").replace("模擬候補を保存","この週の候補を保存")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path)
    cli.add_argument("cache",type=Path)
    cli.add_argument("--photos",type=Path)
    cli.add_argument("--pages",default=PAGES)
    cli.add_argument("--at",type=datetime.fromisoformat,default=datetime.now(timezone(timedelta(hours=9))).replace(microsecond=0))
    cli.add_argument("--local-detail",action="store_true")
    cli.add_argument("--previous",type=Path)
    a=cli.parse_args()
    if not a.at.tzinfo: cli.error("Use ISO time with time zone")
    build(a.output,a.cache,a.photos,a.pages,a.at.astimezone(timezone(timedelta(hours=9))),a.local_detail,a.previous)
