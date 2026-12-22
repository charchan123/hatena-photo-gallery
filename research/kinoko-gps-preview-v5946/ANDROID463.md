# 消灯中も探索を記録するには ｜ PWAとAndroidの比較
2026年12月23日　技術判断用。実装範囲はA。B〜Dの作成・配布・実測保存は未承認、未実施。

**結論**　今はPWAで復元と日中の操作を固める。G9 PRO IIで撮影しながら長時間記録する段階では、Dの「GPS記録を独立したAndroidサービスにする」方式を次の試験候補とする。そのUIをBのCapacitorで収容することはできる。重要なのは、Web画面が破棄されても記録側が画面に依存せず動作できること。サービスまで止まった場合に備え、確定済みデータと欠測の境界も必要になる。

## 同じ条件での比較

|判断項目|A　現行PWA|B　Capacitor等でWeb UIをアプリ化|C　Androidネイティブ|D　GPS記録だけ独立してネイティブ化|
|---|---|---|---|---|
|消灯中・別アプリ中|非表示の位置更新は保証できない。現在は一時停止|標準GeolocationとWebViewだけでは不可。専用プラグイン等が必要|位置情報用のフォアグラウンドサービス（FGS）で継続を設計可能|FGSがUIと独立して測位。再表示時は記録の差分だけ渡す|
|許可と停止|ブラウザ／OSの許可、使用中の画面に依存|Web許可とAndroid許可の整合が必要|開始画面で許可、継続通知・停止操作|同左。開始と終了をサービスで一元管理し、UI消失を終了とみなさない|
|3〜5時間・電池・発熱|常時点灯は消費と熱の懸念。切替で穴が開く|描画とJS依存のままでは同じ。ネイティブ測位を使えば改善余地|消灯・測位頻度・書込間隔を制御しやすい|画面を休ませ、記録の有効性を優先できる。UIとの二重測位は禁止|
|完全オフライン|準備済みのSW、地図、IndexedDB|同梱資材＋端末の地図。外部URLに依存させない|ローカルDB、同梱資材、端末測位|地図と記録を端末内で分離。ネットなしの初回測位待ちも記録|
|暗号化・安全性|既存のWeb Crypto。ロックとタブ破棄対策が必要|Webと端末の橋渡しが攻撃面。外部ページと任意コード実行を禁止|Keystore・アプリ専用領域の活用。署名鍵の管理が必要|暗号化記録と閲覧鍵を分離。読出しは再認証、橋渡しは最小限|
|UI・地図・履歴・図鑑|すべて維持|Web資産を大きく再利用。旧Chromeの保存領域は自動共有されない|画面・描画の再構築が中心。形式は再利用可能|既存UIと地図処理を維持し、記録APIだけ差し替える。移行試験が必要|
|写真時刻・Bluetooth|欠測中の照合は不可。カメラアプリ切替時に影響|標準プラグインだけでは同じ|UI外でも取得できれば照合候補が増える|記録の生存とBLE再接続を別々に試せる。探索ナビがカメラ接続を奪う必要はない|
|配布・保守負担|今の更新経路。低|署名APK、Web依存更新、プラグイン監査。中|Android版を一から維持。高|署名APKとサービス、UI間の仕様・移行を保守。中〜高|

消費電力、端末温度、欠測率、Bluetoothへの影響はすべて実測前。優劣の見込みは設計上の推定であり、連続取得を保証する方式はない。

## OSによる制約

- Webの位置情報仕様では非表示の文書への更新は破棄され得る。凍結時にはタイマーや非同期処理も止まり、破棄時に通知が来ない場合がある。SWは資材をオフライン化できるが測位を引き継げない。Wake Lockは消灯防止の補助。Capacitor公式の標準Geolocationもバックグラウンドを直接サポートしない。公開仕様は [W3C Geolocation](https://www.w3.org/TR/geolocation/)、[Chrome Page Lifecycle](https://developer.chrome.com/docs/web-platform/page-lifecycle-api)、[Capacitor Geolocation](https://capacitorjs.com/docs/apis/geolocation) を参照。
- Android 11は「今回のみ」の許可がある。真のバックグラウンド許可は前景許可と段階を分け、設定画面の手順が必要となる。通常のバックグラウンドアプリには位置更新頻度の制約がある。まず**画面表示中に利用者が開始**し、位置情報を有効にして概算／正確の許可を確認した後、location型のFGSを開始する。実行中のFGSによる継続と、背後からの新規開始は条件が異なる。常時許可を初めから要求しない。[Android 11](https://developer.android.com/about/versions/11/privacy/location)・[権限の区分](https://developer.android.com/develop/sensors-and-location/location/permissions)・[通常の背景制限](https://developer.android.com/about/versions/oreo/background-location-limits)
- Android 12以降の背景起動制限、14以降を対象とする型別要件も考慮する。FOREGROUND_SERVICE、FOREGROUND_SERVICE_LOCATION、サービス型 location、位置情報の実行時許可が必要。通知に経路や位置を載せず停止操作を設ける。OSや利用者が停止でき、停止時のコールバックを前提にできない。Android 16ではFGSと並行するジョブも実行枠の対象になる。定期ジョブで連続測位を代替しない。[FGSの型](https://developer.android.com/about/versions/14/changes/fgs-types-required)・[起動制限](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start)・[利用者による停止](https://developer.android.com/develop/background-work/services/fgs/handle-user-stopping)・[Android 16](https://developer.android.com/about/versions/16/behavior-changes-all)
- OPPOではColorOSのアプリ別電池設定、バッテリーセーバー、タスク整理の影響を独立変数として残す。[OPPOの省電力設定案内](https://support.oppo.com/sg/newsroom/party-till-wee-hours-with-the-music-party-app/?curPage=28) は他地域・複数版向け。日本版A5 5Gの実際の項目や今回の終了原因を断定できない。最初は設定を変えず、端末保護を一括解除しない。

## 縦画面と既存インストール

4.6.2でもインストール起動・タッチ端末で portrait-primary を試行していた。拒否を表示せず、一度成功した後の回転を捕捉しにくかった。4.6.3では短辺600 CSS px未満のタッチ対応standaloneに絞り、再表示、resume、向き変更、操作などで再試行する。API拒否時は画面情報に状態を出し、横レイアウトを残す。通常ブラウザと大画面では強制しない。

manifest の portrait はアプリ全体に作用し、タブレットも巻き込む。今回は any のままバイト単位で維持。インストール済みWebAPKのmanifest更新はウィンドウ終了、充電、Wi-Fiなどで遅れ、シェル更新と同時とは限らない。API許可の条件もブラウザに依存する。Android 16でtarget 36以上の大画面（最小幅600 dp以上）の向き制限が緩和される規則はAndroid 11と異なるが、スマホの今回の現象の証拠ではない。CSS pxとAndroid dpの判定も別。詳細は [Screen Orientation](https://www.w3.org/TR/screen-orientation/)、[Chromeのmanifest更新](https://web.dev/articles/manifest-updates)、[Androidの大画面対応](https://developer.android.com/develop/adaptive-apps/guides/app-orientation-aspect-ratio-resizability) を参照。

## 家族内配布とデータ移行

Google Playなしでも署名APKを私的に配布できる。入手元ごとのインストール許可、端末管理の制限、更新時の署名・パッケージ名の連続性、versionCode、署名鍵の保全と更新通知を家族側で管理する。開発者確認の地域展開や限定配布制度が変わるため、日本での配布直前に適用条件を再確認する。少数端末を明示的に認可する方式も候補。現段階で開発者登録・APK作成はしていない。[配布手段](https://developer.android.com/distribute/marketing-tools/alternative-distribution)・[署名](https://developer.android.com/studio/publish/app-signing)・[開発者確認](https://developer.android.com/developer-verification)・[限定配布](https://developer.android.com/developer-verification/guides/limited-distribution)

PWAの既存データをAndroidアプリが直接読めるとは仮定しない。暗号化エクスポート、別領域への取り込み、地図ハッシュと履歴件数の照合が移行の前提。復号鍵と記録用の短期鍵を分ける。画面ロック中にユーザー認証必須鍵が使えない条件も含め、[Android Keystore](https://developer.android.com/privacy-and-security/keystore) で実験する。UIからの任意URL読み込みや無認証のローカルHTTP公開を避ける。

## 承認後に試すこと

1. まず位置を模擬し、サービスを動かしたまま画面を破棄・再作成する。連番、UTC、単調時計、精度、区間IDを照合する。停止・権限取消時に記録が確実に止まることを確認する。実位置保存はさらに別途判断する。
2. OPPOとAQUOSで短時間から3時間、5時間へ進む。カメラアプリなし／あり、消灯／点灯、電池節約の有無を一度に一つだけ変える。開始終了の電池残量、温度警告、最長欠測、95パーセンタイル間隔、復帰遅延、BLE切断と再接続を記録する。[電池と測位](https://developer.android.com/develop/sensors-and-location/location/battery)・[BLEの背景動作](https://developer.android.com/develop/connectivity/bluetooth/ble/background)
3. 撮影前後に端末とG9 PRO IIの時計差・タイムゾーンを控え、架空の撮影時刻で照合を評価する。補正前後の時刻を分け、有効な同一区間の近傍点だけを候補にする。欠測や複数候補は未確定として人が選ぶ。実写真・気象・観察情報はこの工程に入れない。
