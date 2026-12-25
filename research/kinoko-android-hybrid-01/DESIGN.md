# 方式と動作範囲

## 選定

|案|再利用・保守|権限と安全性|今後|
|---|---|---|---|
|採用　Kotlin＋OS標準WebView|地図の純粋な関数と操作体系を再利用。Android SDKとKotlin標準ライブラリのみ。OSの変更に直接対応|ボタンをネイティブに配置。JSからネイティブを呼ぶ入口を設けず、測位・保存を単一サービスに集約|カメラ時刻、端末鍵、端末ごとのGPS調整に向く。画面の状態契約は自前で保守|
|Capacitor＋独自プラグイン|Web画面の移植や複数OSへの展開には便利。標準Geolocation以外に常駐部分を要する|プラグインの許可範囲、JS経由の権限、依存更新が増える|他OSが対象になった時点で再比較。最小SDKは採用バージョンで再確認|
|全ネイティブ／Compose|OS統合は容易。地図、グラフ、記録操作の移植範囲が大きい|WebView境界をなくせる。画面用ライブラリの監査が必要|実機でWeb描画が支障になる場合に部分移行|

#230 の ANDROID463.md にあるD案。GPSと時計はサービスが持ち、同一プロセスの Session が画面との受け渡しを担当。レンダラとActivityの破棄には対処する一方、アプリのプロセスごと落ちればサービスも消える。複数プロセス化による障害分離は次段階。GPS二重取得、常時位置許可、BOOT受信、アラーム、自動再起動、常時WakeLock、最適化除外は使わない。

消灯中のCPU保持は POWER.md、通知・コピーと診断は DIAGNOSIS.md を参照。

## OSと権限

|Android|採用した処理|
|---|---|
|11 / API 30|位置用FGSを宣言。「今回のみ」の終了や設定変更で失効し得る。画面で開始、バックグラウンドから新規開始しない|
|12 / 31・32|FGSバックグラウンド起動制限。実測では概算と正確を同時要求、概算だけなら実測しない。PendingIntentは明示かつimmutable|
|13 / 33|通知の実行時許可、実行中アプリの停止。OS上、通知許可はFGS起動の必須条件ではないが、この試作では利用者への表示を優先して拒否・チャネル無効時は開始しない|
|14 / 34|FOREGROUND_SERVICE_LOCATIONと型、使用中の位置権限、位置情報ONを確認。画面表示中にサービス起動。継続通知も消せる場合があるため、通知が見えないことだけで停止を判断しない|
|15 / 35|データ同期・メディア処理向け時間制限をlocationの保証時間に読み替えない。システムバーとカットアウトを避ける|
|16 / 36|FGSが起動したJobにも割当制限。記録にJobを使わない。小画面は縦優先。大画面等で固定が無視されても表示を縮める|

### 合成は位置情報を使わない

通常合成・異常試験は人が開始するオフラインの長時間シミュレーター。API 30〜33は実行時の種別0、34以上は specialUse を指定し用途をManifestのpropertyに記載。実測のときだけ location を指定する。通常権限は FOREGROUND_SERVICE とその LOCATION、SPECIAL_USE。実行時は合成で位置権限を要求しない。実測はCOARSEとFINE。POST_NOTIFICATIONS はAPI 33以上の両モードでアプリ側が必須とする。API31以上でFOREGROUND_SERVICE_IMMEDIATE、全版で低重要度「探索の記録」。通知の更新は原則5秒。許可画面に進んだ明示開始は同一Activityで60秒以内、許可が揃い、再び前面で端末のロックがないときのみ続行。Activityを作り直した場合は改めて操作。復元後の再開時に権限が足りない場合は設定を確認。Play配布は対象外であり、specialUseの審査を経ていない。将来配布では試験専用モードを分離して再評価する。

## 停止と復元

|条件|期待する挙動|失われる可能性|
|---|---|---|
|画面表示、別アプリ、消灯、ロック|開始済みのFGSが継続を試みる。画面の更新を止める|Doze、メーカー制御、測位環境、CPU休止で間隔が開く。合成のタイマーも睡眠中に動く保証なし|
|再読込、WebViewレンダラ終了|画面再作成でサービス状態を取り直す。異常時はメニューから再読込|プロセス全体が落ちれば下記と同じ|
|タスク一覧から除去|stopWithTask=false。サービスが生きれば通知から戻れる|機種によりプロセス終了もあり得る|
|省電力、信号悪化、7.5秒超の採用間隔|測位点を捏造せず区間を切る。実測の位置設定OFF・通知無効・権限取消時は停止方針|再取得まで移動量や高度差を加算しない。権限変更で即プロセス終了もある|
|一時停止|GPS購読解除。サービスは通知付きで存続。再開は画面上の明示操作だけ|再開後は別区間|
|終了、OSの停止、強制停止、メモリ回収、再起動|明示終了以外では終了処理の実行を仮定しない。START_NOT_STICKY。起動後の自動測位なし|実測全消失。合成は認証後に確定分だけ復元。端末再起動後はOSの初回ロック解除も必要|

常駐通知はモード・状態・経過分・測位状態・CPU保持の表示。開始・終了・警告は別チャンネル。タップで戻る、一時停止、終了、停止中は再開画面へ。座標・発見・名前は載せない。通知の操作はサービス内の対象IDを照合。ロック中に第三者が停止するリスクは残る。

## 位置と時刻

#230 navigation.js の半径6371008.8mの球面距離、真北基準の初期方位、8方位を移植。緯度±85.05112878度、経度±180度、精度正値、35m超を除外、15m超に注意。GPS_PROVIDERから5秒、最小移動0mで要求。時刻はLocation.elapsedRealtimeNanosで古い測位を除外。現在の連続区間で max(15m, 3.5m/s × 間隔 + 大きい方の精度) を超える飛びは不採用。次の点は区間の初点として採用し得るため連続する異常点には弱い。累積には max(4m, 0.85 × 大きい方の精度) 以上の変位だけを加算。描画は採用点列で、表示線の長さと累積値は一致しない場合がある。

SystemClock.elapsedRealtime はスリープを含む。経過は休止を除き、起動をまたぐときは確定した経過に新しい単調時計を足す。UTC epoch msは照合用。高度はGPSの楕円体高で、標高とは異なる。未取得時は空欄。グラフは区間を分け、発見番号を線上に描画。方位は現在地から出発点へ。端末方位センサー、磁北補正、帰還経路誘導は未実装。追従中の現在地は地図中央、精度円は緯度とズームを反映。無効時は最終点を灰色で示す。

## WebView契約 v1

HTTPS形式の仮想オリジン hybrid.invalid の固定パスだけを shouldInterceptRequest でメモリから応答する。サーバーなし、外部遷移禁止。HTML、map.js、panel.js、検証済み地図を表す area.kmap のみ。外部HTML、file/content URL、DOM保存、Cookie、Web測位、混在コンテンツ、デバッグを無効化。CSPはスクリプトと接続を同一オリジンに限定。JSからJava/Kotlinを呼ぶブリッジなし。ネイティブ操作は下部ボタンと通知。戻り値は失敗時false、ackCount指定時は受領点数。それ以外の成功はtrue。

ネイティブからJSONで receive を呼ぶ。v、real、faults、next（異常予告）、accepted（全採用数）、segments、mode、ms、status、valid、distance、home、angle、from（開始添字）、points、marks（0起点の点番号）、more。点は緯度、経度、水平精度m、高度mまたはnull、UTC ms、区間番号、休止を除く経過msの順。最大300点ずつ。from=0で表示列を交換、不一致はfalseで再送。表示中約1秒ごと、非表示時はresetViewで画面列を解放。地図読込はloadArea。再読込では同じActivity内の地図も再供給する。再送中の大きな描画負荷は実機評価が必要。

## 地図・電池

map-store.js の KNMAP42 読取・境界検査、JPEG等の署名と256角、各SHA-256、map-render.jsの架空地形生成を抽出した。SAFで利用者が選択、最大5,000,000バイト、ファイル全体のハッシュをMain.ktの2件と照合。最大320枚。表示時のタイルキャッシュ32枚。実地形への合成探索の誤重畳は禁止。公開地図中心を置くブラウザ単体試験だけは実測表示経路に架空点を渡した。1本指移動・2本指の段階ズーム・経路全体・現在地追従を実装。任意の地図変換、多地域管理、履歴ごとの地図再選択は未実装。

移動中も静止中も今回は5秒要求。次は静止が続くと10〜15秒へ変更し、動き始めの取りこぼしと欠測閾値、林内の揺れを比較する。消灯で描画負荷の減少を見込むが、GNSSと暗号化の消費は残る。保存5秒案は最大約3倍の書込回数、30秒案は約半分。現状15秒＋イベント時で、全列の再暗号化は時間とともに増える。1・3・5時間で電池開始終了%、温度警告、復帰時間、欠測率、最長空白、メモリ、位置間隔p95、保存失敗とBLE切断を機種別に比較。5時間の実電力・実温度は未測定。

## 公式仕様の参照先

- [FGS変更点](https://developer.android.com/develop/background-work/services/fgs/changes) ／ [location型](https://developer.android.com/develop/background-work/services/fgs/service-types) ／ [起動制限](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start)
- [Android 11](https://developer.android.com/about/versions/11/privacy/location) ／ [概算位置](https://developer.android.com/develop/sensors-and-location/location/permissions/runtime) ／ [通知権限](https://developer.android.com/develop/ui/compose/notifications/notification-permission) ／ [停止操作](https://developer.android.com/develop/background-work/services/fgs/handle-user-stopping)
- [大画面](https://developer.android.com/guide/practices/device-compatibility-mode) ／ [電力](https://developer.android.com/develop/sensors-and-location/location/battery) ／ [Capacitor](https://capacitorjs.com/docs/apis/geolocation)


## 診断の読み方

非表示はActivityのonPauseからonResumeまで。直近1回について開始・終了時のネイティブ採用列長、受信数、累積、区間の差を示す。システムダイアログ等も含み得る。途中でプロセスが死ぬとその回の最終差分は確定しない。合成では直前までに暗号化できた観測値だけを復元可能。復帰直後に診断を開く。受信は判定に渡った点、除外は受信−採用。無信号中は受信を加算しない。最終受信点の測位UTCと最終有効点のUTCを端末の現地時刻で表示。鮮度は実測なら端末起動基準、合成なら休止を除く探索経過基準。後者の経過は休止中に進まない。遅延分の点をまとめて挿入しない。

異常試験は180秒周期で30〜55秒未満は信号なし、70〜85秒未満は75m精度、100〜110秒未満は30秒古い点を模擬し明示除外、120〜125秒未満は800mずれ、140〜160秒未満は静止。実測とは別の注入処理で、実測の古い点の判定はJVMでも確認。区間の最初は褐色、無効時は最終点が灰色。発見は直近の有効点番号に紐付く。重なれば件数で確認。全体表示では範囲を優先するため地図収録倍率を下回ると背景なし。追従で初期倍率に戻る。

描画は採用列のコピーを使用。簡略化や再標本化なし。差分・再送でackCountを指定して採用数を照合し、失敗時は次の周期で再同期する。通常1秒の表示周期、点は約5秒ごと。時計だけの更新は地図・グラフ再描画を抑える。ドラッグは描画フレーム単位。全量送信は再読込・前面復帰・対象変更・不一致時。地図はActivity再生成で再選択が必要。

[Foreground Serviceの種別と要件](https://developer.android.com/develop/background-work/services/fgs/service-types) ／ [通知表示の指定](https://developer.android.com/reference/android/app/Notification.Builder#setForegroundServiceBehavior(int))
