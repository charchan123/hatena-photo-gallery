# 引き継ぎ

- 主ブランチ `draft/field-forecast-v2-20261206`。GitHub上の試作はDraftで未公開。既存の本番生成やVer.1のDraft #200への接続はありません。
- UI確認は `index.html` を直接開きます。実データ分析を再現するときは固定gh-pagesの `portal-data.json` を別の一時ファイルから読み、`python audit_titles.py <input>` を使います。元のデータをコミットしません。
- 境界を再生成する場合はREADMEのSmartNews固定版から山梨・静岡の元GeoJSONを一時領域に取得し、`python build_boundaries.py <山梨> <静岡> > boundaries.js` を実行します。画面以外の境界製品の利用に条件がある場合は原典を確認します。
- 次回はスマートフォン実機と、地図の粒度・参考候補の置き方をユーザーと確認します。実データと写真の組合せは非公開で再特定試験を行い、公開可否の関係者確認とユーザー承認までDraftを維持します。
