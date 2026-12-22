import {createServer} from 'node:http';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const port=8641,host='127.0.0.1',base='/kinoko-pwa/';
const expectedHost=host+':'+port;
const read=name=>readFileSync(new URL(name,import.meta.url));
const integrity=JSON.parse(read('package-integrity.json'));
const mime={html:'text/html; charset=utf-8',js:'text/javascript; charset=utf-8',css:'text/css; charset=utf-8',webmanifest:'application/manifest+json; charset=utf-8',png:'image/png'};
const files=new Map();
const allowed=['index.html','navigation.js','pwa.css','pwa.js','maps.css','map-store.js','map-render.js','map-ui.js','replay.js','history.css','recovery.js','vault.js','search.js','voice.js','ui451.js','improvements.css','field.js','field.css','manifest.webmanifest','icon-192.png','icon-512.png','icon-maskable.png','sw.js'];
for(const name of allowed){
 const b=read(name),v=integrity.files[name];
 if(!v||v.bytes!==b.length||v.sha256!==createHash('sha256').update(b).digest('hex'))throw Error('Package integrity failure: '+name);
 files.set(base+name,{b,type:mime[name.split('.').pop()]});
}
files.set(base,files.get(base+'index.html'));
const server=createServer((req,res)=>{
 const file=req.headers.host===expectedHost&&['GET','HEAD'].includes(req.method)?files.get(req.url):null;
 res.writeHead(file?200:404,{'Content-Type':file?.type||'text/plain; charset=utf-8','Cache-Control':'no-store','Permissions-Policy':'geolocation=(self), camera=(), microphone=(self), on-device-speech-recognition=(self)','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Content-Security-Policy':"frame-ancestors 'none'",'Connection':'close'});
 res.end(file&&req.method==='GET'?file.b:undefined);
});
server.on('error',()=>{console.error('8641番ポートを使用できません。起動済みの配信を確認してください。');process.exitCode=1});
server.listen(port,host,()=>console.log('Preview 4.6.3 / '+integrity.build+'\nhttp://127.0.0.1:8641/kinoko-pwa/\nPCのウィンドウは初回準備が済むまで閉じないでください。Ctrl+Cで終了。'));
for(const sig of ['SIGINT','SIGTERM'])process.on(sig,()=>server.close());
