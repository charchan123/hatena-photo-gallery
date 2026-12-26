# 回収した実行記録

指定13実行・21ジョブはすべて終了。事前に保存されたActions成果物は全件0でした。納品ファイルは作業環境で生成しています。試験情報と実行時刻は actions.json、OSの測定値は run-*.json、許可項目に絞ったログは run-*.txt、基準試験は reference.txt に収録しています。

|Run ID|対象のコミット|結果|
|---|---|---|
|[51880365633](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51880365633)|[c513d1b83f](https://github.com/charchan123/hatena-photo-gallery/commit/c513d1b83fd1bd00b84cab0df37f8b04d3aaacc3)|第1次の再現。5分は両OSとも60/60。消灯待ち込み61点、全体302秒と303秒|
|[51881238000](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51881238000)|[5a693cca2f](https://github.com/charchan123/hatena-photo-gallery/commit/5a693cca2fefdc674b5b7bddd48cdec7ac47ba71)|10分と30分。両OS成功|
|[51882343798](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51882343798)|[67a7fb454c](https://github.com/charchan123/hatena-photo-gallery/commit/67a7fb454cdd0626820d269daba7e5ab2e45ba00)|5分と時刻調整した標準API。両OS成功|
|[51881643299](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51881643299)|[d68990c688](https://github.com/charchan123/hatena-photo-gallery/commit/d68990c6888d5d9e18a9249b5a5ff6c9ea69e3bf)|初回の中断試験。ジョブ成功、破損時は発見1件に戻る|
|[51882686023](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51882686023)|[d706705d15](https://github.com/charchan123/hatena-photo-gallery/commit/d706705d15027457fb1c9137f575d6839a86b462)|修正後の中断試験。前世代から2件|
|[51882845703](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51882845703)|[680052c0b2](https://github.com/charchan123/hatena-photo-gallery/commit/680052c0b22f45f6c11e13e44cde28ab50407736)|独立電源比較＋1時間。11成功、16は前提不成立で計測なし|
|[51884411589](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51884411589)|[a824fb2972](https://github.com/charchan123/hatena-photo-gallery/commit/a824fb297283894b9b038f5c8ef84386bb19cf89)|16の電源比較と1時間を再試験、成功|
|[51884336200](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51884336200)|[8d6ca93024](https://github.com/charchan123/hatena-photo-gallery/commit/8d6ca9302470764ee3836888f31515cfc8e32265)|標準API複合。11成功、16は欠測3100msで不合格|
|[51888020002](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51888020002)|[dd2762d5ab](https://github.com/charchan123/hatena-photo-gallery/commit/dd2762d5ab13be92633620a082ebcf4ac7045a65)|16の複合再試験。欠測0、成功|
|[51888327975](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51888327975)|[f2e97fb8f5](https://github.com/charchan123/hatena-photo-gallery/commit/f2e97fb8f5f8c0861d9b922a72c086dc544780ee)|梱包時に検査式の自己一致で失敗|
|[51888606519](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51888606519)|[cb01f3e846](https://github.com/charchan123/hatena-photo-gallery/commit/cb01f3e846605204e70820759808913d3297116f)|組立検査成功。正式アップロードなし|
|[51888706497](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51888706497)|[4ba73be835](https://github.com/charchan123/hatena-photo-gallery/commit/4ba73be8359638cdf44a42dc9a0900a71cab3765)|ジョブ成功。組立と保持のステップは両方スキップ|
|[51888706492](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51888706492)|[4ba73be835](https://github.com/charchan123/hatena-photo-gallery/commit/4ba73be8359638cdf44a42dc9a0900a71cab3765)|両OSで5時間の実時間試験と途中3時間を確認|
