# キノコと田舎遊び ｜ 公開前のデザイン比較
2026-12-16 JST ・ [DESIGN-RENEWAL-001](https://github.com/charchan123/hatena-photo-gallery/pull/198#issuecomment-7739195387)

## 調査と構成案

起点 main b75b87c6aa5cf4335cd1b486927ac3682cbc982b、公開ブランチ参照 731299eae253eb901b2e89ac6d56efbdc32df417。Chromeで[はてな](https://exsudoporus-ruber.hatenablog.jp/)と[図鑑](https://charchan123.github.io/hatena-photo-gallery/)をPCと390px幅で閲覧。トップ本体は [new-top.html](https://charchan123.github.io/hatena-photo-gallery/new-top.html) の埋め込み。

- 良いところは赤い傘がページの目印になること、記事の写真・日付・本人の文章が一緒に読めること。「名前・季節・特徴」はそのまま目的を選べる。図鑑の五十音と名前入力は使い分けられる。お願い・自己紹介も残す。
- PCでは森林の写真の下に複数の水彩背景と写真、スターが同じ強さで並ぶ。実写の質感が小さくなり、研究室とBest Shotは一段下へ。390pxでは題名と傘が重なり、観察記録の3件目までで画面が埋まる。図鑑では「トップへ」はあるが、記事検索や特集を横断する操作が一定でない。
- 常設の4入口を図鑑・観察記録・ベストショット・不明キノコ研究室とし、検索の対象を明示。サイト名は各案のトップに戻す。紹介文と案内文は公開版から移し、現行ヘッダーの切り抜きと模様が一致する[2025年年間作品](https://charchan123.github.io/hatena-photo-gallery/best-shots-2025.html)の[実写](https://cdn-ak.f.st-hatena.com/images/fotolife/e/exsudoporus_ruber/20261004/20261004221847.jpg)を全案の表紙に使う。
- Aは写真の隣に目的別の目次、Bは撮影作品から図鑑と記事に分岐、Cは新着記事と名前検索を同時に出す。発生ナビは承認後のみ季節検索の隣に一般向けの入口を検討する。

## 再開
専用ブランチ draft/design-renewal-001-20261216 のみ。git fetch origin で同名のリモートと手元の git status、git log -6、git diff を照合する。分岐や未保存分は別途退避して確認。強制上書き禁止。最新SHAは git rev-parse HEAD で取得。変更対象はこのフォルダのみ。generate.yml の push は main 限定、配信は output のみ。PR検査と公開は別。マージ・設定変更・本番適用は禁止。
- 1 調査・情報設計を保存。次は preview/ にA案、画面と操作の検査、B・C、比較の順。各段階の追記を優先。
- 2 A案と共通下層の抜粋、検索、拡大を実装。preview/index.html 起点。check.cjs a で6幅・66画面状態を確認。screens/ に代表例。次はB。
- 3 B案を追加。6幅・96画面状態で作品の前後移動、サムネイル、拡大と共通導線を検査。次はCと比較。
- 4 C案を追加。6幅・72画面状態で地域の直接検索、拡大と共通導線を検査。次は選定用画面と全体の再検査。
