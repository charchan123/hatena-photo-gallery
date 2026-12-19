# Preview 4.3 暗号化保存技術設計
2026-12-18 JST / 基準 #223 / 専用 #224
## 境界
合成終了記録1件。実GPSを模擬テスト以外で要求しない。位置の外部送信・実記録永続化・同期・写真・音声・クラウド接続なし。地図IDB、アプリCache Storageと分離。地図画像、名称、範囲は未暗号化。旧平文LocalStorageキーは読み込み/移行/書込を廃止し、同一オリジンに残存時は警告と明示削除のみ。
## データ由来
navigation.jsの内部合成生成関数からしか登録できないWeakMapの点の同一性・セッショントークン、座標/標高/精度/時刻の値一致を確認。実GPS経路から発行しない。実GPS開始・モード変更・リセットで由来情報を破棄。ラベル・syntheticプロパティだけでは判定しない。保存は実GPSでない終了状態、実際の内部合成開始・終了、復元記録でないことに限定。出発・最終点・経路・ピンまで検査。採取点の集合とも照合。任意JS実行権限を持つ悪意者や改造版への対策ではない。今後の実記録は別型・別ストア、正式認証統合後に承認。
## 保存内容
暗号化内側 schema=2, source=built-in-simulation-v1, id (96bit乱数), day、startedAt/endedAt、elapsed (シミュレーション秒)、pauses(pausedAt/resumedAt/elapsed)、samples（有効測位点、時間・x/y/緯経度/標高nullable/精度/合成コース距離）、start/end、track（欠測で分割した描画経路）、altitudes（相対秒・標高/欠測）、metres/walked、problem、discoveries（ID、点、名前、種区分、図鑑ID、メモ、発見登録の壁時計時刻）、savedAt/updatedAt、state=complete。壁時計は端末時刻であり信頼できる外部署名なし。測位時刻は架空の朝8時からの相対秒で、操作時刻とは別。疑似的GPS停止/欠測は経路分割と標高欠測で表現。元サンプルを数値そのまま保存し再生成しない。JSONのSHA-256を暗号文内に格納し復号時に検証（主たる認証はGCMタグ）。
## 暗号方式
Web Crypto AES-256-GCM, 128bit tag, PBKDF2-HMAC-SHA256 600,000回。非抽出CryptoKey、保存ごとに32byteランダムsalt、12byteランダムIV、16byteランダムrevision。直前slotとの一致を拒否（全履歴での絶対一意保証はない）。saltが異なれば別の導出鍵。AADに用途・slot・形式版・KDF・回数・salt・nonce・revision・合成専用を固定順配列で結合。パスフレーズ16〜256文字、正規化/trimなし、入力後DOMから削除。形式/パラメータの未対応値は拒否、最大暗号化前8MiB・有効サンプル22000・実行上限20000合成秒・ピン2000件・一時停止2000件、超過時は保存拒否。地図ズーム等は探索内容ではなく保存対象外。
## 原子性
DB kinoko-gps-v5943-vault version1 / records / single。平文はメモリのみ。外側のslot/format/version/kdf/iterations/salt/nonce/revision/cipher以外なし。保存前に旧暗号文を読み、置換ならパスフレーズで旧データも認証、新暗号文を生成・復号一致確認。その後readwriteトランザクション内で読み直し、外側値と暗号文が全一致のときのみput/delete。完了イベントの後に画面内元記録を破棄。処理中断時はabortまたは旧/新のどちらかの原子的結果。strict durability要求、未実装ブラウザは通常トランザクションにfallback。OS電源断/ストレージ故障まで保証しない。非表示・別タブ通知でロック、処理世代番号により遅延復号の再表示拒否。BroadcastChannelは変更通知のみ、非対応でもCASで保存競合を拒否。全ロールバック/複製復元の検出は未実装。
## 参照資料（確認2026-12-18）
- https://developer.mozilla.org/en-US/docs/Web/API/AesGcmParams — 同一鍵でIVを再利用しない、96bit推奨。
- https://developer.mozilla.org/en-US/docs/Web/API/Pbkdf2Params — Web CryptoのPBKDF2 salt/iterations/hash。
- https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html — PBKDF2 HMAC SHA256 600000回の推奨値を参照。オフライン暗号化の強度はパスフレーズ強度にも依存。
- https://developer.mozilla.org/en-US/docs/Web/API/IDBTransaction/durability — strictは永続化を重視するヒントでありOS障害の保証ではない。
- https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria — オリジン単位の容量と消去。
