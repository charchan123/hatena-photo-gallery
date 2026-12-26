# 眠ったのは何か　技術調査と反証計画

2026-12-26確認。対象はOPG06 Android 16、比較はSH-RM12 Android 11。ColorOSビルド番号不明。OBSERVATION.mdの入力値は利用者の観測。AOSP main/masterは比較用の実装例であり、OPPOの出荷バイナリではない。

## 時計と電源は別々に読む

- [時計](https://developer.android.com/reference/android/os/SystemClock) のelapsedRealtimeは深いスリープ込み、uptimeMillisは除く。UTCは変更され得る。Recorder.pulseは[Handler](https://developer.android.com/reference/android/os/Handler)で稼働時間の遅延を待ち、Track.sampleは有効経過時間で1回分だけ進む。非対話中のイベントでも期限到達時に再評価。Executorの相対待機やcoroutine delay（MainはHandler系）に移してもサスペンド中の実行保証は得られない。[AlarmManager](https://developer.android.com/reference/android/app/AlarmManager)の起床型はDoze制限・割当・正確なアラームの許可条件があり、[WorkManager](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work)の周期最短は15分で遅延可能。5秒周期の代替にはしない。[Executor](https://developer.android.com/reference/java/util/concurrent/ScheduledExecutorService)で復帰後に連続実行しても実測値は戻らない。
- [DozeとStandby](https://developer.android.com/training/monitoring-device-state/doze-standby) は端末のアイドルとアプリ利用状況による制約を分ける。FGSは重要度・使用中の扱いに役立つ。CPUを起こす仕組みは別。標準の部分除外ならDoze中にもpartial lock使用が想定される。端末のidle観測だけでは当アプリへの無効化を説明しきれない。
- [PowerManagerService](https://android.googlesource.com/platform/frameworks/base/+/master/services/core/java/com/android/server/power/PowerManagerService.java) のsetWakeLockDisabledStateLocked付近。cached制限、device idleのappIdリストと状態、Low Power StandbyのUIDリストは別の条件。後者では非対話時にFGSでも影響し得る。[API](https://developer.android.com/reference/android/os/PowerManager) のisLowPowerStandbyEnabled (33+) は機能設定、isExemptFromLowPowerStandby (34+) は適用対象の手掛かり。どちらも当時作動した証明ではない。通常の省電力・標準除外・ColorOS背景許可のどれとも同一視しない。OPG06での搭載・作動は未確認。
- [PowerManager.WakeLock](https://android.googlesource.com/platform/frameworks/base/+/master/core/java/android/os/PowerManager.java) のacquire(timeout)はmReleaserをHandlerへpostDelayed。300秒は稼働時計基準の解放予約。2本目の64.357秒なら、経過486.556秒でも解放処理前でisHeld=trueと両立する。Leaseは経過240秒を過ぎた**次の観測時**に新規取得後に旧要求を解放。稼働64秒で既に更新しても、その前に眠れば止まる。区間末で更新し125ms後に解放した形で、遅れは結果でも説明できる。
- [Notifier](https://android.googlesource.com/platform/frameworks/base/+/master/services/core/java/com/android/server/power/Notifier.java) の取得・解放通知。setStateListener (33+)の配送先もmainExecutor。旧Leaseは現tokenのみ数え、交換後の旧通知を捨てる。取得3に対するtrue3とfalse1からOSの停止回数・時刻・主体は識別不能。配信時刻と世代、端末の深い/軽いidle、ロック解放操作の順で比較する。無効化の通知を受けても時計差と独立に時間一致を確認するまで原因認定しない。

## 実測系

[FGS変更履歴](https://developer.android.com/develop/background-work/services/fgs/changes)・[location型](https://developer.android.com/develop/background-work/services/fgs/service-types)・[16 CDD §8.3](https://source.android.com/docs/compatibility/16/android-16-cdd)。CDDは互換要件であり毎5秒の保証ではない。

|API|影響|
|---|---|
|30|位置FGSの型・使用中許可を守り、画面から開始。背景起動時の位置アクセス制約。ExitInfo導入|
|31–32|背景からのFGS開始原則制限、概算のみ許可を区別。位置リスト配送あり|
|33|通知許可、タスクマネージャ停止、WakeLock状態通知追加。アプリは通知拒否時開始しない|
|34|型と型別権限、使用中許可の開始時検査。合成specialUseとlocationを分離|
|35|dataSyncとmediaProcessingの時間上限をlocationに一般化しない。起動時の制限も考慮し再起動しない|
|36|FGS併用ジョブにも割当。直接のGPS購読とJobSchedulerを分離|

Recorder.listenの[LocationManager](https://developer.android.com/reference/android/location/LocationManager) GPS_PROVIDERは5秒・0m要求。オフラインでも衛星を受信できるが初回捕捉や屋内・樹林の遮蔽に注意。[AOSP配送処理](https://android.googlesource.com/platform/frameworks/base/+/master/services/core/java/com/android/server/location/provider/LocationProviderManager.java) の期限付きロックはコールバック配送用で、測位間のCPU連続稼働を保証しない。[LocationListener](https://developer.android.com/reference/android/location/LocationListener)のリスト既定処理は各点へ分解。[FLP](https://developers.google.com/android/reference/com/google/android/gms/location/LocationRequest)は遅延・バッチ設定が可能だが順序、Google依存、オフライン条件の再評価が必要。今回は標準APIを維持する。

Track.liveは測位elapsedと受信elapsedを分け、開始前・逆順・重複、未来、20秒超遅延を拒否。従って遅着バッチで測位済みの前半が捨てられる可能性がある。更新履歴と現在地をRAM内で分け、履歴は同一セッション・昇順・精度検査済みに限定、最新表示は鮮度優先とする比較を勧める。実測用の連続ロックは配送欠損の証拠が得られるまで追加しない。終了でRAM消失。バックアップ・外部コピー・補間なし。

## 仮説別に何を変えるか

|順位・確度|整合する証拠・留保|再現と反証|候補と副作用|
|---|---|---|---|
|確定・合成生成段階の不足|生成受信一致、件数は個々の一致までは示さない|同じTrackで観測を飛ばす、入力増でWebだけ不足なら別障害|観測窓を明記、穴を残す|
|強い・サスペンド|2本目の時計差422199ms、main混雑だけでは稼働時計は止まらない|二時計＋世代通知、同じ空白で時計差なしなら混雑へ|OS配送を先に測る。実GPSは別試験|
|有力な候補群・OS無効化、独自制御|false1、深いidle。標準除外ありは通常Doze単独説に不利|AVDで除外有無＋要求状態、LPS無効ならLPS説を下げる。OEMは物理比較のみ|状態採取、設定強要なし。端末差あり|
|低下・更新切れ単独説|超過は大きいがisHeldかつ稼働300秒未満|同じ休止窓に更新周期だけ変更。最初の無効化が更新前なら更新失敗を主因にしない|短縮は交換コスト増、延長は異常保持増、無期限は漏れ危険|
|低下・プロセス終了、保存待ち、表示脱落|開始1、発見維持、保存待ち最大112ms、Web差0。過去の別試験は未確定|force-stopでExitInfoと保存世代を照合、再同期|明示復元。末尾未保存分の消失|
|未判定・実GPS停止|位置OFFのため観測なし|同じFGS条件でエミュレータ入力、次に屋外。測位時計連続なら配送側を疑う|バッチ許容は古い現在地表示のリスク|

[OPPOサポート](https://support.oppo.com/en/answer/?aid=2167255)・[中国開発者投稿](https://open.oppomobile.com/bbs/forum.php?mod=viewthread&tid=4788)（2021年、異なる終了報告）・[DKMA](https://dontkillmyapp.com/oppo)（旧機種含む）・[Stack Overflow](https://stackoverflow.com/questions/54051043/keep-foregroundservice-alive-when-in-doze-mode)・[GitHub Discussions](https://github.com/Ikolvi/Tracelet/discussions/225)は手掛かり。[Google Issue 37066444](https://issuetracker.google.com/issues/37066444)は本文詳細取得不可。OPG06固有の内部条件や16用修正の裏付けは得られず。背景許可変更と標準除外の因果は断定しない。
