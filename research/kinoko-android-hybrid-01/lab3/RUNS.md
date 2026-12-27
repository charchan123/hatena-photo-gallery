# 実行証跡

第3次 26実行、28ジョブを収録。表の成功は記載した範囲だけ。API 37の小版は各ログ先頭のChosen imageで区別する。端末認証は使い捨てゲストの認証操作。実際の個人端末では実施していない。各リンクはオンライン参照用。

|実行とジョブ|API・試験|対象SHA先頭|結論|備考|
|---|---|---|---|---|
|[51971099535 / 160685977582](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51971099535/job/160685977582)|37 short|4d327d7432|失敗|初回ADB待ち100秒で停止。再試験を採用|
|[51971592880 / 160687525370](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51971592880/job/160687525370)|37 short|068900cc19|成功|17.0の短時間試験。端末認証、強制停止、同期|
|[51971766436 / 160688091742](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51971766436/job/160688091742)|30 short|32072199a2|成功|11・16互換性。長時間は第2次の記録と区別|
|[51971766436 / 160688091943](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51971766436/job/160688091943)|36 short|32072199a2|成功|11・16互換性。長時間は第2次の記録と区別|
|[51972109698 / 160689134711](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51972109698/job/160689134711)|37 stages|0a1ab8cfb5|成功|5・10・30・60分を個別に終了、認証復元|
|[51972175520 / 160689345100](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51972175520/job/160689345100)|37 stress|1c1a3122af|成功|異常終了、復元、比較電源、鍵消失|
|[51972240722 / 160689551618](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51972240722/job/160689551618)|37 api|3fad3b5d02|成功|通信切替と時刻調整による遅延人工入力|
|[51972366965 / 160689954249](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51972366965/job/160689954249)|37 mixed|27e3ea2fff|失敗|途中終了。Wi-Fi制御も失敗、原因未確定|
|[51972491300 / 160690351482](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51972491300/job/160690351482)|37 upgrade|aac7f7c3c0|成功|仮想旧版からの移行、合成測位形の暗号化|
|[51972699668 / 160691008418](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51972699668/job/160691008418)|資料 references|be0eab566d|成功|SDKとAOSP両版の照合のみ|
|[51972935238 / 160691747092](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51972935238/job/160691747092)|37 mixed|b639aa1929|失敗|37.2 Google APIs。APKインストール失敗|
|[51973426040 / 160693289053](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51973426040/job/160693289053)|37 qpr|ef446b276d|失敗|37.2 Google APIs。インストール時に容量不足応答|
|[51973461450 / 160693402913](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51973461450/job/160693402913)|37 mixed|ce9bc1c2e1|失敗|別UID起動後に途中終了。測定開始約27秒後|
|[51973521173 / 160693591888](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51973521173/job/160693591888)|37 regular|2a0f3a80d9|失敗|普段使い初回。画面切替後に集計なし|
|[51973894930 / 160694765232](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51973894930/job/160694765232)|37 qpr|ee40ecdcf7|失敗|37.2 Google APIs。空き約5GiBでもパッケージ照会失敗|
|[51973943367 / 160694919884](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51973943367/job/160694919884)|37 mixed|d3654e1caa|失敗|別UID起動後に計測プロセス停止。直後のシェル入力も失敗|
|[51974299657 / 160696048151](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51974299657/job/160696048151)|37 qpr|4064441b66|成功|37.2 default。パッケージサービスの起動を確認してから実行|
|[51974398027 / 160696353822](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51974398027/job/160696353822)|37 mixed|47339d0c50|失敗|別UIDの測位要求を分けた複合試験|
|[51974439226 / 160696476995](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51974439226/job/160696476995)|37 overlap|8c272efb44|成功|別UIDとの同時要求を単独検査|
|[51974846995 / 160697762491](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51974846995/job/160697762491)|37 regular|bd9ae3629d|失敗|普段使いモード・37.2|
|[51975040768 / 160698372003](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51975040768/job/160698372003)|37 mixed|4e32c4abcf|成功|37.2で同時測位・通信・消灯の複合試験|
|[51975869011 / 160700965728](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51975869011/job/160700965728)|37 regular|6fbffc7d7d|失敗|設定から直接復帰後に計測停止。OS再起動イベントを観測|
|[51975938710 / 160701185408](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51975938710/job/160701185408)|37.2 対照|fdf88e1db7|失敗|アプリなしで設定→消灯→復帰→ホーム、system_server交代|
|[51976410569 / 160702675717](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51976410569/job/160702675717)|37.2 対照|0d28dcca2d|失敗|Vulkan無効でも同様に交代|
|[51976771929 / 160703834660](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51976771929/job/160703834660)|37.2 対照|827cba5674|失敗|ホームのみ2回成功、設定ありで中核プロセス交代|
|[51976819850 / 160703980517](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51976819850/job/160703980517)|37 regular|c7df37e4e5|成功|設定を使わない別UIDとの普段使い|
|[51979158650 / 160711406439](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51979158650/job/160711406439)|37 reconnect|e7b1cf4932|成功|消灯と両方向の再接続を実測|
|[51972109698 / 160730918861](https://github.com/charchan123/hatena-photo-gallery/actions/runs/51972109698/job/160730918861)|37 fiveHours|0a1ab8cfb5|成功|5時間連続消灯・終了・認証復元。3時間は途中集計のみ|

control-*.txt は探索ナビ未導入で行った対照試験。各 run-*.json の対象SHAとジョブIDを照合。ドキュメント・試験・梱包のコミットは分離し、第2次の成績を第3次に移していない。aosp.txt は公開ソース検査。数値JSONにない短時間検査は同名のtxtに選別保存した。元ログ・端末識別子・認証情報は収録しない。
