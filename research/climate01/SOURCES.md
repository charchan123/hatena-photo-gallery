# 出典・利用条件と継続取得の判断

確認日 2026-12-23（日本時間）。「採用」はこの試験に使用したもの。候補のうち利用範囲を確定できないものはURLと選定理由だけを残した。リンク先の例外、第三者権利、改訂を再取得時に再確認する。

## 公開記録・標本

[公開ブログ](https://exsudoporus-ruber.hatenablog.jp/)・[公開図鑑](https://charchan123.github.io/hatena-photo-gallery/) の公開済みメタデータから種名・日・地域・件数を計算。記事本文・写真・撮影機材・座標は配布物に含めない。出典のGit版は PROGRESS.md と inventory.json。分類は同リポジトリの data/mushroom-master.json と公開版、表示用生態は data/taxonomy-display-ja.json。生態別に用いた資料のIDとURLは配布データ ecology-sources.csv。

[GBIF API](https://techdocs.gbif.org/en/openapi/v1/occurrence) と[引用方法](https://www.gbif.org/citation-guidelines)を確認。日本・1970〜2025年、分類名の完全照合後、標本は300行ずつ最大1,200行、画像付き観察はメタデータ300行まで。無料の検索API、混雑時打切り・キャッシュ再利用。大規模更新・外部発表では登録が必要な正式ダウンロードとDOIを優先する。今回は索引検索で、固定DOIの取得はない。個票、画像、採集者、標本番号は同梱しない。以下は #211 の出典台帳を継承。採用時には行ごとにCC BY 4.0またはCC0を検査した。

| コード | 出典 | 利用条件 |
| --- | --- | --- |
| TNS | [国立科学博物館 菌類標本](https://www.gbif.org/dataset/96029706-f762-11e1-a439-00145eb45e9a)、DOI 10.15468/y8xhm7 | CC BY 4.0 |
| KPM | [神奈川県立生命の星・地球博物館 菌類標本](https://www.gbif.org/dataset/96001198-f762-11e1-a439-00145eb45e9a) | CC BY 4.0 |
| IBA | [ミュージアムパーク茨城県自然博物館 菌類標本](https://www.gbif.org/dataset/81251eee-f762-11e1-a439-00145eb45e9a) | CC BY 4.0 |
| GUN | [群馬県立自然史博物館 菌類標本](https://www.gbif.org/dataset/95f62232-f762-11e1-a439-00145eb45e9a) | CC BY 4.0 |
| OSA | [大阪市立自然史博物館 菌類標本](https://www.gbif.org/dataset/f3bfae2e-ae07-4e06-86e2-3fcb7dea8c4f) | CC BY 4.0 |
| CBM | [千葉県立中央博物館 菌類標本](https://www.gbif.org/dataset/80df7e5c-f762-11e1-a439-00145eb45e9a) | 該当する採用行は CC BY 4.0 またはCC0 |
| SAI | [埼玉県立自然の博物館 菌類標本](https://www.gbif.org/dataset/0ece0e1d-ab8c-48fd-aaff-b2811cb090bc) | CC BY 4.0 |
| KAW | [川崎市青少年科学館 菌類標本](https://www.gbif.org/dataset/8619a294-f762-11e1-a439-00145eb45e9a) | CC BY 4.0 |
| KOM | [小松市立博物館 菌類標本](https://www.gbif.org/dataset/e82f2a08-095b-432c-980d-b10e9cd9370f) | CC BY 4.0 |
| iNaturalist | [Research-grade Observations](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7)、DOI 10.15468/ab3s5x | データセット表示はCC BY-NC 4.0。行ごとのCC BY 4.0／CC0、種階級、日付、県、画像付きフラグの調査だけに使用。写真のライセンスや個別同定は未検証。モデル・試作品・画像には未採用 |

## 気象

|資料・採否|対象期間・範囲と分解能|取得、欠測と継続|費用・加工・表示|
|---|---|---|---|
|[気象庁 過去の気象データ](https://www.data.jma.go.jp/stats/etrn/)・[アメダス](https://www.jma.go.jp/jma/kishou/know/amedas/kaisetsu.html) 採用|日本の地点観測。気象台は地点により長期、アメダスは1974年から順次整備。10分・時・日など。地点、要素、時期で異なる。今回は2025年3月〜2026年10月のうち照合に必要な月のみ。|[ダウンロード画面](https://www.data.jma.go.jp/risk/obsdl/)は1回上限あり、過度の自動アクセスを避ける。安定した公開履歴APIを前提とせず、月表を直列に低頻度取得。局名・日数を検査し原表を再利用。様式変更時は処理停止。|閲覧無料。[公共データ利用規約1.0・個別条件](https://www.jma.go.jp/jma/kishou/info/coment.html)の範囲内で保存・加工・共有。第三者資料を除く。「気象庁『過去の気象データ』を加工」と表示。|
|[気象庁 平年値](https://www.data.jma.go.jp/stats/mdrr/normal/2020/doc/kaisetsu.pdf) 採用|浜松・静岡・河口湖の対象月の1991〜2020年日別平均気温。平滑化等を含む統計値。|局名・統計期間・要素を確認し、平年値のない局や要素は空欄。再計算時は旧版と混ぜない。|上記気象庁と同条件。normals.csv に各ページのURL。|
|[ERA5](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=overview)・[ERA5-Land](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land?tab=overview) 採用|世界、国内対応。前者1940年〜毎時0.25°、後者1950年〜陸域毎時0.1°配布。再解析・地表モデル。土壌水分、地表面温度、蒸発量など。|CDSは無料アカウント・ライセンス同意・APIキー、品目別上限・待ち行列あり。陸海境界・速報版・改訂に注意。今回は下記の提供経路で日次に限定。|CDSの各カタログのライセンスと帰属を維持。Copernicus Climate Change Service (C3S), ERA5 / ERA5-Land, modified via Open-Meteo. Neither the European Commission nor ECMWF is responsible for use of this information.|
|[Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) 採用|3局の公開位置、2014-01-01〜2026-11-30、JST日別。気温・降水・相対湿度・10m風・日照時間・参考蒸発散量ET₀・降雪量はERA5系列と派生値。地表0〜7cmの体積含水率はERA5-Land。|[規約](https://open-meteo.com/en/terms)。非商用無料枠は日10,000、時5,000、分600呼び出し未満。長期や多変量は重く数えられる。公開観測所だけを照会。単独Land試行の降水・ET₀・日照は全欠測で除外。4地点目の429で拡張停止。安定運用はCDSの一括取得か契約を検討。|この非商用調査では無償。Open-Meteo 提供、加工済み、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。保存・加工・帰属付き再配布。商用API利用は別契約。|
|[NASA POWER](https://power.larc.nasa.gov/docs/services/api/temporal/daily/) 候補|世界、日本を含む。気象は主に1981年〜、放射等は要素ごと。時・日・月・平年統計。MERRA-2系の気象は概ね緯度0.5°×経度0.625°、放射は別格子。|無料の自動API。日別点は1回最大20項目、地域要求は1項目。時刻体系、応答のfill_value（例 −999）、源資料の期間・改訂を照合。山地の局所判定には粗い。|[帰属指定](https://power.larc.nasa.gov/docs/acknowledgements/)に従いNASA POWERと原資料を表示する候補。元製品別の再配布条件は採用前に確認。今回は未取得。|
|[気象庁 防災情報XML](https://xml.kishou.go.jp/xmlpull) 候補|国内の予報区・地点。予報種別ごとに発表周期と対象時間が異なる。実況・再解析と分離。|公開Atomフィード。取得の集中を避け、1日10GB以上で遮断。差分と訂正・取消・欠報を処理。過去予報の全履歴を保証しない。|公開フィード閲覧無料、気象庁の規約・個別仕様に従う。継続的な大容量取得は別配信経路を検討。今回は予報履歴を未取得。|

[値欄の記号](https://www.data.jma.go.jp/stats/mdrr/man/remark.html)に従い降水の「--」は該当現象なし、「0.0」は表示単位未満を含む。計算は双方0で原表記を保存。「)」「]」「×」「///」等の注記・空欄は今回の厳格集計で不採用。日照は気象庁の推計日照時間を含み得る。全項目を実測扱いしない。気象庁は日照を時間、ERA系列は秒から時間に変換。降雪深と積雪深は別列。ERAのET₀は基準作物の参考値で、森林の実蒸発散量ではない。

## 土地・植生・地質

|出典|時空間・用途|利用範囲・今後|
|---|---|---|
|[国土地理院 標高タイル](https://maps.gsi.go.jp/development/demtile.html) 採用|全国の標高モデル。dem、z14の3タイル。元の約10mメッシュと出力ピクセルの地上間隔約7.8mを区別。地域ごとに原典年代が違う。|無料。[利用手続](https://maps.gsi.go.jp/help/use.html)を確認。標高タイルを加工した集計図、数値のみ。元タイルの複製や地図再配信は行わず、用途に応じ測量法上の手続きを再確認。|
|[産総研地質調査総合センター 20万分の1日本シームレス地質図V2](https://gbank.gsj.jp/seamless/v2/api/1.3/) 採用|全国の地質図。2026-12-23取得時点の公開観測所3地点で凡例を参照。1点の岩相と周囲全域は区別。|無料Web API。[利用条件](https://gbank.gsj.jp/seamless/agreement.html)の政府標準利用規約2.0準拠。出典と加工を明記。|
|[ESA WorldCover 2021 v200](https://doi.org/10.5281/zenodo.7254221) 採用|世界、10m級11分類。2021年の樹木被覆コード10。Sentinelに基づく分類、樹種は不明。|[公開COG](https://esa-worldcover.org/en/data-access)を範囲読み込み。© ESA WorldCover Consortium 2021, Zanaga et al., modified, CC BY 4.0。無料、帰属付き加工再配布。|
|[ISRIC SoilGrids](https://isric.org/explore/soilgrids) 採用|全球約250mのデジタル土壌推定。0〜5cmの水抽出pH平均層をWCS取得。時間変化の観測ではない。|[REST停止のお知らせ](https://docs.isric.org/globaldata/soilgrids/)と[換算](https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html)を確認。ISRIC – World Soil Information, SoilGrids, modified, CC BY 4.0。WCS小範囲のみ。|
|[環境省 植生調査](https://www.biodic.go.jp/kiso/vg/vg_kiso.html) 候補|第2〜5回は1/5万、第6回以降は1/2.5万。各図郭の調査年と更新年を保持。群落凡例からアカマツ林、コナラ・ミズナラ林、ブナ林、スギ・ヒノキ植林等を抽出する候補。|[利用規約](https://www.biodic.go.jp/copyright/terms_of_service.html)と個別属性の権利を確認してからGISデータを加工。混交や複合凡例は複数候補のまま扱う。|
|[JAXA HRLULC](https://www.eorc.jaxa.jp/ALOS/en/dataset/lulc/gsimap_lulc_en_ver2504.htm) 候補|国内10m級、閲覧確認版v25.04は2020・2022・2024年。常緑・落葉、針葉・広葉の組合せを比較する候補。|[配布入口](https://www.eorc.jaxa.jp/ALOS/jp/dataset/lulc/data/index_j.htm)で対象版・登録条件・表示義務・第三者提供の確認が必要。未収録。|
|[林野庁](https://www.rinya.maff.go.jp/j/keikaku/smartforest/smart_forestry.html)・[国土数値情報](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-L03-b-2021.html) 候補|自治体ごとに公開範囲・測定年が違う森林資源情報と、2021年100m細分メッシュの森林区分。|個別配布元のライセンスを確認。所有者情報を除き、森林区分を単木・樹種の証拠にしない。|
|[農研機構 日本土壌インベントリー](https://soil-inventory.rad.naro.go.jp/) 候補|全国1/20万土壌図と農耕地1/5万等の対象差を保持。黒ボク土、排水性関連属性を検討。|[利用条件](https://soil-inventory.rad.naro.go.jp/pdf/soil_map_application.pdf)の確認を配布形態ごとに行う。今回は閲覧調査に限定。玄武岩の地質だけから火山灰由来土壌や排水性を判定しない。|

上記の候補のうち認証・最新版の利用条件・再配布可否を確定できないものは未取得。データの長期提供や無料枠の継続は保証されない。
