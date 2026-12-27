# Ver.1.2 納品検査記録
- 配布ソース基準: 647320c99f6088c07f667495da06eec1ad07cdcd（#240 Draft）。
- 2026-12-27 18:51 JST、配布ZIP 19,686,950 bytes / SHA256 752ebd3db331f63d4fe03cfc760ed7a830a2b003b65101639b579fd2f37e6c0b。
- 画面ZIP 4,870,955 bytes / SHA256 f5c1c21c885d5e87da777acef3af0ddabb7a77e7800bb64bf42c3fceb7c3f3b0。
- 配布996エントリ、画像938枚、画面例10 PNG、CRC・SHA256・ZIP内ファイル完全一致・展開パス安全・秘密鍵等のパターン非収録検査: 合格。
- 展開後のPACKAGE-SHA256.txt の全995行照合成功（manifest自体のSHA256 434637db431feed706d06fa577fcf8597aec8c519e7abfa1942713aeb610c9c7）。配布物16ファイルのSHA256SUMS照合成功。
- 展開先からChrome for Testing headless shell 151.0.7922.34、file://で全45項目再合格、外部通信/JS例外/console error 0。旧版13実行ファイルは旧CI配布ZIPとバイト一致。旧版V1.0・V1.1回帰を同ローカルブラウザーでも全合格（5144規模、プレビュー・CSV・RAW/JPEG、合成保存復元、日付・グループ・IME等）。
- 合成GPS25条件、公開modelの4カテゴリ、合成メタデータ除去試験を再実行成功。実GPS・非公開場所なし。
- GitHub独立最終run 52090671469 / job 161068676584: 18:51時点で実行中（準備中）。以前の3runで公開/GPS/旧版回帰成功。最終ローカル実行と区別する。
- 配布ZIPは全画像を含む。GitHubには公開スナップショット・再生成手順・コード・検査ハッシュのみを保存し、938枚のサムネイルは配布ZIPに収録する。17ファイルのライブラリ保存処理中。
