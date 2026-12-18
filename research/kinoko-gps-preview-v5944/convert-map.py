"""Offline, read-only raster MBTiles -> KNMAP42. No network, no GPS, no source modifications.
Python 3.9+ stdlib. Only 256x256 PNG/JPEG/WebP XYZ tiles, z12..18, bounded output.
"""
from __future__ import annotations
import argparse, hashlib, json, os, pathlib, sqlite3, struct, tempfile
MAX_SOURCE=128*1024*1024
MAX_TILES=4096
MAX_TILE=256*1024
MAX_INDEX=2*1024*1024
MAGIC=b"KNMAP42\n"

def dimensions(b: bytes) -> tuple[str,int,int]:
    if len(b)>=24 and b.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png',*struct.unpack_from('>II',b,16)
    if len(b)>=30 and b[:4]==b'RIFF' and b[8:12]==b'WEBP':
        tag=b[12:16]
        if tag==b'VP8X':return 'image/webp',1+int.from_bytes(b[24:27],'little'),1+int.from_bytes(b[27:30],'little')
        if tag==b'VP8L' and b[20]==0x2f:
            v=int.from_bytes(b[21:25],'little');return 'image/webp',1+(v&0x3fff),1+((v>>14)&0x3fff)
        if tag==b'VP8 ' and b[23:26]==b'\x9d\x01\x2a':
            w,h=struct.unpack_from('<HH',b,26);return 'image/webp',w&0x3fff,h&0x3fff
    if b[:3]==b'\xff\xd8\xff':
        n=2
        while n+4<=len(b) and b[n]==255:
            while n<len(b) and b[n]==255:n+=1
            if n+3>len(b):break
            m=b[n];n+=1
            if m in (0xd9,0xda):break
            ln=int.from_bytes(b[n:n+2],'big')
            if ln<2 or n+ln>len(b):break
            if m in (0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf) and ln>=7:
                h,w=struct.unpack_from('>HH',b,n+3);return 'image/jpeg',w,h
            n+=ln
    raise ValueError('Unsupported raster image header')

def convert(inp,out,title,attribution,revision,style,kind='local'):
    inp=pathlib.Path(inp).resolve();out=pathlib.Path(out).resolve()
    if not inp.is_file() or inp==out or out.exists() or out.suffix.lower()!='.kmap':raise ValueError('Select a new .kmap output; the input is read-only')
    for label,v,n in [('title',title,80),('attribution',attribution,200),('revision',revision,80)]:
        if not v or not v.strip() or len(v)>n:raise ValueError(label+' is empty or too long')
    if style not in ('topo','pale','aerial','other') or kind not in ('local','synthetic'):raise ValueError('Invalid map type')
    out.parent.mkdir(parents=True,exist_ok=True)
    # Immutable is intentionally not used: valid SQLite WAL read-only logic is retained.
    con=sqlite3.connect(inp.as_uri()+'?mode=ro',uri=True)
    temp=None
    try:
        con.execute('PRAGMA query_only=ON');con.execute('PRAGMA trusted_schema=OFF')
        # The source may include other zoom levels; deliberately ignore them.
        count=con.execute('SELECT count(*) FROM (SELECT 1 FROM tiles WHERE zoom_level BETWEEN 12 AND 18 LIMIT 4097)').fetchone()[0]
        if not 1<=count<=MAX_TILES:raise ValueError('No z12-18 tiles or too many tiles (>4096); crop the source to a smaller region')
        index=[];offset=0;seen=set()
        # First write tile bytes to a temporary bounded local file without retaining images in RAM.
        with tempfile.TemporaryFile() as payload:
            for z,x,tms,data in con.execute('SELECT zoom_level,tile_column,tile_row,tile_data FROM tiles WHERE zoom_level BETWEEN 12 AND 18 ORDER BY zoom_level,tile_column,tile_row'):
                if type(z)!=int or type(x)!=int or type(tms)!=int or not (12<=z<=18 and 0<=x<2**z and 0<=tms<2**z):raise ValueError('Invalid tile coordinates')
                y=2**z-1-tms # MBTiles TMS -> XYZ, crucial.
                if (z,x,y) in seen:raise ValueError('Duplicate tile')
                seen.add((z,x,y))
                if not isinstance(data,bytes) or not 16<=len(data)<=MAX_TILE:raise ValueError('Tile too large or invalid')
                mime,w,h=dimensions(data)
                if (w,h)!=(256,256):raise ValueError('Only 256x256 tiles are supported')
                if offset+len(data)>MAX_SOURCE-MAX_INDEX-12:raise ValueError('Source payload exceeds 128 MiB bound')
                index.append(dict(z=z,x=x,y=y,offset=offset,length=len(data),sha256=hashlib.sha256(data).hexdigest(),mime=mime))
                payload.write(data);offset+=len(data)
            if len(index)!=count:raise ValueError('Source changed during read')
            raw=json.dumps(dict(schema=1,kind=kind,style=style,title=title.strip(),attribution=attribution.strip(),revision=revision.strip(),tiles=index),ensure_ascii=False,separators=(',',':')).encode()
            if len(raw)>MAX_INDEX:raise ValueError('Index too large')
            fd,temp=tempfile.mkstemp(prefix='.kmap-',dir=out.parent)
            with os.fdopen(fd,'wb') as f:
                f.write(MAGIC+struct.pack('<I',len(raw))+raw)
                payload.seek(0)
                while chunk:=payload.read(1024*1024):f.write(chunk)
                f.flush();os.fsync(f.fileno())
            # Exclusive target creation, no overwrite. Copy verified temp in bounded chunks.
            try:
                with out.open('xb') as f,open(temp,'rb') as src:
                    while chunk:=src.read(1024*1024):f.write(chunk)
            except FileExistsError:raise
            except BaseException:
                try:out.unlink()
                except OSError:pass
                raise
        return len(index),out.stat().st_size
    finally:
        con.close()
        if temp:
            try:os.unlink(temp)
            except OSError:pass

def gui():
    import tkinter as tk
    from tkinter import filedialog,simpledialog,messagebox
    root=tk.Tk();root.withdraw()
    try:
        inp=filedialog.askopenfilename(title='利用条件を確認済みのラスターMBTilesを選ぶ',filetypes=[('MBTiles','*.mbtiles'),('All files','*.*')])
        if not inp:return
        if not messagebox.askyesno('利用条件','この地図の端末内保存を提供元の利用条件が認めていますか？\n不明な場合は中止してください。元ファイルは読み取りのみです。'):
            return
        out=filedialog.asksaveasfilename(title='新しい .kmap ファイルの保存先',defaultextension='.kmap',filetypes=[('KMAP','*.kmap')])
        if not out:return
        title=simpledialog.askstring('名称','地図の名称',initialvalue='探索用地図');attribution=simpledialog.askstring('出典','提供元・出典URL・必要なクレジット（200字以内）');revision=simpledialog.askstring('版','データの版・更新日',initialvalue='未確認')
        style=simpledialog.askstring('種類','topo / pale / aerial / other のいずれか',initialvalue='topo')
        if not all((title,attribution,revision,style)):return
        n,b=convert(inp,out,title,attribution,revision,style)
        messagebox.showinfo('完了',f'{n}タイル / {b:,}バイト\n.kmapを端末にコピーし、地図準備から選択してください。')
    except Exception:
        messagebox.showerror('変換失敗','形式・縮尺・容量・重複・出典・既存ファイル名を確認してください。元ファイルは変更していません。')
    finally:root.destroy()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',nargs='?');p.add_argument('output',nargs='?')
    p.add_argument('--title');p.add_argument('--attribution');p.add_argument('--revision');p.add_argument('--style',choices=['topo','pale','aerial','other'],default='topo')
    p.add_argument('--rights-confirmed',action='store_true');p.add_argument('--synthetic',action='store_true',help='Mark only genuinely fictional test maps; not shown in real GPS mode')
    p.add_argument('--gui',action='store_true')
    a=p.parse_args()
    if a.gui or not a.input:gui();return
    if not (a.output and a.title and a.attribution and a.revision and a.rights_confirmed):p.error('output, title, attribution, revision and --rights-confirmed are required')
    try:
        n,b=convert(a.input,a.output,a.title,a.attribution,a.revision,a.style,'synthetic' if a.synthetic else 'local')
        print(f'Converted {n} tiles, {b} bytes. No files sent over network.')
    except Exception:raise SystemExit('Conversion failed: check format, limits, attribution, and a new output filename. Input unchanged.')
if __name__=='__main__':main()
