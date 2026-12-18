# キノコ探索ナビ Ver.5.9 Preview 4.4
非公開、Draft #225。基準 #224 HEAD 9226858a4b7b3ecebd64908cf4a8577b9b7c325d。
合成GPS履歴を最大15件暗号化保存し、旧4.3の記録を無変更でコピー移行、一覧から検索・復元・時間軸再生。実GPS永続保存は無効。
- PC: ZIP展開 → start-pwa.cmd → http://127.0.0.1:8641/kinoko-pwa/ （Node.js LTS、同一オリジン・ブラウザ）。HTML直接開き不可。
- 操作: HISTORY-GUIDE.md。旧4.3移行: MIGRATION43.md。
- Android: ANDROID-INSTALL.md、ANDROID-CHECKLIST.md。4.1独立起動はユーザー実機検証済み、4.2〜4.4は未検証。先行開発は4.4で停止。
- 設計: HISTORY-DESIGN.md、REPLAY-DESIGN.md、SECURITY44.md。旧4.3 VAULT-DESIGN.md / KEY-MANAGEMENT.md / SECURITY43.md / VAULT-GUIDE.md は参考資料で4.4操作ではない。
- 旧版の平文履歴、自動移行なし。地図の名称・範囲・画像は未暗号化。復旧鍵、バックアップ、同期は未実装。サイトデータ消去、端末故障、パスフレーズ紛失で失われ得る。試作に機密情報を入れない。
- 公開富士山の実標高由来等高線サンプル .kmap は継承（道路・登山道なし、GPS合成）。MAP-GUIDE.md。外部地図直接取得なし。帰還安全性は保証しない。
- テスト: TEST-RESULTS.txt。test_vault.py --baseline <4.3展開フォルダ>、test_maps.py、test_terrain.py、test_android_profiles.py（Python Playwright、Node.js、Pillow、Chromium）。Android実機性能は未測定。
