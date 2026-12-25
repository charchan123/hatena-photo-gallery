# 0.2.2 試験署名と引き継ぎ

|対象|applicationId / versionCode|署名証明書 SHA-256|
|---|---|---|
|0.1|jp.kinoko.hybrid.preview01 / 1|5065f821d0bf4d88d132ad4de30c0140b19e2654e83ef59a352a0152f5879291|
|0.2|jp.kinoko.hybrid.preview02 / 2|b1a41c8290719d9408334b2211c54470cd1fcfff1aa60f606bf6947cf24352e0|
|0.2.1|jp.kinoko.hybrid.preview021 / 3|11a8bff733abab81cf716780fec8215ff60eacf16fc02f2e029cb80be73fee8d|
|0.2.2|jp.kinoko.hybrid.preview022 / 4|b010ed0841ab855a4dd0b7ace93c87457fc12e468f3bed180e52b2c9fb662c36|

0.2.1の試験鍵は前回破棄、旧版は別管理。0.2.2は一時的なRSA 3072試験鍵で署名。署名用秘密鍵の永続保管・引き渡しは行っていない。同じ鍵での次回更新は保証できず、別IDでの共存を前提にする。どちらの端末でも0.1・0.2・0.2.1やPWAを削除しない。端末の復号鍵は別の鍵で移行できない。

## 次に所有者のPCで行う独立工程

1. 今回のAPKを検証し終えてから、継続用に別の固定IDを決める。正式版はさらに別管理。WINDOWS.md の keytool 例で専用PKCS12を所有者がローカル作成。チャットやリポジトリへの鍵・秘密値の入力禁止。自動同期対象外の暗号化ドライブを使用。
2. 暗号化した別媒体2本に保管し物理的に分ける。パスワードは鍵と分けてパスワード管理ツールに保存。公開台帳に担当者、復旧担当、ID、alias、証明書SHA-256、有効期日、最新versionCodeだけを記録。
3. 予備PCへバックアップを復旧し keytool -list -v -keystore で対象ファイルを指定。指紋と期限を照合。検証用アプリを同じ鍵で署名して空端末で旧版→新版の上書きと認証後の合成記録を確認。復旧テスト前に唯一の原本を廃棄しない。
4. 毎回同じIDと鍵で versionCode を増やす。versionName は画面・資料と合わせ、build_apk.py と app/build.gradle.kts の両方を変更。保存形式やAAD/鍵別名は互換性確認なしに変更しない。署名照合と全テスト後に限定共有。紛失・不一致なら配布を止め、アンインストールや保護解除を促さず別IDでの再出発を判断。

## 誤鍵検査

BUILD_TOOLS に36.0.0の場所を指定し python tests/check_update.py 旧.apk 候補.apk を実行。両方をapksignerで検証、ID・署名者1名・指紋・版の増加を比較。同一ID・別鍵の候補の期待値は REJECT signer mismatch、今回の0.2.1→0.2.2 は SEPARATE application ID。署名ローテーションには非対応。この事前検査とAndroidのパッケージ管理による更新拒否は別試験。端末では空のテスト用AVD限定で正規試験版を入れ、別鍵同一ID版の adb install -r が署名不整合になることを確認する。別鍵APKを通常配布しない。

[Android アプリ署名](https://developer.android.com/studio/publish/app-signing) ／ [更新](https://developer.android.com/google/play/app-updates)

## 継続版の導入リハーサル

所有者のPCでのみ実施する。WINDOWS.mdの生成例で初回だけ鍵を作成。復旧時は新規作成せず保管済みの鍵を指定する。0.2.2の試験鍵を求める必要はない。独立した家族用IDを両ビルド設定へ反映し、監査スクリプトの期待値・テストtargetPackageも合わせる。端末の署名鍵と探索記録を守るKeystoreは別系統。PC側の鍵を復旧しても端末内の復号鍵は戻らない。移行は合成データのみで検証し、実探索データには別途の承認と独立した暗号化バックアップ・復旧試験が必要。

    keytool -list -v -keystore <保管したPKCS12のパス>
    py -3.12 build_apk.py
    apksigner verify --verbose --print-certs 旧.apk
    apksigner verify --verbose --print-certs 新.apk
    py -3.12 tests/check_update.py 旧.apk 新.apk
    adb -s <空の試験端末> install 旧.apk

旧版で合成探索を行い、発見と欠測を含む記録を停止・保存。その後同じ環境で次を実行する。端末で認証復元し、件数・区間・距離・ピンを照合。対応するSDK Build ToolsをPATHとBUILD_TOOLSに設定する。

    adb -s <空の試験端末> install -r 新.apk

旧鍵紛失時は同じIDで配布し直さず作業を止める。鍵・パスワードをチャットやリポジトリで受け渡さない。0.2.2はこの手順で作る継続版の更新元にしない。
