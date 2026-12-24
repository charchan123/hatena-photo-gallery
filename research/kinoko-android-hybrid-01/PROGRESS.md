# 0.2.1 消灯試験・再開台帳

draft/kinoko-android-hybrid-021 の末尾から再開。research/kinoko-android-hybrid-01 が継承したプロジェクト。変更一覧は各コミットの git show --stat。0.2の履歴は #233 固定。途中の旧版資料・検査値は更新が済むまで0.2用。実測永続化、公開、旧PRや本番の変更は禁止。

1. #233 の最新HEAD c1109a1266750e40b103e616b32aeaaddbb354bb と既存ツリー・SDK・試験資材・署名証明書を照合。秘密鍵は回収できず、新規IDで試験。KVMなし（emulator -accel-check = 3）、前回と同じため長時間AVD再試行を省く。OPPO観察は FIELD.md。次は時計・サービスの調査。
2. CAUSES.md、tests/SleepBaseline.kt。公式仕様とコードを照合。0.2で遅延注入により+8点・区間+3を再現。OPPO原因未確定。次は合成の消灯時に限定したCPU保持と期限管理。
3. Lease・ScreenMonitor・Recorder・Track・Manifest、POWER.md、LeaseTest、unit.sh。CPU保持と遅延時の1点限定生成を実装。JVMで1/2/5/10/30分・1/3/5時間相当、失効と更新例外の解放を確認。OS実時間は未確認。次は画面別診断・コピーと通知。
4. RunStats/Track/Main/Recorder・panel.js・Manifest・ビルド識別子、DIAGNOSIS.md。消灯前後3回、非表示、欠測、保存、画面受領の診断と合成限定コピー、イベント通知を実装。Gaps.kt で290秒休止注入、発見・欠測つきの復号一致を確認。FLAG_SECUREを維持。次は回帰と署名APK照合。
5. FrameworkTest・panel.py・audit.py・compare_payload.py・results.txtを更新。Robolectric API30/36各11件、5分間の+60点と取得更新・解放を確認。両試験地図とWeb受領数照合、描画と暗号化復元回帰成功。Android OS・実機は未確認。次は導入資料と端末別試験。
6. 署名済み試験APKを生成し別ビルド11項目の一致と別署名の検出を確認。JVM実時間60.053秒13点。RESULTS、README、署名・導入・セキュリティ資料、案内、2機種の記録表と生成スクリプトを整備。次はZIP展開・入力操作とGitHub保存の照合。
7. 一括ZIP 25項目とソースZIP 55項目で展開・CRC・SHA-256・ファイル一覧を照合。通常APKは1個、テストAPKと鍵なし。監査コード自身の鍵検出用文字列が配布検査に反応したため、比較値を分割表記し同じ検査を再実行。360pxで案内ページのリンク・画像、端末別19項目ずつの操作・集計・診断文とコメント出力に成功、外部要求0。最終コミットとZIPハッシュはPR本文に記載。次はOPPO初期設定のまま5分の実機検証。実機・OS・電池は未判定、合成が失敗したら長時間・屋外へ進まない。
