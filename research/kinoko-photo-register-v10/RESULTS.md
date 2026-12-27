# Ver.1.1 検証結果
Windows実機は未実施。Ver.1.0の実機結果は9 OK、6改善、2未確認、0 NG（ユーザー報告）。

初回CI（Run 52055783893）では旧版全試験と1.1回帰全試験に合格。追加試験は日時補正まで合格したが、テストランナーの wait_for_function による文字列evalがCSPで拒否されたため中断。CSPは緩めず、テスト側を通常の評価と待機に変更。第2回CI 52056032984 では合成CSV・旧版移行まで合格。不完全な旧データを既定値補完してしまう問題が検出され、旧形式に必要な全フィールドを要求するよう修正。既存データの保護を再検証する。

|改善|Ver.1.0 → 1.1|検証|
|---|---|---|
|時間帯|チェック変更 → 実一覧絞り込み。午前/午後/任意、全解除|追加試験|
|選択・ページ|操作混在/下のみ → 2領域と上下ページ、表示組/選択組|追加試験|
|場所|日既定/個別 → サムネイル・根拠・未確認/不明へ|追加試験|
|地図|発見中心の表示 → 場所一覧の撮影組と発見件数の別集計|追加試験|
|発見|観察登録に統合 → 発見作成/追加/編集/解除を分離、プレビュー|追加試験|
|除外|対象の意図が曖昧 → 組数確認と復帰、元写真不変|追加・回帰|
|掲載|承認 → 比較、紐づけ/候補除外/復帰/解除、日付のみ確定不可|追加・回帰|
|日付|補正ラベル → 全日/選択/確認、元日時保持|追加・回帰|
|検索|文字列一致 → NFKC/かな/部分一致/IME|追加試験|
|ガイド|なし → 内蔵図解、戻ると選択維持|追加試験|
|CSV・保存|一時入力 → 内蔵サンプル、旧キー移行と合成バックアップ|追加・回帰|
|安全|既存のCSP・GPS破棄・一時閲覧制約維持|追加・回帰|

詳細な自動試験結果は配布版のCI実行証跡を参照。実IME操作・Windowsシェル起動・ブラウザー個別のfile://保存領域は実機未確認。実写真・実位置・発生予測との連携は未実施。

## CI実行証跡
生成元 5640f79579aeb37fbc1c32874d9efbed8735d97f

### baseline.txt
```text
Startup ms 714 Chromium 158.0.8127.88
PASS scale, 4 PC widths, bulk/slot/single areas, favorites, reject/reinstate/approve, burst + stack one observation, count, search, reload
PASS unpair, exclude/restore, split/merge, date correction retains original
GPS [True, False, False, False, False]
Match {'same': [16, 16], 'resize': [16, 0], 'crop': [16, 0], 'color': [16, 0], 'different': [0, 0], 'burst': [16, 0]}
PASS malformed metadata, summary-only rejection
LARGE [135, 175, 15]
JS heap snapshot MiB 53.44
PASS Preview 3 SQLite 5144 rows, location fields discarded, original DB unchanged
PASS offline CSV, Preview3 JSON stripping GPS, folder attachment, exact SHA pair, thumbnail, immutable inputs, temporary actions did not change demo storage, no external requests, no page errors
PASS cold Chromium process restart with same file path/profile (synthetic location assignment)

```
### regression.txt
```text
Startup ms 562 Chromium 158.0.8127.88
PASS scale, 4 PC widths, bulk/slot/single areas, favorites, reject/reinstate/approve, burst + stack one observation, count, search, reload
PASS unpair, exclude/restore, split/merge, date correction retains original
GPS [True, False, False, False, False]
Match {'same': [16, 16], 'resize': [16, 0], 'crop': [16, 0], 'color': [16, 0], 'different': [0, 0], 'burst': [16, 0]}
PASS malformed metadata, summary-only rejection
LARGE [149, 174, 15]
JS heap snapshot MiB 54.65
PASS Preview 3 SQLite 5144 rows, location fields discarded, original DB unchanged
PASS offline CSV, Preview3 JSON stripping GPS, folder attachment, exact SHA pair, thumbnail, immutable inputs, temporary actions did not change demo storage, no external requests, no page errors
PASS cold Chromium process restart with same file path/profile (synthetic location assignment)

```
### v11.txt
```text
PASS fixture scale
PASS layout 1100
PASS layout 1280
PASS layout 1440
PASS layout 1920
PASS initial unregistered day
PASS all pages
PASS top pager cross-page selection
PASS bottom pager
PASS custom time interval
PASS filter clears selection and filters cards
PASS hidden selection fenced at action boundary
PASS time assignment excludes hidden and unknown distinct
PASS unregistered filter
PASS page selection
PASS day assignment preserves override independent of discoveries
PASS place normalized search
PASS location-only records visible
PASS single override
PASS group preview
PASS preview removal
PASS two groups one discovery
PASS explicit add
PASS detach
PASS excluded
PASS restore
PASS match retains existing name
PASS unlink
PASS hiragana partial match
PASS halfwidth match
PASS IME composition focus preserved
PASS IME commit
PASS guide return preserves selection and page
PASS single date confirmation
PASS date correction
PASS embedded sample
PASS date only blocked
PASS legacy migration
PASS invalid migration preserves edits
PASS backup export/import
PASS all v1.1 checks; external requests 0; JS errors 0

```

## 最終判定・配布検証（2026-12-27 JST）

- GitHub Actions [Run 52056625264](https://github.com/charchan123/hatena-photo-gallery/actions/runs/52056625264)、Job 160959830264: success。未変更のVer.1.0、Ver.1.1回帰、Ver.1.1追加試験、配布生成が成功。
- 第3・4回CIで発生した再読込の待機超過は、合成JPEG生成の非同期処理を同期Blob生成に置き換えた後の最終CIで解消。コールド起動による保存復元も再度成功。
- 合成5,144ファイル・3,231撮影組（RAW/JPEGペア1,913組）。大量試験51,440行は処理149ms、表示更新174ms、1ページ15カード、JSヒープ54.65MiB（CI実測値でありWindows性能保証ではない）。
- 画面幅1,100・1,280・1,440・1,920px、外部通信0、JS例外0。IMEはイベントによる自動模擬検証であり、Windowsの実IME確認ではない。
- GitHub生成artifact 17955230061から受領したZIPを両方展開。全22アプリ収録ファイルを作業元とバイト比較、10枚のPNG（全1,440×950px）をデコード・目視、両ZIPのCRC、SHA-256、危険な展開パス、全JS構文、一般的な秘密鍵・秘密トークン形式の非収録、CSP維持を確認。元ZIPを改変していない。
- ZIP内の資料はCI生成時点。個別配布のRESULTS.md・PROGRESS.mdは取得検査後の追記を含む。
- Windows実機未実施。Windowsの実IME、file://の保存領域、start.cmd、切断状態での実機操作は次回の確認項目。実写真・GPS・実地形・暗号化・発生予測連携は実施していない。
