# 元データと利用条件　2026年12月30日確認

## 収録データ

- © OpenStreetMap contributors — [著作権とライセンス](https://www.openstreetmap.org/copyright)。OSM地物の抽出・変換部分は [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) で提供します。地図画像は描画成果物。ODbL 4.3〜4.6に従い、出典表記、ライセンスの案内と、派生DBまたは変更を再現できる機械可読の差分・手順を無償提供できる状態を維持してください。広域ファイルのうち地物は公開の派生DBです。dev/extract.py、build.py、origins.jsonに対象・処理と版を記載。再配布時は出典表示を残し、対応する広域ファイル・仕様・再現手順も一緒に提供。地物の取り出しは dev/unpack.py。私的な地図範囲や記録を提供する必要が生じる構成は採用しません。配布と個人の記録を分離してください。
- [Geofabrik Japan](https://download.geofabrik.de/asia/japan.html) の中部・四国・近畿の一般配布 .osm.pbf、2026-12-28版を固定。通常は日次更新。中部は #242 の検査済み原本を再利用。四国・近畿は公表MD5と照合し、全原典はSHA-256で固定。個々の地域の取得元、原本バイト数、日付は dev/origins.json。行政界外にバッファがあっても隣の配布地方のデータは保証しません。[OSMの公式配信タイル](https://operations.osmfoundation.org/policies/tiles/) と検索APIは使用していません。
- [Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) のSkadi 1度角 HGT 8点。[原典一覧](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) と[処理説明](https://github.com/tilezen/joerd)。SRTM data courtesy of the U.S. Geological Survey. GMTED2010 data courtesy of the U.S. Geological Survey. © COPYRIGHT (2000) BY THE UNITED STATES GOVERNMENT. NO COPYRIGHT CLAIMED UNDER TITLE 17 U.S.C. Global ETOPO1, NOAA National Geophysical Data Center, Amante & Eakins (2009), doi:10.7289/V5C8276M. 対象地域のUSGS・NOAA公開資料に基づく合成標高。陰影・補間・等高線処理を加えています。原典の公開時期と今回の取得日は別です。Skadiは過去の標高モデルで固定更新周期を想定しません。海面下の負値は表示対象外。詳細な水深図や現地の安全判断には使用不可。追加地域の原典は再確認が必要です。
- 今回は上記以外の地図を新規地図に合成していません。比較画面の旧版は #242 の「富士山・登山道」（OSM＋Mapzen/USGS）。地図選択・生成・復号中の外部問い合わせはありません。使用言語、OS、フォントの違いで文字幅やJPEGに差が出ます。

## 今回収録しなかった候補

|候補と資料|取得・品質・更新|オフラインと再配布の判断|
|---|---|---|
|[国土地理院 基盤地図情報](https://service.gsi.go.jp/kiban/)・数値標高モデル|地図情報と細かな標高をメッシュ別に選択。1/5/10m等の提供範囲と更新時期は製品別。利用者登録等の確認が必要|[測量成果ワンストップ](https://service.gsi.go.jp/onestop/)で複製・使用の手続を判断。個別の成果・加工・配布目的が未確定のため未取得|
|[地理院タイル](https://maps.gsi.go.jp/development/ichiran.html)・写真・陰影|資料年ごとに異なる。閲覧と一括取得・保存を区別|[地理院地図利用規約](https://maps.gsi.go.jp/help/termsofuse.html)・出典・第三者権利・処理負荷を確認。未取得|
|[国土数値情報](https://nlftp.mlit.go.jp/ksj/)|行政界、土地利用メッシュ、河川など。データ別の整備年・配布単位|利用規約と個別条件、出典・加工表示を確認してから。行政界と土地利用の対照候補|
|[環境省 生物多様性センター](https://www.biodic.go.jp/ikimonomap.html)|現存植生図等。調査時期、縮尺、群落分類に注意|公開GISでも成果別の利用条件・再配布範囲を要確認。未取得|
|[林野庁 森林生態系多様性基礎調査](https://www.rinya.maff.go.jp/j/keikaku/tayouseichousa/chousakekka.html)|樹種、プロット調査。樹種面分布と調査点を区別|研究者向け申請等あり。未申請・未取得|
|[産総研 シームレス地質図](https://gbank.gsj.jp/seamless/use.html)|20万分の1、V2ベクトル等。小範囲の地層断定には粗い|利用規約と出典表記を維持し、配布版を固定して追加する候補|
|[農研機構 日本土壌インベントリー](https://soil-inventory.rad.naro.go.jp/)|デジタル土壌図等。整備年・縮尺・対象地域を区別|CC BY 4.0の対象資料を選び、出典・変更を明記して別レイヤーにする候補|
|気象・標高派生量|#231での時系列研究を参照。斜面方位や傾斜を別途計算可能|日時・位置誤差・メッシュ対応とライセンスの確認後に別管理|

未取得データの容量と更新周期は今回の実測値に含めません。これらは将来の判断材料です。権利条件は新しい版を取得する前に原典を再確認してください。
