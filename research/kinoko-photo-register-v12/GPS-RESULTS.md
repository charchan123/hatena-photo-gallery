# 合成GPS照合試験結果

合成固定データの基礎判定。実GPS・物理端末・実写真への記録を実施していない。eligible_synthetic_only は将来の信頼性評価候補であって実自動登録ではない。

```text
PASS exact route_candidate
PASS interpolation route_candidate
PASS known clock offset route_candidate
PASS explicit timezone route_candidate
PASS missing timezone time_or_timezone_unknown
PASS clock unconfirmed unconfirmed_clock
PASS drift only with two anchors route_candidate
PASS drift unknown baseline unconfirmed_drift
PASS gap gap
PASS poor accuracy accuracy_or_invalid_point
PASS jump jump_or_speed
PASS pause paused_or_segment_boundary
PASS segment boundary paused_or_segment_boundary
PASS overlapping sessions multiple_sessions
PASS different nonoverlap session route_candidate
PASS outside outside_exploration
PASS A/B conflict photo_route_conflict
PASS A/B consistent correlation consistent_sources_not_independent
PASS stale camera GPS photo_gps_freshness_unknown_or_stale
PASS unknown time time_or_timezone_unknown
PASS imprecise time time_precision
PASS manual protection manual_confirmed_preserved
PASS RAW/JPEG proven pair deduplicated
PASS blog association exact / date-only reject / transformed candidate
PASS real-data processing rejected
```

加えてschema試験では公開スナップショットの緯度・GPS追加フィールドを拒否。合成GPS付きJPEGのEXIF/XMP/IPTC除去、向き・原本不変を検査。RAW/JPEG重複・画像リンクは契約レベルの合成例であり、従来画像照合・実ファイル解析の回帰は別途Ver.1.1全試験を維持。
