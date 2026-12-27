# 連携データ契約案　kinoko-private-observation 0.1（実運用未解禁）
**実装済みは公開スナップショット1と合成照合の基礎だけ。以下は将来の非公開DB/端末連携仕様。**
IDは永続的なランダムUUID等を新規生成して固定し、日時・地名・移動経路から生成しない。公開側写真IDは既存obs-IDを維持。実データのID対応表は端末内暗号化。未知値は null。時計補正・採用位置は元を上書きしない。公開版には下記private側のレコードを一切出力しない。

|エンティティ|フィールド|
|---|---|
|Photo（撮影組）|photoId, schemaVersion, cameraModel, rawTime, timezoneOffset, timezoneEvidence, subsecond, correctedInstant, timeErrorMs, clockCorrectionId, timeEvidence, rawGpsAssertionId, adoptedPositionAssertionId, photoRole|
|File（RAW/JPEGなど）|fileId, photoId, originalLocalReference（非公開）, contentDigest, fileType, rawJpegPairId, captureEvidence, cameraModel, createdAt, fileMetadataVersion|
|PublicLink|photoId, publicPhotoId, relationId, matchMethod, exactDigestEvidence, perceptualMatchEvidence, confidenceState, reviewedAt, sourceRevision, activeStatus|
|PublicPhoto / Placement|publicPhotoId, publicUrl, thumbnailKey, articleId, articleUrl, articleTitle, publishedAt, updatedAt, ordinal, sequence, publicName, scientificName, guideId, identificationState, researchCaseId, bestShotId, provenance|
|Discovery|discoveryId, sessionId nullable, photoIds, name, guideId, identificationState, individualCount nullable, observedTime nullable, placeAssertionId nullable, state, evidence|
|ExplorationSession|sessionId, trackId, deviceAlias, intervalStart, intervalEnd, segments, timeBase, clockDiscontinuity, recordingQuality, dataVersion|
|Segment / Point|segmentId, trackId, pointId, utcInstant, monotonicElapsedMs, lat, lon, altitude nullable, horizontalAccuracy, verticalAccuracy nullable, provider, paused, discontinuity, fixState|
|ClockCorrection|correctionId, cameraId, offsetMs（符号＝補正後−原時刻）, anchorOriginal/UTC, anchorEvidence, driftPpm nullable, validFrom/To, uncertaintyMs, approvedBy, reviewedAt|
|PositionAssertion|assertionId, photoId, sessionId, trackId, segmentId, pointIds, lat/lon/altitude nullable, horizontal/verticalAccuracy nullable, timestamp, sourceDevice, provider, sourceType, method, geometry (point/range/region/null), geometryRef, precisionClass, timeDifferenceMs, interpolated, boundMeters, correlation, confidenceState, proposedAt, correctionId, reviewState, evidenceRef, supersedes nullable|
|AuditEvent|eventId, recordId, priorAssertionId, newAssertionId, action, reviewedAt, actorRole, sourceRevision, integrityDigest|

## 根拠・精度
位置種別: photo-gps, route-exact, route-interpolated, manual-point, manual-range, coarse-region, article-candidate, unknown。範囲はポリゴン/円等の geometryRef と精度区分、中心点を撮影地点にしない。地点も撮影位置であり子実体の位置とは限らない。候補・修正・採用位置のレコード分離。手動確認済みは自動候補が上書き不可。採用には新しい明示確認。位置と発見記録は独立。実際のGPSが得られない写真も手動範囲登録可。
## 方向に依存しないID関係
写真先行: 元ファイル→撮影組→探索セッション/位置候補→後から公開写真の照合。ブログ先行: publicPhotoId→永続Photo対応表→後から元写真照合/探索照合。公開掲載先は1対多、同一元写真組と公開写真の一致は再登録ではなくリンク、同じ観察IDを維持。RAW/JPEGは根拠のあるペアだけ、時刻のみ一致は候補。リサイズ・トリミングは近似画像候補（人確認）。候補の名称変更は既存確認済み名称を上書きしない。
## Android Lab3・発生ナビ・分析
#238の合成GPS、UTCとelapsed・区間・精度・標高・記録状態を公開仕様に対応づける。実GPSの暗号化I/Oは別承認。5時間はAndroid17エミュレーター3600/3600、暗号化1203回・失敗0、実機/実衛星/LUMIX併用未確認。Androidの送信・永続化を解禁しない。
#211と#231の発生分析は種×日（確認済み名称＋Exif日付＋厳格条件）を集約。写真・発見・個体数とは別物。詳細位置は暗号化側でのみ環境データと結合し、公開・共有する場合は粗地域の承認済み集計へ変換。推論や気象モデルの入力は精度区分と出典付き。既存本体・本番同期は変更しない。
## 安全な機器間連携（将来）
認証済み端末、端末ごと失効可能な鍵、暗号化・認証付き交換パッケージ、スキーマ・端末・連番・完全性検査、再送時ID重複防止、変更履歴の競合解決・手動位置保護。鍵分離、暗号化バックアップ・復元試験、紛失時失効、診断に座標を残さない。実際の交換や正式鍵生成は未実施。公開用と非公開用のI/Oを物理的に分離、許可リスト投影だけで公開データを組む。
