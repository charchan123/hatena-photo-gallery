# 自動検証結果 4.5.1（2026-12-19 JST）
最終build d920ba5cd9d73a8037834d78。デスクトップ Chrome for Testing 151.0.7922.34 headless shell + Playwright、Node.js。実際の旧版配布ZIPを展開・配信、同一オリジンに段階更新。実機ではない。Android 11/16風UA及びタッチ・画面寸法を使用。4.5.1のAndroid実機未検証。実GPS/実マイク/実写真/実観察データ未使用。外部要求は試験で監視しブロック。音声API、容量不足、休止・可視性は部分的に模擬。言語パックの実取得なし。全7スクリプト48 PASSグループ、コードの再生・回帰確認。個別アサーションの件数ではない。

## 主要受入結果
- 4.5で作った地図3件、暗号履歴4件（5h1）、全項目復号・暗号文・地図タイルSHA一致。更新失敗と正常更新を確認。実OPPOの記録には触れていない。
- 固定ヘッダー9サイズ（320×568、360×640、390×844、390×690、768×1024、1280×800、844×390、568×320、390×350）。最後はソフトキーボード相当の縮小ビューポートで、実IMEではない。4運用ダイアログ×9サイズ、発見登録×9、詳細系4は小型画面で確認。確認ダイアログは明示選択を維持。
- 32地域の実保存/33拒否（合成共有小タイル、固有1,897,790 bytes、追加29地域1.39秒）。地図256MiB満杯実測なし。30履歴/31拒否、5h×3＋短時間27件、暗号文12,699,937 bytes、25件追加22.46秒（デスクトップ・操作込み、試験時間）。Android性能/電池/メモリ未測定。1/3/5h別試験で5h暗号文4,602,815 bytes（約4.39MiB）。32MiB上限全体の物理書き込み試験なし。
- 容量不足の見積もり拒否、実トランザクション例外の注入、CAS競合/中断/改ざん/旧記録保護/実GPS保存拒否を検証。容量と件数の上限は双方適用。
- ブラウザ再起動＋配信停止＋オフラインで復元。合成GPS、地図、履歴・経路再生、暗号化索引、音声設定のみ保存。外部通信/JS例外なし。
- スクリーンは実ブラウザの合成データ表示を12枚収録。縦/横/PCを目視確認。音声設定スクリーン専用 capture_settings451.py は追加の表示確認。
- OPPO 4.5ユーザー報告60/68は今回とは別。4.5.1実機・実IME・パック取得・マイク権限・端末内認識・Androidでの保存容量/長期保持・連続実時間の探索は未検証。独自音声の根因は未確定。
- GitHub Actionsは最終HEAD確定後に別途確認（CI結果をこのローカル試験で代用しない）。

## 実行ログ（機密値を含まないPASS行）

### test_preview451.py --baseline <4.5> — 8 PASS

- PASS actual 4.5 baseline 3 maps + 4 histories including 5h, failed update retained byte-identical encrypted rows and map hashes
- PASS actual 4.5→4.5.1 SW update: full encrypted envelope + map hashes + every decrypted field match, old passphrase and manifest unchanged
- PASS common header 4 operational dialogs × 9 viewports + 4 detail dialogs; no horizontal overflow, close reachable after scrolling
- PASS advisory vault quota shortage refused addition; prior encrypted envelope unchanged and unsaved draft retained
- PASS voice mock available / explicit install / denial / no speech / cancel / downloadable/downloading/unavailable/unsupported / raw fallback split & confirmation / snapshot position/time / no automatic recording; 9 editor viewports
- PASS 32 actual map regions incl 8/9/30, shared small tiles; 33rd refused; page list + fixed close. unique tile bytes=1897790 elapsed_s=1.39
- PASS 30 encrypted histories, 15/16/30 accepted, 31 refused unchanged; three complete 5h; pagination/search/seek/lock; ciphertext_bytes=12699937 elapsed_s=22.46
- PASS full Chromium restart & loopback server stopped, offline, maps and history fingerprints unchanged, preference retained; no JS errors/unexpected external requests

### test_vault.py --baseline <4.3> — 13 PASS

- PASS actual 4.3 app produced encrypted synthetic record
- PASS same-origin PWA update; migration wrong key rejected, verified ALL fields, idempotent and old ciphertext unchanged
- PASS three independent encrypted histories; previous ciphertext unchanged; unique nonces; no plaintext index/storage content
- PASS search, seek, paused time, missing fix, discovery highlight, altitude/distance synchronization, 1/2/5/10x, immutable source, responsive screens
- PASS explicit lock during replay removes decrypted UI and stops playback
- PASS offline after browser process restart and PC server shutdown; all three records restored; wrong passphrase blocked
- PASS record / index tamper and unknown format fail closed; healthy individual record remains readable
- PASS quota and interrupted add transaction protect all saved histories and unsaved draft
- PASS interrupted deletion and stale CAS (second IDB connection) protect existing records
- PASS mock real GPS and forged visible mode cannot persist
- PASS pagehide locks playback; confirmed per-record deletion; old encrypted data retained; old plaintext never auto-imported
- PASS five-minute inactivity callback mocked and verified; no search text retained
- PASS zero page JS errors and unexpected external requests

### test_maps.py --baseline <4.3> — 9 PASS

- PASS MBTiles conversion / TMS inversion / 75 SHA / original unchanged
- PASS real 4.3 baseline -> 4.5.1 shell update（旧試験のログ表記だけ修正） at same origin
- PASS 6 layout widths/orientations (desktop Chromium)
- PASS region limits / simulated quota shortage / pause / offline resume after server stop / 88 tiles
- PASS multiple regions / dedup / rename / shared deletion / cancel staged update / atomic replacement
- PASS corrupt/missing tile audit & repair / local offline rendering / heading / observation pin / graph / return / pan / pinch / bounds / forged synthetic point rejected
- PASS mock imported raster / consent / corrupt-file retry / mock GPS overlay / no real-data persistence
- PASS persistent map after full Chromium process restart / offline / no PC server
- PASS shell update preserves maps AND encrypted record / all map deletion / offline app + vault still start / zero JS errors and external requests

### test_terrain.py — 4 PASS

- PASS public DEM package: 119 JPEG decode + SHA256 + center tile at z14–17
- PASS real terrain import while server OFF, storage/credit, synthetic geometry/route/pin, rotation, zoom, 4 layouts, bounds, graph/return, full offline restart
- PASS same real terrain / mocked Geolocation coordinate alignment, explicit consent, zero real-history persistence
- PASS no JS errors or external network requests

### test_android_profiles.py — 2 PASS

- PASS Android 11 Chrome-like UA/touch/portrait/landscape / offline real terrain + fresh Chromium context (not Android OS/browser)
- PASS Android 16 Edge-like UA/touch/portrait/landscape / offline real terrain + fresh Chromium context (not Android OS/browser)

### test_preview45.py --baseline <4.4> — 8 PASS

- PASS actual 4.4 baseline: two encrypted records, three map regions, SHA-256 for every tile
- PASS failed update with PC stopped retained original data
- PASS 4.4 -> 4.5.1 actual SW update: byte-identical vault/map records and tile SHA, decrypted ALL fields, stable app ID, new short_name
- PASS state-specific direct save / no duplicate / confirmation / wrong key focused / quota retains draft / actual commit
- PASS Unicode original-span multihighlight / XSS-safe / combined range filters / boundaries / clear / all-field restore / replay layout and lock
- PASS full 1/3/5-hour synthetic records captured and encrypted; sizes [(3600, 915473, 4134.136891630029), (10800, 2751112, 12405.915163053018), (18000, 4602815, 20676.042543469706)]
- PASS offline server-off browser restart: six records, three map regions, 5h replay
- PASS zero JS exceptions / external requests, no actual microphones or GPS sampled

### test_history_limits.py — 4 PASS

- PASS 30 histories accepted; 31st refused and unchanged ciphertexts
- PASS all filters; one KDF for unlock + 30 summaries + selected-record decryption; graph seek
- PASS second-tab/visibility lifecycle clears replay (synthetic visibility fallback in headless)
- PASS XSS text-only rendering, no altitude, no external requests or errors
