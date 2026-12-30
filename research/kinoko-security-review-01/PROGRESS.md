# キノコ関連アプリ 第1次セキュリティ・プライバシー検査
2026-12-30 JST。AIによる別工程。監査認証ではありません。各PRの編集・実データ利用・公開なし。

## 固定した対象（すべてDraft）
- #242 a077e18b82fe085738fbbeaf136dbc21d8b75702 draft/kinoko-photo-register-v14
- #243 8651c34b75d9aa21e26cac1323e70ad922e183bd draft/kinoko-common-map-v10
- #238 91b855bf5f3ab85e307b2eef9f115820032c296f draft/kinoko-android-lab-03
- #232 7003039676311471d36eb6df3a22f5567fcfe5a8 draft/kinoko-android-hybrid-01
- #234 841a060b3f5b92cbb0400f8ca3e96be5219d0c87 draft/kinoko-android-hybrid-021
- #211 0ac516eec98cb0d05d1d8196b80c0279eadd27be draft/field-observations-phase3-20261209

## 1. 対象を確認
A 写真登録と B 地図工房を優先し、配布版とソースを照合。C Androidと D 発生ナビは連携境界を点検。
次は隔離した一時プロファイルで合成試験、保存復元、通信、相互運用を確認。実機は対象外。
再開時は上記SHAと配布物のハッシュを照合。公開用記録に入力データ、詳細な指摘、再現手順、鍵、ログを含めない。

## 2. 配布物・既存回帰
前段 b499765。写真版1,039点、地図版25点の内部ハッシュと両本体ZIPのCRCを再検査。verify_release.py は既知の本体2点だけをローカル照合。
A 旧版移行・地図復元・データモデル・元写真、B オフライン生成・再読込、D 端末台帳と認証の既存7試験を再実施。C 配布記録に対してAPK、DEXと証明書を区別して確認。
次は独立の相互運用・保全・残留検査。詳細は私的な納品経路に限定。
