# 共通オフライン地図生成 1.0　2026-12-30 JST
独立試作。main b75b87c6aa5cf4335cd1b486927ac3682cbc982b 基準。既存アプリの変更・公開・実GPS・私的記録利用なし。再開はこのブランチの最新HEADと本台帳を確認してから。
- #242 a077e18、#230 f64eaf9、#211 0ac516e、#218 dda05f3、#232 7003039、#238 91b855b、#231 2fa319eを読み取り確認。旧版のkn.jsを再利用。KNMAP42の検査とブラウザー内描画、公開地物とDEMの分離を継承。旧版の6図固定制限は解除しない。
- #242の中部 chubu-261228.osm.pbf 526620795 bytesを再利用し SHA256 2712ffedf310128ce7098f2a09a31de507e4cdd2504cea20ad89e9e9471868ed 一致。© OpenStreetMap contributors / ODbL 1.0。個人の位置を取得先に渡さず公開の地方単位で準備。
- 次は大区画標高と追加地方の取得確認、広域変換、ローカル生成UI、共通読込、検証、配布。大容量素材はGit管理外。Windows・Android実機は未確認。
- 4784631 から進行。#243。中部・近畿・四国の公開PBF（後2件は配布MD5と一致）とMapzen Skadi 8区画、計1,060,426,235 bytes。取得URL・SHAはdev/origins.json。標高は全区画3601角を検査。pyosmiumとShapelyによる抽出、0.05度分割・圧縮・地名索引の構築中。再開時はsrc/のハッシュとlayers/<region>/meta.jsonを先に確認。完了分を上書きせずdev/build.pyで広域化。実装・画面試験は未完。
