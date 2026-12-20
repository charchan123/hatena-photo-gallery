"""Optional Windows GUI for rights-cleared local elevation GeoTIFF; no network."""
import importlib.util, pathlib, tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
root=tk.Tk();root.withdraw()
try:
    spec=importlib.util.spec_from_file_location('terrain',pathlib.Path(__file__).with_name('build-terrain.py'));mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    inp=filedialog.askopenfilename(title='利用条件確認済みの標高GeoTIFF（EPSG:4326）',filetypes=[('GeoTIFF','*.tif *.tiff')])
    if inp and messagebox.askyesno('利用条件','提供元の加工・私的端末内保存条件を確認しましたか？\n機密地点は入力しないでください。外部通信・元ファイル変更はありません。'):
        out=filedialog.asksaveasfilename(title='新しい地図パッケージ',defaultextension='.kmap',filetypes=[('地図','*.kmap')])
        if out:
            lat=simpledialog.askfloat('中心','公開・非機密地域の緯度',minvalue=-80,maxvalue=80)
            lon=simpledialog.askfloat('中心','公開・非機密地域の経度',minvalue=-179,maxvalue=179)
            radius=simpledialog.askinteger('範囲','中心から四方の半幅 m',initialvalue=1000,minvalue=100,maxvalue=5000)
            lo=simpledialog.askinteger('最低縮尺','ズームレベル',initialvalue=14,minvalue=12,maxvalue=18)
            hi=simpledialog.askinteger('最高縮尺','ズームレベル',initialvalue=17,minvalue=12,maxvalue=18)
            title=simpledialog.askstring('名称','地図名')
            attribution=simpledialog.askstring('出典','出典・提供者・URL・加工の説明（200字以内）')
            rev=simpledialog.askstring('版','原データの取得日またはデータ版')
            if all(x is not None for x in (lat,lon,radius,lo,hi,title,attribution,rev)):
                mod.build(inp,out,lat,lon,radius,lo,hi,title,attribution,rev)
                messagebox.showinfo('完了','新しい .kmap を作成しました。Androidの地図準備で選択してください。')
except (ImportError,ModuleNotFoundError):messagebox.showerror('必要ライブラリ','Python、NumPy、Pillow、contourpy を公式配布から導入してください。MAP-GUIDE.md参照。')
except Exception:messagebox.showerror('変換停止','座標系・標高単位・欠損・サイズ・範囲・利用条件・出力ファイル名を確認してください。元ファイルは変更していません。')
finally:root.destroy()
