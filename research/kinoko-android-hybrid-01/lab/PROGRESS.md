# Android自動検証 第1次　再開台帳

draft/kinoko-android-lab-01 の research/kinoko-android-hybrid-01/lab。各段階は git show、最終照合値はPR本文を確認。上位の0.2.2資料は比較基準として保持。実測保存・本番適用・外部端末登録は禁止。

1. #235 cd0f112032879ce007d1d3f1bb71cc5ec6f241e6 の資料とコードを照合。旧Androidブランチ4本。731秒は正常、FGS開始1回、生成前に不足。停止主体は不明。次は限定CIと空AVD。外部設定を要求しない。
2a. public・標準ubuntu-24.04のみ。空AVDと合成限定、秘密不要の専用push試験を用意。actionsの実行結果とローカルTCGは追記予定。
2b. ワークフローの登録後、初回SHAのrunは照会時0。専用パスの変更で再試行。課金ランナー・既存WF変更なし。
2c. 専用push初回・再試行のrunを検出できず、対象#236の同期イベントでも確認。ローカルgit pushのdry-runは認証不可。既存の連携経由で書込み可能。
2d. PR同期run 51869649898 で両OSの公開ソース取得成功。emulatorコマンドが未配置。SDK導入後にaccel-checkを行うよう修正して再実行。
3. 電源・FGS・実測配送・反証表はPOWER-LAB。両APIでKVM利用可能、51869965537でavd保存パス不一致。パスを明示。OPPO固有の原因は未確定。次は他ロガーと比較。
