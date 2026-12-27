"""Rebuild the execution ledger from sanitized per-job evidence."""
from pathlib import Path
import json
root=Path(__file__).resolve().parent
items=[json.loads(f.read_text()) for f in root.glob('run-*.json')]
info=(root/'aosp.txt').read_text().splitlines()[0].split()
assert 'Retrieved 10 of 10' in (root/'aosp.txt').read_text()
items.append(dict(run=int(info[1]),job=int(info[3]),api='資料',sha=info[5],conclusion='success',status='pass',plan='references'))
for f in root.glob("control-*.txt"):
    a=f.read_text().splitlines()[0].split()
    items.append(dict(run=int(a[1]),job=int(a[3]),api='37.2',sha=a[5],conclusion='failure',status='review',plan='対照'))
notes={
51979158650:"消灯と両方向の再接続を実測",
51975869011:'設定から直接復帰後に計測停止。OS再起動イベントを観測',
51975938710:'アプリなしで設定→消灯→復帰→ホーム、system_server交代',
51976410569:'Vulkan無効でも同様に交代',
51976771929:'ホームのみ2回成功、設定ありで中核プロセス交代',
51976819850:'設定を使わない別UIDとの普段使い',

51971099535:'初回ADB待ち100秒で停止。再試験を採用',
51971592880:'17.0の短時間試験。端末認証、強制停止、同期',
51971766436:'11・16互換性。長時間は第2次の記録と区別',
51972109698:'5・10・30・60分を個別に終了、認証復元',
51972175520:'異常終了、復元、比較電源、鍵消失',
51972240722:'通信切替と時刻調整による遅延人工入力',
51972366965:'途中終了。Wi-Fi制御も失敗、原因未確定',
51972491300:'仮想旧版からの移行、合成測位形の暗号化',
51972699668:'SDKとAOSP両版の照合のみ',
51972935238:'37.2 Google APIs。APKインストール失敗',
51973426040:'37.2 Google APIs。インストール時に容量不足応答',
51973461450:'別UID起動後に途中終了。測定開始約27秒後',
51973521173:'普段使い初回。画面切替後に集計なし',
51973894930:'37.2 Google APIs。空き約5GiBでもパッケージ照会失敗',
51973943367:'別UID起動後に計測プロセス停止。直後のシェル入力も失敗',
51974299657:'37.2 default。パッケージサービスの起動を確認してから実行',
51974398027:'別UIDの測位要求を分けた複合試験',
51974846995:"普段使いモード・37.2",
51975040768:"37.2で同時測位・通信・消灯の複合試験",
51974439226:'別UIDとの同時要求を単独検査'
}
items.sort(key=lambda v:v['job'])
assert len(items)==len({r['job'] for r in items})
lines=['# 実行証跡','',f'第3次 {len(set(r["run"] for r in items))}実行、{len(items)}ジョブを収録。表の成功は記載した範囲だけ。API 37の小版は各ログ先頭のChosen imageで区別する。端末認証は使い捨てゲストの認証操作。実際の個人端末では実施していない。各リンクはオンライン参照用。','',
'|実行とジョブ|API・試験|対象SHA先頭|結論|備考|','|---|---|---|---|---|']
for r in items:
    i,j=r['run'],r['job']
    url=f'https://github.com/charchan123/hatena-photo-gallery/actions/runs/{i}/job/{j}'
    label='成功' if r['status']=='pass' else '失敗' if r['conclusion']=='failure' else '採用せず'
    note="5時間連続消灯・終了・認証復元。3時間は途中集計のみ" if j==160730918861 else notes[i]
    lines.append(f'|[{i} / {j}]({url})|{r["api"]} {r.get("plan","boot")}|{r["sha"][:10]}|{label}|{note}|')
lines+=['','control-*.txt は探索ナビ未導入で行った対照試験。各 run-*.json の対象SHAとジョブIDを照合。ドキュメント・試験・梱包のコミットは分離し、第2次の成績を第3次に移していない。aosp.txt は公開ソース検査。数値JSONにない短時間検査は同名のtxtに選別保存した。元ログ・端末識別子・認証情報は収録しない。']
(root/'RUNS.md').write_text('\n'.join(lines)+'\n')
