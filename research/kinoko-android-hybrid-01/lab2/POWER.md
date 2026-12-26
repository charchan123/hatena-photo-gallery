# 消灯時に何が止まるか

Android 16 のリリースタグ android-16.0.0_r1 を確認した。基準のAOSP、仮想端末の実行イメージ、メーカーのビルドは異なる。

- [構成既定値](https://github.com/aosp-mirror/platform_frameworks_base/blob/android-16.0.0_r1/core/res/res/values/config.xml#L6973) は対応なし・初期無効・非対話5000ms。オーバーレイ次第で違い得る。5秒で全端末が発動するわけではない。
- [LowPowerStandbyController](https://github.com/aosp-mirror/platform_frameworks_base/blob/android-16.0.0_r1/services/core/java/com/android/server/power/LowPowerStandbyController.java#L599) は有効設定、非対話、経過時間、メンテナンス条件を判定する。強制有効も別にある。深いDoze入りだけから発動を推定できない。blob 421471e2eeec1421f769a8f911d050cb224085fc。
- [PowerManagerService](https://github.com/aosp-mirror/platform_frameworks_base/blob/android-16.0.0_r1/services/core/java/com/android/server/power/PowerManagerService.java#L4409) は通常idle時のappIdと一時許可、プロセス重要度と、待機節電時のUID許可・BOUND_TOP境界を別判定する。FGSや通常の電池除外だけでは待機節電を回避できるとは限らない。blob bef505867a14a761791aab7a04a7849766bd794f。
- [PowerManager](https://developer.android.com/reference/android/os/PowerManager) のAPI 33以上で有効設定、34以上で適用除外を参照できる。isExemptFromLowPowerStandby は機能自体が無効でもtrue。表示する「同除外 はい」は必ず設定と組み合わせる。一般アプリには作動履歴や個別ロックの実効時間が見えない。isHeld はアプリの保持状態。setStateListenerの通知は配信時刻であり、交換後の世代もある。0回は未観測。
- [通常のDoze](https://developer.android.com/training/monitoring-device-state/doze-standby) と[OPPOの背景許可](https://support.oppo.com/en/answer/?aid=2167255) は別の設定。OPPO A5 5Gの該当ビルドの導入状況・実効化条件の公開根拠は見つからない。設定を変更させる根拠にはしない。
- 仮想機では消灯時の現在のPARTIAL_WAKE_LOCK行だけを抽出する。listed は一覧にあり無効表記なし、disabled は無効表記あり、absent は一覧上なし。dumpsysの形式が読めなければunknown。低電力待機の対応・有効・作動は別の値。状態を読み取れない場合は無効扱いにしない。

## OPPOの731秒の見直し

|候補|確信度|証拠と反証・切り分け|
|---|---|---|
|生成前の処理停止|高|予定146に対し生成61、受信61、Web差0。生成後の転送だけでは85点の差を説明できない|
|CPU休止|高い推定|経過と稼働の差422.208秒、更新区間だけでも422.199秒。単なる画面処理遅延ではこの差を説明しにくい|
|更新期限切れが単独原因|低い|486.556秒の間の稼働時計は64.357秒。Handlerの解放予約が稼働300秒に到達していない可能性。遅れは休止の結果でも説明できる|
|通常Dozeだけ|弱い|観測あり。一方、標準除外あり・FGS継続のため個別要求の無効化証拠が不足|
|Low Power Standby、メーカー独自制御|未判定|OS実装上は候補。該当ビルドの対応、作動、当時のUID判定が不明。仮想機の成功で棄却できない|
|プロセス終了、表示だけの脱落|低い|開始1回・発見維持・受信数と生成数一致。別の異常終了試験の結果はこの日の停止理由にならない|
|実GNSS停止|未確認|当該試験は合成。受信した遅着を保持する改良は、生成・測位自体が止まった時間を復元しない|

5秒ごとに起こすアラーム、期限なしロック、メーカー設定の自動変更は採用しない。ロック更新を短くしても、更新処理の前にCPU休止が始まれば動けない。合成の時間基準を補正しても休止中の点は作らない。実測でセンサーの連続性があるかは、将来の別承認の物理試験で測位時刻差と配送遅延を並べて確認する。
