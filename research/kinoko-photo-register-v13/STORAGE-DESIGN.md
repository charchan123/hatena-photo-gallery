# 保存方式と確認範囲
起動は展開先のindex.html / start.cmd。Windows Chrome・Chromium版Edgeを想定。追加ソフト不要。Web Crypto、IndexedDB、Web Locksを実行時確認。file: の保存領域はブラウザー依存で同じPCでもプロファイルや配置で共有・分離され得る。移動・更新前に必ず暗号化バックアップを別媒体へ。通常プロファイルを使用する。実際のWindows版と管理ポリシーは未確認。
|候補|判断|
|---|---|
|暗号化ファイル|移動・復旧用に採用。自動上書きは選択権限・媒体消失に弱い|
|IndexedDB|暗号化後に最新・直前を一括保存。ブラウザー消去・容量・プロファイル故障に弱い|
|指定フォルダー・File System Access|バックアップ時のみ対応ブラウザーで保存先を選択。再許可・キャンセル・拒否あり。非対応時はダウンロードを移動|
|ローカル専用アプリ|OS鍵保管と世代管理の利点あり。配布・更新・追加導入が必要で今回は不採用|
|平文localStorage|採用しない。既存配布物の保存領域は書き換えない|
保存は世代ごとに新しい塩でPBKDF2-HMAC-SHA256 600,000回、AES-256-GCM、96bit乱数IV、128bitタグ。パスワード由来の非抽出鍵を解除中のメモリー内でのみ保持。#211のパラメータとOWASP推奨値を基準とし、保存ごとの負荷はRESULTSで実測。サーバー認証・Android Keystoreは使わない。用途・形式・版・日時等は追加認証データ。復元は復号・検査後、確認してローカルの鍵で再暗号化。保存済みデータを先に消さない。版変更は旧版専用デコーダーで検証、別形式で試験後に切替。未知の版は停止。
## 参照
- https://developer.chrome.com/docs/capabilities/web-apis/file-system-access
- https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria
- https://developer.mozilla.org/en-US/docs/Web/Security/Same-origin_policy
- https://developer.mozilla.org/en-US/docs/Web/API/AesGcmParams
- https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- https://learn.microsoft.com/en-us/deployedge/microsoft-edge-policies/filesystemwriteaskforurls

Chrome系デスクトップでの保存先選択はユーザー操作と実行環境に依存します。Edgeは管理ポリシーで権限要求が制限されます。選択ハンドルは永続保存せず、都度選び直します。環境依存のため任意フォルダーへの自動バックアップは行いません。自動二世代と外付けへの手動退避を併用します。機能不足時は公開閲覧だけを続け、平文保存へ降格しません。
