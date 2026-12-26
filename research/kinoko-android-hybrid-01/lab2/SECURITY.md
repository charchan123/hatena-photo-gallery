# 保護範囲と配布確認

試験名「探索ナビ 自動検証 2 試験版」 / jp.kinoko.hybrid.lab02 / versionCode 6 / 0.2.2-lab2 / min 30 / target 36。旧アプリのUID、データ、鍵にはアクセスしない。PWAとのブラウザ領域共有なし。別IDを静的に確認。旧全版を同時に入れた物理試験は行っていない。

- 配布用は build_apk.py が app/src/main だけから生成。権限は位置2種、通知、FGS・location・specialUse、WAKE_LOCK の7件。INTERNETなし。監査は tests/audit.py の署名・整列・DEX文字列・資産照合・マニフェストとソース検査。WebViewのネットワーク、ファイル、コンテンツ、保存、リモートデバッグを無効化。FLAG_SECURE を維持。バックアップ除外、非公開サービス、起動時受信なし、START_NOT_STICKY。
- 配布APKに人工入力用のテストプロバイダー、独自ADB命令、Instrumentation、テスト鍵は入らない。通常の内蔵合成コースと自動検証はユーザー機能。OS試験では同じ本体ソースを別の一時鍵で再ビルド。単体インストール後に計測入口と権限を確認し、別パッケージ jp.kinoko.testlab02 を追加。Androidゲスト専用の試験アプリは配布しない。家庭の端末へテスト権限を付与しない。
- 実測はRAM限定。非表示で描画コピーを外し、終了で参照を解除。GCによる即時消去やOS全体の痕跡消去までは保証しない。Recorder / Session / Track.checkpoint の書込み拒否、実測時のコピー操作なし。位置・観察名・写真・端末識別子・秘密を収集しない。端末の位置情報サービス自体の通信やシステム内部のログは監査外。
- 合成のみ。探索と診断は別々の二世代、AES-256-GCM、Android Keystore内の端末認証つきRSA-OAEPで保護。ファイル同期後に原子置換。探索ID・保存世代で診断を照合。復号は明示操作と端末認証。古い世代への意図的な差戻しの防止、ハードウェア鍵の全機種保証、実機の電源断下のディレクトリ永続性は未確認。異常終了理由は匿名のセッション照合と時刻整合時だけ表示する。[Android Keystore](https://developer.android.com/privacy-and-security/keystore) / [ApplicationExitInfo](https://developer.android.com/reference/android/app/ApplicationExitInfo)。
- 静的検査、Robolectricと使い捨てゲストの実行結果は、脆弱性網羅検査や本人確認画面の実機E2Eを保証しない。実測永続化は同意、保持・消去規則、端末別の鍵失効試験、バックアップ・通知・ログ監査と別途承認が必要。今回は実装しない。

## 試験用署名

RSA 3072、APK v3。API 30〜36の署名確認、zipalign、ZIP検査。今回の秘密鍵は使い捨てで作業用ファイルを削除。継続上書きや再配布用の鍵は未確立。将来は所有者が隔離保管し更新を管理する別IDへ移行。納品ZIPにもGitにも署名秘密鍵やパスワードは含めない。

以下の2値は初回ローカル検査だけの参照値。作業環境切断前の署名であり、配布には使わない。納品用は隔離した標準ランナーで同じアプリツリーから再ビルドし別の独立鍵で署名する。配布APKの値は同じZIPの SHA256SUMS-lab02.txt、証明書は README.txt とHTMLを参照。

- 初回検査の証明書 SHA-256　d45d0089e6a92218c92d99046dd80620b8f833b74afb5390ffd0f6f164a1670c
- 初回検査のAPK SHA-256　7f56d47f8f92729dc8f317746f4eef8cdb9abbd66d18de3db98e477d895623e6

Windows の確認コマンドは Get-FileHash .\kinoko-lab02.apk -Algorithm SHA256 。別署名の再ビルド物とAPK全体のハッシュは一致しない。

GitHubから再取得してツリー一致を確認した 680052c0b22f45f6c11e13e44cde28ab50407736 のアプリを、別の空のフォルダ、一時鍵で再構築。署名メタデータを除く10エントリーの展開後バイト列がすべて一致した。classes.dex SHA-256 は fd6804ee50a6711ea4e4c558e28b311bbfab2d340d1a8d9f89c05b0908cd3d04 。配布APKとActionsの別署名APKのバイナリ同一性は主張しない。
