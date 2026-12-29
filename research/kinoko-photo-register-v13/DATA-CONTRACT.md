# Ver.1.3 写真・編集・探索データの対応
公開版は kinoko-public-snapshot-1 のまま。記事ID・写真ID・掲載先・候補を読み取り用に分離。実際の公開写真を非公開の編集レコードに結合する運用は未解禁。
## 今回の暗号化ペイロード
kinoko-private-demo-13 に revision、edits、originals、shared、history、trail を収録。外側の kinoko-13 v1 で用途と世代を認証。写真本体は含めず、固定の合成写真はIDから再構築。公開JSON・ZIP・デバッグ出力に編集結果を返さない。
- edits は locations（場所・日/時間/個別根拠）、favorites、groups（従来のid、ids、name、count）、excluded、links、counter、supplement。個体数不明はnull。写真グループの件数は種日・個体数と分離。名称変更で旧IDを改番しない。
- originals はVer.1.1互換の合成メタデータ。合成範囲・お気に入り・movesとcorrected・個体数・メモ・撮影組など。共有の元写真IDはd番号。写真組のJPEG/RAW、カメラ、時刻は固定の合成台帳から復元。ペアの分離済み状態を考慮する。共有済み組の分割や共有中の旧版上書きは止める。
- sharedに送られた組はraw-d番号で表示。未掲載のまま操作できる。確認後のlinksで合成ブログIDに統合し同じ撮影組を重ねない。場所の不一致・異なるグループの衝突は拒否。ブログ側の場所とグループは同じ対象IDに集約。初回の元写真画面からは共通の架空3範囲または不明だけを引き継ぐ。独自範囲と元写真側グループは独立保持し、元画面への逆同期・自動統合を行わない。
- historyは直近100回の時刻と変更元の簡易記録。変更ごとの完全な差分監査には未対応。trailは合成試験専用の探索・区間・時計補正・精度・点参照・手動保護フラグ1組。実座標を受け取らない。GPSの詳細契約は次節に保持。
- 新規公開差分の取り込みはセッション内のスナップショットのみ。ID競合は拒否し、掲載終了は保留。合成版の名称変更・掲載終了も関連編集を残す。URL変更は既知IDの照合後、明示確認が必要。別IDの復旧は自動化せず、対応表で確認する。
## Ver.1.2から継承する将来仕様　連携データ契約案　kinoko-private-observation 0.1（実運用未解禁）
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
