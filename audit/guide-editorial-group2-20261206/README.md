# 図鑑情報の編集 第2組（2026-12-06）

基準 main `6de379d539bac2cd34e645b61454515a14f55edf`、固定公開データ `e3e26429c2a31301dbab721b5a655a2a54fa83c5:portal-data.json`。PR #194固定版 `068212e7eb82653bac84210e9f71ec56c6eb6815` の調査を参照。ユーザーが第2組の5種8欄の掲載原稿案と原典最終照合・実装・検証・Draft PR保存を承認。分類・写真・食毒・マージ・本番公開は承認対象外。

## 原典と適用範囲

- ウスタケ：京都府RDB2015 [種別ページ](https://www.pref.kyoto.jp/kankyo/rdb/bio/db/fun0048.html) 形態・生態的特性。Gomphus floccosus 名義でフジウスタケを区別し、外生菌根菌と分類することを直接確認。2026年版の一覧も両種を分けて記載。属名の変更は行わない。根端試験によるモミとの共生を証明した記録とは扱わない。形態・環境・生態の承認文を採用。根拠: round4/05-diversity-and-field-context.json。既存出典を保持。
- ホテイシメジ：[厚労科研報告書](https://mhlw-grants.niph.go.jp/system/files/report_pdf/202323005A-buntan6.pdf) PDF 37ページ（誌面138ページ）、形態欄、Ampulloclitocybe clavipes。本文取得成功、ページ画像取得はツール制約で失敗。石川県の既存資料にある放射状繊維紋と中実を維持。研究報告のひだの密度と既存資料の「やや疎」は異なるため承認文では密度を断定しない。round3/07-substrate-and-compared-morphology.json。round5/02-isotopes-and-trade-vouchers.json の生態追加は未承認のため採用しない。食毒情報は不変。
- カエンタケ：[神奈川県立生命の星・地球博物館](https://nh.kanagawa-museum.jp/new-arrival/curator-topics/news20161103.html) 2016-11-03 学芸員解説、Podostroma cornu-damae。ナラ枯れの被害が広がる低地林で枯死木周辺から発見される事例を確認。直接の基質や因果関係の断定はしない。round3/04-verified-habitat-and-local-seasons.json。毒性・注意事項は不変。
- ウスムラサキシメジ：[工藤・長沢（1995）](https://www.jstage.jst.go.jp/article/jjom/36/3/36_jjom.H06-103/_pdf) pp.103–106、p.106の本文・ページ画像を直接確認。青森県の渓流沿いの雑木林の事例で、全国の発生傾向には一般化しない。既存出典 guide-expansion-usumurasakishimeji を再利用。round3/04-verified-habitat-and-local-seasons.json と followup-20261202/05-specimen-and-incidents.json。食毒情報は不変。
- カニノツメ：[石川県](https://www.pref.ishikawa.lg.jp/ringyo/kinoko/data/kaninotume.html) の形態・林地庭園記述、[科博標本 TNS-F-49339](https://www.kahaku.go.jp/research/db/botany/kinoco/search/detail.php?grid=j08&id=1305&p=1) の常緑広葉樹林区画を直接確認。Linderia bicolumnata 名義。宿主や生態は推定しない。round3/04-verified-habitat-and-local-seasons.json。

後続調査の追加候補は今回の承認範囲に含めない。すべての発生時期を保持。ベニハナイグチの保留・豆知識の非公開を維持。第1組3種4欄は変更なし。

## 実装と検証

`data/guide-editorial-overrides.json` に第2組5件を追加。既存の反映機構は変更しない。固定公開データから種ID、分類・注記、旧表示、出典を照合し、既存3件の承認ハッシュと分類ハッシュを独立計算で照合した。追加出典4件、既存出典の再利用1件。原稿の新旧対照・対象欄・出典の完全な記録は台帳に保持。

`tests/test_guide_editorial_group2.py` が第1組公開基準と候補版の105種を独立に比較し、5種8欄・追加出典4件のみの差分を要求する。第1組テストは当時の確定台帳を固定参照し、現行の第2組テストで第1組の保持を検証する。全ページ生成の比較と保護テストは最新基準SHA・原稿台帳の完全なGit blobを指定した場合だけ変更を許す。その他の本番ファイルは変更禁止。

実行例（依存関係とGit履歴を取得済みの環境）：
- `python -m pytest -q tests/test_guide_editorial.py tests/test_guide_editorial_group2.py`
- `python tests/browser/ai_artwork_fixture.py /tmp/guide-editorial-group2-review 6de379d539bac2cd34e645b61454515a14f55edf e3e26429c2a31301dbab721b5a655a2a54fa83c5`

CIの実際の結果はDraft PRの最終HEADに対して確認する。マージと公開は別途承認。

## 初回CIの修正（2026-12-06）

初回HEAD `2b9f4f373219b774c3fede6f6d905b14dbe3fbb2` は9成功・2失敗。AI画像保護テスト（run 47654446915）は有毒種の観察写真タブにも同じ出典一覧が表示されることを比較条件に含めていなかった。ウスタケ・カエンタケの2ページに限り、基準版の警告・全行を維持しつつ検証済みの出典一覧のみを置換したHTMLと候補版の警告HTMLが完全一致することを確認する。その他のHTML比較は維持する。はてなスター（run 47654446832）はSVGの route.fetch 中に request context が破棄された。正常終了時はページ・コンテキストのルート処理完了を待ってから閉じる。通信エラーを無視せず、既存のスター数・色・操作・書込禁止検証を維持する。いずれもテストと監査資料のみの変更で、承認原稿台帳・本番コードは不変。再実行結果は新HEADで確認する。
