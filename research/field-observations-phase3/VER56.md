# キノコ発生ナビ Ver.5.6　登録解除が再起動を越えて残るか

合成試験限定。開始時に PR #211 と checkpoint/field-observations-phase3-20261209 は 4f7271138ebba11d51e3470351da326584bd7b59 で一致。Draft、未マージ、CI 7/7 成功。手元は未保存差分なし。main b75b87c6aa5cf4335cd1b486927ac3682cbc982b、gh-pages 3518f05ddfa7076165e667a1bceb5f9eacd74cf0。公開版の更新分を試験入力に取り込まない。Ver.5.3と並行PRは変更対象外。

## 1　構成と脅威

端末内はVer.5.5の暗号化・履歴検査を再利用。端末ごとの署名と本人確認を両方要求する。試験サーバーの再起動ではセッションと使い捨てチャレンジを破棄し、登録鍵・失効・権限・配信停止は永続化する。攻撃者が旧端末、Cookie、古い資料、復旧前の台帳のいずれかを持つ場合を試す。別世代への差し替え、同じ公開鍵の再登録、他人の解除、古い許可による配信、同時更新に注意する。圏外は既存の12時間を上限とし、自動延長しない。

| 保存先 | 整合性と権限 | 使い分け |
|---|---|---|
| ローカルSQLite | 単一ホストで書き込みを直列化。別の世代記録との照合を必須にする | 合成試験で再起動・障害・競合を再現。OS権限が境界 |
| 専用D1 | 権限・登録・失効・世代を条件付きSQLと同一バッチで更新可能。失効確認はプライマリを使用 | 本番候補。コメント用DBとは権限もDBも分離。SQLiteの処理をそのまま移せない |
| 非公開R2 | オブジェクト単位の強整合性。複数オブジェクトをまたぐ台帳の一括変更には不向き | 不変の版別資料向け。Workerの専用バインドだけに読取を許可し、配信許可は別管理 |

## 料金確認　2026年12月16日

米ドル、税・為替・ドメイン代を除く。公式資料を参照した概算。実アカウントの契約、利用済み枠、支払情報、通知の利用可否は未確認。追加月額0円は目標。

- [Access](https://www.cloudflare.com/plans/zero-trust-services/) Freeの上限は50人。既存利用者を含めた席数を事前確認し、有料移行は見積り・承認後に限定。
- [Workers](https://developers.cloudflare.com/workers/platform/pricing/) Freeは日10万件、CPU 10ms/呼出。Paidはアカウント月額最低5ドルで月1000万件とCPU 3000万msを含み、追加100万件0.30ドル、100万CPU msあたり0.02ドル。暗号検証と資料ハッシュを含む実測が必要。
- [D1](https://developers.cloudflare.com/d1/platform/pricing/) Freeは日500万行読込、10万行書込、計5GB。Paidは月250億行読込・5000万行書込・5GBまで含み、超過は100万行読込0.001ドル、100万行書込1ドル、1GB月0.75ドル。索引更新も監視。
- [R2 Standard](https://developers.cloudflare.com/r2/pricing/) 月10GB月・A操作100万・B操作1000万まで。超過はA百万回4.50ドル、B百万回0.36ドル。保管料は現行GB月0.015ドルから0.0185ドルへ変更予定。新規は2027年1月1日、既存は同年3月15日からの案内を契約直前に再確認。[開始手続き](https://developers.cloudflare.com/r2/get-started/)はR2契約とcheckoutが必要。支払手段を求められたら停止する。
- [独自ホスト](https://developers.cloudflare.com/workers/configuration/routing/custom-domains/)には管理できるアクティブなゾーンが必要。既存ドメイン利用可否、更新料は未確認。既存サービスとアカウント枠を合算。3人が毎日各2時間利用し1分毎に確認すると、署名用と状態用で概算720リクエスト/日。再試行、鍵取得、資料配信、他のWorkerは別途加算する。
- 利用量を各製品のメトリクスと請求画面で確認し、70%・90%で通知、超過前に新規配信を停止する案。無料枠では拒否や機能停止も想定する。Workersの支出制限の適用範囲は別製品や基本料金まで含まない。[請求閾値](https://developers.cloudflare.com/billing/threshold-billing/)は支払発生の仕組みで、総額の上限には使えない。

[Access署名検証](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/) ・ [D1バッチ](https://developers.cloudflare.com/d1/worker-api/d1-database/) ・ [R2整合性](https://developers.cloudflare.com/r2/reference/consistency/)

次の作業は永続台帳と巻き戻し試験。

## 2　永続台帳

lab56/registry.mjs の registry.sqlite に合成利用者、端末ID、正規化したP-256公開鍵、権限、登録・最終認証・期限・失効日時、失効フラグ、登録世代、認証世代を保存。秘密鍵・合言葉・復旧キー・日誌は送らない。通常の監査は操作、世代、試験アカウント、対象ID、時刻の直近128件。失効行は監査の上限で消さない。登録時の鍵の再利用を別IDでも拒否。

同一ローカルディスクでBEGIN IMMEDIATE、DELETEジャーナルとFULL同期を使用。別ファイルwitness.sqliteの番号・内容指紋を毎回照合し、同じトランザクションで進める。片側の欠落、台帳だけの巻き戻し、整合性エラーなら停止。故障後は最後の正常な両ファイルを対で戻し、失効一覧を照合する。双方が古い場合やディレクトリ全体の削除は判別できない。実運用では復旧対象外の独立した失効台帳と復旧中の配信停止が必要。

node --test lab56/registry.test.mjs の2件成功。再オープン・鍵使い回し・権限・二接続・書き込み中断・旧版差し替えを確認。次は本人・端末認証。
