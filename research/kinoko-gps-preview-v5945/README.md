# キノコ探索ナビ Ver.5.9 Preview 4.5
2026-12-19、Draft PR #226（基準 #225 `cc15d4ac0679d83c60fc4fe80ee85f75cb714ca8`）。この版は非公開・未マージ。実GPS履歴の永続保存は無効。
- **PC:** ZIPを新フォルダに全展開 → `start-pwa.cmd` → Chromeで http://127.0.0.1:8641/kinoko-pwa/ 。Node.js LTSが必要、HTMLを直接開く方式ではありません。
- **Android更新:** UPDATE45.md を最初に読む。アプリのアンインストールやサイトデータ削除は厳禁。元のオリジン・manifest ID・ブラウザ・保存領域を維持。
- **操作:** GUIDE45.md。OPPO用 CHECKLIST-OPPO45.md、AQUOS用 CHECKLIST-AQUOS45.md。利用者報告と実機未検証を区別。
- **資料:** VOICE45.md、SECURITY45.md、TEST-RESULTS45.txt。旧版資料は参考用（旧版の未検証記述は当時のもの）。MIGRATION43.md は旧記録保護・コピー移行手順として引き続き有効。
- **上限:** 合成履歴15件・1件8MiB／全体16MiB、地図8地域・64MiB、最大320タイル/地域、同時デコード24枚。5時間合成は1秒ごと18001点（開始点含む）、実5時間稼働とは別。元の制限は維持。
- 地図の地域名・範囲・画像は未暗号化。機密地点・実写真・実観察データは入力しない。回復鍵・バックアップ・端末同期は未実装。帰還安全性は保証しない。
- 公開富士山等高線・陰影サンプル `fuji-terrain-demo.kmap` は既存資産をそのまま継承。登山道・道路なし。地図標高と合成GPS標高は別。外部地図直接取得は無効。
- テストコード・実績は TEST-RESULTS45.txt。Chrome/Edge風UAはChromiumであり実機ではない。
