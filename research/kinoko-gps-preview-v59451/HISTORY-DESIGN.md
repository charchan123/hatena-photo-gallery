# Preview 4.4 複数探索履歴設計（2026-12-18）
## 基準と互換性
PR #224 HEAD 9226858a4b7b3ecebd64908cf4a8577b9b7c325d を基準とする。配布ZIPと既存ファイル照合済み。同一オリジン http://127.0.0.1:8641/kinoko-pwa/・同一ブラウザプロファイル必須。4.3 DB・平文履歴・地図DB・PWA CacheStorage の仕様を変更しない。旧4.3データの読み取り専用コピー手順は MIGRATION43.md。
## 鍵方式の比較
| 方法 | 負荷 | 安全性/課題 |
|---|---|---|
| 各記録でPBKDF2 | 最大15回 | 鍵を分離できるが一覧の負荷が大 |
| 領域ごとのPBKDF2 | 解除1回 | 同じ鍵を使用するためnonce管理が必須 |
| ランダムDEKをラップ | 解除1回＋鍵unwrap | 鍵交換、共有、復旧に適するが追加仕様/試験が必要 |
| 解除中メモリで鍵再利用 | 1回 | ロック/離脱時の破棄が必須 |
採用は2と4。Web Crypto PBKDF2-HMAC-SHA256 600,000回、32バイトの領域salt、AES-256-GCMの非抽出CryptoKey、96bit暗号乱数nonce、128bitタグ。領域saltは初期作成時に生成し、毎回異なるnonceを使う。異なるレコード/索引のslot、revision、形式、KDF、salt、nonce、synthetic-onlyをAADで束縛。確定済みnonceの暗号化台帳（4096個上限）で再使用を拒否。未確定操作は乱数に依存し、悪意あるストレージ巻き戻し防止は未実装。将来ランダムDEKラップと端末鍵へ移行を検討。
## 保存形式
別DB kinoko-gps-v5944-vault / vault / catalog。公開ヘッダは形式・version・KDF・salt・ランダムslot/revision/nonce/暗号文のみ。暗号化索引スキーマ1に探索ID・日時・距離・時間・発見名称/区分/メモ・経路サムネイル（16区間×最大8点）・record SHA-256・移行済みID/ハッシュ・nonce台帳。暗号化記録は独立して保存、復号しない記録は変更しない。index+recordsを単一IDB行で原子的に置換。形式不正は拒否。索引改ざんは領域全体をロック、個別暗号文の破損は該当記録のみ表示不可。
記録schema2は4.3の完全な形を維持（source, id, day, startedAt, endedAt, elapsed, metres, walked, problem, pauses, samples, start, end, track, altitudes, discoveries, savedAt, updatedAt, state）。発見ID、図鑑ID・分類・メモ・時刻・標高を含む。trackのセグメント境界とsamples/elevations欠測で位置欠損を表現。旧記録は内容と時刻を変更しない。記録数15、単一暗号化前8MiB・暗号文計16MiB、22000点/記録、2000発見点/休止。低性能端末で巨大記録・全行複製時のピークは未測定。上限を増やさない。
## 操作/競合
一覧は索引のみ復号、検索語を保存しない。選択時に該当記録だけ復号しSHA/索引一致を再確認。登録ID重複は拒否、削除は2回確認。全バイト比較CASを同一readwriteトランザクション内で実行し stale更新を拒否。durability strictを要求（非対応時は通常トランザクション）。書き込み前に新しい暗号文を復号検査、元記録を画面から消すのは成功後。処理中の明示ロック/非表示ではepochで未確定操作を中止。既にcommit済みなら新状態が残り得る。別タブ通知で閲覧をロック。未同期機器のアクセス制御ではない。
## 将来
Ver.5.6認証/端末管理、家族2台、同期の競合や端末失効、バックアップ、復旧鍵は別工程。4.3 KEY-MANAGEMENT.md と SECURITY43.md は旧仕様の参考。オフライン失効は即時でない。端末単位の認証鍵、探索IDの不変性、変更revision/削除記録、個別暗号化DEK、明示的なバックアップ/復元、同期と写真の暗号化分離を今後設計。写真/ログ時刻補正、観察ID、図鑑ID、不明研究室・発生予測参照を個々のデータモデルで管理する。実GPS保存は別の承認・認証統合・実機テストを経るまで不可。
## 参考（2026-12-18）
- https://developer.mozilla.org/en-US/docs/Web/API/AesGcmParams （同鍵でnonce再使用禁止、96bit推奨）
- https://developer.mozilla.org/en-US/docs/Web/API/IDBTransaction/durability （strictはブラウザに対する耐久性ヒント、保証ではない）
- https://developer.mozilla.org/en-US/docs/Web/API/SubtleCrypto/deriveKey
- 4.3 VAULT-DESIGN.md / KEY-MANAGEMENT.md の基準を継承。
