# 第7次調査の再開記録

- 統合先はPR #194。開始時Draftは `4de9f4439ca805159119b41150675ee162877742`、第6次回収時点のcheckpointは `cf36406efb7b73c1d458fbc139d56b30c20cebd3`。
- 最新保存コミットは `git ls-remote origin refs/heads/checkpoint/guide-enrichment` で確認する。第6次README・RESUME・JSONは隣の追補ディレクトリにある。
- 第7次の原典の確認箇所、本文／要旨等の区分、資料の適用範囲は各JSONにある。対象IDと適用SHA、SHA順序、出典を確認してから既存Draftへfast-forwardする。
- 未統合の有無は `git log <Draftの最新HEAD>..<checkpointの最新HEAD>` で、CIは既存Draftの実際のHEADに付いたチェックで確認する。途中保存のコミット時点では更新Draftの通常CIは未実施。
- 次の調査先。マクキヌガサタケの胞子散布では研究地点と昆虫を照合する。ツチグリでは国内標本に対応する実測、アミガサタケでは国内標本と栄養様式研究の種の対応を検討する。白色テングタケの写真と過去の中毒記録の狭義種への適用には対応標本が必要。
