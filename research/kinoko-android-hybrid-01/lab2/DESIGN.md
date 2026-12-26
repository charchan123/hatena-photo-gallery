# 受け取れた点を残す　Lab 2

## 受信から表示まで

1. 画面からの明示操作で location 型 Foreground Service を始める。API 30 は従来の GPS_PROVIDER 5000ms / 0m、31以上は LocationRequest で希望・最小とも5000ms、高精度、最大遅延0。正確位置の許可と端末の位置ONを確認。API 34以上の型別権限を維持。バックグラウンドからの自動開始・自動復帰なし。通知を開始条件にするのは利用者が停止できるようにするアプリ側の方針。
2. Recorder.listen は現行 listener だけを受理。リストを測位順にし、単点と同じ Track.deliver へ渡す。GPS以外は購読しない。Fix に測位時刻、緯度経度、有効精度、任意の高度、取得元を持ち、Sample が受信単調時刻・受信UTC・区間・有効経過を保持する。現在地と履歴を分離。衛星時刻・壁時計・タイムゾーンは順序判定に使わない。起動内の elapsedRealtimeNanos をミリ秒へ切り捨てる。同じmsの別点は先着の有効点を残す。再起動時には旧セッションごと消える。診断の時刻表示はローカル時刻なので時差や壁時計補正でずれ得る。
3. 探索前・未来・重複・同時刻競合・不正精度・35m超の精度・投影範囲外・位置飛びを区別。異常な高度は欠値。前後それぞれについて許容距離は15mと「3.5m/s×時間差＋大きい側の精度」の大きい方。外れ値を補間しない。相反する点では既採用点を優先するため、最初に届く単独の外れ値は識別しきれない。待ち時間に一律120秒の上限は設けず、開いている購読内に限定する。
4. 二分探索後、末尾なら差分計算。途中ならその購読の区間・累積・標高用経過・欠測を再評価。停止前の距離・区間は確定済み。7.5秒を超す点間は分割し、間の移動分を算入しない。欠測推定は間隔から5秒を引いた値。遅れて埋まった分を「遅着解消」に計上する。発見IDは探索UUIDと連番のまま。元の点の前の挿入だけ添字をずらし、WebViewへ先頭から300件ずつ再送。元点は間引かない。大量の逆順単発では再計算負荷が増えるため、通常順・逆順を分けて監視する。
5. 20秒超は履歴にだけ残す。判定は受信時・表示時・発見時。精度不良、信号断、停止時は現在地マーカー、精度円、現在標高を出さず、最終点を明記。Web表示タイマーやOSが停止すれば見かけの更新も遅れる。実測終了時は即時に受付を閉じる。終了指示より前に処理できた遅着点は反映し、停止後のキュー、休止より前の旧購読、前回探索を持ち越さない。終了後待機は0秒。保存を許可しないので終了時のflush待ちは設けない。将来の保存承認時には31以上で終了時刻を凍結し requestFlush → 完了通知または短い上限で確定する方式を別評価。removeUpdatesを先に行うと通知を受け取れない。

## 実装を選んだ根拠

|方式|電力と配送|運用判断|
|---|---|---|
|標準 LocationManager＋GPS|衛星の追跡には電力を使う。測位とアプリ配送は別段階。5秒を要求しても遮蔽・端末制御・初回捕捉による空白はあり得る|採用。アプリの外部通信権限なし。補助データ・OS自体の通信有無を保証する設定ではない|
|標準バッチ許容|希望間隔の2倍以上の最大遅延でまとめられる場合あり。HAL対応や他要求にも依存。起床を減らせても現在地・発見の判断は遅れ得る|通常版は意図的にまとめない。OS側に保持されなかったデータは回収不可|
|Google Play services FLP|有効なセンサーを組み合わせる。バッチ間の順序逆転もある。位置許可は必要|Googleサービスへの依存、オフライン性能と運用・情報取扱の追加検証が必要。未採用|
|常時部分WakeLock|位置配送の間までCPU稼働を要求し、発熱や消費増のリスク。OSの無効化もある|実測には追加しない。位置コールバックで渡された値をRAMへ取り込む。合成だけ期限付き|

Android 16 r1の [GnssLocationProvider](https://github.com/aosp-mirror/platform_frameworks_base/blob/android-16.0.0_r1/services/core/java/com/android/server/location/gnss/GnssLocationProvider.java#L1045) はハードウェアのバッファと要求間隔を判定する。[LocationProviderManager](https://github.com/aosp-mirror/platform_frameworks_base/blob/android-16.0.0_r1/services/core/java/com/android/server/location/provider/LocationProviderManager.java#L1015) は配送時に期限付きロックを取得する。測位の間のCPU連続稼働を示すものではない。

参照　[測位時計](https://developer.android.com/reference/android/location/Location#getElapsedRealtimeNanos()) · [購読・flush](https://developer.android.com/reference/android/location/LocationManager) · [最大遅延](https://developer.android.com/reference/android/location/LocationRequest.Builder) · [複数点](https://developer.android.com/reference/android/location/LocationListener) · [FGS](https://developer.android.com/develop/background-work/services/fgs/service-types) · [配送と起床](https://developer.android.com/develop/background-work/background-tasks/awake/wakelock/identify-wls) · [FLP](https://developers.google.com/android/reference/com/google/android/gms/location/LocationRequest)

## 公開ロガーで追加確認した箇所

2026-12-26 に本文を再照合。Git blob は lab/LOGGERS.md と同じ。コードの転載・組み込みなし。

- [GPSLogger](https://github.com/mendhak/gpslogger/blob/master/gpslogger/src/main/java/com/mendhak/gpslogger/GpsLoggingService.java#L1047) は開始中か、前回時刻以下か、異常な移動か、精度が有効かを検査する。順序逆転時は今回の履歴再構成と判断が異なる。
- [OpenTracks](https://github.com/OpenTracksApp/OpenTracks/blob/main/src/main/java/de/dennisguse/opentracks/services/TrackRecordingManager.java#L151) はUI用の速度・高度と保存済み位置を区別し、記録距離の上限と最小間隔を判定。表示値と記録の分離を参考にした。
- [OsmAnd](https://github.com/osmandapp/OsmAnd/blob/master/OsmAnd/src/net/osmand/plus/plugins/monitoring/SavingTrackHelper.java#L555) は受信時刻と位置時刻を比較し、記録間隔や180秒の区切りを処理。[#18642](https://github.com/osmandapp/OsmAnd/issues/18642) には日付異常の報告がある。探索内での順序と絶対時刻を分けた理由の一つ。区間基準は用途が違うので借用していない。
- [Trackbook](https://github.com/y20k/trackbook/blob/master/app/src/main/java/org/y20k/trackbook/helpers/LocationHelper.kt#L81) は時刻と精度によって表示候補を比較。blob 784deac0b942be5058513bd21d2e8b9b323f21ca。新旧判定が履歴採否も兼ねると遅着を落とし得る。
- [OpenTracks #967](https://github.com/OpenTracksApp/OpenTracks/issues/967)、[GPSLogger #1224](https://github.com/mendhak/gpslogger/issues/1224)、[OsmAnd #18303](https://github.com/osmandapp/OsmAnd/issues/18303) は第1次の参考事例。いずれも今回の端末で原因を確定する証拠ではない。
