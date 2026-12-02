# 第7次調査の再開記録

- 統合先はPR #188。開始時Draftは `aea604e36d667b03c35fad464ca68aa6e0f600d3`、第6次回収時点のcheckpointは `38c9881c336cd5c83ab68cdfa4201ddf9cfba804`。
- 最新保存コミットは `git ls-remote origin refs/heads/checkpoint/guide-manuscripts` で確認する。第6次README・RESUME・JSONは隣の追補ディレクトリにある。
- 第7次の原典の確認箇所、本文／要旨等の区分、資料の適用範囲は各JSONにある。対象IDと適用SHA、SHA順序、出典を確認してから既存Draftへfast-forwardする。
- 未統合の有無は `git log <Draftの最新HEAD>..<checkpointの最新HEAD>` で、CIは既存Draftの実際のHEADに付いたチェックで確認する。途中保存のコミット時点では更新Draftの通常CIは未実施。
- 次の調査先。フジイロチャワンタケモドキの焼け跡での発生を裏付ける地域資料と、ヤグラタケの宿主範囲を優先する。食毒資料の未確認45項目は公的・専門資料を探索する。カノシタの番号差には原ラベル、シロハツにはYamada & Katsuya（1996）の本文が必要。
