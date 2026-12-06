# Ver.7のWindows・Android再確認

既存の確認用リポジトリと仮想環境を使い、日時付きの新規フォルダーに確認用サイトを生成します。旧確認用サイトには手を加えません。前の確認用サーバーが8768または8769を使っている場合は、そのコンソールで Ctrl+C を押してから進めてください。

## Windowsで確認サイトを起動

最初の行に報告された最終HEADを貼り付け、ブロック全体をPowerShellで実行します。

```powershell
$ExpectedHead = '報告された最終HEADをここに貼り付け'
$Repo = 'F:\KinokoGuideV7-Test'
$Python = Join-Path $Repo '.venv\Scripts\python.exe'
$Draft = 'refs/heads/draft/guide-v7-production-20261205'
$Base = '8b9186663857ebf8fbf9bb1224230e6f57629829'
$Published = 'f0564b259fd42979fa8c1b79213f3dca3cb48a09'
$SourceFile = 'audit/phase4c9/v2/phase4c9-feature-source-snapshots-2026-10-03.jsonl'
$SourceHash = '5583716324d8ba2600352241c47ff5b61f5f2cef0bea9180f34f4315e2ec048e'
$Audit = 'audit/guide-ui-v7-20261205'

if ($ExpectedHead -notmatch '^[0-9a-f]{40}$') { throw '最終HEADを入力してください。' }
if (!(Test-Path $Python -PathType Leaf)) { throw "既存の仮想環境が見つかりません。 $Python" }

git -C $Repo fetch --no-tags origin $Draft
if ($LASTEXITCODE -ne 0) { throw 'Draftの取得に失敗しました。' }
$FetchedHead = git -C $Repo rev-parse FETCH_HEAD
if ($LASTEXITCODE -ne 0 -or $FetchedHead -ne $ExpectedHead) { throw "DraftのHEADが予定と異なります。 $FetchedHead" }
foreach ($Ref in @($Base, $Published)) {
    git -C $Repo cat-file -e "${Ref}^{commit}"
    if ($LASTEXITCODE -ne 0) {
        git -C $Repo fetch --no-tags origin $Ref
        if ($LASTEXITCODE -ne 0) { throw "固定スナップショットの取得に失敗しました。 $Ref" }
    }
}

$Run = 'F:\KinokoGuideV7-Recheck-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
New-Item -ItemType Directory -Path $Run -ErrorAction Stop | Out-Null
$Code = Join-Path $Run 'code'
$Site = Join-Path $Run 'site'
git -C $Repo -c core.autocrlf=false -c core.eol=lf worktree add --detach $Code $ExpectedHead
if ($LASTEXITCODE -ne 0 -or (git -C $Code rev-parse HEAD) -ne $ExpectedHead) { throw '確認用worktreeのHEADが一致しません。' }
$ActualHash = (Get-FileHash (Join-Path $Code $SourceFile) -Algorithm SHA256).Hash
if ($ActualHash -ine $SourceHash) { throw "保護ファイルのSHA256が一致しません。 $ActualHash" }

Push-Location $Code
try {
    & $Python tests/browser/ai_artwork_fixture.py $Site $Base $Published
    if ($LASTEXITCODE -ne 0) { throw '確認サイト生成・保護監査が失敗しました。' }
    $Receipt = Get-Content (Join-Path $Site 'reference-audit.json') -Raw | ConvertFrom-Json
    if ($Receipt.published -ne $Published -or $Receipt.base_main -ne $Base) { throw '使用した公開データまたは基準コミットが一致しません。' }
    & $Python "$Audit/serve_embedded_preview.py" (Join-Path $Site 'after')
} finally { Pop-Location }
```

- 直接表示は [index.html](http://127.0.0.1:8768/index.html) です。候補の `gallery.js` をそのまま配信します。
- 埋め込みは [hatena-embed-test.html](http://127.0.0.1:8768/hatena-embed-test.html) です。別ポートの8769を子ページに使います。8769で配信する検証用JS応答だけに厳密なループバック親オリジンを設定し、送信元、親オリジン、ACK、要求IDの照合を通します。実際のオリジン名はCIのルーティング試験で検証します。両サーバーはループバックに限定されます。
- 図鑑一覧からドクツルタケを開き、ページを下げ、代表写真を開いてください。写真・4行キャプション・×が画面内に収まること、左右送りやズーム、閉じた後の元の位置とタブを確認します。「観察写真」タブでも同じ手順で比較します。

## Android Chromeで再確認

Windows側の上記サーバーを起動したまま、別のPowerShellで実行します。

```powershell
$Adb = 'C:\Users\USER\Downloads\platform-tools-latest-windows\platform-tools\adb.exe'
& $Adb devices
& $Adb reverse tcp:8768 tcp:8768
if ($LASTEXITCODE -ne 0) { throw '8768のADB転送に失敗しました。' }
& $Adb reverse tcp:8769 tcp:8769
if ($LASTEXITCODE -ne 0) { throw '8769のADB転送に失敗しました。' }
& $Adb reverse --list
& $Adb shell am start -a android.intent.action.VIEW -d 'http://127.0.0.1:8768/hatena-embed-test.html' -p com.android.chrome
```

縦画面で両タブから開閉し、閉じる前に横画面へ回転しても×とキャプションが画面内に収まるか確認します。直接表示へ切り替える場合は、同じコマンドのURLを `http://127.0.0.1:8768/index.html` に変更します。確認を終えたらサーバーのコンソールで Ctrl+C を押します。


## Best Shotの最終確認

WindowsとAndroidの両方で直接表示・埋め込みを確認します。

- Best Shotトップ、年間ベスト、月別カード、過去年（2025年など）で、撮影日と場所、コメント、既存の記事リンクを確認します。
- セイタカイグチ、ヌメリササタケ、オオワライタケ2枚、フジイロタケモドキ？では、記事から補った地域と注記を確認します。
- 拡大して写真を切り替え、日付、場所、撮影者コメントが揃って更新されることを確認します。場所から開いた別タブを閉じると拡大画面に戻れます。
- Androidの縦・横画面で折り返し、写真とキャプション、×の表示を確認します。その後、Best Shotと図鑑の両タブで開閉し、閉じた位置を確認します。

## 2026-12-06 キャプションの最終調整

PCの確認後、図鑑情報・観察写真の2→3行目、3→4行目の間隔を詰めること、Best Shotの拡大画面の文字を図鑑と統一することを承認済み。通常ページ、撮影情報、リンク、開閉制御は変更しない。

- 図鑑のキノコ名と1→2行目の間隔は維持。2・3行目の下余白はPC・スマホとも1px、行高1.25。
- Best Shotのキノコ名はPC20px・スマホ17px、太さ600。コメントはPC15px・スマホ14px、行高1.5。撮影日・場所13/12px、地域注記11pxは維持。
- 「ドクツルタケ」と「ヌメリササタケ」でPC・Androidの縦横表示を確認し、写真・キャプション・×印の重なり、開閉後の位置、元記事リンクも再確認する。
- 上記の数値は自動ブラウザ検証の対象。実機目視確認は別途必要。
