# 検証記録

2026-12-23（日本時間）。実測、実写真、私的な採取場所は使用せず。過去のPWA実績はこのAPKの合格数に含めない。

## 再現できた範囲

|対象|確認内容|
|---|---|
|直接ビルド|Kotlin 2.2.21、OpenJDK 21、SDK 36、Build Tools 36.0.0でコンパイル、D8、aapt2、zipalign、RSA 3072試験署名。API 30〜36指定でapksigner v3成功。API 30以上での検証表示はv3。META-INFには署名関連ファイルも存在|
|APK静的検査|min 30、target 36、versionCode 1、独立ID、5権限、DEX形式・ABI専用.soなし。ARM64実行は未確認。ZIPのCRCと全assetsをソースと照合|
|JVM単体試験|球面距離、方位、静止ゆらぎ、精度、飛び、欠測、遅延点、休止、時計巻き戻し、実測の保存拒否、合成への実測注入拒否|
|JVM保存|標準JCEのテスト鍵で重複抑止、誤鍵、空き容量0の注入、中断を模した残存一時ファイル、最新1バイト破損と両世代破損を試験。新しいStoreインスタンスで再読込。Android Keystore認証、物理容量不足、突然の電源断とは別|
|Chrome Headless Shell 146|Web部分単独。受信→再読込→再送、誤った開始番号、欠測、振り返り、5サイズの横幅検査。外部リクエスト0、ページ例外0。Android WebViewの実測とは別|
|地図|架空地形、富士山119枚、掛川152枚をメモリに読込み。各画像の256角・ハッシュ・デコード、破損拒否、拡縮、公開範囲中央の架空点、合成と実地図の分離。実際の探索地点は使っていない|

## 加速した長時間試験

ホストJVMのヒープ上限64MiB。経過を5秒ずつ進め、実行中の保存を15秒相当ごとに実ファイルへ書込。各終了時点で探索ID、経路、区間、距離、発見、経過を再構成し、復元時に停止、再開時に区間分離、終了後の再開拒否を確認。保存回数は0秒時点を含み、発見等での追加保存は負荷集計に含めない。

|相当時間|採用点|区間|保存回数|累計書込バイト|2世代バイト|
|---|---:|---:|---:|---:|---:|
|1時間|691|13|241|1,575,838|25,368|
|3時間|2,071|37|721|13,613,002|74,736|
|5時間|3,451|61|1,201|37,498,486|124,104|

実行時間は tests/results.txt を参照。64MiBはテスト用上限で、アプリの消費量ではない。実時間5時間、深いスリープ、GPSチップの電池消費、発熱、実メモリ、BLEの安定性、メーカーの停止制御は評価できない。

## 開発者向け

プロジェクト直下でKotlin CLI、Python、Playwright、Chrome Headless Shellを用意。地図2ファイルは配布外の既存ファイルを絶対パスで指定。引数を省略すると架空地形の試験だけになる。

```sh
sh tests/unit.sh
CHROMIUM=/path/to/chrome-headless-shell python tests/panel.py /path/to/fuji-terrain-demo.kmap /path/to/kakegawa-gps-test.kmap
python tests/audit.py build/kinoko-hybrid-01.apk "$ANDROID_HOME/build-tools/36.0.0"
```

tests/avdは廃棄できる空のエミュレーター向けの別テスト。実機に入れない。テストアプリは配布物のAPKに含めない。直接ビルド用の環境変数に加え、テスト鍵のパスワードファイルをプロジェクト外に用意し、TRIAL_PASS_FILEで指定して bash tests/avd/build.sh を実行する。アプリとテストを同一の試験鍵で署名。エミュレーターと対象を照合した上で以下を使う。

```sh
adb -s "$AVD" install -g build/kinoko-hybrid-01.apk
adb -s "$AVD" install build/avd-only.apk
adb -s "$AVD" shell am instrument -w jp.kinoko.test01/jp.kinoko.avd.Smoke
```

テストは権限付与済みで合成セッションをテスト側から明示開始する。権限ダイアログや本体の確認ボタンを通らない。端末ロックを設定していない場合は暗号化の成功を判定しない。WebViewロード、画面の非表示、再読込、通知中のサービスを切り分ける。実GPSプロバイダを呼び出さない。

## 中断後の照合

再開基準は #232 ccef678cfcda23253011cdb60cb91b50400e2e85、Gitツリー2f29611e3d8c5658398d708e9829eba2423f6b72。ローカルの履歴IDは異なるが全ツリーが一致し、作業差分なし。インストール用とInstrumentation用APK、試験地図、エミュレーター構成を回収。前の一時領域の署名秘密鍵・画面例・SDKは消失。秘密鍵は再生成せず、元の署名付きAPKを配布する。Windows手順の指紋が一致。テスト専用APKは配布しない。

回収APKは684,878バイト、SHA-256 は 17dff6bd1467dc0ba1bb2a058ec5d2437305a1bfbc4ea6651b1814cdc21d6ef3。復旧したSDKでbuild_apk.pyと同じ入力・設定を使い署名前まで再コンパイルし、tests/compare_payload.py に回収APK、aapt2出力、D8出力を渡して照合。署名関連3ファイルを除く10項目（classes.dex、マニフェスト、リソース3、assets 5）がすべて一致。tests/audit.py と apksigner、JVMとブラウザ試験を再実行し合格。経路件数・世代サイズ等は前回と同値。画面例は同じWebView用資材をブラウザで撮り直したもので、下部のAndroid操作列は含まない。
