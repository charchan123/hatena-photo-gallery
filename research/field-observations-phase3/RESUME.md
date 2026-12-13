# 第3次分析の再開記録
最新の隔離試験は [Ver.5.4の起動・構成比較・検証・再開](VER54.md) を参照。実資料は従来の端末限定版を維持。
旧版は [Ver.5.3の実装と再開](VER53.md) を参照。
旧版は [Ver.5.2の対応表と再開](VER52.md) を参照。
旧版は [Ver.5.1の比較・確認・再開](VER51.md) を参照。
Ver.5.0 は [実資料の接続・検証・再開](VER50.md) と [端末限定版の生成](LOCAL50.md) を参照。以下は第3次の固定評価と旧版の記録。公開用は引き続き合成データのみ。

Ver.4.3 の日誌、試験、5分の確認手順、再開方法は [VER43.md](VER43.md) を参照。

Ver.4.2の再開は [VER42.md](VER42.md) を参照。分析・取得の再実行は不要。

Ver.4.1の再開は [VER41.md](VER41.md) の後半を参照。標本再取得は不要。

2026-12-09 JST。既存PR・main・gh-pagesは読み取り参照。再開の作業基準は main `9fba12dcd2781edcb0c5b9655b6fef9726b69f87`、確認時の gh-pages は `e0107af899f76e0c0a4bd7898879c2f8ea48a9ae`。分析には固定公開版 `2cf2d8889a8f160bd62a022e2556938be1379ac2` を使用。#205・#207・#209の各HEADは依頼記載と一致。#198 `9e4c3f99012e82fceec3609864e801dc66409b08` の FIELD-WEATHER-001、FIELD-EXTENSION-001、FIELD-DIARY-STOPWATCH-001 を確認済み。

ローカル作業ツリー、Gitの到達可能・不能な既存ツリー、リモートの関連ブランチ、保存成果物を照合。第3次のソース・取得キャッシュ・スクリーンショット・ZIPの実体は未回収。途中報告の7,217件、静岡21件、山梨153件、主評価35/38、図鑑未掲載17/18種は再照合対象。第1・2次のコード・固定データ参照とVer.3.1を復元し、欠けた第3次部分から再開する。

精密位置、個別標本・観察・日誌、気象結合表はブランチに載せない。チェックポイントはPRを開かない専用ブランチ。既存ワークフローのpush対象は本番main。

## 再実行

Python 3.10以上。キャッシュをGitツリーの外に作成し、前回の取得キャッシュが残っていれば再利用します。標本キャッシュと観察ファイルは個別データを含むため配布しません。許可された非公開環境の再利用を前提とします。

```sh
umask 077
private="$(mktemp -d)"
git fetch origin refs/pull/207/head refs/pull/209/head 2cf2d8889a8f160bd62a022e2556938be1379ac2 cf9dd4da2e3157dace7aafb6c9a46447f99f9332
git archive d34b446d49305c7204a92dcbcbd806fa581d4ec6 research/field-weather-phase1 | tar -x -C "$private"
git archive 519063890eaa6789e8dd075337b8331653a902b8 research/field-observations-phase2 | tar -x -C "$private"
git show 2cf2d8889a8f160bd62a022e2556938be1379ac2:portal-data.json > "$private/portal.json"
git fetch origin e0107af899f76e0c0a4bd7898879c2f8ea48a9ae
cd research/field-observations-phase3
python collect.py "$private"
# 既存の気象取得関数を使い、同じERA5リクエストを再現
python - "$private" <<'PYWEATHER'
from pathlib import Path
from sys import argv
from collect import setup

private = Path(argv[1])
setup(private)
from weather import jobs, record
for name, query in jobs("archive", "2024-09-01", "2026-11-30", "first"):
    record(private, name, query)
PYWEATHER
python analyze.py "$private" --published e0107af899f76e0c0a4bd7898879c2f8ea48a9ae
python -m unittest discover -v
python build_preview.py "$private/review"
node browser.test.cjs "$private/review" "$private/screenshots"
```

ブラウザ検証はPlaywrightとChromium。必要なら環境変数 `PLAYWRIGHT_MODULE`・`CHROMIUM_PATH` でパスを指定。最終版のGitHub ActionsはDraftのチェックを参照します。取得条件の違い、応答の更新、独立資料を利用するときは、新しい集計として識別し過去の数値を上書きしないでください。

## 確認済みのテスト

- 第3次Pythonの6件、第2次の5件、Ver.3.1保護の3件とモデル・お気に入りの10件。
- 図鑑・編集承認・公開データ・Best ShotのPython 99件、ブログ埋め込み・写真拡大・高さ同期のJavaScript 59件。
- 新規Chromiumで公開例・個人用の各320/390/768/1280px。オフライン、地図、スライダー、カレンダー、未撮影・☆、ブラウザ終了と再起動の計時復元、日時修正、日付跨ぎ、日誌バックアップ、GPSの成功・拒否・失敗・削除、位置出力の遮断を確認。
