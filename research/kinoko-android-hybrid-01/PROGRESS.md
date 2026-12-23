# Hybrid 0.2 作業台帳

draft/kinoko-android-hybrid-02 の最新コミットを取得し、継承した research/kinoko-android-hybrid-01 で作業。各工程の変更全件は git show --name-status で確認。再開時はこの末尾から。旧版は #232 の 7003039676311471d36eb6df3a22f5567fcfe5a8 に固定。実GPS永続化、公開、マージは禁止。

1. #232 のコード・設計・既存検証・旧署名を照合。CAUSES.md と tests/ClockRegression.kt を追加。旧版で13点13区間・0mの異常を再現（期待通り失敗）。端末での初回許可と通知遅延は未確定。次は時刻と精度表示を修正し同じ試験を実行。
