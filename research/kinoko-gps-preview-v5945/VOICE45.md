# 音声入力 技術判断（2026-12-19）
|方式|判断|
|---|---|
|Web Speech API 通常の SpeechRecognition|認識処理がサーバーの場合があるので無効。|
|Web Speech API 端末内|processLocally=true と static available({langs:['ja-JP'],processLocally:true}) が available の場合だけ開始。非対応・未導入・拒否・例外なら手入力。自動言語パックダウンロードや通常認識への切替なし。|
|Android ネイティブ|createOnDeviceSpeechRecognizer/isOnDeviceRecognitionAvailable はAPI31から。Android 11（API30）にこの方式は使えない。Android 16でもサービス・言語次第。PWAから直接呼べない。将来ネイティブ案。|
|Android キーボード（Gboard等）|キーボードアプリ依存。日本語・オフライン機能の提供条件は端末/バージョンに依存。PWAは処理先を保証できないので自動的に音声入力を起動しない。完全オフラインで本人が設定した通常入力のみ。|
|WASMモデル|モデル配布・容量・発熱・日本語精度・ライセンス課題。Android 11優先のため今は保留。|
仕様根拠：
- https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition
- https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition/processLocally
- https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition/available_static
- https://developer.android.com/reference/android/speech/SpeechRecognizer
- https://support.google.com/gboard/answer/17468539?hl=ja
- https://web.dev/articles/manifest-updates
Web APIは限定提供・実験的で、Chrome/EdgeのAndroid 11/16やPWAで日本語が利用できる保証はない。実機未検証。ブラウザの利用可能性申告を前提としておりOS内部通信は監査できない。端末内利用可能と確認できなければ録音を開始しない。
実装：利用者の発見入力方式選択＋発見ボタン、または個別音声ボタン。結果はテキスト欄へ追加するだけ。キャンセル時は結果無効化、入力済み内容を残す。マイク権限はブラウザが管理。録音ファイル、MediaRecorder、送信API、外部音声APIなし。設定の選択はメモリ内だけ（再起動時キーボード）。
ロック猶予：PWAはアプリ切替・画面消灯の確実な識別ができず、バックグラウンド停止やプロセス凍結があるため今回は実装しない。即時非表示ロック＋5分無操作を維持。

追加の仕様上の重要点：MDNの available() 説明（2026-12-19確認）では、サイトが install() を実行するまで、端末に言語パックがあっても downloadable と返すブラウザがある。今回の試作は許可前の追加外部通信を避けるため install() 自体を呼ばず、安全側に倒す。そのため初回環境では実装済み認識UIが手入力フォールバックになる可能性が高い。次工程では実機で対応を確認し、必要ならユーザーが自宅Wi-Fiで明示承認する言語パック準備を独立実装する。
