# 開発側の再現方法　地図工房1.1
この資料は合成・公開例専用。開発側の期待値は独立監査の代用になりません。実パスワードや実データを使わないこと。試験中に生成するファイルはすべて使い捨ての作業領域に限る。

## 検証ZIPだけで再試験
空のフォルダーに展開。ルートで以下を実行。Python 3.12 と cryptographyを使用。-Oは使わない。

- python qa/verify.py maps registry.js
- python qa/trust.py

verify は試験用平文・暗号の2図を独立復号・検証。切断・未対応の合成旧版・認証不一致の3種類を拒否。trust は毎回合成鍵をメモリーで生成、失効等10条件で停止。秘密鍵は成果物に出ない。maps/README.md は試験用文字列を含む。実運用には決して使わない。証拠保護のため下記は別の作業コピーで実行。

## 本体を組み合わせる
配布ZIPを src/ へ展開。node check.cjs は本体のあるフォルダーに check.cjs をコピーして実行。以下は展開ルートから実行する。環境変数CHROMIUMにChrome for Testing実行ファイルの絶対パスを設定。Playwright Pythonとcryptographyが必要。Linux上で headless 151、offline=True。MAPS と PICS はコピー先の作業用ディレクトリに設定し、mapsの試料一式を事前に複製。APPは展開先、未指定ならsrc。旧版ZIPは old/ に展開。旧版対照のみで上書きしない。
- python qa/smoke.py は旧版・新版の再利用後の一覧解除。
- python qa/edge.py はブラウザー2タブ、作業中のロック、履歴と暗号ファイル境界。python qa/profile.py は個別プロファイルで一時領域等の比較。python qa/synthetic.py は合成標高と地物、広域再照合と撮影。
- BASESは chubu.kbase, kansai.kbase, shikoku.kbase, fuji.kbase のフォルダー。前3つは1.0の静岡山梨・京都高松の広域ZIPを展開。最後は本体のcredits/README.mdにある方法で抽出。EXAMPLESは1.0地図例11枚、LEGACYは1.4固定6図が入った各ディレクトリ。旧版関連のファイル名とハッシュはevidenceに記録。
- python qa/browser.py は画面操作・模擬故障。保存先の容量不足や拒否はダウンロード起動境界で例外を合成。OSやダイアログ本体は対象外。python qa/content.py は生成物の仕様適合、固定乱数、旧版と新版の比較。python qa/compat.py は旧版の実読取関数をローカルHTML上に隔離。ref/ は製品には含まれない。受け入れの並びは固定富士、共通1.0、共通1.1、比較用42。#230・#238は索引まで。#249は実際の固定リストを保持。Android実機ではない。
- python qa/bench.py は10条件。bench/に試験地図を生成。INPUTSに固定HGT gzip、OUTにbench/を指定しpython qa/dem.pyで照合（numpyが必要）。python qa/audit.py BASESのパス 原典11点のフォルダー src/origins.json で公開原典と全区画を別検査。registry.jsが出力されるため原典照合は必ず空の一時作業先で行う。
- 外部通信用のサーバーは不要。Windows実機・契約・プライベートな位置や画像は一切不要。旧版の操作中に上書き確認を使わない。検査ではempty profileのみ使用。

## 再試行の扱い
初期試験のCSPによる文字列wait拒否をポーリングに変更。非同期削除の完了待ちを追加。初期ロード中のモード開始ボタンを無効化。互換性対照はWeb Cryptoのない空ページから空のfileページに変更。初期描画時の宣言順も修正。改修後の配布版7本の完走ログはevidence/release-*。以前のログを合格数に追加していない。ベンチは開発中計測。当該処理の最終境界変更後に再度比較可能。Windows実機試験や独立レビューは含まない。
