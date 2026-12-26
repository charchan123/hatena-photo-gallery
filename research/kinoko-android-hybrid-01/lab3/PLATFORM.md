# Android 17とPixel 8aの動作条件

2026年12月27日確認。目標はPixel 8aの通常設定で、撮影アプリを使いながら3〜5時間記録すること。机上・仮想端末・物理端末の判定を分ける。電源管理を解除する前提を置かない。

## OSの差分と判断

- [Androidのビルド表](https://source.android.com/docs/setup/reference/build-numbers)では16がAPI 36、16 QPR2が36.1、17が37、17 QPR2が37.2。OS表示が17だけでは小版を決められない。[SDK設定](https://developer.android.com/about/versions/17/setup-sdk)と実際の sdkmanager 一覧を照合した。Run 51972699668 で37.0と37.2のx86_64を確認。主試験は37.0 default。37.2 defaultでも起動、アプリ導入、短時間の復元まで確認した。Google APIs版の失敗も試験台帳に残した。表示名がPixelの仮想機でもTensor、電源回路、無線、メーカー配信のWebViewを再現しない。
- [全アプリの変更](https://developer.android.com/about/versions/17/behavior-changes-all)にメモリ制限、Keystoreの鍵数制限、Bluetoothの再ペアリングなど。QPR2から終了理由17がメモリ制限。37.0では同じ数字を当てはめない。履歴が取得できなければ原因不明のままにする。生の終了説明・トレースは収集しない。アプリ本体はcompile/target 36、min 30のまま。新しい終了コードの名称表示は未対応。
- [target 37以降](https://developer.android.com/about/versions/17/behavior-changes-17)ではローカルネットワーク保護やメッセージキューの変更も対象。カメラと直接通信しない構成で権限の追加理由はない。Android 17上の互換動作を検査した。target 37での挙動は別途検査が要る。
- [FGS種別と権限](https://developer.android.com/develop/background-work/services/fgs/service-types)。利用者が画面から開始する。実測経路は位置サービスと位置権限を確認して location FGS、合成は specialUse。通知を表示し、停止経路を用意。実測で正確な位置を利用できないときは精度を保証できない。ACCESS_BACKGROUND_LOCATION、起動時の自動再開、正確なアラームは使わない。[時間制限](https://developer.android.com/develop/background-work/services/fgs/timeout)で示される dataSync 等の枠を location の保証時間に読み替えない。
- 保存・描画を分け、記録はRecorder、画面はローカルのWebView。画面破棄後もメモリ上の正本から区切って再描画する。プロセス自体が終わると実測は失われる。ブラウザから権限を取得せず外部URLを遮断。[WebViewのローカル読込](https://developer.android.com/develop/ui/views/layout/webapps/load-local-content)。物理機ではWebView版差と画面復帰も別途見る。

## ソースで確認した範囲

GitHub Actions [51972699668](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51972699668) で [AOSP 16 r1](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-16.0.0_r1/) と [AOSP 17 r2](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-17.0.0_r2/) から各5ファイルを取得した。SHA-256、調べた識別子、公開定数は aosp.txt。ソースは source_check.py で再照合可能。特定機種の内部状態や全分岐が同一という証明には使えない。

|対象|確認した点|設計への反映|
|---|---|---|
|[LocationProviderManager](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-17.0.0_r2/services/core/java/com/android/server/location/provider/LocationProviderManager.java)|両版に配送用の保持要求と30秒の上限値|測位周期やCPU常時稼働の保証ではない。配送された点を短く処理する|
|PowerManagerService、LowPowerStandbyController|両版に低電力待機、ロック無効化に関する処理|保持要求と実効、待機機能の有効設定と実作動を分ける|
|ActiveServices|両版にlocation FGSの処理|最初に画面上で起動、背景から勝手に起動しない|
|ApplicationExitInfo|17 r2に REASON_MEMORY_LIMITER。16の別のサブ理由にも数値17がある|主理由とサブ理由を区別。模擬トリムを実際のメモリ回収と混同しない|

[DozeとApp Standby](https://developer.android.com/training/monitoring-device-state/doze-standby) は端末アイドルとアプリ利用状況による制約。FGS稼働でも端末Dozeの影響を一律には除けない。[Low Power Standby](https://developer.android.com/reference/android/os/PowerManager) は別条件で通信やWakeLockの効力に影響し得る。通常の電池除外と同一視できない。API 34以降の除外表示は機能無効時も真になり得る。アプリは設定と観測値を表示し、除外要求をしない。

## Pixelの電池と温度

- [Pixelのバッテリーセーバー](https://support.google.com/pixelphone/answer/6187458?hl=en-GB)は消灯中に位置情報サービスが停止する旨を明記。スーパー節電では多くのアプリが一時停止する。省電力状態での空白をアプリの取りこぼしと即断しない。電話を受けられる普段使いを基本にする。
- [自動調整バッテリー](https://support.google.com/pixelphone/answer/7015477?hl=en) は利用状況に応じて制御する。例外を恒久設定すると電池との引き換えになる。標準設定で時刻・残量・省電力・FGS・経路欠測を対応付けてから必要性を判断する。
- [高温時の制限](https://support.google.com/pixelphone/answer/3333708?hl=en) はCPUや充電、カメラ、モバイルデータやWi-Fiにも及ぶ。カメラからの大量転送と画面常時点灯を避けられる構成にする。起終点の電池割合と熱状態0〜6は端末全体の粗い指標。温度、消費電力量、途中のピークや探索ナビ単体の電力を示さない。圏外の基地局探索や復帰時の負荷も本物のSIM環境でのみ評価できる。

## 既存ロガーと利用者報告

|根拠|参考になる点|判断の限界|
|---|---|---|
|[GPSLogger](https://github.com/mendhak/gpslogger/blob/master/gpslogger/src/main/java/com/mendhak/gpslogger/GpsLoggingService.java) ソース bc17c78a、[設定](https://github.com/mendhak/gpslogger/blob/master/gpslogger/build.gradle) 611129e1|位置FGS、複数Providerの要求。確認した139-rc1のtargetは35|常時WakeLockやアップロード機能をそのまま採らない|
|[BasicAirData](https://github.com/BasicAirData/GPSLogger/blob/master/app/build.gradle) 7f116dcc|3.3.0のtargetは35|いずれもtarget 37対応済み、Pixel 8aで5時間保証とは読めない|
|[Pixel 8aのStrava利用者](https://www.reddit.com/r/Strava/comments/1rxuxkx)|通勤時の飛びと同時実行した別アプリでの良好な結果を報告|アプリ差を示唆。OS小版、衛星条件や原因は未確定|
|[Colota #951](https://github.com/dietrichmax/colota/issues/951)|Pixel 7a・17、約4時間の省電力寄りの試行に実用的との報告|テスト版、Play Services、30秒級、他アプリなし。こちらの5秒要求とは条件が違う|
|[Home Assistant #6199](https://github.com/home-assistant/android/issues/6199)|Pixel 10 Pro XL・17で他のセンサーが動いていても測位が途絶えた報告|別機種・別アプリ。共通障害の証明ではない|

各投稿は観察例。Pixel 8a・17・G9 PRO II・長時間という組合せを保証する公開事例は確認できなかった。

## OPPOは比較材料

第1・2次のA5 5Gで予定146、合成生成61、受信61、Web差0。生成処理以前の停止は強く支持される。経過時計と稼働時計の差422.208秒、更新区間422.199秒、更新予定超過246.556秒からCPU休止の可能性が高い。期限切れ自体が原因との確信度は低い。Doze観測と背景制限、Low Power Standby、ColorOSの関与は個別ロックの実効履歴がなく未確定。休止を固定した再生では更新周期を短縮しても84枠抜けた。実GPSに常時WakeLockを増やす根拠は弱い。合成タイマーの停止とGNSS測位・遅延配送を分離する。PixelにColorOSの原因を当てはめない。
