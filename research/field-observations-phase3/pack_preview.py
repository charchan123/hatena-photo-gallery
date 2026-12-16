"""Create two allowlisted ZIPs. Detailed builds and runtime user data are never packaging inputs."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

from build_preview import generate, PERSONAL, SHARED, HERE
from build_live import private, build, PHOTO
from verify_live import read


def files(root):
    return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob("*") if p.is_file()}


def check(root,personal,baseline):
    bundle=files(root)
    if any(p.is_symlink() for p in root.rglob("*")):
        raise ValueError("Links not allowed")
    if not personal:
        if bundle!=files(baseline/"public") or read(root)["source"]!="synthetic":
            raise ValueError("Public edition must match clean synthetic build")
        if set(bundle)!=set(SHARED)|{"demo.js","index.html","app.js"}:
            raise ValueError("Unexpected public asset")
        return bundle
    data=read(root)
    if (data["detail"] or data["source"]!="real" or set(data["counts"])!={"all","national"}
            or set(data["forecast"])!={"all"} or set(data.get("daily",{}))!={"all"} or "outlines" in data):
        raise ValueError("Not a portable snapshot")
    if set(data)!={"source","detail","edition","species","forecast","counts","version","asOf",
                   "generatedAt","model","cache","portalHash","pages","main","annual","filterVersion","daily","sourceDate"}:
        raise ValueError("Unexpected fields")
    for bins in data["counts"].values():
        for period,counts in bins.items():
            if not re.fullmatch(r"(?:w-[1-9]\d*|\d{4}-(?:0[1-9]|1[0-2]))",period) or len(counts)<3:
                raise ValueError("Invalid or small period")
    legacy=files(baseline/"personal")
    expected={**{"legacy/"+k:v for k,v in legacy.items()},
              **{k:v for k,v in legacy.items() if k not in {"publication.html","publication.js"}}}
    expected["live.js"]=(HERE/"ui/live.js").read_bytes()
    expected["SOURCES.md"]=(HERE/"SOURCES.md").read_bytes()
    for k in ("demo.js","representative-photos.js","index.html","diary.html","build.json"):
        expected[k]=bundle[k]
    for k,var in [("boundaries.js","NAV_BOUNDARIES"),("prefecture-outlines.js","NAV_PREFECTURE_OUTLINES")]:
        expected[k]=("globalThis."+var+" = [];\n").encode()
    for key,digest in PHOTO.items():
        name="representative-photos/"+key+".jpg"
        if name in bundle:
            if sha256(bundle[name]).hexdigest()!=digest:
                raise ValueError("Unexpected image")
            expected[name]=bundle[name]
    if expected!=bundle:
        raise ValueError("Unrecognized code or asset")
    for key,raw in bundle.items():
        if key.endswith((".jpg",".webp")) and any(tag in raw for tag in [b"Exif",b"EXIF",b"XMP ",b"ns.adobe.com"]):
            raise ValueError("Image metadata")
        if key in ("demo.js","build.json","representative-photos.js"):
            if re.search(r"observation_id|article_id|https?://|\.map\b|latitude|longitude|標高|\d+月\d+日|gbif-v3|appendLog|reviewRows",raw.decode(),re.I):
                raise ValueError("Unexpected record content")
    return bundle


def archive(out,assets):
    stream=BytesIO()
    with ZipFile(stream,"w") as z:
        for name,body in sorted(assets.items()):
            z.writestr(ZipInfo(name),body,compress_type=ZIP_DEFLATED)
    with ZipFile(stream) as z:
        if z.testzip() or {k:z.read(k) for k in z.namelist()}!=assets:
            raise ValueError("Archive mismatch")
    with out.open("xb") as dest:
        dest.write(stream.getvalue())
    print(out.name,len(assets),sha256(stream.getvalue()).hexdigest())


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("portable",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("cache",type=Path)
    cli.add_argument("--photos",type=Path)
    args=cli.parse_args()
    root,out=private(args.portable),private(args.output)
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        base=Path(tmp)/"synthetic"
        generate(base)
        public=check(base/"public",False,base)
        personal=check(root,True,base)
        # Rebuild without any private-regional flag. Reject edited or stale files.
        from datetime import datetime
        live=read(root)
        rebuilt=Path(tmp)/"portable"
        build(rebuilt,args.cache,args.photos,live["pages"],datetime.fromisoformat(live["generatedAt"]),False)
        if files(rebuilt)!=personal:
            raise ValueError("Non-reproducible output")
        for edition,assets,start in [
            ("public",public,"合成データの表示例です。実際の発生情報は含みません。"),
            ("personal",personal,"個人確認専用。再配布・公開はしないでください。地域別の実集計は入っていません。\n"
             "地図の操作例・旧版の日誌は合成データ専用です。旧版の履歴と下書きは旧版側で取り込んでください。\n"
             "この版の操作確認も架空のメモを使い、バックアップは個人で保管してください。")]:
            assets["START.txt"]=("キノコ発生ナビ Ver.5.3\nすべて展開し、index.html を Chrome または Edge で開きます。\n"
                                 +start+"\n図鑑など外部リンクのみインターネット接続が必要です。\n").encode("utf-8-sig")
            archive(out/("kinoko-field-v53-"+edition+".zip"),assets)


if __name__=="__main__":
    main()
