# Ver.5.9 Preview 3 — 開発チェックポイント
2026-12-17。基準 #219 HEAD 33ab2b1a03394c44d02e339b4de3d466eaacc00b。Preview 2.1の第13節と成果物を確認。PR #219コメント 7804332361・7806742214 を確認。オフライン必須、音声入力、位置の非公開を引継ぎ。専用ブランチ draft/kinoko-gps-preview-v593、baseは前版専用ブランチ。既存PRを変更しない。
## 01 PC用Exif調査
Python/ExifTool読み取り専用スキャナ、Windows GUIとCMD、SQLite中断再開、集計・プライベート出力、利用手順を実装。合成1220件弱・模擬ExifToolで4試験合格（実ExifTool未導入、実RAW/Windows未検証）。次：合成履歴復元画面・信頼度・編集・照合機能。
再開：専用ブランチHEADを確認し research/kinoko-gps-preview-v593/ 内のファイルから続行。実写真取得、GPS取得、公開禁止。
