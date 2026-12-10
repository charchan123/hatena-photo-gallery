# 再開

基準mainは cf9dd4da2e3157dace7aafb6c9a46447f99f9332、観察の固定gh-pagesは 2cf2d8889a8f160bd62a022e2556938be1379ac2、比較コードは #207 d34b446d49305c7204a92dcbcbd806fa581d4ec6。#205と第1次フォルダは未変更。

図鑑の事前分布はコードが第1次の固定mainのデータファイルをGitから取得します。本フォルダを含むcheckoutで、リポジトリ外にアクセス制御した作業フォルダを準備。Python 3.10以上。標本・観察の明細をコミットせず、個別の確認表は手元だけで使用してください。

```sh
cache="$HOME/kinoko-field-phase2-private"
umask 077
mkdir -p "$cache"
git fetch origin refs/pull/207/head cf9dd4da2e3157dace7aafb6c9a46447f99f9332
git archive d34b446d49305c7204a92dcbcbd806fa581d4ec6 research/field-weather-phase1 | tar -x -C "$cache"
git fetch origin 2cf2d8889a8f160bd62a022e2556938be1379ac2
git show 2cf2d8889a8f160bd62a022e2556938be1379ac2:portal-data.json > "$cache/portal.json"
cd research/field-observations-phase2
python weather_inputs.py "$cache"
python external.py "$cache/portal.json" "$cache"
python compare.py "$cache/portal.json" "$cache"
python -m unittest -v
```

外部取得は --observed-only で69種を先に実行可能。同じ条件で再試行すると成功済みの種をキャッシュから読み、欠けた種だけ取得します。再検索でデータが更新された場合は新しい分析版として扱います。今回の集計は results.json。種別の外部標本件数と個別の観察見直し候補はローカルのキャッシュで扱います。

diary.html をChrome・Edgeで展開して開くとオフラインで使用できます。node diary.test.cjs はPlaywrightとChromiumを使います。必要に応じて PLAYWRIGHT_MODULE と CHROMIUM_PATH を指定してください。

公開前に関係者の確認、検索結果や写真との再特定リスク評価、公開データ範囲の記録、利用者の明示承認を行います。観察と天気の個別結合、GPS、標高、採集者の情報、標本番号はDraftにも置きません。
