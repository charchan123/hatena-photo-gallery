# 原典と気象データの取得記録

## キノコの発生と気象

| 原典・確認範囲 | 対象・解析 | 今回の利用と限界 |
| --- | --- | --- |
| Sato H, Morimoto S, Hattori T (2012), PLOS ONE 7:e49777。本文 Materials and Methods（Study site、Fruitbody sampling、Statistical analysis）、Results、Figs. 2–4、Table S1/S2の参照箇所を確認。 [原著](https://doi.org/10.1371/journal.pone.0049777) | 京都・東山、1982–2011、274調査回、11,923記録、668種。京都官署の気温・月積算雨量・直前週雨量を用い、検出も扱うzero-inflated binomial。外生菌根菌・落葉分解菌・木材分解菌を比較。 | 菌根菌で高い気温と月雨量に正の傾向がある一方、週雨量は弱い負の傾向。落葉・木材分解群は属により反応が異なる。雨の時間窓を分ける理由になる。京都の定点調査の係数や最適条件を静岡・山梨の各種に転用しない。 |
| Kauserud H et al. (2008), PNAS 105:3811–3814。Results、Fig. 2付近、Materials and Methodsを確認。 [大学所蔵本文](https://www.mn.uio.no/ibv/english/people/aca/haavarka/Kauserud%20et%20al%202008.pdf) ・ [DOI](https://doi.org/10.1073/pnas.0709037105) | ノルウェー、1940–2006年の標本記録約34,500件。秋型を中心に、月気温・降水や季節をGAMで比較。 | 年ごとのずれと種間差を探索する根拠。標本採取日と現地の初発日は異なる。現地調査の12.9日という遅れを日本の候補に転用しない。 |
| Warton DI, Renner IW, Ramp D (2013), PLOS ONE 8:e79168。本文のモデル方針を確認。 [原著](https://doi.org/10.1371/journal.pone.0079168) | オーストラリアの植物の存在記録で観察者バイアスを明示した点過程モデル。菌類の気象研究ではない。 | 地域・アクセス等による観測努力の偏りを別に扱う設計の参考。今回の探索時間・訪問可能性は不明で、その偏りを補正済みとは扱わない。 |
| 調査PR #194、ドクツルタケの国内ブナ属自然根端と基準標本の配列照合。 [監査記録](https://github.com/charchan123/hatena-photo-gallery/blob/068212e7eb82653bac84210e9f71ec56c6eb6815/audit/guide-105-sources-20261201/followup-20261202-round6/01-dokutsurutake-root-and-name-scope.json) | 種名の適用・根端材料の範囲を確認できる候補。既存の公開ガードに従う。 | 生態欄の次回照合候補。撮影個体の分類確定、気象閾値または公開承認へは流用しない。 |
| 調査PR #188、ベニヒガサ等の安定同位体と腐朽試験の再照合。 [監査記録](https://github.com/charchan123/hatena-photo-gallery/blob/606ae96202ce7aa07ad852f3602047a0f5791ff0/audit/guide-manuscripts-20261128/followup-20261202-round5/03-decay-and-isotope-research.json) | 研究材料・分類範囲・基質・栄養様式の区別を確認。 | 予測用生態区分の精査に使える。培養や資化条件を野外の発生条件に読み替えない。 |

## 提供元

- **気象庁**　実測の開始日は官署と項目で異なる。10分・時・日・月等の値と品質情報を取得可能。日値は翌日までの公開、後日修正があり得る。今回の3官署は2025年9月の日別実測と1991–2020年の日別平年値を使用。降水欄の現象なし（`--`）を0、品質記号付き・欠測を空欄扱い。平年値の正式データセットは2020年平年値第5版。予報端点は週次の日付、気温・降水確率等、発表日時を返す。WebのJSON経路には開発者向けの固定仕様や利用枠・稼働保証を確認できていないため、低頻度・キャッシュ利用に限定。公開Web資料には出典、加工の明記、第三者権利等の例外に注意。再配布や独自の気象予報公表の可否は実装前に個別確認する。 [気象データ検索](https://www.data.jma.go.jp/stats/etrn/index.php) ・ [CSV](https://www.data.jma.go.jp/risk/obsdl/) ・ [記号](https://www.data.jma.go.jp/stats/data/mdrr/man/remark.html) ・ [平年値](https://www.data.jma.go.jp/stats/data/mdrr/normal/) ・ [利用規約](https://www.jma.go.jp/jma/kishou/info/coment.html)
- **Open-Meteo Historical Weather**　ERA5約0.25度（1940年以降）、ERA5-Land約0.1度（1950年以降）、IFS約9km（2017年以降）など。モデルで更新・測地の差があるため今回の時系列はERA5に固定。現地観測のない格子をモデルも用いて推定した再解析。温度・降水のほか湿度・日射・土壌系等は提供元に依存。直近の遅延があれば別系列を明示するか、気象補正を休止する。 [仕様](https://open-meteo.com/en/docs/historical-weather-api)
- **Open-Meteo Forecast**　通常7日、最大16日（モデル依存）。今回のGFS Seamlessは2m気温と日降水が14日。モデルの解像度・更新頻度はモデル別で、GFSの資料では6時間ごと。応答を取得日時とダイジェスト付きで保存する。無料APIは非商用、日10,000・時5,000・分600未満、稼働保証なし。得られたデータはCC BY 4.0で表示・加工の帰属を付ける。公開サイトの目的や広告の有無を確認し、有料サービスの契約を伴う構成は別途承認。 [仕様](https://open-meteo.com/en/docs) ・ [料金](https://open-meteo.com/en/pricing) ・ [利用条件](https://open-meteo.com/en/terms)
- **予報アーカイブ**　Historical Forecastはモデルにより概ね2021/22年以降で最新寄りのランを接続した系列。Previous Runsは1～7日前のリード別で多くは2024年以降（GFSの気温、JMAモデルは例外あり）。Single Runsは初期化時刻つき（IFSは2024年3月から、他は2026年4月2日以降との記載）。精度検証では固定リードまたは明示された初期化時刻を使い、再解析と区別する。 [Historical Forecast](https://open-meteo.com/en/docs/historical-forecast-api) ・ [Previous Runs](https://open-meteo.com/en/docs/previous-runs-api) ・ [Single Runs](https://open-meteo.com/en/docs/single-runs-api)

個別のリクエストURL（市域の代表点のみ）、取得時刻、HTTP Date、ハッシュ、欠測は [weather-acquisitions.json](weather-acquisitions.json)。API停止時は直近の有効なキャッシュを期限付きで参照し、気象補正を止めて季節参考へ戻す。今回の試験では2回の取得で予報更新差を観測できず、同一発表の再取得を確認した。
