# 601秒と540秒を分けて読む

0.2.1の Lease.retire は各取得について経過を0〜300000msに切り詰めて合計し、表示で秒未満を切り捨てる。取得が2回で最初240秒、次361秒なら240+300=540秒。表示の丸めだけで61秒は消えない。最終状態が解放済みでも過去の有効時間を証明しない。旧失効は確認時に isHeld が偽だった回数。途中の無効化やCPU休止の回数ではない。

例として次のような系列が両立する。240秒に更新、以後361秒の間に289.141秒休止すると稼働時計の増分は71.859秒。AOSPの時間指定取得はHandlerで解放を予約するため、300秒の稼働期限にまだ達せず、復帰時に保持表示のまま解放できる。定期監視の次の更新自体も遅れる。これは集計の再現例で、端末上の時系列の復元ではない。Doze中のロック無視、OEM制御、更新遅延、イベント通知の遅延、メインスレッド混雑も区別する。elapsedRealtime−uptimeMillis の増分は深い休止の推定。画面OFF、非対話、Doze、Activity非表示は同義ではない。

## OS要件と選択

- 11は画面から明示起動。実測だけlocation型、正確な位置と端末位置ONを必須とする。12以降は背景からの新規開始に制約。13以降は通知許可も本アプリの開始条件。14以降は型別権限と使用中権限の起動時検査に注意。合成は位置を用いずAPI 30〜33で型0、34以降は用途記載のspecialUse。Play審査未実施。15のdataSync等の時間枠、16のジョブ割当は今回の直接測位に稼働保証を与えない。
- App Standbyの非使用判定と端末のDozeは別。FGSでもDozeやメーカーの停止を防ぐ保証なし。Androidの除外対象はDozeでも部分ロックを使えるが制限が全廃されない。標準設定一覧のみ案内。直接除外要求は主要機能への支障・配布ポリシーの検討が必要で、現状は実測で必要性未立証。自動変更、アラーム、再起動なし。OPPOのアプリ別設定と標準除外の同一性は不明。
- Activity再生成、Web描画プロセス再生成では同じサービスから再送できる。サービス終了だけではアプリプロセス終了記録は出ない。旧プロセスの一時カウンタは再起動で失われる。終了情報なしで低メモリ、例外、OS停止等を断定しない。

## 調査資料　2026-12-26

[Doze・除外条件](https://developer.android.com/training/monitoring-device-state/doze-standby) ／ [Handler](https://developer.android.com/reference/android/os/Handler) ／ [AOSP PowerManager.java の acquire(long)](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/os/PowerManager.java) ／ [WakeLock](https://developer.android.com/reference/android/os/PowerManager.WakeLock) ／ [PowerManager](https://developer.android.com/reference/android/os/PowerManager) ／ [設定](https://developer.android.com/reference/android/provider/Settings) ／ [FGS変更](https://developer.android.com/develop/background-work/services/fgs/changes) ／ [FGS種別](https://developer.android.com/develop/background-work/services/fgs/service-types) ／ [OPPO公式・旧ColorOS設定例](https://support.oppo.com/sa-en/answer/?aid=2020322)。OPPOの参照はA5の実装の証明には使えない。
