# Hybrid 0.2 作業台帳

draft/kinoko-android-hybrid-02 の最新コミットを取得し、継承した research/kinoko-android-hybrid-01 で作業。各工程の変更全件は git show --name-status で確認。再開時はこの末尾から。旧版は #232 の 7003039676311471d36eb6df3a22f5567fcfe5a8 に固定。実GPS永続化、公開、マージは禁止。

1. #232 のコード・設計・既存検証・旧署名を照合。CAUSES.md と tests/ClockRegression.kt を追加。旧版で13点13区間・0mの異常を再現（期待通り失敗）。端末での初回許可と通知遅延は未確定。次は時刻と精度表示を修正し同じ試験を実行。
2. Track.kt で合成の鮮度を探索経過、実測を起動経過に統一し発見操作時にも検査。panel.js で初期z18・現在点半径4px。ClockRegression は13点1区間74.585m・61/61に改善。描画の実測は工程5。次は通常と異常の分離・採用数診断。
3. Track/Store/Recorder/Main と tests/EngineTest.kt・unit.sh。通常・異常を分離、受信/有効/除外と非表示中の実差分を追加。sh tests/unit.sh 成功。10/30/60/180/300分相当で121/361/721/2161/3601点、各1区間。異常周期は5区間で復元一致。OSスリープは別試験。次は権限・復元。
4. Main・Recorder・Vault・Manifest・FrameworkTest。合成と実測の権限/サービス種別を分離。許可直後の継続、通知即時要求、自動保存の最終成功、復元・新規・消去確認、鍵準備を実装。python tests/framework.py がAPI 30/36合計12件成功。OS上の認証・通知・復元は未確認。次は地図・描画負荷。
5. Main・index・panel・Trace/EngineTest/unit/panel。二指ピンチ、パン、全体・追従、経路の切断と発見ピン、時刻だけの再描画抑止。SYNTHETIC_FIXTUREを同じパスにしてunit.sh → panel.py。Chromeでネイティブ合成列の全点/距離/発見・描画画素・2指・4幅・両地図成功、外部0。端末WebView負荷は未確認。次は別IDの署名確認。
6. ID preview02、versionCode 2、試験鍵で通常APKと別のAVD専用テストをビルド。build_apk.py・Gradle・tests・WINDOWS・SIGNING更新。署名v3/6権限/同一ID別署名の事前拒否、Robolectric計16件成功。鍵の継続管理・OSでの更新拒否は未完了。再開時は配布APKの指紋とSHAを照合し、鍵の再利用を仮定しない。次はOS結果の集計・納品検査。
7. README・DESIGN・SECURITY・CAUSES・RESULTS、START-HERE、OPPO/AQUOS・tests/sheets.py を更新。通常と開発ZIPの展開・CRC・SHA・漏れ検査、360pxで両記録表各26行の集計を確認。新規API 30/36 AVDでインストールを再試行したがOS初期化未成立。次回はこのブランチの最新HEADを照合し、RESULTS.md の再現手順と端末別記録表から再開。実機・継続鍵は保留。旧版・PWAは削除しない。
   追加切り分け　権限拒否後の許可をAndroidの結果処理経由でテストし、最終Robolectric 18件成功。試験側の修正詳細はRESULTS.md。開発ソースの再ビルドで11項目一致。
