# 画面消灯試験の切り分け

## 0.2の観察とコード

FIELD.md の観察値では約300秒で8点・区間+3。復元時の102点一致と地図の描画成功は別試験。画面が同じ状態で戻っただけではサービス稼働を証明できない。ColorOSの設定は変更されていない。

0.2のRecorderはSTART_NOT_STICKYの前面サービス。合成はメインLooperのHandler.postDelayedで約1秒ごとにage、sampleを呼ぶ。合成点は前回から探索経過で5秒以上のときだけ1件生成。Handlerは深いスリープを除くuptimeMillisが基準。探索のelapsedRealtimeはスリープを含む。実行できなかった区間で時計だけ進む構造。0.1で起きていた時計基準の混同は0.2で修正され、合成の鮮度比較は休止を除く探索経過同士、実測は起動経過同士。WakeLockはなかった。通知付きFGSはCPUの連続稼働を保証しない。Coroutine・常時ポーリングへの置換だけではサスペンドに対応できない。

別要因としてメインスレッドの遅延がある。保存時にイベント列をコピーする処理は同じスレッド。暗号化・書込と地図ファイル読出しは別の単一ワーカーを共有。書込待ちの間に定期保存を見送るが、合成生成自体を待たせる制御ではない。WebViewが非表示の間は画面列を捨て、再同期は300点ずつ。描画の遅れとネイティブ側での点の欠落は別に判定する。

## 仮説と次の観測

|候補|診断の見方|
|---|---|
|CPUサスペンド|消灯中の経過とuptimeの差が大きく、監視の最大間隔も伸び、生成が不足。差は端末全体の推定でアプリ停止時間の直接測定ではない|
|メイン処理の停滞・OSやメーカー制御|uptimeとの差は小さいのに監視間隔が伸びる。保存遅延や設定差も比較。ColorOS固有と断定しない|
|実測プロバイダ・権限|監視は動くが実測受信が増えない。実測コールバックはOS依存で、合成の5秒タイマーとは独立|
|採用処理|受信だけ増えて採用は増えない。精度・飛び・時刻等の除外内訳を確認。異常試験の無信号は生成・受信なし|
|画面同期|ネイティブ有効点に対しWeb応答点が少ない。復帰直後の再送中は待ち、再読込後に再比較|
|サービス終了|通知消失と待機画面、保存分だけ復元可能。自動再始動なし。プロセス外に診断を保存しないため、終了理由が分からないことがある|

## 参照した資料（2026-12-24）

- [Handler](https://developer.android.com/reference/android/os/Handler#postDelayed(java.lang.Runnable,long)) ／ [SystemClock](https://developer.android.com/reference/android/os/SystemClock) ／ [画面の非対話状態](https://developer.android.com/reference/android/content/Intent#ACTION_SCREEN_OFF)
- [DozeとApp Standby](https://developer.android.com/training/monitoring-device-state/doze-standby) ／ [WakeLockの扱い](https://developer.android.com/develop/background-work/background-tasks/awake/wakelock/best-practices) ／ [タイムアウト](https://developer.android.com/reference/android/os/PowerManager.WakeLock)
- [FGSの用途と種別](https://developer.android.com/develop/background-work/services/fgs/service-types) ／ [通知チャンネル](https://developer.android.com/develop/ui/views/notifications/channels) ／ [画面の保護](https://developer.android.com/security/fraud-prevention/activities)
- [OPPO公式・アプリ別の管理例](https://www.oppo.com/content/dam/oppo/jp/mkt/accessories/watch-free/other/oppo_watch_free_user_guide.pdf#page=7) は他製品向けの旧例。現行A5の項目名・制御内容や本件への関与を証明するものではない。

## 遅延の再現

0.2のTrackに毎秒の監視を175秒与え、次の5分は5,10,100,105,195,200,295,300秒の8回だけ監視を実行。tests/SleepBaseline.kt の結果は36→44点、1→4区間、距離+19.55m。点と区間の症状は再現できた。遅延時刻を意図的に選んだ試験で、実機の+31mとは異なる。実機の原因を特定した試験ではない。復帰時の一括生成は禁止。新版も処理が実際に止まれば同様に欠測を残す。
