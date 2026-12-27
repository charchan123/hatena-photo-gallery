# 第3次の納品検査

生成元 `8aed9f9642a07c1615488bc8a6bb4281e388106e` の [kit final01](https://github.com/charchan123/hatena-photo-gallery/actions/runs/52039222239/job/160903784935) が成功。5項目のアップロードが完了。2026年12月27日、各項目を独立にダウンロードし、サイズとSHA-256を照合した。保持期限はGitHub表示で2027年1月26日10時40分〜10時41分頃（日本時間）。同時の [通常ジョブ](https://github.com/charchan123/hatena-photo-gallery/actions/runs/52039222250/job/160903784642) は端末試験をスキップした。

|ファイル|バイト数|SHA-256|
|---|---:|---|
|[kinoko-lab03-report.html](https://github.com/charchan123/hatena-photo-gallery/actions/runs/52039222239/artifacts/17948150306)|1391457|`529dbd5b7d68d62a1efcfa536fd4c3849a2e849ac5dd91baedbe6d4617318094`|
|[kinoko-lab03.apk](https://github.com/charchan123/hatena-photo-gallery/actions/runs/52039222239/artifacts/17948145812)|729934|`2867f48bef932ef60659e43fb6fe69342e50c7258c61f1f0df05259439deb40a`|
|[kinoko-lab03-source.zip](https://github.com/charchan123/hatena-photo-gallery/actions/runs/52039222239/artifacts/17948120795)|287937|`c98b6f032b73a791e579f31055e785dbf2f3a3e9714f0805f55360e64b24d717`|
|[SHA256SUMS-lab03.txt](https://github.com/charchan123/hatena-photo-gallery/actions/runs/52039222239/artifacts/17947866915)|347|`cd53d09453fc9961fae4f6b4f5ba764c17d316d667e585ff156ce8901af42fb5`|
|[kinoko-lab03.zip](https://github.com/charchan123/hatena-photo-gallery/actions/runs/52039222239/artifacts/17947498866)|4363776|`f67dcb0174c38187722836df8cf86a1212452e647e203cca6adddb38e4c767be`|

- 外側のハッシュ表は個別4点を対象とする。一式の内部は同名の別表で84点、ソース内部はCONTENTS.sha256で177点を照合。両ZIPを展開してCRC・重複・パス・全項目を再確認。APK・報告書・ソースZIPはそれぞれ一式内と個別版が一致した。
- Gitのアプリツリー `e4a7aff88695ed3c45e2bebf2691628cccd41651` はソースZIPから再計算して一致。align.pyで24件を再照合。初回の起動失敗は旧ツリーで対象外。DEXの記録がある20件は全件、配布APKの `49a2e8cf6729c4a57ff1e68c21c26d8508014d62792b3b8d145a5b789963813e` と一致。5時間、段階、再接続を含む。台帳・試験記録・ワークフローと生成元の内容も一致。
- Actionsで展開後にapksigner検証（API 30〜37）。ダウンロード後にも署名証明書SHA-256 `a13310a994eba90be402b45be8ea6aeb5298c6f1db1d269c562e1e76e77cd579` と報告書を照合。使い切り試験鍵。候補版と混用しない。宣言は7権限でINTERNETなし。バックアップ除外・画面保護・実測の保存と診断コピーの拒否・自動再開なしを維持。配布物内の鍵ファイル、秘密鍵・認証情報の既知パターンを検査し該当なし。
- Actions上のChromeで320・390・768・1280pxのオフライン表示、画像、目次に合格。取得先にはローカルChromium本体がないため、取得後はHTMLのハッシュと構造・外部読み込みの有無・埋め込みPNG2点・目次の参照先・試験結果を静的に再確認。
- この文書と以後の納品記録は生成後の台帳。納品物の基準は上記生成元に固定。実機での利用判定は保留。

