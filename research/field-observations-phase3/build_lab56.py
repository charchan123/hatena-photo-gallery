"""Synthetic-only local lab. No network or source ledgers."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

from build_lab55 import build as base, transform, LAB

SRC = LAB.with_name('lab56')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def build(root):
    base(root)
    shell = root/'personal'
    for file in ['registry.mjs', 'delivery.mjs', 'gate.mjs', 'serve.mjs', 'start.bat']:
        shutil.copy(SRC/file, root)
    # Only use the pinned JWT validator. Do not expose a second handler.
    validator = (SRC.with_name('lab55')/'access.mjs').read_text(encoding='utf8')
    (root/'access.mjs').write_text(validator[:validator.index('export async function handle')], encoding='utf8')
    transform(root/'gate.mjs', [('../lab55/access.mjs', './access.mjs')])
    private = root/'private'
    private.mkdir()
    pins = {}
    report = json.loads((root/'report.json').read_bytes())
    for n in (1, 2):
        src = root/f'synthetic{n}.json'
        raw = src.read_bytes()
        doc = json.loads(raw)
        if digest(raw) != report['digests'][n-1] or doc['source'] != 'lab54' or doc['revision'] != n:
            raise ValueError('fixture mismatch')
        for user in ['family', 'guest', 'manager']:
            name = f'{user}-{n}.json'
            body = json.dumps(dict(doc, account=user), ensure_ascii=False, separators=(',', ':')).encode()
            pins[name] = digest(body)
            (private/name).write_bytes(body)
        src.unlink()
    (root/'report.json').unlink()
    (root/'pins.mjs').write_text('export const pins=Object.freeze('+json.dumps(pins)+');\n', encoding='utf8')
    for p in shell.glob('*.html'):
        p.write_text(p.read_text(encoding='utf8').replace('Ver.5.5','Ver.5.6'),encoding='utf8')
    transform(shell/'index.html', [
        ('起動した黒い画面で利用者名の右にあるコードを使います。圏外では登録済みの端末を合言葉で開けます。',
         '初回とサーバー再起動後は、黒い画面にある利用者ごとの最新コードを入力します。圏外では認証から最長12時間使えます。'),
        ('この利用者の登録端末を確認できます。','自分の端末のみ表示します。登録番号と最終認証を確認してから解除してください。')])
    transform(shell/'vault.js', [('field-lab55','field-lab56')])
    host = shell/'host.js'
    host.write_text(host.read_text(encoding='utf8').replace('k55-logout','k56-logout'),encoding='utf8')
    # A redundant, non-secret presence flag can be REMOVED even if an IDB write hits quota.
    # It never grants access independently of the authenticated encrypted state.
    transform(host, [
        ('function valid(s){', """function flag(vault){return "k56-logout-allow-"+vault.user;}
function denyLocal(vault){try{localStorage.removeItem(flag(vault));}catch{}}
function valid(s){"""),
        ('dead=true;document.body.hidden=true;', 'if(logout)denyLocal(v);dead=true;document.body.hidden=true;'),
        ('if(!valid(vault.state)){await vault.save', 'if(localStorage.getItem(flag(vault))!=="1"||!valid(vault.state)){await vault.save'),
        ('{await vault.save({until:0});throw e;}', '{denyLocal(vault);await vault.save({until:0});throw e;}'),
        ('kinoko-55-', 'kinoko-56-'),
        ('"lab55"', '"lab56"'), ('"request55"', '"request56"'), ('"kinoko55"','"kinoko56"'),
        ('起動時のコード','最新のコード'),
        ('date(d.registered)+" 登録を解除";',
         '"№"+d.generation+"　登録を解除";\n    const label=document.createElement("p");\n'
         '    label.textContent="登録 "+date(d.registered)+"\\n最終認証 "+date(d.lastAuth)+"\\n許可期限 "+date(d.expires);\n'
         '    $("devices").append(label);'),
        ('if(code){await retire();await authenticate(vault,code);}',
         '''if(code){
        await retire();
        try{await authenticate(vault,code);localStorage.setItem(flag(vault),"1");}
        catch(e){
          if(vault.state.pair&&["401","403"].includes(e.message)){denyLocal(vault);await vault.save({until:0});}
          throw e;
        }
      }''')])
    transform(host,[('if(!confirm("この登録を解除しますか？', 'if(!confirm("登録番号 "+d.generation+" を解除しますか？')])
    assets = {'/'+p.relative_to(shell).as_posix(): digest(p.read_bytes())
              for p in sorted(shell.rglob('*')) if p.is_file() and p.name!='sw.js'}
    sw = (LAB/'worker.js').read_text(encoding='utf8').replace('/*FILES*/',json.dumps(assets))
    sw = sw.replace('kinoko-shell-','kinoko-56-').replace('if(previous)return previous;', '''
    if(previous?.ok && previous.type==="basic"){
      const sum=await crypto.subtle.digest("SHA-256",await previous.clone().arrayBuffer());
      if(Array.from(new Uint8Array(sum),n=>n.toString(16).padStart(2,"0")).join("")===files[path])
        return previous;
    }''')
    if 'previous.type' not in sw:
        raise ValueError('cache verification hook')
    (shell/'sw.js').write_bytes(sw.replace('BUILD_ID',digest(sw.encode())[:16]).encode())


if __name__=='__main__':
    build(Path(sys.argv[1]))
