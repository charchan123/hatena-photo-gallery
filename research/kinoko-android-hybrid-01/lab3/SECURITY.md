# 安全検査と再現手順

## 配布用と試験用の分離

第3次の試験版は jp.kinoko.hybrid.lab03、versionCode 7、0.2.2-lab3。第2次とは別ID。旧候補と今回の試験版は同じIDでも別署名。最終一式の外部ハッシュ表と一致するAPKだけが納品対象。旧候補と混ぜず、上書きや削除は行わない。APKに含めるコードは app/src/main だけ。署名は試験ごとに使い切る。配布用秘密鍵も保管せず破棄した。

- tests/audit.py で署名、整列、圧縮データ、アセット一致、宣言権限、サービス非公開、起動受信なし、テスト用の入力処理がないことを確認。権限は ACCESS_COARSE_LOCATION、ACCESS_FINE_LOCATION、FOREGROUND_SERVICE、FOREGROUND_SERVICE_LOCATION、FOREGROUND_SERVICE_SPECIAL_USE、POST_NOTIFICATIONS、WAKE_LOCK の7件。INTERNET、ACCESS_NETWORK_STATE、Bluetooth、カメラ、背景位置、電池最適化除外要求なし。
- FLAG_SECUREを維持。WebViewはネットワーク、ファイル、コンテンツ、DOM保存を禁止。診断のクリップボード出力は合成だけ。allowBackupとfullBackupContentを無効化し、抽出規則でクラウド・端末間転送を除外。保存先はバックアップ対象外のアプリ内領域。サービスはSTART_NOT_STICKY。WebView画面はブラウザ上の合成例で、端末の保護を解除していない。
- 合成コース、自動検証、合成診断コピーは利用者が使う機能。外部からの人工点注入、別UIDのリスナー、破損操作、模擬更新、容量注入は検証環境だけ。検証用APKや鍵は同梱しない。ジョブの署名は配布ファイルとは別。DEX、ソースと資産で実装を照合し、完全に同じ署名バイト列が実機上で試されたとは扱わない。
- バックアップ設定の全メーカー実効性、物理機の画面保護、端末侵害耐性は検査範囲外。秘密情報や生ログを収録しない。OSの認証情報は使い捨ての仮想端末内だけ。

## 開発者向け再現手順

1. SDK platform 36、Build Tools 36.0.0、JDK 17、Kotlin 2.2.21を使う。SDKと署名鍵は収録しない。ANDROID_HOME、BUILD_TOOLS、PLATFORM_JAR、KOTLIN_HOME、PATHを用意。使い捨ての試験鍵とパスワードファイルを作業ツリー外から TRIAL_KEYSTORE と TRIAL_PASS_FILE に渡し、python3 build_apk.py を実行。検証後は破棄。旧版の上書きや公開には使わない。
2. Python 3、Playwright、Pillow、Chromium、Markdownを用意。CHROMIUMを指定し、SUBJECTに対象Git SHAを渡して python3 lab3/check.py audit unit panel cut replay framework schema bridge を実行。frameworkは初回のみハッシュ付き依存を取得。unitの人工トレースをpanel・bridgeが使用する。各結果は build/lab3 配下。旧 lab2 の成果表は比較資料であり、現在のAPKに再分類しない。
3. OS試験は隔離されたGitHubホストの一時AVDだけ。workflowは参照コピー。lab3/request が変わるPR #238の同期に限定する。通常コミットで試験を重複実行しない。短時間 short、異常 stress、通信と測位 api、普段使い regular、複合 mixed、移行 upgrade。段階試験の実行定義はコミット 0a1ab8cfb512db5a77d988e30995827f53b190d2 に固定。再実行には目的と枠を再確認する。利用者の端末を接続しない。
4. 終了ログから lab3/collect.py にSHA・実行ID・ジョブID・API・成否を付けて許可した集計値だけを取り出す。lab3/summary.py で窓内件数、保存失敗、発見、区間、保持・解放、復元、画面件数を照合する。操作不能や欠測があれば成功ジョブだけで判断しない。
5. リポジトリのプロジェクトディレクトリから lab3/kit.py を実行し、検査済みの合成画面と署名済みバイナリをまとめる。別署名ならAPKのハッシュは変わる。再現用ソースZIPからは、ワークフローの相対位置とGitのファイル一覧を元の配置に戻してから梱包する。

## 試験対象の固定

最初の起動待ち失敗後、068900cc1907caddce55512ddad634402bdb3b03 でアプリとビルド処理を固定した。第2次との差はアプリIDと表示・版、熱状態と電源案内、保存形式の識別と読込である。実測記録中のWakeLock方針と位置処理は維持。以後の変更はAndroid試験コード（同時測位・移行・普段使い等）、ホスト制御（ゲスト資源・段階・電波模擬・集計）、試験資料、梱包。lab3/align.py が各対象のGitツリーとビルドスクリプトを照合する。alignment.json の dex_match が null は当時DEX照合値を出力しなかったことを示す。初回の起動前失敗は採用しない。
