# 次回も自動で回すための構成　2026-12-26

## 先に使うのはGitHub標準環境

リポジトリはpublic。#236内の .github/workflows/kinoko-lab.yml（同内容をlab/hosted.ymlに収録）は親ブランチがdraft/kinoko-android-hybrid-022、番号236、同一リポジトリ・専用head・題名に「第1次」の同期イベント限定。pushではrunを確認できず、PR synchronizeで起動を実証。workflow_dispatchをdefaultブランチへ追加しない。変更は必ず信頼済み作成者が検査し、次回はこのDraftへ試験変更を通常commit、またはlab/run-idだけ更新する。既存本番WFや親PRを操作しない。別PRなら専用条件を改めて設計する。Draftのまま運用、マージ禁止。

- 使い捨てubuntu-24.04を2台、各22分上限。GitHub標準の[Linux仮想化](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)・[課金](https://docs.github.com/en/billing/concepts/product-billing/github-actions)、[搭載SDK](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md)を参照。公開リポジトリ標準枠。大型・有料・契約変更なし。既定イメージにemulatorの配置を仮定しない。
- readのみ、公開ソースのhead SHAを照合、秘密や外部Actionを渡さず、KVM権限はエフェメラルなランナー利用者だけ。比較した[ReactiveCircus/android-emulator-runner](https://github.com/ReactiveCircus/android-emulator-runner)はApache-2.0。今回は追加せず手順を明示。導入時は提供元・変更差分・依存を確認し完全なコミットSHAに固定。Kotlinは2.2.21のZIPをSHA-256照合。Google SDKとOSイメージのリビジョンは変動し得る。バイナリ同一性の保証なし。
- hosted.shで環境を準備し、独立署名の本体と同じ一時鍵でInstrumentationを作る。device.pyはemulator形式だけを受け付け、名前/API/qemu/未インストールを検査。必ず新規の空AVD専用。画面・位置・一時認証・電池・idle設定を変更するため常用AVDにも使わない。失敗時も環境ごと破棄。通信を要するのはホストの準備でアプリにINTERNETなし。
- 実行結果はPRのChecksとActionsログ。Workは対象SHAのruns→jobs→job logsからPASS、失敗段階、件数だけ抽出。生のlogcat、端末ダンプ、PIN、鍵、画面は保存しない。自動起動しない場合はhead、イベント、ジョブ条件、Actionsポリシー、contents読取とworkflow書込・run読取の範囲を点検。ジョブ失敗は個別のPASSと区別する。履歴の期限前に要約をコミット。

## Workローカルと外部

Workで/dev/kvmなし、accel-checkでは加速不可。Emulator 37.3.10、x86_64、ヘッドレス、GPU off、accel off、2コア、メモリ2048MB指定のソフトウェア試行。30はADBでAPI番号まで返ったがpackage/mount未準備、36も初期offlineから約669秒でAPI番号を確認。どちらもboot_completed=1未確認で打切り。36は終了指示後にsegfault表示。旧試験同様、OS合格には含めない。別の軽量起動は別プロセスのADB可視性にも制約。Robolectricと仮想時間で短い回帰を先行し、OSはKVMに集約する。

|候補|実行・費用・上限|選択条件|
|---|---|---|
|[Firebase Test Lab](https://firebase.google.com/docs/test-lab/android/available-testing-devices)|[Spark](https://firebase.google.com/docs/test-lab/usage-quotas-pricing)仮想10回/物理5回の日次枠、Blaze超過は仮想$1/時、物理$5/時。[仮想60分・実機45分](https://firebase.google.com/docs/test-lab/android/avds)まで|gcloudでカタログのAPI30/36・モデル・利用可否を都度照合。Instrumentationは可能。任意のhost ADB、強制Doze権限、OPG06在庫は未確認。準備込みで1時間消灯に不向き|
|[AWS Device Farm](https://aws.amazon.com/device-farm/pricing/)|初回1000デバイス分、その後従量$0.17/分の例。[既定150分](https://docs.aws.amazon.com/devicefarm/latest/developerguide/how-to-set-default-timeout-for-test-runs.html)|実機カタログ・Android 11/16・ColorOSビルドの在庫未確認。Appium/カスタム試験でもshellの特権や自然休止は保証されない|

外部2社はアカウント・プロジェクト・APK送付、ログや動画の保管条件、リージョン、削除・費用の同意が必要。利用可能な認証・承認なし。実行、登録、アップロードはなし。OPPOであることだけでOPG06同等とはみなさない。

## Windows専用機の準備（今回設定変更なし）

1. まず候補機のOSビルド・x64・RAM・空き・仮想化を確認。i7-12700H、32GB、RTX3060なら順次1台で開始。GPUを共有せずソフト描画。AC接続で吸排気を確保。Windowsの[WHPXとVT-x](https://developer.android.com/studio/run/emulator-acceleration)を使用。管理者作業は後日別承認。Android Emulatorのaccel-checkが成功するまで起動しない。
2. 第一選択は別の検証専用OSで家族データ用ドライブを接続しない。日常PC上の専用ユーザーだけでは共有領域・脆弱性からの隔離は不完全。隔離VMは共有フォルダ、ホストクリップボード、USB転送、家庭内LAN宛を遮断。[Hyper-Vの入れ子](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/enable-nested-virtualization)はIntel VT-x/EPTと対応ホスト、VM停止中の仮想化拡張公開が前提。Androidエミュレータのゲスト内加速は公式サポートを前提にできない。不可なら隔離を緩めずGitHub標準へ戻す。
3. 新規の一般ユーザーで空の使い捨て作業場所のみ使用。JDK 21、Python 3.11以上、Google公式Command-line ToolsをANDROID_HOME直下のcmdline-tools/latestへ、検証済みKotlin 2.2.21のkotlincフォルダをKOTLIN_HOMEへ。PATHは信頼できるものだけ。実行場所はソースZIP展開直下。既存端末を全て外し、ADBサーバーの共有禁止。利用条件は本人が確認。以下は後日承認後のみ。既存のbuildディレクトリを再利用しない。

```powershell
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,OSArchitecture
Get-CimInstance Win32_Processor | Select-Object Name,VirtualizationFirmwareEnabled,SecondLevelAddressTranslationExtensions
foreach ($api in 30,36) {
  python lab/windows.py install-sdk --api $api --isolated
  if ($LASTEXITCODE) { throw 'SDK' }
  python lab/windows.py check --api $api
  if ($LASTEXITCODE) { throw 'WHPX' }
  python lab/windows.py test --api $api --isolated
  if ($LASTEXITCODE) { throw 'AVD' }
}
```

windows.pyは一時AVD・一時鍵・テストAPKを用意しdevice.pyを使う。Windows実行未検証。途中停止時は当該環境のプロセスを止め、専用の作業領域ごと破棄。複数端末同時起動禁止。長時間は承認済みの専用端末で別枠、初回は5分、本試験は10→30→60分。GPU負荷、温度、空き容量と電源断リスクを確認する。

## Self-hostedとAQUOS（別途承認まで設計のみ）

- 公開ギャラリーへ家庭のrunnerを登録しない。承認後も専用非公開repo・専用グループ限定、保護した承認済みSHAの固定スクリプトだけ、外部PR・fork・pull_request_target・未審査artifact・任意文字列シェル禁止。標準ランナーで検査→承認済みハッシュ照合→手動dispatchまたは制限された起動→隔離runnerで一回だけ実行→検査済み数値だけをGitHubに出力→Workが読取。ワークフロー変更も別の審査対象。非公開repoの分数・保管課金を先に確認。
- [安全設計](https://docs.github.com/en/actions/reference/security/secure-use)。常駐管理者権限・本番secret・個人トークン・家庭ファイル・クラウド同期なし。必要なGitHub宛の送信443のみ、SDKは事前検証。受信ポート開放、RDP、共有パスワード不要。CPU4コア、RAM12GB、空き30GB以上を目安、同時1件、通常30分、長時間は別承認で最大330分、監視タイムアウト、短期ログ7日を目標。異常時はジョブ取消→runnerプロセス停止→設定画面で無効化・[削除](https://docs.github.com/en/actions/hosting-your-own-runners/managing-self-hosted-runners/removing-self-hosted-runners)→トークン失効確認→隔離領域を初期化。
- SH-RM12は[USB ADB、Android 11のペアリング式無線ADB](https://developer.android.com/tools/adb)対応可否を端末で確認。別の承認済み物理用手順に限る。信頼済みPCの鍵だけ許可し対象を1台に限定、署名・ID確認後に通常APKを新規導入。端末操作は画面から明示開始、必要なら対象指定のinput keyevent 223/224だけ。画面保護を維持し、PINは本人入力、コピーは合成のみ。消灯時間と終了遅延はアプリ内で集計。強制停止を試すなら別承認後に合成の保存確定を待ち、当該IDだけを対象。復元は端末認証で本人操作。無差別logcat取得なし。
- USB給電では自然Dozeの比較が難しい。充電あり対照と、USBを抜きADBを切断した自律試験を分ける。無線ADBもWi-Fi・操作による覚醒が交絡。ペアリングは隔離LANのみ、外部公開・常時TCP待受なし、終了後に無線デバッグ解除・鍵削除。物理端末で強制Doze、電池偽装、PIN設定、pm clear、AVDスクリプトの流用禁止。
