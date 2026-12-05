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
