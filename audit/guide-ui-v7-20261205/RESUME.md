# 図鑑UI Ver.7 再開記録

- 基準 main: 8b9186663857ebf8fbf9bb1224230e6f57629829
- 確認用 gh-pages: f0564b259fd42979fa8c1b79213f3dca3cb48a09
- 承認済み仕様の添付HTML SHA-256: e0d2b9ee248eb0a68a34c6ae094a6aee5270f1bb6268ef03449d1f775fc959d6
- 添付の試作専用データは含めない。公開ポータルの観測・図鑑情報だけを使う。
- 実装は観察写真の既存タイルとLightGalleryを維持し、図鑑タブの代表写真も同じギャラリーへ観測IDで接続する。
- checkpoint/guide-v7-production-20261205 を起点に、mainとの差分と最新CIを確認する。本番へのpushや公開には別途承認が必要。
- 統合レビュー先は Draft PR #197（draft/guide-v7-production-20261205）。最新状態は `git ls-remote origin refs/heads/checkpoint/guide-v7-production-20261205 refs/pull/197/head` で確認する。初期試作の #196 および図鑑調査の #188・#194 は読み取り専用。
- ローカル確認では Python の一時ディレクトリに充分な空き容量を確保し、`python -m pytest -q` を実行する。関連する既存ブラウザ監査は固定Gitコミットと公開データを読み取り専用で利用する。確認用ZIPの再生成・再配布時は作業環境で生成し、公開リポジトリにHTML、架空原稿、写真を追加しない。

- 撮影情報の追加調整は 50cbaa0b22983406c5234a6d555b75c65e3668b6 を基準とし、ユーザー承認の案B＋Cと行間維持を実装。最終HEADの通常CIと実機表示確認は別途確認すること。

## 埋め込み時のLightGallery再確認

- 調査開始時のDraftとcheckpointは 9ebfe29e30d7525e1d5b85e611c121d7118db78c。通常CIは12ワークフロー成功。mainは上記と同じで、最新公開スナップショットは fcd525a86e7b63305bd277758c6f0619246cc873。
- `shared_lightgallery_fixture.py` で実際の個別ページを読み取り専用で生成し、`shared_lightgallery_guide.cjs … --probe` で同一オリジンと正式な親子オリジンを比較した。旧版では、ローカル1280×844で代表写真のiframe高が1,800px、閉じるボタンの画面上端が-96px、キャプション下端が約1,604pxだった。観察写真は同一オリジンでブラウザの全画面表示に入る別経路。正式オリジンでは両方の表示は収まったが、代表写真の `lgBeforeOpen` が発火した時点ではまだiframe高が1,800px（モバイルは3,001px）だった。
- 修正後は `shared_lightgallery_guide.cjs` を通常の共有LightGallery CIで走らせる。旧版の実測スクリーンショットは別途提供。自身の環境で再生成する場合は旧版checkoutで `--probe`、修正版で同オプションなしを使用する。
- 実機用には固定の公開データ f0564b259fd42979fa8c1b79213f3dca3cb48a09 と最終Draft HEADを [RECHECK.md](RECHECK.md) に従って使用する。今回のWindows・Android実機確認はユーザー側の再確認工程。


## Best Shotの撮影情報

- 開始時Draft HEAD `51ec46edc09e085f2f2e1c0532776681b3212040`。Linuxの作業環境は起動時に environment_offline で停止したため、GitHub上で差分を作成。
- 固定公開データの17件を観測IDで照合。地域抽出で日付範囲を扱う必要がある3件と、手動撮影日を維持すべき1件を確認。検証の期待値は隣接する `best-shot-capture-receipt.json`。
- [RECHECK.md](RECHECK.md) の固定公開データ・独立オリジンの確認手順を継続使用する。今回の実機チェックリストを追記。
