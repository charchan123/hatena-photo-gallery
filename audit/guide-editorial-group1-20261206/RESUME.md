# 再開記録

- 基準は `f5fee20a836691195b1016810938ccfd405f02cf` と固定公開データ `76d9f1308bf1f2ab2ba84d1c5dfd26ce7d5a723b`。新規Draftブランチは `draft/guide-editorial-group1-20261206`。
- 基本情報の承認対象は3種4欄、追加出典は3件。保留1件と未承認の豆知識は [監査記録](README.md) を参照。第1組以外への適用は行いません。
- CIはDraftの最終HEADで確認します。固定版の照合は `git fetch origin gh-pages` の後、依存関係を用意して `python -m pytest -q tests/test_guide_editorial.py`。全ページの隔離再生成は `python tests/browser/ai_artwork_fixture.py /tmp/guide-editorial-review f5fee20a836691195b1016810938ccfd405f02cf 76d9f1308bf1f2ab2ba84d1c5dfd26ce7d5a723b` を実行します。
- 次の4～5種は [編集基準](../../docs/guide-editorial-standards.md) に従い、旧行と分類、出典を照合して対象文言の承認を得てから別の変更セットで追加します。
- 本番反映前に差分、CI、出典リンク、分類上の注記、発生時期、豆知識が表示されないことを確認し、ユーザーのマージ・公開承認を得ます。
