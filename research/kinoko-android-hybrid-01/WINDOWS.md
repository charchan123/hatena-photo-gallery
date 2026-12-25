# Windows での確認・ビルド・インストール

## 配布APKを試す場合

1. 一括ZIP直下のSHA256SUMS.txtで配布元の値と照合します。PCで全展開し、APKのあるフォルダーでPowerShellを開きます。
2. 下記の先頭のコマンドでSHA-256を確認します。SDK導入済みなら署名も照合できます。0.2.2試験用証明書のSHA-256は b010ed0841ab855a4dd0b7ace93c87457fc12e468f3bed180e52b2c9fb662c36 です。不一致は中止してください。

```powershell
Get-FileHash .\kinoko-hybrid-022.apk -Algorithm SHA256
$sdk = Join-Path $env:LOCALAPPDATA 'Android\Sdk'
& "$sdk\build-tools\36.0.0\apksigner.bat" verify --verbose --print-certs .\kinoko-hybrid-022.apk
```

3. USBで対象の試験端末のダウンロードフォルダーへAPKだけをコピーします。端末の「ファイル」から選択し、表示名と入手元を確認。必要な場合だけそのアプリからのインストールを一時許可し、直後に戻します。OSの保護機能・Play Protectを一括解除しないでください。警告や管理上の禁止がある場合は中断します。
4. USBデバッグを使う開発者の場合は下記も選べます。複数台なら対象シリアルを確認します。上書き、ダウングレード、自動アンインストールは行いません。

```powershell
& "$sdk\platform-tools\adb.exe" devices
$serial = Read-Host '対象の試験端末シリアル'
& "$sdk\platform-tools\adb.exe" -s $serial install .\kinoko-hybrid-022.apk
```

5. アプリ名「探索ナビ Hybrid 0.2.2 試験版」を確認。Wi-Fiとモバイル通信をOFF。PIN等の画面ロックを用意し「通常合成」→「開始」。位置情報はOFFでも可能。初回の通知許可は60秒以内に完了。実GPSボタンには触れず、端末別のチェックシートに沿って試します。許可を拒否した場合は開始されません。Android 11では独立した通知の実行時許可はありません。Android 13以降では通知を許可します。

## ソースからの再現

配布APKを使うだけなら開発環境は不要です。Windows用コマンド自体は未実行。実ビルドはLinux、OpenJDK 21、Kotlin CLI 2.2.21、Android SDK Platform 36 r02、Build Tools 36.0.0、Python 3.12で行いました。0.1で用意したSDKを再利用しています。JDK、SDK、Kotlinの導入には別途ネット接続が必要です。APK実行のためのアカウントやAPIキーはありません。

Android StudioのSDK Managerで Android SDK Platform 36、Build-Tools 36.0.0、Platform-Tools を用意し、JDK 21のbinをPATHに設定します。公式の [Kotlin compiler 2.2.21](https://github.com/JetBrains/kotlin/releases/tag/v2.2.21) を展開し、Python 3.12を用意。展開済みソースで build_apk.py のあるフォルダーを開いてください。以下のパスは実際の配置に合わせます。

```powershell
$env:ANDROID_HOME = Join-Path $env:LOCALAPPDATA 'Android\Sdk'
$env:KOTLIN_HOME = 'C:\Tools\kotlinc'
$keyDir = Join-Path $env:USERPROFILE 'KinokoPrivateKeys'
New-Item -ItemType Directory -Path $keyDir -Force | Out-Null
$env:TRIAL_KEYSTORE = Join-Path $keyDir 'hybrid-family-test.p12'
if (-not (Test-Path -LiteralPath $env:TRIAL_KEYSTORE)) {
    keytool -genkeypair -alias familytest -keyalg RSA -keysize 3072 -validity 10000 -storetype PKCS12 -keystore $env:TRIAL_KEYSTORE
    if ($LASTEXITCODE -ne 0) { throw 'Key creation failed' }
}
py -3.12 .\build_apk.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
Get-FileHash .\build\kinoko-hybrid-022.apk -Algorithm SHA256
```

パスワードは対話入力し、鍵・パスワードをソース、配布フォルダー、チャット、コマンド引数に残さないでください。Windowsのフォルダー名は短く、ASCIIかつ空白なしを推奨。スクリプトはaapt2、Kotlin、D8、zipalign、apksignerを呼びます。ビルド結果は署名やZIP時刻によってバイト単位では変わります。

Gradle用設定も収録。別経路としてAndroid Studioでsettings.gradle.ktsのあるディレクトリを開き、Gradle 8.13、AGP 8.13.2、JDK 17を指定して同期し :app:assembleDebug を実行できます。Wrapperは同梱せず、この経路のビルドと推移依存は未確認です。デバッグ署名版を配布しないでください。今回のAPKは直接ビルドした非デバッグ版です。

## 署名と引き継ぎ

- 今回の署名は使い切りの試験用。秘密鍵を納品・保管しません。**次回別の鍵で作成したAPKは、このAPKに上書きできません。** 合成試験限定で使用してください。別IDによる共存を優先し、既存データを失うアンインストールは利用者が判断します。
- 継続試験を始める時点で家族管理の専用鍵を作り、保管庫外の暗号化媒体2か所で保全。パスワードは別の認証情報保管庫へ。担当者、復旧担当、alias、公開証明書指紋、アプリID、versionCodeを記録し、予備環境で署名・更新をテストします。正式版は別ID・別鍵です。
- 同じ鍵の更新ではパッケージを固定し、Gradle設定とbuild_apk.pyのversionCodeを両方増やします。署名と配布ハッシュを照合後、試験端末で更新します。異なる署名での更新拒否を無理に解除しないでください。正式配布前に地域・OSの開発者確認制度を再確認します。

[SDK](https://developer.android.com/tools) ／ [署名の仕組み](https://developer.android.com/studio/publish/app-signing) ／ [配布方式](https://developer.android.com/distribute/marketing-tools/alternative-distribution) ／ [開発者確認](https://developer.android.com/developer-verification)

別鍵で手元ビルドしたものは今回の0.2.2へ上書き不可。0.1、0.2、0.2.1、PWA、今回の0.2.2を残す場合は新しいIDを利用。SIGNING.md の引き継ぎ手順を参照。試験用テストAPKの追加インストールは不要。
