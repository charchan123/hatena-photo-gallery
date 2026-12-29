# 過去写真登録 Ver.1.3　進捗 2026-12-30 JST
基準 #240 bfe8c75ca1f202b7240d384ce6f02bc49c479acc。Run 52090671469 success。DELIVERY・DESIGN・RESULTS・PROGRESS・DATA-CONTRACT・GPS-DESIGN・GPS-PRIVACYを取得確認。前版配布ZIP SHA256 752ebd3db331f63d4fe03cfc760ed7a830a2b003b65101639b579fd2f37e6c0bをライブラリから再取得、内部995件一致。938公開縮小写真を再利用。#229/#239/#240/#211/#238はDraft、既存PR変更なし。
#211 SECURITY55/56・VER55のブラウザー暗号・ロック・復旧分離、#238 SECURITYの実測拒否と世代管理を参照。既存サーバー・Android鍵は使用しない。Ver.1.2 Windows実機は9 OK、2改善、1未確認。今回のWindows実機は未実施。
専用draft/kinoko-photo-register-v13だけで作業。中断時は同ブランチ最新SHAと本台帳を確認し、基準ZIPに本ディレクトリの変更を適用。非公開実データ、実GPS、本番公開、マージ禁止。設計・実装・障害試験・納品の順で記録。
- 設計段階 e586188。#241 Draft。HTML + IndexedDB二世代 + 外部暗号化ファイル。共同編集禁止、故障試験は合成のみ。
- 34ac647 設計後、Web Crypto、IndexedDB、世代CAS、Web Locks、共通合成データ、記事リンク、図解ガイド、グループ用語を実装。初回設定・元写真画面で共通解除と5,144枚の起動を確認。次に障害試験とZIP検査。基準ZIP上の変更ファイルを本ディレクトリから上書きする方式。
