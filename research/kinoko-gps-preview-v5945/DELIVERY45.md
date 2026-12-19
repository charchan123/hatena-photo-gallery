# Preview 4.5 最終配布・再開チェックポイント
2026-12-19 JST / Draft PR #226 / 基準 #225 cc15d4ac0679d83c60fc4fe80ee85f75cb714ca8
- 実装・6本自動試験（39 PASSグループ）、追加の展開ZIP実試験、ZIP CRC、全19アプリアセットSHA、配布物SHA照合は完了。実機は未実施。
- 4.4から暗号化履歴2件、地図3地域の全バイト/復号内容/タイルSHA保持を再現。ユーザーOPPO実機データには未接触。
- ZIP 1,679,432 bytes / SHA-256 46f2cf80b07d05af4a7628b370ec77919660dc11c4b6f92b55cca7d06ad4ccc7
- 画面集ZIP 1,196,453 bytes / SHA-256 93b59c9d3b7d6d20f8b4abe3bc13736cd975a0708566d5a0ce5555265fd1d277 / 20枚（閲覧例はブラウザ）
- Library ZIP: https://chatgpt.com/library?file_id=libfile_91797ecf58888191aaad22da61eedc5c&account_id=personal
- Library 画面集: https://chatgpt.com/library?file_id=libfile_b5719b57724481918b9ddf9b14ac8140&account_id=personal
- Library SHA: https://chatgpt.com/library?file_id=libfile_f2634b5035b881919ca8402911df95aa&account_id=personal
- 実機次工程：UPDATE45.md → CHECKLIST-OPPO45.md / CHECKLIST-AQUOS45.md。4.6開始禁止。旧版データ・サイトデータ・ホームアイコン削除禁止。合成だけ試験。音声API/言語パック・ホーム名反映・省電力・長時間実機は未確認。ロック猶予は安全性優先で延期。
- 配布ZIPからの展開実試験：サーバー起動、オフライン準備、合成直接暗号化保存、PC停止再読み込み、履歴復元、再生、JS例外/外部要求なし。
- 復帰時は専用ブランチ draft/kinoko-gps-preview-v5945 の最新HEADを取得。元PR・main・gh-pagesには変更しない。
