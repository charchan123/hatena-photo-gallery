# 連続ロガーから借りる設計

2026-12-26。GitHubのファイル本文を取得し比較。下記はURLとGit blob（ブランチ移動時は内容を再照合）。Git直取得のTLS失敗後にGitHub連携経由で確認。実装の転載なし。機種特有の保証・独立した5時間成功試験は確認できなかった。

|アプリ|実装上の分岐と保存|採用判断|
|---|---|---|
|GPSLogger for Android（GPL-2.0以降）|GpsLoggingService.onStartCommand 139–161はlocation FGS・START_STICKY。817付近でGPS_PROVIDER 1秒・0m、passive等も選択可。392付近の正確な起床アラームと1343付近のidle対応予約を区別。writeToFileで記録。Manifestに除外要求、取得版target35|計測とファイル出力間隔の分離は有用。細かい起床と自動復帰は本件の安全条件に不適。サービス本文に常時ロックは見つからず|
|OpenTracks（Apache-2.0、GitHubにある移転前後のスナップショットに限定）|TrackRecordingService 158,216–244でSTICKY、位置＋接続機器FGS、SystemUtils.acquireWakeLockで未保持なら期限なしpartial、終了処理で解放。TrackRecordingManagerが区間・点をProviderへ。対象build設定36|寿命を記録セッションへ結び付ける。期限なしは解放漏れ・発熱・OS無効化時の限界から今回採用せず。target値だけで16実機合格とはしない|
|OsmAnd（GPL-3.0、素材は別条件）|NavigationService 126–204。再入時も前景化、正常時REDELIVER_INTENT、失敗時NOT_STICKY。requestLocationUpdates、263付近でリスト末尾を扱う経路あり。SavingTrackHelperがSQLiteに保存|[修正 #26459](https://github.com/osmandapp/OsmAnd/commit/45559d01d4d870e8d9f6a0481517f31f029908f7)はタスク除去後の再開始時の前景化期限例外対策。今回と異なる症状。現在地表示の末尾選択を履歴に流用しない|
|Trackbook（MIT）|TrackerService.onStartCommand 107–128で再生成処理、START_STICKY。startTrackingのFGS、348/384でLocationManager購読、onLocationChangedで位置処理、252/544でIOへ一時保存|非同期保存と画面から独立した購読を参考にする。常時ロックやOPPO特例は同ファイルで未確認|

いずれもサービスと画面を分ける点を重視。画面ロック・アプリ切替の瞬間に記録を画面へ戻さない。明示停止、START_NOT_STICKY、合成専用暗号化を優先する。プロジェクト全体でのロック不使用、バッチ全件処理、Doze除外、16対応、ColorOS対応を未確認箇所に推定しない。

## 不具合・実績の読み方

- [GPSLogger #916](https://github.com/mendhak/gpslogger/issues/916) 2021-10 Huawei P10 Lite / 8の早期終了と[同 #871](https://github.com/mendhak/gpslogger/issues/871) Galaxy S10/S21のAndroid 11関連疑いの散発記録は違う現象。
- [OpenTracks #967](https://github.com/OpenTracksApp/OpenTracks/issues/967) 2021-10のロック中停止、[OsmAnd #18303](https://github.com/osmandapp/OsmAnd/issues/18303) 2023-10 Galaxy S5eで同じ機器のGaia GPSとの差、[Discussion #11713](https://github.com/osmandapp/OsmAnd/discussions/11713) 2021-05 Mi 9T Proでの消灯中消失は利用者の報告。後者の約8時間は登山の利用想定。比較アプリの成功談にも条件統制はない。
- [Geo Tracker開発者](https://geo-tracker.org/en/docs/phone-setup/)のメーカー別設定案内、[AlpineQuest説明書](https://alpinequest.net/res/alpinequest_2.x_help_en.pdf#page=133)、[山旅ロガー](https://play.google.com/store/apps/details?hl=ja&id=com.kamoland.ytlog)は公開案内レベル。OPG06/16に移植できる内部コード・修正・同条件の成功率は特定できなかった。利用者に一括して全省電力解除を勧めない。

## 読んだ本文

- https://github.com/mendhak/gpslogger/blob/master/gpslogger/src/main/java/com/mendhak/gpslogger/GpsLoggingService.java　bc17c78a522d0ab28612f84421c8ba6eba27322b
- https://github.com/mendhak/gpslogger/blob/master/gpslogger/src/main/AndroidManifest.xml　54db9d659776628be1ea02cf0dfba00c9009b546
- https://github.com/mendhak/gpslogger/blob/master/gpslogger/build.gradle　611129e134b022f875233ab7f186bc99613f8719
- https://github.com/OpenTracksApp/OpenTracks/blob/main/src/main/java/de/dennisguse/opentracks/services/TrackRecordingService.java　984de4cc680037acad2cd8f7590976c1a305c04e
- https://github.com/OpenTracksApp/OpenTracks/blob/main/src/main/java/de/dennisguse/opentracks/util/SystemUtils.java　76412758e0954f7c8404c165eef770954655a5c2
- https://github.com/OpenTracksApp/OpenTracks/blob/main/src/main/java/de/dennisguse/opentracks/services/TrackRecordingManager.java　0ccc4616a7184566fa38d74c5315c39ba9436ef7
- https://github.com/OpenTracksApp/OpenTracks/blob/main/build.gradle　66fafd6295a91d9e7912f91a440cab6628ae2fa9
- https://github.com/osmandapp/OsmAnd/blob/master/OsmAnd/src/net/osmand/plus/NavigationService.java　c3cd7bd902eb97f83fd98268132ddd7fdbbb1d1c
- https://github.com/osmandapp/OsmAnd/blob/master/OsmAnd/src/net/osmand/plus/plugins/monitoring/SavingTrackHelper.java　a4ab3991c2a8616ee3ee0c8ade25ab3e94ba0a16
- https://github.com/y20k/trackbook/blob/master/app/src/main/java/org/y20k/trackbook/TrackerService.kt　de41efd2ac480b2305f1ccb73aa5159a018543f0

## 追加の実例

[OPPO A5 2020の国内利用者報告](https://bbs.kakaku.com/bbs/J0000031620/SortID%3D23323424/)にGeo Trackerなら動作した例がある（2020年頃の別機種、同じ試験時間という保証なし）。一方[GPSLogger #1224](https://github.com/mendhak/gpslogger/issues/1224)は数時間後に同一座標が繰り返されるとの報告で、経過時間から周期的に周回する今回の合成経路とは仕組みを区別する。OPPOの[背景許可の案内](https://support.oppo.com/en/answer/?aid=2167255)はColorOS 14・15以降に言及するが、WakeLockの実効条件やGPS連続時間は示さない。Android16リリース枝のPowerManagerService直接参照も試したが取得エラーのため、POWER-LABの根拠は公開masterに限定した。
