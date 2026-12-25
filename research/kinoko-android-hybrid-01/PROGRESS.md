# Android Hybrid 0.2.2　再開台帳

draft/kinoko-android-hybrid-022 の最新コミット、research/kinoko-android-hybrid-01 から再開。旧資料・検査値は7段階の更新中は版を確認。実測永続化・公開禁止。

1. #234 HEAD 841a060b3f5b92cbb0400f8ca3e96be5219d0c87 から分岐。FIELD・CAUSESに実機2事象、集計上限と公式資料を記録。実機での終了原因・Doze因果は未確定。KVMなし、accel-check 3。次は設定診断。
2. Environment、Main、両ビルドと試験IDを0.2.2用に変更。標準設定一覧のみ手動で開く。権限7のまま。旧版の設定は別IDに継承されない前提。機種固有画面は未確認。次は保持・測位の時計。
3. Lease・ScreenMonitor・RunStats・Recorder・Track更新。上限で消えた時間を分離し、電源遷移時に期限を再判定。SDK36コンパイル成功。実Dozeと電池は未検証。次は合成診断の暗号化と終了照合。
4. Checkpoint・ExitHistory・Store・Vault・Activity・サービスを接続。API36でコンパイル。暗号化した合成情報だけを2世代・7日管理、履歴をランダム値と時間で照合。OSが情報を残さない場合は不明。実端末認証未検証。次は異常注入。
5. JVM・Chromium回帰成功。Robolectric既存22件成功後に追加試験が内部プロパティ参照でコンパイル不可、公開診断での確認に直しAPI30/36計26件成功。模擬10分各+120、Doze観測、実測コピー不可を確認。Android OS上の深い休止は未確認。次は長時間・配布監査の集計。
6. RESULTS・tests/results.txtに集計。5時間相当、実時間1分、子JVM中断、世代不一致拒否と前世代復旧、構成監査、署名と別ビルド10項目一致。異常中断直前は診断だけ不明になり得る。OSでの終了照合・電力は保留。次は最終配布と記録表。
7. 別ID・試験用署名のAPKを生成。OPPO・AQUOS各20項目、360pxで10→30→60分の操作制限、集計・診断とコメント、案内ページを検証。ZIP 27項目とソース62項目を展開しCRC・SHA・一覧照合。最終HEAD・配布ハッシュはDraft PR #235本文。次は0.2.2のOPPO設定を確認して連続10分。失敗時は診断を優先。実機合否未確定、公開不可。
