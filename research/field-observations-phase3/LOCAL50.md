# Windowsで市町村集計を端末内生成する場合のみ

通常の確認は個人用ZIP内の index.html で完了します。実集計の市町村地図が必要な場合のみ、下記を使用してください。元データを外部配信しない個人用の作業です。既存リポジトリのチェックアウトや設定は変更しません。Gitの取得と切り離した作業ツリーの追加を行います。

発生ナビの個人用ZIPを展開しておきます。第3次の非公開キャッシュZIPが手元にある場合は、Git・同期フォルダ外に展開してください。キャッシュがない場合には再収集せず、個人用ZIPの全地域集計を使用してください。Windows PowerShell用の例です。Windows実機では未実行です。

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $repo = 'F:\KinokoGuideV7-Test'
  $py = Join-Path $repo '.venv\Scripts\python.exe'
  $cache = (Read-Host 'gbif-v3 が入っているフォルダ').Trim('"')
  $photos = Join-Path ((Read-Host '個人用ZIPを展開したフォルダ').Trim('"')) 'representative-photos'
  $root = 'F:\Kinoko-V50-' + (Get-Date -Format yyyyMMdd-HHmmss)
  $sha = (Read-Host '今回の最終HEAD（40文字）').Trim()
  if ($sha -notmatch '^[0-9a-f]{40}$' -or (Test-Path $root)) { throw '作業先または版を確認してください' }
  if (!(Test-Path $py) -or !(Test-Path "$cache\gbif-v3") -or !(Test-Path $photos)) { throw '入力先を確認してください' }
  & $py -c "import sys; assert sys.version_info >= (3,11)"
  if ($LASTEXITCODE) { throw 'Python 3.11以上が必要です' }
  git -C $repo fetch --no-tags origin refs/pull/211/head refs/heads/main:refs/remotes/origin/main refs/heads/gh-pages:refs/remotes/origin/gh-pages
  if ($LASTEXITCODE) { throw '取得を確認してください' }
  git -C $repo cat-file -e "$sha^{commit}"
  if ($LASTEXITCODE) { throw '指定の版がありません' }
  git -C $repo merge-base --is-ancestor $sha FETCH_HEAD
  if ($LASTEXITCODE) { throw 'PRの履歴を確認してください' }
  git -C $repo -c core.autocrlf=false -c core.eol=lf worktree add --detach "$root\code" $sha
  if ($LASTEXITCODE -or (git -C "$root\code" rev-parse HEAD) -ne $sha) { throw '版が一致しません' }
  $generator = "$root\code\research\field-observations-phase3\build_live.py"
  & $py -X utf8 $generator "$root\local" $cache --photos $photos --at '2026-12-13T02:39:59+09:00' --local-detail
  if ($LASTEXITCODE) { throw '生成を停止しました。キャッシュ、Git履歴、写真の版を確認してください' }
  Start-Process "$root\local\index.html"
}
```

生成された local とキャッシュは端末内に保管し、再圧縮・アップロード・公開しないでください。浅いクローンで固定版が欠けている場合はその時点で停止します。旧版フォルダやブラウザの履歴は削除しないでください。履歴を移す場合は履歴JSON、続いて下書きJSONの順に、同じ種類の版へ読み込んでください。
