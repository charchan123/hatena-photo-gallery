# キノコ探索ナビ Ver.5.9 Preview 4.1
初回導入後にオフラインで繰り返し起動するためのPWA試作です。Draft・非公開。実機でのホーム画面からの再起動は未検証です。

**Windows**: ZIPを展開→ `start-pwa.cmd` → Chromeで http://127.0.0.1:8641/kinoko-pwa/ 。Node.js LTSが必要です。起動準備完了を確認してください。単独HTMLのダブルクリックではPWAのキャッシュを登録できません。

**Android**: ANDROID-INSTALL.md を先に読んでから、Wi-Fi ADB、キャッシュ確認、ホーム画面追加、PC停止と端末再起動の順で試験。ANDROID-CHECKLIST.md に結果を記録。実GPS永続保存と外部地図通信は今回停止（実GPSは相対表示）。

**開発者**: `node build-release.mjs` で静的ファイルのハッシュとsw.jsを生成。通常の導入では不要。テストはPythonとPlaywright/Chromiumが必要（通常利用では不要）。専用ポート8641を占有して試験する。既存サーバーが起動中なら停止確認。 `python test_pwa.py` と `python test_android_profiles.py`。実GPS・外部タイルなし。TEST-RESULTS.txt と PWA-DESIGN.md を参照。

**注意**: 端末上のキャッシュ消去、OS都合の停止、長時間測位は保証しません。正式な山岳ナビ・安全な帰還案内ではありません。
