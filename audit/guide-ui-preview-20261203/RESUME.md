# 再開手順

- 基準mainは 8b9186663857ebf8fbf9bb1224230e6f57629829、公開スナップショットは 3c0d3b2265f5026050c69c7aff822cf40c195f72。
- 原稿の参照先は #188 の 606ae96202ce7aa07ad852f3602047a0f5791ff0 と #194 の 068212e7eb82653bac84210e9f71ec56c6eb6815 にある第8次の ui-prototype.json と追補。いずれも読み取り専用。
- 試作は監査ディレクトリの template.html、style.css、app.js、render.mjs を使用する。両試作用台帳の観測IDを公開 portal-data.json に結合し、ギャラリー名、マスターID、元記事、退役記録を再照合する。
- 実写真と候補を含む試供版は手元用パッケージ内の provenance-private.json に対応と表示改訂案を保持する。ソースと違い、このパッケージは公開GitHubへ追加しない。
- render.mjs の入力は対象ごとの publicProfile、internalProfile、notes の配列。プロフィールは name、facts （label/value/note）、photos （id/src/width/height/article/articleUrl）、sources、warning/caution、revision、scientific/taxonomy を用いる。notes は status、approval、revision、appliesToRevision、heading/body/scope/research/location/sources を持つ。承認済みの場合は approvedRevision を照合する。
- 公開組み込みの前に、写真の同定とは独立に、豆知識IDと改訂SHAを単位とした確認・承認が必要。本文の変更は新改訂の確認を要する。PR #186の管理室への接続、対象PRの競合解消、既存LightGalleryとの接続、PC・Android実機、読み上げ試験は別工程。
