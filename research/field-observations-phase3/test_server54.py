"""Test driver, never distributed. Control faults through a private pipe only."""
import json
from pathlib import Path
import sys
from threading import Thread
from tempfile import TemporaryDirectory

if __name__=="__main__":
    from build_lab54 import build
    with TemporaryDirectory() as folder:
        root=Path(folder)/'lab'
        build(root)
        sys.path.insert(0,str(root))
        from serve import Lab
        server=Lab(root)
        original=server.files['/sw.js']
        good=dict(server.packs)
        Thread(target=server.serve_forever,daemon=True).start()
        print(json.dumps([server.server_port,server.codes]),flush=True)
        for cmd in sys.stdin:
            cmd=cmd.strip()
            if cmd=="expire":
                server.sessions.clear()
            elif cmd=='bad-shell':
                server.files['/sw.js']=original.replace(b'kinoko-shell-',b'kinoko-shell-bad-')
                server.files['/app.js']=b'truncated'
            elif cmd=='bad-data':
                k=('family',2)
                server.packs[k]=(good[k][0],good[k][1][:100])
            elif cmd=='reset':
                server.packs=dict(good)
            print('true',flush=True)
        server.shutdown()
