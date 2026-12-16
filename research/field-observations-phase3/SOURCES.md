# 取得元・利用条件

2026-12-09 JST取得。取得時刻の範囲、出典別の返却数・除外理由・採用数は [results.json](results.json) に保存。原データは配布せず、GBIFの出典ページと取得条件を示します。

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

- [GBIF Occurrence API](https://techdocs.gbif.org/en/openapi/v1/occurrence) を使用。1970–2025年、日本、1種1ページ300、標本最大1,200、画像付き観察最大300。比較期間の外側は候補に使いません。日付が単月に限定される記録は月集計だけに使用。日付は採集日・観察日です。現在のGBIF索引を引くため公開当時の索引と一致する保証はありません。
- S-Netは国立科学博物館が運営し、収録情報はGBIFにも提供されます。独立か重複か確認できる標本集合だけを今後追加します。今回のモデル入力へのS-Net直接追加は0件。詳細地点を含む資料の一括ダウンロードは見送りました。[科博のS-Net案内](https://www.kahaku.go.jp/kenkyu/s-net/) · [日本菌学会](https://www.mycology-jp.org/html/gbif.html)
- 地域資料は [山梨県富士山科学研究所の「富士山研究」目次](https://www.mfri.pref.yamanashi.jp/mfr/mokuji/mokuji.html) などを探索。モデルに入れられる日付・分類・来歴・利用条件の揃った独立記録は確定していません。生育環境などの本文資料は、収録前に地域・年代・同定の適用範囲を確認します。
- 気象研究用入力は第1次と同じ都心・市域の代表気象グリッド、ERA5の7日平均気温と14日積算降水。4地点の固定リクエストを再取得し、個別結合を配布せずSHA-256を保存。発生地点の座標や標高を使っていません。[第1次分析 #207](https://github.com/charchan123/hatena-photo-gallery/pull/207)
- 試作の行政区域はVer.3.1から転用した2021年行政区域（N03 第3.0版）の表示用パスです。架空データ専用で、行政区域は観察地点を表しません。[原典・国土交通省](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N03-v3_0.html) · [利用規約](https://nlftp.mlit.go.jp/ksj/other/agreement_02.html) · [加工元](https://github.com/smartnews-smri/japan-topography/tree/b403e71eb97f1fdf32f63d16bd485129f703855e/data/municipality/geojson/s0010)
