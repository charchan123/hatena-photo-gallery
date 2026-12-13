"""Local demonstration only. No arbitrary files, remote services or user uploads."""
from hashlib import sha256
from release import Staging
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import secrets
import time
import webbrowser

ROOT=Path(__file__).resolve().parent
HOST='127.0.0.1'
TTL=12*3600
USERS=('family','guest','manager')


class Lab(ThreadingHTTPServer):
    def __init__(self, root, port=0):
        self.root=root
        self.codes={u:secrets.token_hex(5) for u in USERS}
        self.sessions={}
        self.stage=Staging(json.loads((root/"report.json").read_bytes()))
        shell=root/'personal'
        worker=(shell/'sw.js').read_text(encoding='utf8')
        allow=json.loads(worker.split("const files=",1)[1].split(";")[0])
        self.files={'/sw.js':worker.encode()}
        for name,expected in allow.items():
            path=(shell/name[1:]).resolve()
            if not path.is_relative_to(shell.resolve()) or sha256(path.read_bytes()).hexdigest()!=expected:
                raise ValueError("Invalid app package")
            self.files[name]=path.read_bytes()
        self.packs={}
        for rev in [1,2]:
            raw=(root/f'synthetic{rev}.json').read_bytes()
            if sha256(raw).hexdigest()!=self.stage.summary["digests"][rev-1]:
                raise ValueError("Incomplete data")
            data=json.loads(raw)
            if data.get('source')!='lab54' or data.get('revision')!=rev:
                raise ValueError('Synthetic fixtures only')
            for user in USERS:
                body=json.dumps(dict(data,account=user),ensure_ascii=False,separators=(',',':')).encode()
                self.packs[user,rev]=(sha256(body).hexdigest(),body)
        super().__init__((HOST,port),Handler)


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self,status,body=b'',mime='application/json',cookie=None):
        if not isinstance(body,bytes):
            body=json.dumps(body,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Cache-Control','private, no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Permissions-Policy','geolocation=(), camera=(), microphone=()')
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data:; script-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        if cookie is not None:
            self.send_header('Set-Cookie','nav54='+cookie+'; HttpOnly; Path=/api; SameSite=Strict'+('' if cookie else '; Max-Age=0'))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):
            pass

    def do_GET(self):
        self.dispatch(False)

    def do_POST(self):
        self.dispatch(True)

    def dispatch(self,post):
        server=self.server
        host=f'{HOST}:{server.server_port}'
        if self.headers.get('Host')!=host or self.headers.get('Origin','' if post else 'http://'+host)!='http://'+host:
            return self.reply(403)
        path=self.path if self.path!='/' else '/index.html'
        if not post and path in server.files:
            mime={'.js':'application/javascript','.webmanifest':'application/manifest+json',
                  '.webp':'image/webp'}.get(Path(path).suffix,mimetypes.guess_type(path)[0])
            return self.reply(200,server.files[path],mime or 'application/octet-stream')
        cookies=SimpleCookie(self.headers.get('Cookie',''))
        key=cookies['nav54'].value if 'nav54' in cookies else ''
        if post:
            n=self.headers.get('Content-Length','')
            if not n.isdecimal() or len(n)>4 or int(n)>256 or self.headers.get('Content-Type')!='application/json':
                return self.reply(400)
            try:
                body=json.loads(self.rfile.read(int(n)))
                if not isinstance(body,dict):
                    raise ValueError()
            except ValueError:
                return self.reply(400)
            if path=='/api/login':
                user=body.get('user')
                if user not in USERS or not secrets.compare_digest(str(body.get('code','')).encode(),server.codes[user].encode()):
                    return self.reply(401)
                server.sessions.pop(key,None)
                key=secrets.token_urlsafe(32)
                server.sessions[key]=(user,int(time.time())+TTL)
                return self.reply(200,{'user':user},cookie=key)
            if path=='/api/logout':
                server.sessions.pop(key,None)
                return self.reply(200,{},cookie='')
        who,expires=server.sessions.get(key,(None,0))
        if not who or expires<=time.time():
            return self.reply(401)
        rev=server.stage.revision
        digest,pack=server.packs[who,rev]
        if not post and path=='/api/state':
            return self.reply(200,dict(user=who,expires=expires*1000,version=digest,revision=rev))
        if not post and path=='/api/data/'+who:
            return self.reply(200,pack)
        if path.startswith('/api/manage') and who=='manager':
            return self.management(path,post)
        self.reply(403)

    def management(self,path,post):
        if not post and path in ("/api/manage/office.html","/api/manage/office.js"):
            name=path.split("/")[-1]
            return self.reply(200,(self.server.root/name).read_bytes(),
                              "text/html" if name.endswith(".html") else "application/javascript")
        step=path.removeprefix("/api/manage/")
        if (post and step in ("prepare","simulate","rollback")) or (not post and step=="view"):
            try:
                return self.reply(200,self.server.stage.preview(step))
            except ValueError:
                return self.reply(409)
        self.reply(403)


if __name__=='__main__':
    lab=Lab(ROOT,8754)
    print('Local synthetic demo only. Use the temporary code for the selected profile.')
    for name,code in lab.codes.items():
        print(name,code)
    url=f'http://{HOST}:{lab.server_port}/'
    print(url,'  Ctrl+C to stop')
    webbrowser.open(url)
    lab.serve_forever()
