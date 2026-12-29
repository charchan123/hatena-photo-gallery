# 公開試験図の選定と条件　2026-12-30
一般に知られた渓谷、火口湖、火山を選び、高低差と道、水面、範囲の比較に使用。本人の探索履歴を選定に使っていない。地図と写真の組合せはすべて架空。登山・通行判断には使えません。
## 収録したもの
- 米国2地域は [USGS Topo](https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer) の地名・道路・歩道等・水系・植生・等高線・陰影のある合成図。記号や収録テーマは地域と縮尺に依存し、通行可否や登山道を網羅しない。米国図上の標高表記はフィートの場合あり。別表示の推定標高はm。
- [USGS利用条件](https://www.usgs.gov/faqs/what-are-terms-uselicensing-map-services-and-data-national-map) は無料・public domain。ダウンロードした地図サービスのデータを家族用に保存・加工・オフライン利用、配布、後続Androidでの利用が可能。Map services and data available from U.S. Geological Survey, National Geospatial Program. 古いGeoPDF等にある商用道路の例外を含む印刷図や航空写真は未使用。
- [AWS Open Data](https://registry.opendata.aws/terrain-tiles/) の Mapzen Terrain Tiles / Terrarium Z12。[原典と帰属](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) に従い USGS 3DEP / SRTM・GMTED2010 陸域の公開データを丸め・再標本化。SRTM data courtesy of the U.S. Geological Survey. © COPYRIGHT (2000) BY THE UNITED STATES GOVERNMENT. NO COPYRIGHT CLAIMED UNDER TITLE 17 U.S.C. この3地域に限る。国別・海域別の条件を他地域に一般化しない。富士山は地形を自作し、街路・登山道・水系の詳細は未収録。元DEM・補間・測定時期等で誤差がある。
- 両配信元で今回の公開データに保存期限・最低キャッシュ期間・定量的な取得上限の指定は参照資料で確認できず。大量API取得の許可と解釈せず、固定小範囲・逐次・既取得分を再使用。アカウント・キー不要。配信停止・更新はあり得る。出典URLと原本ハッシュは MAP-ORIGINS.json。アクセス先にIP、タイル番号が渡るため、開発用 build_maps.py は非公開情報から隔離し固定例以外に使用しない。
## 未収録の候補
- [国土地理院](https://maps.gsi.go.jp/help/termsofuse.html) の[タイル別条件](https://maps.gsi.go.jp/development/ichiran.html)と[測量成果の手続](https://www.gsi.go.jp/LAW/2930-index.html)。無償での閲覧、リアルタイム読込時の出典表示と一覧リンク、家庭内利用とオフライン配布を個別に判定する。標準・淡色地図など基本測量成果は測量法の確認が必要。陰影起伏等の出典明示区分、DEM、空中写真の時期・第三者権利、加工表示も資料ごとに確認。過負荷は遮断対象。共通の保存期限・一括取得許容量は確認できず。国内詳細図とAndroidへの転用は利用態様を決めて再判定する。
- [OpenStreetMapのデータ](https://www.openstreetmap.org/copyright) はODbL。道路・登山道・河川等の抽出をオフラインで自前描画する案。データ入手元の利用条件に従い、© OpenStreetMap contributors、ライセンス案内、派生DB公開利用時の継承・提供義務を確認。私的利用だけと外部配布を分ける。編集APIを閲覧収集に使わない。[公式ラスター配信](https://operations.osmfoundation.org/policies/tiles/) はオフライン先読み禁止。通常表示のHTTPキャッシュ指示を尊重し、読めない場合の最低7日も先読み許可ではない。PC、Androidとも公式タイル一括取得はしない。
- 更新時は利用条件を再確認。試験地図を含むファイルの引き渡し時にはこの文書も残す。

## 再開後に追加した国内詳細図3点
上記の未収録は最初の3点について。今回追加した本栖湖北部・中ノ倉、竜ヶ岳・朝霧高原、富士山・登山道では **© OpenStreetMap contributors** の地物を独立に描画し、Mapzen / USGS SRTM の陰影と合成した。背景色は標高と陰影の表現を含み、森林実測や植生分類に使えない。
- 既存の掛川試験（KAKEGAWA-GPS-TEST.md）と同様のOSM生データ＋標高方式。以前の試験図の位置・履歴は流用しない。#223と#230のbuild-terrain.pyは主にDEMを描画。今回のOverpassの限定問合せは応答エラー、描画には使わず、[Geofabrik中部](https://download.geofabrik.de/asia/japan/chubu.html)の匿名化済み配布抽出物 chubu-261228.osm.pbf を1回取得。配布元チェックサム一致。公式タイル・編集API不使用。中部全体のファイルは同梱しない。
- [OSM著作権表示](https://www.openstreetmap.org/copyright)・[表示ガイド](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines)・[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) の4.3〜4.6を確認。OSMデータはODbL。出典表示を保ち、派生DBを同ライセンスで扱う。地図画像は描画成果物。派生DB提供に備え、地図ZIPの中に機械可読の抽出データと再現手順を提供。OSM部分の抽出・分類の変更方法も extract_jp.sh と build_japan.py に収録。地図を他者に渡す場合も権利表示と派生データ・手順を一緒に無償提供する。非公開の観察記録は入力・出力とも含めない。ローカル加工・保管・家族利用と将来のAndroidでの描画でも表示条件を維持。利用期間の一律上限を確認していない。大規模な自動収集の許可とはみなさない。
- 道の色は分類の目安。trackは林道を含み得る作業道等、path等は登山道を含み得る歩道等。林道や登山道であることを一律に保証しない。元データに欠落や古い情報があり得る。切り出し時に一部ポリゴンで不正形状の警告・除外があったため、特に面の網羅性は未確認。収録名称と描画候補の件数は MAP-JP.json。分割線・外接矩形による集計で実在路線数ではない。
