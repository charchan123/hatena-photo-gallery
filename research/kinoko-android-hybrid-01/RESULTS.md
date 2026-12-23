# Preview 0.2 検証報告　2026年12月23日

試験対象は版名0.2、versionCode 2。インストール用APKのSHA-256は 071fc9b0b4040aee9a6ae0a8923e383c39cb0363385c85f3bd35e54c533dca54。0.1のOPPO結果25/51は参考情報。0.2実機合格数として扱わない。

## 判定

|層|結果|境界|
|---|---|---|
|Kotlin/JVM|旧版で失敗、新版は13点・1区間・74.585m・61/61発見。毎秒判定。端末時計逆行・遅延時の無補間・距離と方角・静止・休止・欠測・実測保存拒否も確認|架空点のみ。GNSS受信なし|
|異常試験|3分で受信32、採用26、除外6、5区間。信号断・精度低下・古い点・飛び・静止・復帰・非表示差分。無効中の発見拒否、区間内に空白の誤接続なし。再構成一致|指定時刻を進めたモデル試験|
|保存|JCEでAES-GCMとRSAの実ファイルを新しいStoreから復号。空き0注入・一時ファイル残留・誤鍵・1世代破損時の前世代選択・両世代破損の拒否・重複抑止・復元時停止・終了後再開拒否|実端末の容量枯渇や電源断は未実施。秘密鍵認証成功を含まない|
|Robolectric 4.16.1|API 30/36で各9件、計18件成功。下記参照|JVM上のAndroid模擬。インストールや端末結果とは別|
|Chromium|実装のHTMLとJS、Kotlin合成列で経路/精度円の画素・全点/累積/発見、2指拡縮、ドラッグ、追従、全体、再読込、誤カーソル拒否、履歴、時刻のみ更新。外部要求0、例外0|Android WebViewのタッチ・描画・大文字設定の実動作は未確認|
|地図|富士山119枚・掛川152枚。全タイルのハッシュ・デコード、改変拒否、拡縮、実地形と合成の分離|公開地図中心を架空点として実測用表示経路に入力。配布対象外|
|APK|SDK36、min30、target36、v3署名、整列、独立ID、6権限、ABI専用ライブラリなし。別ディレクトリで再ビルドし署名関連を除く全11項目の内容一致|Android 11〜16対象。ARM64実行は未確認。署名やZIP時刻を含むファイル全体は再ビルドで変わる|
|実OS・実機|API 30・36のAVDへインストール未成立。OPPO・AQUOSの0.2試験なし|OS動作・電池・発熱・実時間5時間・実GPS連続取得の合格判定なし|

## サービスと復旧の模擬

- activityAndDenial / backgroundStartAndRevocation　起動時測位なし。位置情報OFFと権限なしでも合成の位置条件を通過、通知無効なら両方停止方針。正確な位置なしで実測拒否、裏から起動拒否、実測中の権限取消で停止。
- mockProviderAndLifecycle / serviceDeath　架空のGPSプロバイダ、Activity再生成、非表示、休止、再開後区間分離、実測経路の保存要求0、サービス破棄後自動復帰なし。
- syntheticServiceLifecycle / sleepFlagsAndPageResync　開始を端末起動より90秒遅らせ、非表示中の点・距離・区間、通知のIntentとプライバシー、消灯・ロックのフラグ、再読込後の先頭からのJSONを確認。JSの実行は別のChromium試験。
- syntheticWithoutLocationAndAfterTaskRemoval　位置権限なし・位置OFFで合成。タスク除去コールバックと31秒の非表示で有効+6、累積30m超、1区間。OSが本当に生存させるかは別。
- cancelAuthenticationPreservesArchive　認証取消、および結果OKでも有効な鍵・暗号文がないケースで、ファイル保持・開始なし。端末認証画面・認証成功や認証失敗時のシステム挙動は未確認。

- permissionResultConsumesOneExplicitStart　実測開始の要求→拒否→再度明示要求→許可→画面復帰の順でサービス開始予約が1回だけ作られること、単独・重複の許可結果では予約されないことを確認。測位自体は開始しない。初回の試験ではActivityの結果通知を直接呼び、OS側の権限要求中フラグが残り2件失敗。テスト専用JVMからAndroidのdispatchRequestPermissionsResultを介する形に直し両APIで合格。APKにはこの試験処理を含めない。端末の権限ダイアログは未検証。

## 長時間相当の加速試験

|相当|有効点|区間|累積m（切捨）|発見|保存|JVM使用ヒープ MiB|描画呼出し ms|
|---|---:|---:|---:|---:|---:|---:|---:|
|10分|121|1|611|2|41|30.5|0.70|
|30分|361|1|1900|4|121|5.0|3.58|
|1時間|721|1|3797|7|241|20.5|4.65|
|3時間|2161|1|11452|19|721|7.9|6.66|
|5時間|3601|1|19109|31|1201|30.7|5.05|

探索を1秒刻み、5秒ごとに受信、0秒から15秒ごとに暗号化。発見は0秒から10分おき。実アプリの発見時などの追加保存はこの表に含めない。5時間分で累計37,499,687バイト、最後の2世代124,106バイト、JVMループ約2.59秒。ヒープは上限64MiBのテスト終了時点で、他のテストやGCの影響を受ける。ピーク・端末メモリとは異なる。

描画は別試験。同一の生成式を動かしたKotlinから書き出し、15秒と50秒と各10分に発見を付けるため5時間分は32件。300点ずつ分割して全点・各発見・距離の表示を検査した。12回の再描画の平均はJS呼び出し分だけ。画面合成・GPU完了時間は含まず、端末の滑らかさは判定できない。時計だけの差分では描画増加0。320/360/390/412px幅でbodyを20pxにして横あふれとフッター位置を検査（一部固定文字サイズはそのまま）。画面例7枚はブラウザ実装部分で、端末やAVDの撮影ではない。

## OS上の試行と残件

KVMデバイスなし、emulator -accel-check は vmx/svm 非対応。以前のAVDの使用中判定を避けて専用の新規AVDを作成。x86_64 API 30・36を2コア、ハードウェア支援なしで並行起動。推奨メモリ不足警告もあり。両方でadbのofflineを経て、通常APKのインストール時に Can't find service: package が反復した。API 30ではその後、設定プロバイダ未初期化とStorageManager.getVolumesの呼出先がnullの例外を経て再度サービス不在に戻った。API 36ではdevice is still bootingも繰り返した。約13分で両AVDを停止。アプリのインストール成立を確認できず、アプリ起因の起動失敗とは判定しない。Instrumentationは別APKのビルドまで。端末認証とKeystore、実際の通知・権限画面と取消、他アプリ・消灯・タスク除去・強制停止・再起動・鍵変更、同一ID別署名のOS拒否は未確認。署名の事前検査は別鍵で拒否、同じ版番号でも拒否を確認した。

## 開発者の再現方法

JDK 21・Kotlin 2.2.21・SDK36・Build Tools 36.0.0。WINDOWS.md に直接ビルド手順。Linuxではプロジェクト直下で次を実行。Python 3.12・Playwright・Chromeを用意。初回のframework.pyは検証専用依存をネットから取得して固定SHAと照合する。取得済みなら --download を省く。地図引数は任意。詳細出力は tests/results.txt。

    export SYNTHETIC_FIXTURE="$PWD/build/trace.jsonl"
    mkdir -p build
    sh tests/unit.sh
    python tests/framework.py --download
    CHROMIUM=/path/to/chrome python tests/panel.py /path/to/fuji-terrain-demo.kmap /path/to/kakegawa-gps-test.kmap
    python tests/audit.py build/kinoko-hybrid-02.apk "$BUILD_TOOLS"
    python tests/sheets.py

空の検証用AVDのみ、同じ試験鍵とプロジェクト外のTRIAL_PASS_FILEを使い bash tests/avd/build.sh。通常版とテスト版を同じ環境でビルド。テストはメニューや権限ダイアログを通らず、合成サービスを検証する。端末認証成功の代用にしない。

    adb -s "$AVD" install -g build/kinoko-hybrid-02.apk
    adb -s "$AVD" install build/avd-only02.apk
    adb -s "$AVD" shell am instrument -w jp.kinoko.test02/jp.kinoko.avd.Smoke

## 配布検査

一括ZIPには通常APK 1本、開発用ソースZIP、案内、端末別の記録表、資料、ブラウザ画面例7枚を収録。キーストア、資格情報、テスト専用APK、地図パックを除外。両ZIPの全展開・CRC・一覧・SHA-256を検査。案内のリンク先と画像、幅360px、OPPO/AQUOS各26行の選択・集計と自由コメント出力をローカルChromiumで確認。外部リクエスト・画面例外0。実機ブラウザのファイル取扱いは未確認。記録表の入力は自動保存せず、画面を閉じる前に報告文をコピーする。

GitHub Actionsの既存PR検査はmain向け。#233は0.1を比較先とし、既存のワークフローは変更していない。本書の成功数はWorkで実行した検証に限る。
