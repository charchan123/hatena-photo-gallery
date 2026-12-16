# キノコ探索ナビ Ver.5.9 Preview 2
専用ディレクトリ research/kinoko-gps-preview-v592/。再開時は draft/kinoko-gps-preview-v592 の最新HEADを照合し、最後の節から続行。各節は当該コミットの親SHAを記載。最新SHAはPRのheadで確認する。実測・実写真・実日誌・公開は禁止。基準は #218。#211 の認証基盤と #217 の画面は変更しない。

## 01 Preview 1の継承と情報の分離

直前HEAD dda05f34f4c6431c6daeef10a0b0eb889df1c9e0。前版HTMLのSHA-256、試験、画面、資料、5.6の暗号化と日誌境界を確認。実装は未着手。次は取得開始・停止、異常判定、地図連携。

## 02 実GPSと合成GPSを分け、測位許可と停止を実装

直前HEAD 534a3617efb4a7fe1132f0dba6077e18e1ed9ecc。Chromiumの位置エミュレーションで開始前の未測位、有効点と一時停止時の購読解除を確認。背景は仮。次は地理院タイルと相対表示を実装。
