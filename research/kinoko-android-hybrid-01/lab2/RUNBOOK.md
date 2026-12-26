# 第2次　再現と中断後の回収

## 安全な入口

- 公開リポジトリ charchan123/hatena-photo-gallery の [Draft #237](https://github.com/charchan123/hatena-photo-gallery/pull/237) のみ。#236、main、gh-pages は更新しない。第1次の lab/ 内の記録は過去版。新しい試験は lab2/ を優先。既存Windows手順は維持し、検証用別APKの名前を更新、短時間試験に限定した。Windows上では未実行。
- 利用直前に[標準ランナーの費用](https://docs.github.com/en/actions/concepts/billing-and-usage)と[上限](https://docs.github.com/en/actions/reference/limits)・公開状態を確認。今回は公開・標準 ubuntu-24.04 (GitHub-hosted) で従量分の追加購入なし。1ジョブ6時間上限、今回の専用設定345分、端末試験コマンド19900秒。2 OS並列。課金設定、契約、Actions権限、self-hosted runner は変更しない。大型ランナーへの切替禁止。
- GITHUB_TOKENをスクリプトに渡さず公開Gitを取得。APKに署名する一時鍵とPINは使い捨て。使い捨ての空AVDだけにテスト用APKと配布相当APKを入れる。物理端末や個人AVDに実行しない。試験は一時ロック設定、画面、テストGPS、電源状態、試験記録の削除、鍵消失、再起動等を含む。

## まず照合する

1. PRの最新head、Draft、base、マージ状態と既存Actionsを確認。PROGRESS.md と RESULTS.md のSHA・Run IDで当該試験を検索。完了前はログが404でも失敗とは限らない。ジョブが進行中なら重複起動せず待つ。headが進んでも試験対象SHAを変えない。
2. 各runの jobs を取得。ジョブごとにAPIと結論、実際にSDK・AVDが動いたステップがあることを確認。終了ログを標準入力へ直接渡す。python lab2/collect.py HEAD_SHA RUN番号 JOB番号 30 success の形式。30または36、successの箇所は実際の結論。合成数値のみを出力し、SHA不一致や未知の項目は拒否。生ログ、PIN、環境情報、端末ダンプは保存しない。出力を目視監査してから公開する。第1次形式の5分だけは lab/review.py と元のジョブ結論を照合。
3. 緑色のスキップ、観測なし、不完全な試験は合格に数えない。失敗は当該stageまでの結果だけ回収し、原因を修正して対象だけ再試験する。自動再実行ループなし。過去のジョブを再実行しても新しいコードは試せない。

## 層別に実行する

展開したプロジェクト直下でJDK21、Kotlin 2.2.21、Android SDK 36、Build Tools 36.0.0、Python 3.11以上を使用。KOTLIN_HOME、ANDROID_HOME、BUILD_TOOLS、PLATFORM_JAR を設定。ソースZIPのみからの再実行では SUBJECT に実行対象のGit SHAを指定。APKの再構築はソースの外にある試験専用キーストアを TRIAL_KEYSTORE、パスワードファイルを TRIAL_PASS_FILE に設定し python build_apk.py。署名は毎回違う。新しい配布版には別IDを用意する。

|層|手順|範囲|
|---|---|---|
|1|python lab2/check.py unit cut replay|JVM上の人工時計・保存・異常系。cutはコンパイル用コピーだけに終了点を挿入する|
|2|最初に python tests/framework.py --download でハッシュ確認付き依存導入。次に python lab2/check.py framework|Robolectric API30/36。OSの電源制御は対象外|
|補助|PlaywrightとChromiumを用意して python lab2/check.py unit panel audit|ブラウザ、数値転送、署名、権限。CHROMIUM で実行ファイルを指定。出力は build/lab2 配下|
|3|専用PRに short、idle または stress |Android OS上の短時間の標準位置API・サービス・WebView・認証後復元。idle は独立Doze比較、stress は強制停止などを追加|
|4|専用PRに five / api / ten / half / both / hour / three / fiveHours|順に5分・5分後の遅着API・10分・30分・10→30分・1時間・3時間・5時間。extended は独立Doze比較後の1時間。実時間で待機|
|5|今回は実行しない|物理CPUの休止、ColorOS、AQUOS、実GNSS、発熱・電池、LUMIX併用|

専用ワークフロー .github/workflows/kinoko-lab02.yml は #237 の同一repo・専用head/base・第2次の題名・synchronizeに限定。明示的に lab2/request の1行を例えば「hour 002」に変更し、差分を確認した1コミットだけを対象ブランチへ反映。第1語がプラン、第2語は試行ID。latest commitの差分にこのファイルが無ければAVD手順を飛ばす。資料のみのコミットには [skip ci]。スケジュールなし。並行中のジョブには手を加えない。5時間は残り枠と起動所要時間を確認し、単独で行う。

## 数字の読み方

- timedStart はホストからの命令、timedEnd は終了確認、verify は解錠後の照合。utc はホストUTC。実測窓は端末の非対話＋表示OFF観測を含み、終了予定瞬間を含まない。分数×12が予定点数。window が窓内の実点数、points と seconds は消灯待ちを含む全体。消灯時間 offMs は秒表示からの換算、超過 overMs はミリ秒。maxGap は実測点間、missing は7.5秒超の間隔から通常周期を差し引いた推定。区間数・距離・保存は全体。再同期差は復元時のネイティブ件数とWeb受領件数の差。消灯時はWebViewから経路を外す設計。
- cpuMs はプロセスの累積CPU時間、pssKiB は終了時のPSS標本。電池消費・全期間ピークではない。idle は観測有無、standby は設定ONの検出のみ。API30のfalseは非対応。enable/disable は現在世代の通知回数、lateMs は更新期超過最大。active_lock はその時点のOS表記の有無。
- providerHistory の値は受信、採用、20秒超、最後180秒分、最後60秒分、区間、古い間の現在地抑制、終端の現在地、距離m、最大遅延ms。人工的に時刻をずらした個別送信であり、GNSSバッチ機能の証明にはならない。
- recovery は直前と復元の順に有効時間ms、点、発見、区間、距離m。直前には最後の保存点数も追加。delta は最初の3項目の差。負の時間差は停止処理中に最終保存が進んだ場合を含む。exit はAndroid履歴で対応付いた場合だけ。OSメモリ不足の強制回収は別。

## 第2次で追加した複合試験

- mixed は新規の空AVDで位置情報型サービスを30分間運転する。5秒ごとにリアルタイムで生成した架空点のうち40〜75番と120〜239番を送信側RAMに置き、各ブロック最後の点を作ってから25ms間隔で個別に送信する。測位の作成が1秒以上遅れたら打ち切り。位置APIの処理は実時間、時刻や点数の後付けはしない。設定画面へ移り、途中で消灯し、終盤に点灯してナビへ戻す。
- mixed の値は経過ms、受信、採用、20秒超、区間、距離m、最大遅延ms、待機中2標本の大きい方の未解消ms、受信後の未解消ms、画面非表示かつ対話中の入力数、非表示かつ非対話の入力数、古い現在地の抑制成功回数、再開成功回数。mixedSample は60秒間隔25標本。画面とFGS、結果を別に確認する。設定アプリが前面であることは初回の標本。物理CPU、カメラ連携、GNSS測位ではない。
- fiveHours では5時間の試験内に3時間の途中観測を加えた。途中で終了・復元はしない。intermediate の値は窓開始からの観測時刻ms、最初の180分間の点数、区間数、発見数、欠測ms、保存成功、失敗、同サービス継続、窓内最大間隔ms。3時間ちょうどでの終了・暗号化復元を調べるには three を使う。180分・300分は初回以降のホスト標本を5分間隔にし、ログ量を抑える。
- 有効な時間窓は python lab2/summary.py で再集計する。試験の前提を満たせず計測値が空になった試行は該当runのJSONに残し、点数0として扱わない。個々の判定、ジョブ全体、比較条件の成立は区別する。
