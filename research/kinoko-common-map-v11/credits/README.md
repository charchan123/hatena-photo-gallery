# 公開素材の来歴と再利用　2027-01-02
© OpenStreetMap contributors — https://www.openstreetmap.org/copyright
OSM由来の地物、検索名、道路、森林等の派生データベースは ODbL 1.0。https://opendatacommons.org/licenses/odbl/1-0/ 4.3〜4.6。データを含む配布物には表示とライセンス案内を残す。公開利用には対象の派生DBまたは必要な変更一式を機械可読かつ無償で提供できる状態を維持する。暗号化した私的な切出しを公開しない。本体は配布元の固定された非暗号化の富士体験DB全体を含む。開発者向けに次の手順で取り出せる。

1. sample.js をテキストで読み、両端の二重引用符の間をBase64復号して fuji.kbase にする。Python 例は下記。registry.js の fileHash と長さを確認する。
2. 本体ルートから python credits/unpack.py fuji.kbase features.jsonl を実行。既存ファイルに上書きしない。展開確認95,368行（区画で重複あり）。各行は変換内ID、分類、名称、旗、経緯度の十万倍整数の交互列を含むパス群。旗の1は橋、2はトンネル、4は通行制約の一部。分割・区画間反復があるためID単独で同一形状を意味しない。
3. 他3地域の広域DBは1.0納品のまま同じ方法で抽出可能。配布地域を追加するときは該当の派生DBも提供する。原典からの変換は同梱のextract.py・build.pyを参照。これらは参照用でアプリから実行しない。環境や日付で再構築物のハッシュは変わる。無審査で許可一覧に加えない。

```python
from pathlib import Path
from base64 import b64decode
with Path("fuji.kbase").open("xb") as f:
    f.write(b64decode(Path("sample.js").read_text().split('"')[1],validate=True))
```

Geofabrik Japan https://download.geofabrik.de/asia/japan.html 中部・近畿・四国の261228版PBFを使用。日付は版識別。2026-12-30に前工程で取得・確認（中部は再利用のため初回取得日不詳）。原本別URL、長さ、確認日、SHA-256は本体 origins.json。2027-01-02にローカル原典11点と固定4広域を再照合した。原典サーバーの現行ファイルを再取得した証明ではない。地域の矩形と対応するPBFは registry.js。座標は経度・緯度。0.05度区画に抽出し、線と面は必要に応じて分割。概略図は同じ地物と標高から作成。名寄せや地域外の連続性、規制、通行可否は保証できない。

陰影・等高線は Mapzen Terrain Tiles Skadi の角度1秒、3601×3601の8区画から2秒ごとに間引き・補間。標高原典の更新日・個別画素の寄与元は不詳。USGS SRTM/GMTED2010、NOAA ETOPO1 等の表記は同梱 SOURCES-v10.md 参照。原典案内 https://registry.opendata.aws/terrain-tiles/ と https://github.com/tilezen/joerd/blob/master/docs/attribution.md を再確認。対象地域・素材変更時には個別の権利確認が必要。地図画像の出典、加工説明を残す。OSM公式タイルは使用しない。
