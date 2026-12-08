# 再開と再現

このフォルダは独立した実験です。PR #205のUI・本番ビルド・定期処理には接続していません。2026年12月8日の主分析は基準main・gh-pagesのSHAを [README](README.md) に記録しました。

1. リポジトリの外に確認用ディレクトリを作成し、観察の基準版を取得。公開版の名称・地域の情報を含むためGitに追加しないでください。
2. 基準mainの図鑑データと、このフォルダのコードを使います。Python 3.10以上が必要です。pytestは基準リポジトリ側の回帰確認にだけ使います。
3. 初回取得と再集計。予報は常に取得時点で変わります。同じ版を再現するには、日付・リクエスト・ハッシュが一致するキャッシュを使います。CSVの配布版では時刻・天気の値と単位に必要な列だけを渡します。丸めた公開集計と、ローカルで再計算できる非公開集計を分離します。

```sh
mkdir -p "$HOME/kinoko-weather-phase1"
cache="$HOME/kinoko-weather-phase1"
git fetch origin 2cf2d8889a8f160bd62a022e2556938be1379ac2
git show 2cf2d8889a8f160bd62a022e2556938be1379ac2:portal-data.json > "$cache/portal.json"
cd research/field-weather-phase1
python weather.py archive "$cache"
python analysis.py "$cache/portal.json" "$cache" --as-of 2026-12-08
python -m unittest -v
```

予報の試験は `python weather.py forecast "$cache"` と `python weather.py jma "$cache"`。更新比較は両者に `--label second` を付けて別時点で実行。気象庁実測と平年は `references`、過去の予報取得試験は `historical`、`previous`、`single`。各モードは元応答と取得日時・SHA-256をキャッシュしてから、何が取れたかを通知。`--refresh` を明示しなければ同じ取得条件のキャッシュを利用。`python weather_report.py "$cache" --export-weather-csv "$cache/csv"` は全取得完了後に検証と集計を行います。回線失敗時は既存キャッシュを保持します。再解析値は提供元による訂正で同じリクエストでも変わることがあります。

次回は、モデルAを内部比較の基準として維持し、気象類似度を採用する前に市域の観察機会を増やして年を跨いで再評価してください。気温・降水の予報単独取得は成功しましたが、同じ発表の再取得で更新差はなく、過去の発表当時に知り得た予報値を使ったキノコ順位比較は未実施です。利用者の承認と公開可否の確認まで、本番入口・自動実行・通知には接続しません。
