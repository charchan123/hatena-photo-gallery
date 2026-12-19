# Preview 4.5.1 チェックポイント
2026-12-19 JST。基準: PR #226 f0e71028c0893bdc97a6273ce327a9737f7c26a8。配布4.5 ZIP SHA-256 46f2cf80b07d05af4a7628b370ec77919660dc11c4b6f92b55cca7d06ad4ccc7。PRコメント7860842256/7861083569/7861133834/7861320899確認。OPPO報告 60/68（独自音声1/9、他59/59）、旧地図3/履歴4（5h1）。AQUOS4.1。実データに未接触。
## 01 設計・独立Draft
PR #227 branch draft/kinoko-gps-preview-v59451。checkpoint f363208d42998218e7ff02f9f45d4c057d29a732。既存PRは変更しない。
## 02 実装
checkpoint f2918bfd23c81a8ffa68ebe18e6e803fb21c39e3。9ダイアログ共通固定ヘッダー/閉じる、音声UI・診断・明示準備・手入力/原文候補、設定保存、地図32/256MiB、履歴30/32MiB、ページング。旧暗号形式/DB/manifest/origin維持。
## 03 主要試験・追加修正
実4.5の保存3地図/4履歴（5h1）を生成し、更新失敗/正常更新で全暗号文・地図タイルSHA・復号全項目一致。32地域/30履歴（5h3）まで実保存、上限超過拒否。固定ヘッダー9サイズ、模擬音声・完全オフライン再起動。小型横画面のPWAボタン、ロック時ページ情報消去等を修正。4.5.1実機未実施。
再開: node build-release.mjs; Python Playwright + Chromium で python test_preview451.py --baseline <展開4.5>。旧版回帰は TEST-RESULTS451.md に従う。同一ポート8641のため順次。残りは最終回帰・配布/CRC・GitHub/Library。

## 04 全回帰・配布準備
追加チェックポイント 4cccc8b6cebb8d6bce69cdafe2cd9fa8b4257ba0。最終build d920ba5cd9d73a8037834d78。7スクリプト48 PASS、容量不足、旧4.3/4.4→4.5.1回帰、全ブラウザ再起動/配信停止、地図/暗号化領域独立、Android風UA、5h複数記録。TEST-RESULTS451.mdにPASSログ。実機は未検証。画面例12枚、配布ZIP/SHA別途保存。再開時はDraft #227のHEADとSHAを照合し、最新版を使う。OPPOの4件・3地域確認を最初に、AQUOSは4.1→4.2→4.2.1→4.3→4.4→4.5→4.5.1。Preview 5以降を開始しない。
