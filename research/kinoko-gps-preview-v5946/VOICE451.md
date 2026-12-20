# 端末内日本語音声：調査・診断（2026-12-19）
## OPPO報告と判断
4.5の実機報告は独自音声1/9成功（残りは未確認/未成功混在）。他59/59成功。標準キーボードでは完全オフライン日本語入力成功。端末全体の非対応ではない。Web Speech APIの端末内日本語能力・ブラウザの実バージョン・言語パック・ポリシー・マイク権限のどれが原因か、現在の情報だけでは特定不能。Android 11/16のOS番号からWeb Speechの可否を決めない。
## 公式資料と採用判断
- Chrome 139 release notes: https://developer.chrome.com/release-notes/139?hl=ja , https://developer.chrome.com/blog/new-in-chrome-139 — 端末内認識API追加。Android/日本語/個別端末の動作保証ではない。
- MDN https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition/processLocally — 規定値false、端末内を必ずtrueにする。APIの存在だけでは不十分。
- https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition/available_static — ja-JP・processLocally:trueで照会。available / downloadable / downloading / unavailable。downloadableは事前準備が必要な状態で、必ずしも端末内パック未格納を意味しない。未認識値は不明扱い。
- https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition/install_static — ブラウザ公式のパック準備機能。準備通信は音声認識通信とは別。探索前に利用者のWi-Fi確認・同意がある場合だけ実行。可否を再照会し、失敗時は手入力。
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Permissions-Policy/on-device-speech-recognition — ポリシー制約、既定許可リストself。ページ/ブラウザで制限され得る。マイク権限の状態が取得できる場合だけ補足。拒否は区別し、原因不明を断定しない。
- Android IMEはWeb Speechとは別経路。https://developer.android.com/develop/ui/views/touch-and-input/keyboard-input/visibility — 入力フォーカスとIME表示はOS/ブラウザ依存。Webから標準IMEのマイクを直接始動する標準APIは確認できない。PWAは入力欄フォーカスと手順案内のみ。OSの通信/処理はアプリで保証不可、通信OFFで利用。
## 実装・プライバシー
APIとprocessLocallyを確認→availableがavailableの場合に限り、インスタンスのprocessLocally=trueが読めることを確認し、ユーザーのマイク押下に応じ開始。既存認識の中止、画面離脱/非表示時の停止、結果の原文はダイアログのメモリのみ。認識音声自体を保存しない。通信認識への切替なし。設定保存は keyboard/voice のみ。観察内容は合成記録の既存暗号化保存以外に永続化しない。ブラウザ実装が条件どおり処理するかは実機で要検証。
## 次の実機検証
同じChromeプロファイルでPWAと通常タブの「探索設定→確認」を比較（同時に開かず、先にロックして閉じる）。ブラウザの版、準備可否、権限状態、通信OFFでの結果を記録。パック操作が表示された場合だけWi-Fiで明示準備。標準キーボード側は別に通信OFFで確認。実際の音声はユーザーによる非機密の合成例のみ。アプリ側のローカルAPIが未対応ならこれ以上無理に使わない。PWAと通常画面/Android 11/16の差は未確定。実際のレコーディング、パック取得、OS通信の確認は今回未実施。端末内処理を保証できない環境では手入力を推奨。
