# Ver.3.1 引き継ぎ

- 基準mainは `cf9dd4da2e3157dace7aafb6c9a46447f99f9332`、公開基準は `98926b7b16517692773c6a96038ad23a6287d49f`。Ver.3の起点はPR #204の `939502378e5d77e0d596dc82cd4bf116f803d5af`。旧版のPRはそのまま保持します。
- 作業対象は `prototypes/field-forecast-v31/`。Windowsの `index.html` または `open-preview.cmd` でオフライン起動できます。月見出し・お気に入りの操作は [README](README.md)。
- 照合ロジックは `favorites.js`、表示状態は `app.js`、集計は `model.js`。ギャラリー側の `lg_favorites` は読み取り専用。別途、バージョン付きの種IDを使った明示操作を保存します。
- Draftは空の `representative-photos.js` と模式イラストのみ。6種の実写真と実写真入りスクリーンショットは個別確認用ZIPにだけ含めます。公開台帳の画像URLや観測IDと種IDを結び付けた新規ファイルは作らず、公開オリジンのブラウザで必要時のみ既存スナップショットを照合します。
- 再検証は `node --test tests/*.test.cjs`、`python -m unittest discover -s tests`、Chromiumで `node tests/browser.cjs`、`node tests/favorites-browser.cjs`、`node tests/photos-scale.cjs`。Playwrightは `PLAYWRIGHT_MODULE`、ブラウザ指定は `CHROMIUM_PATH` を利用できます。次の確認は利用者のChrome/Edge・Android、実際のはてなブログ埋め込み時と直接表示時のストレージ分離の確認です。
- 将来の通知設計は `FIELD-FAVORITES-001` と `FIELD-NOTIFY-001` に従い、種IDを共有し、お気に入りの状態と通知同意を独立させます。本人確認、通知対象、同意の変更や解除・削除、頻度とまとめ通知、費用上限、重複送信防止及び予測精度・公開安全性を先に検討します。実際の通知・アカウント連携はありません。
- 公開前に関係者への公開可否確認、データと画像の再特定リスクの点検、公開範囲の記録、ユーザーの明示的な公開承認が必要です。
