# キノコ発生ナビ　気象・環境データ統合　第1次調査

**最初に配布ZIPをすべて展開し、index.html をChromeまたはEdgeで開く。** 画面ファイルだけをコピーしても動く。スマートフォンは端末に保存してブラウザで開く。ファイル管理アプリの簡易プレビューでは操作できない場合がある。ログイン、現在地の許可、インターネット接続は不要。

## 試す順番

1. 「観察と気象」の初期画面は浜松・2026年9月19日。14日降水量310 mmと12種の記録を確認する。グラフ下のスライダーを動かすと、前日までの日別値と同じ局に対応した記録を見られる。観測所と日付は記録のある組合せのみ選択できる。
2. 浜松・掛川・河口湖は気象庁と再解析を切り替える。日別表の0.0には表示単位未満の雨も含む。「—」は欠測等で、降水なしとは異なる。掛川の観測値で気温が空欄になるのは仕様。
3. 種名を押して「種別の記録」へ。各年の日付を押すと該当日のグラフに戻る。「地形と植生」では3地点を切り替える。観測所周辺の図で、探索地の地図ではない。
4. 「検証結果」で候補順位の変化を確認。発生の有無、確率、食用判定、探索の安全を予報する画面ではない。合成の観察や予測結果は表示していない。

## 資料とデータ

|ファイル|収録内容|
|---|---|
|REPORT.md / STUDIES.md / SOURCES.md|結論、統計と限界／学術原典と仮説／出典・利用条件|
|DATABASE.md / public.sql / device.sql|将来の統合案と空の検査用スキーマ|
|inventory.json / quality.csv / coverage.csv|棚卸し、局別の有効数、照合数|
|models.csv / uncertainty.csv / differences.csv|年・地域検証、日単位の再標本化、観測と格子の差|
|environment.csv / era-meta.csv / era-annual.csv / jma-manifest.csv|地形と環境指標、気象格子、通年値、気象庁月表とハッシュ|
|vouchers-*.json / gbif-change.csv|GBIFの除外理由・収録数と前回差|
|data/audit.csv / events.csv / counts.csv|写真行の判定、種日、種×年×地域。idは公開版ID。obsの行番号順は公開版に依存。|
|data/species.csv / regions.csv / ecology-sources.csv|161 ID、既存62市町村、採用した生態出典|
|data/features.csv / exceptions.csv|観察単位の特徴量と保留・一部欠測。eventはこの版内の連番。JMA 155行、ERA 119行、保留18行の計292行。別系列が同じ観察を参照するので行数を合算しない。|
|data/daily.csv / normals.csv / jma.csv / extra.csv / *era5*.json|日別系列、日別平年値、気象庁の加工表、3地点の再解析。extra は近隣と御殿場。|
|data/statistics.csv / episodes.csv / prior_years.csv / ranks.csv|群別中央値、連日記録の感度分析、過去10年の同日差、各分割の順位と同点数。first=0は候補外。|
|data/voucher_counts.csv / voucher_search.csv|外部資料の種・年・機関・粗地域・日精度別件数と照合状態。地域区分 japan_other は県名の復元不可。|
|screens / code / SHA256SUMS.txt|画面例8枚、再現コード、配布物内のハッシュ|

CSVはUTF-8。表計算ソフトで文字化けする場合はUTF-8のデータ取り込みで開く。一次資料の検索・取得時点は2026年12月23日。個票を含む派生集計とHTMLは手元での利用向け。GitHubにはテンプレートと集計・再計算手順だけを収録し、公開済みの観察日と気象を行単位で結合した表や画面例を置かない。

### 特徴量の定義

JST日付Dの p は当日降水量mm、t/tx/tn は平均・最高・最低気温℃、dtr は最高−最低、rh は平均湿度%、wind は平均風速m/s、sun は日照時間h、soil は推定体積含水率m³/m³、et0 は参考蒸発散量mm、snowfall と snowfall_cm は日降雪量cm、depth_cm は最深積雪cm。delta_nml は観測平均気温と平年値との差。これらの当日値は遡及表示専用。

p1 は前日、p3/7/14/21/30 は D−n から D−1 の積算。t1 は前日、t3/7/14/21/30 は同期間平均。trend は直前7日とその前7日の平均気温差。gdd5_30 は30日間の max(日平均−5℃,0) 合計（℃日）。joint は t7×ln(1+p14)。rh7/sun7/soil7/et07/wind7 は前7日平均。sin/cos は閏年の月日を用いた年周期。wet_run/dry_run は前日から遡る1mm以上／未満の連続日数。lag1mm/lag10mm は最後の閾値以上の雨からの日数で前日なら1。窓全体の値や連続区間の始点を確認できない場合は空欄。5℃や雨の閾値は試験用で、キノコの生理条件を意味しない。

## 再開と再現

配布版では Python 3.12、pandas 2.2.3、NumPy 2.3.5 の環境で展開先から次を実行する。分析用コードは画面利用には不要。外部通信せず、一時ディレクトリで日別特徴量・統計・順位・画面を作り直し、同梱版とバイト比較する。集計元が変わるGBIFや観察写真の再取得は行わない。

```sh
python code/offline.py
```

GitHubの調査継続時は Draft #231 の HEAD と PROGRESS.md を確認し、新しい作業領域に旧版を保持してから進める。コードは research/climate01 にある。Pythonに加えて Git、curl、GDAL、Pillow、lxml、SciPy、画面検証用のPlaywrightとChromiumが必要。依存する公開コミットは prepare.py に固定。必要時のみ下記の読取を行う。シェル例はLinux向け。

```sh
cd research/climate01
export RAW="$(mktemp -d)"
export PYTHONDONTWRITEBYTECODE=1
git fetch origin 519063890eaa6789e8dd075337b8331653a902b8 0ac516eec98cb0d05d1d8196b80c0279eadd27be e6ad3bf613ad790fa5f25aa670b313eff8a8baed b75b87c6aa5cf4335cd1b486927ac3682cbc982b
python prepare.py
python inventory.py
```

元データを再取得する場合は SOURCES.md と各提供元の現行条件を確認する。既存の同一版キャッシュがある場合、RAWをそのフォルダに向け直し、欠けた工程だけを実行。権限エラー・429・継続する503では該当先を止める。既存の集計結果や異なる取得版を上書きしないよう、別の作業コピーで実行する。

```sh
python vouchers.py --fetch
python catalog.py
python jma.py
python normals.py
python weather.py
python rasters.py
python terrain.py
python features.py
python stats.py
python sensitivity.py
python models.py
python verify.py
python preview.py
python browser_test.py "$RAW"
```

再開時の標本は集計キャッシュと同じ識別子用ソルトをセットで保持。失敗した検索に限り待機後に vouchers.py --fetch --retry を使用。日別気象の提供側改訂、GBIFの再索引、JSON応答の処理時間によりハッシュや集計が変わり得る。verify.py は今回の固定版を検査するため、数が変わったときは差分を検討する。CHROME 環境変数で検証用ブラウザのパスを指定できる。DBは空スキーマだけをテスト。Windows・Android実機と実地点照合は未試験。
