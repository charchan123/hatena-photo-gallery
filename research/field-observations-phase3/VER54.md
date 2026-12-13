# 発生ナビ Ver.5.4　個人用の持ち出し試験

基準は PR #211 の 08e74c5、main b75b87c6、公開 c3ab91e2。現行の実資料版・モデルB・season-week-v1・69種の写真は従来の端末で継続利用。5.4の通信試験は合成データ専用で、個人情報を入力しない。Android実機、実GPS、実認証、クラウドへの配信・同期は未実施。

## 推奨構成

家族用の専用HTTPSオリジンにホーム画面から起動するPWAを置く。自宅の通信環境で一度認証・端末登録・資料の準備を済ませ、山では端末の資料と日誌を使う。一般公開版は別オリジンに合成の例だけを置く。管理者は別のAccessアプリとする。日常利用にPCは不要という目標で、今回のローカルサーバーだけは試験のためPCで起動する。

| 方式 | 家族の操作と初期準備 | オフライン・復旧 | 保護・移行・費用 |
|---|---|---|---|
| GitHub Pages | 入口は簡単 | 静的資産の再配布可 | 公開物専用。サイト1 GB・月100 GB目安。既存ブログで個人データを配信しない |
| 認証付きWebのみ | 初回の許可リストと都度通信 | 圏外では再起動困難 | 端末に残す量を抑えやすい。サーバーが止まると利用不可 |
| 端末のみ | 導入と更新に手作業 | 圏外に強い。バックアップから移行 | 追加料金なし。破損や紛失には別媒体が必要 |
| Access＋専用Worker＋PWA | 家族のIDで登録し、以後アイコンから起動 | 期限内は圏外でも利用。前版へ戻せる | 推奨。私有データは暗号化して端末内に限定。初期は手動バックアップ |
| 非公開静的パック＋専用D1 | 端末登録と同期同意を追加 | 後で複数端末へ。分岐時は両版を保管 | パックは非公開R2等をWorkerからのみ読む。D1は将来の日誌同期専用。バケットの公開URL禁止 |

### 公式資料と規模の目安（2026-12-13、米ドル、税・ドメイン別）

- [Zero Trust](https://www.cloudflare.com/plans/zero-trust-services/) の家族数名は無料枠の想定（50人未満）。従量プランの表示は月7ドル/人。既存契約・ドメイン・本人認証手段の利用可否は未確認。
- [Workers](https://developers.cloudflare.com/workers/platform/pricing/) と [上限](https://developers.cloudflare.com/workers/platform/limits/) はFreeで10万要求/日、有料は月5ドルから。生成を端末側の隔離ジョブへ切り離し、Workerは認可と配信に絞る。
- [D1料金](https://developers.cloudflare.com/d1/platform/pricing/)・[制限](https://developers.cloudflare.com/d1/platform/limits/) はFreeで500万行読取/日、10万行書込/日、10 DB、各500 MB・合計5 GB、復旧7日。画像や単一巨大JSONは置かない。[R2 Standard](https://developers.cloudflare.com/r2/pricing/) は月10 GB相当、A 100万・B 1千万操作まで無料枠。契約・課金有効化は未実施。既存の消費分を含め枠を確認する。試作の追加費用は初期・月額とも0。家族利用も枠内かつ既存ドメインなら追加0を目標とし、超過前に通知・停止を設ける。
- [Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) と [端末容量](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria)。localStorageは1オリジン約5 MiB、IndexedDBとCache Storageはブラウザ依存で退避され得る。永続化要求・空き容量確認・暗号化バックアップを組み合わせる。

## 既存環境の境界

admin/server.py のループバック限定、Origin検査、CSRF、下書きと承認の分離、admin/static の緑のタブと差分確認を参考にする。comments/worker.mjs は投稿時のTurnstile、管理者Bearer、専用D1を持つ。既存の管理用秘密・DB・権限・Cookie・LINEを一切流用しない。新Workerは [Access JWTの検証](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/) で署名・発行者・有効期限・対象アプリを確認し、主体と承認済み端末から権限を毎回解決する。別ホスト直通・公開バケット・ログの本文や座標・URLへのトークン埋め込みを禁止する。

共有端末は個人オフライン利用の対象外。本人専用OSプロファイルと画面ロックを必須にし、将来は端末鍵と再認証でデータを解錠する。初期案は最終オンライン認証から12時間。圏外では失効を即座に知れず、時計の改変や端末内データの遠隔消去を保証できない。期限超過・失効時は表示を止め、未同期の唯一の記録は保持して本人の再認証後に復旧。紛失時は端末登録・Accessセッションを失効し、OSの紛失対策と別媒体からの復元を使う。
