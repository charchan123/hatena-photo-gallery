# Android Hybrid Preview 0.1 開発記録
2026-12-23 / main b75b87c / draft/kinoko-android-hybrid-01 のみ。マージ・公開禁止。

1. #230 f64eaf9 の ANDROID463・RECOVERY463・SECURITY463・RESULTS463・TEST-OUTPUT463 と navigation.js、map-store.js、map-render.js を確認。#228 45551ca、#229 ff6932e、#211 0ac516e、#231 2fa319e は参照のみ。D案を Kotlin + OS標準WebView で試す。単一サービスが時計と測位の所有者。実測は揮発、合成だけ15秒と操作時に2世代。次はサービス、表示、復旧、署名・検証の順。既存データ読込・実測保存・自動再始動を追加しない。
2. min 30 / target 36。測位・通知・停止をRecorderへ分離。位置飛び、35m、20秒、精度依存の距離加算を移植。合成用の操作列だけを次工程のVaultへ渡す。現段階の参照先Main/Vaultは次コミット。
3. 合成用Store・Vaultを実装。Android Keystoreの端末認証付きRSA秘密鍵と、保存専用の公開鍵を分ける。次は画面・端末認証との接続。
4. ネイティブ操作＋読取専用WebView、旧版の地形描画・パック検査、認証後の復元を接続。SDK 36の直接ビルドでv3署名検証成功。次はOS・合成・地図試験。
5. 直接ビルド手順と検査を追加。非表示時は画面側の経路を消去し、復元後は測位なしで終了可。tests/results.txt にJVM、ブラウザ、APK静的検査の実測を記録。Android起動と長時間実地試験は別。
6. README、方式比較、保護・移行、Windows手順、両端末シート、試験記録を整備。テスト専用Instrumentationを別APKとしてコンパイル。API 30/36のOS試験結果は次報。
7. 中断後にccef678の全ツリーを照合。元の署名APKを回収し、署名以外の10項目を再コンパイル結果と比較して全一致。秘密鍵は残っていない。JVM・地図・APK監査を再実行。OS試験は次項。
8. Android API 30/36のRobolectric試験を追加。模擬測位・サービス・再生成・拒否・通知・消灯ロック相当・再送の計12件合格。本体ソースはccef678と同一。OSの実起動とは別。AVDはKVMなし、前回の初期化中断を受けてソフトウェアで再試行。最終状態はPR本文と配布資料に記録する。
