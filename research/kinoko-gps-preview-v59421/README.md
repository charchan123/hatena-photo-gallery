# キノコ探索ナビ Ver.5.9 Preview 4.2.1
非公開・Draft専用PWA試作。Preview 4.2 HEAD 5c01f3a759f3dfbc2d2aede89e7914cf0550fa87から分離。**富士山の公開SRTM実標高から作成した等高線・陰影図（道路・登山道なし）をオフライン表示し、合成GPSを重ねて操作できます。** 実GPS測位は開発・試験で取得せず、模擬入力のみ。地理院タイル取得は事前一括保存の条件未確定につき無効のまま。
- Windows：ZIPを新規フォルダへすべて展開 → start-pwa.cmd → Chromeで http://127.0.0.1:8641/kinoko-pwa/ （Node.js LTS必要）。HTML直接開きではPWA不可。既存配信を停止。同じURL・同じブラウザで更新。
- スマホ：ANDROID-INSTALL.mdのADB初回/更新手順。**fuji-terrain-demo.kmap** を端末のDownloads等にコピーし、地図→地図準備→手元の地図ファイル→選択→権利確認→保存→探索で使う。詳しくはMAP-GUIDE.md。サンプル用にはPython不要。
- .kmapはシェルと別のIndexedDB。サンプルは試験用の公開地域・合成GPS（標高も合成）。実GPS履歴の永続保存は禁止。機密の探索範囲を未暗号化状態で保存しない。地図・直線帰還支援は遭難防止・安全を保証しない。
- 適法なローカルラスターMBTilesのGUI変換・ローカルWGS84 GeoTIFF標高からの変換は任意。MAP-LICENSE-RESEARCH.md、SOURCE-LICENSE.md、MAP-CAPACITY.md、MAP-DESIGN.md。ローカルGeoTIFFからの生成はPython/追加パッケージが必要、Windows GUIは実行未検証。
- TEST-RESULTS.txtとANDROID-CHECKLIST.mdで検証状態を確認。4.2・4.2.1はAndroid実機待ち。既存 #222 の保留コメントを維持。今回の #223 はDraft未マージ未公開、既存PR・main・gh-pagesに変更なし。
