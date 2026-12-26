# G9 PRO IIの撮影と探索を同時に行う

最初の受け入れ条件は、撮影と連携アプリの利用が重なっても探索記録の開始・終了を繰り返さずに済むこと。探索ナビ自身にカメラ制御や転送を担当させない。

## 2026年12月27日に確認した公式資料

|項目|確認結果と判断|
|---|---|
|[LUMIX Sync](https://av.jpn.support.panasonic.com/support/software/lumix_sync/index.html)|DC-G9M2が対応一覧にあり、2.0.18でAndroid 17対応。個別の端末や長時間併用の保証までは確認できない|
|[LUMIX Lab](https://panasonic.jp/dc/lumix-lab.html)|対象機種にDC-G9M2、3.2.0の案内にAndroid 17対応。[カメラ更新履歴](https://av.jpn.support.panasonic.com/support/dsc/download/fts/dl/g9m2.html)ではVer.2.2でLab対応を追加。実際のカメラの版や利用アプリは未取得。更新操作は行わない|
|[接続と転送](https://av.jpn.support.panasonic.com/support/software/lumix_lab/faq.html)|ペアリング・Bluetoothでの接続と、転送やリモート撮影でのWi-Fi接続は別の段階。実際に使う片方の連携アプリと探索ナビを併用する想定|
|[Syncの位置情報記録](https://av.jpn.support.panasonic.com/support/software/lumix_sync/DC-G9M2_G99M2/adv_positioning.html)・[Labの位置情報付与](https://av.jpn.support.panasonic.com/support/software/lumix_lab/cts/b2.html)|スマートフォンの位置をBluetoothでカメラに渡し、撮影画像に残す別機能。ナビが送信しなくても写真に記録され得る。今回は有効化・送信・画像読込なし|
|[自動時刻合わせ](https://av.jpn.support.panasonic.com/support/software/lumix_sync/DC-G9M2_G99M2/adv_ato_time_sync.html)|有効ならBluetoothやカメラの電源を入れた際などに同期される。同期設定や時計の正確さは未確認。常時一致を仮定しない|

**カメラWi-FiとSIM**　[PanasonicのAndroid向けFAQ](https://av.jpn.support.panasonic.com/support/global/cs/soft/lumix_sync/en/faq.html)には、モバイル通信優先でカメラのWi-Fiに接続できない場合がある。[Androidの端末間Wi-Fi要求](https://developer.android.com/develop/connectivity/wifi/wifi-bootstrap)で作ったローカル接続自体はインターネット接続を提供しない。Wi-Fiの接続表示だけからモバイルデータが停止したとも、一般通信が継続したとも判断できない。両アプリの内部実装やPixelの経路選択は未確認。今回、機内モードやSIM無効化を求めない。

**同時測位**　別UIDからの要求を並行させ、受信数だけを記録する試験を設けた。Androidは複数の要求を受けられるが、連携アプリが背面で位置情報を受け取れるかはそのアプリの許可と稼働条件にも依存する。ナビ側の位置許可を他アプリに移せない。常時位置許可を前提にしない。AVDのBluetooth有効表示、ローカルループバック、通信経路切替は、それぞれペアリング、画像転送、実基地局の移動を再現しない。

## 写真時刻の照合案

1. 将来の承認後、ファイルから撮影日時・サブ秒・時差が読める場合だけ、端末内でUTCに変換する。時計のずれを別に見積もる。時差不明・補正不能は保留する。
2. 配送時刻を使わず、撮影時刻に近い測位時刻を探す。候補が複数、経路が欠測、時計が逆転、一時停止をまたぐ場合は自動確定しない。撮影時刻と座標をサーバーに渡さない。
3. 試験は数値のみ。+3.5秒の時計差を補正し、誤差を含む±2.5秒以内に1点だけある場合を照合した。等距離2候補、欠測、補正情報なし、逆転は採用しない。これは人工データの判定例で、写真やEXIF操作は未実装。

## 通信を増やす際の境界

現在のAPKに通信機能はない。探索開始・現在地・経路・標高・発見・暗号化途中保存の制御はネットワーク応答を待たない。圏外でもGNSSを受信できる可能性はあるが、補助情報の更新、初回測位時間、森林や谷での信号状態は別問題。

将来、承認された場合に限り、地図の追加取得、図鑑、発生情報、気象、更新確認、認証資料を各々独立した明示操作にする。認証の期限切れや通信失敗で記録を止めない。同期は別判断。GPS履歴・地図範囲・診断の暗黙送信はしない。緊急連絡は端末の電話などを妨げない。ナビの通信や救助機能を当てにする設計にはしない。
