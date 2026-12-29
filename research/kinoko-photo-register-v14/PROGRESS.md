# 過去写真登録 Ver.1.4 進捗（2026-12-30 JST）
基準 #241 d36ec677cacb97c74034af9f9a196e34178a9ada。Ver.1.3配布ZIP a840172a799a71de4c35ab2812d333671dbb79c5d13f2c499f79770b960b4876 を再照合、内部1008件一致。設計、実装、試験、納品、GPS-DESIGN・GPS-PRIVACY・DATA-CONTRACT確認。旧版のWindows実機10/10は利用者報告。新版は未実施。
読取専用 #230 f64eaf9 map-store.js、#232 7003039 map.js の KNMAP42、#238 91b855b BRIDGE の地図固定、#211 0ac516e VER56 の認証分離、#231 2fa319e terrain.py の標高タイル変換を調査。#229/239/240/241もDraft維持。専用 draft/kinoko-photo-register-v14 の最新HEADはGitHubブランチ参照。再開は同ブランチのこのフォルダーを基準ZIPの別展開先に重ねる。旧DBや本番を変更しない。
地理院基本測量成果の再配布条件を一律に扱えない。OSM公式タイルの先読み禁止。再配布根拠のある公開試験図を優先。位置は承認済み試験図上の合成描画だけ。実地点・実GPSを使わない。次は試験地図、暗号化と移行、写真地図、障害試験、配布検査。
- 1fb5b5d #242 Draft。USGS Topo 24枚とMapzen陸域DEM 8枚を素材に公開試験図3地域を生成。MAP-SOURCES-LICENSESとMAP-ORIGINS参照。KNMAP42の読み取り・画像検証だけを #230 から抽出。保管は公開パッケージと編集情報を別管理し、固定ハッシュで利用地域を限定。次は認証移行・画面。
