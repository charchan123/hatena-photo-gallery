# Ver.1.4 配布記録
2026-12-30 JST。charchan123/hatena-photo-gallery の [Draft PR #242](https://github.com/charchan123/hatena-photo-gallery/pull/242) のみ。基準 #241 d36ec677cacb97c74034af9f9a196e34178a9ada。実装・検査記録 9fd819ddbc5ada17d4a5824f4d11b8d27003e115。未マージ・未公開の試験用。Windowsの操作、実在の非公開地点の入力、実GPS測位を開発工程に使っていません。
- kinoko-photo-register-v1.4.zip　展開して index.html / start.cmd。実行コード、公開縮小画像938枚、6地図、資料、試験コードを含みます。別の地図ZIPは起動に不要です。
- kinoko-photo-register-v1.4-maps.zip　KNMAP42の6ファイル、原典、加工・再現方法、OSM由来の機械可読抽出物を含みます。写真と編集は含みません。
- kinoko-photo-register-v1.4-screens.zip　実操作の画面例。架空の場所と公開試験図の組合せで実際の撮影場所を示しません。
- kinoko-photo-register-v1.4-report.html　スマートフォン向けの単独HTML。非公開の実観察内容は含めません。
- SHA256SUMS-photo-v14.txt　上記と個別資料の照合用。ZIPの外側のハッシュはZIP自体へ収録できないため、最終照合結果と納品コミットはGitHubの本記録に別途追記します。再開方法はPROGRESS.mdを参照。

## 配布ファイル検査
配布資料確定 9cb4d2f2bbe0150d1736f2244a83fab6109c2336。以後の台帳・外部照合記録の追記は配布物に含まない。実装と配布資料は上記時点と同一。SHA256SUMS-photo-v14.txt は配布版の個別ファイル20点の照合用。ZIP内の PACKAGE-SHA256.txt は各ZIP内だけで使用。
- 本体1,040項目。SHA-256 270bee37c798fa805ccf32982d6b0efeba0316a568e68bca38c1e2ef31094849
- 地図24項目。SHA-256 5ef3cf6ca6b8d60d46a37b3285fc3f69d7220a471138a89e99ef43f502898863
- 画面25枚。SHA-256 9b34be57f23c8c8f12ccb8428158eb99c6384ef3281e40471def9f8934c342a7
- 全ZIP展開・全項目CRC・元バイト一致。公開縮小画像938枚はVer.1.3と一致・Exifなし。秘密鍵・一般的なトークン形式の検査で検出なし。配布版から抽出した3層の地物データ、標高PNG、描画コードを使った国内詳細図3点の再生成で全バイト一致。
- オフラインで本体ZIP展開先から地図試験を再実施、5区分合格（ZIP-TEST.txt）。120 PASS行に重複加算せず。国内詳細図、地図6点の切替、登録、履歴・検索、938枚の架空関連の保存を確認。最終報告書は390/768/1280pxで横はみ出しなし。埋込み画像成功、JS例外・外向き通信なし。

## 再取得の確認と納品
2026-12-30 JST。92017fd9b7ca9b2dea9d6bc3ecf801543a2a0476 に記録した配布物を保存後、別の空フォルダーへ保存版を再取得。21点のバイト比較一致、外部SHA-256一覧20/20一致、3 ZIPのCRCエラー0、内部SHA-256本体1,039/1,039・地図23/23一致。SHA256SUMS-photo-v14.txt 自体のSHA-256は 5edd647243736e1ce85e076600be48b5018463bb5bbcb8446754d9e96365180a。保存先のID・利用者情報はリポジトリに収録していない。
配布ZIP・個別資料は配布版確定時の台帳。以降の追記を含む最終記録は #242 上の本ファイルとPROGRESS.md。実装、公開サイト、他のPRの変更なし。実地での利用・公開・実GPSは未承認。
