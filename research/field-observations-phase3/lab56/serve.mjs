// Loopback simulation only. No external packages, identity provider or production mode.
import http from 'node:http';
import https from 'node:https';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {homedir} from 'node:os';
import {existsSync} from 'node:fs';
import {join} from 'node:path';
import {Registry,hash} from './registry.mjs';
import {gate,limiter} from './gate.mjs';
import * as resources from './delivery.mjs';
const bytes=name=>readFileSync(new URL(name,import.meta.url));
export function laboratory(tls,folder,notify){
  const sw=bytes('personal/sw.js'), manifest=JSON.parse(sw.toString().match(/const files=(.*);/)[1]);
  const assets=new Map([['/sw.js',sw]]);
  for(const [name,d] of Object.entries(manifest)){
    const b=bytes('personal'+name);
    if(hash(b)!==d)throw Error('invalid shell');
    assets.set(name,b);
  }
  const registry=new Registry(folder);
  const {codes,sessions,handle}=gate(registry,undefined,notify);
  const allowed=limiter(300,60000);
  const cookie=tls?'__Host-lab56':'lab56';
  const handler=async(req,res)=>{
    const host='127.0.0.1:'+server.address().port;
    const origin=(tls?'https':'http')+'://'+host;
    const finish=(status,obj={},mime='application/json')=>{
      res.writeHead(status,{'Content-Type':mime,'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff',
        'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; object-src 'none'; form-action 'none'; frame-ancestors 'self'",
        'Permissions-Policy':'geolocation=(), camera=(), microphone=()','Referrer-Policy':'no-referrer',
        'Cross-Origin-Resource-Policy':'same-origin'});
      res.end(Buffer.isBuffer(obj)?obj:JSON.stringify(obj));
    };
    const deny=()=>finish(403);
    try{
      if(req.headers['cf-access-jwt-assertion']||req.headers.host!==host||req.headers.origin&&req.headers.origin!==origin)return deny();
      const path=req.url==='/'?'/index.html':req.url;
      if(req.method==='GET'&&assets.has(path))return finish(200,assets.get(path),{
        js:'text/javascript',html:'text/html',css:'text/css',png:'image/png',jpg:'image/jpeg',
        webp:'image/webp',svg:'image/svg+xml',webmanifest:'application/manifest+json'
      }[path.split('.').pop()]||'application/octet-stream');
      if(req.method!=='POST'||req.headers.origin!==origin||req.headers['content-type']!=='application/json')return deny();
      if(!allowed())return finish(429);
      let raw='';
      for await(const chunk of req){raw+=chunk;if(raw.length>4096)return deny();}
      const sid=req.headers.cookie?.split('; ').find(s=>s.startsWith(cookie+'='))?.slice(cookie.length+1);
      const set=value=>res.setHeader('Set-Cookie',cookie+'='+value+'; Path=/; HttpOnly; SameSite=Strict'+(tls?'; Secure':'')+(value?'':' ; Max-Age=0'));
      const response=await handle(path,JSON.parse(raw),sid,origin,resources);
      response.check?.();
      if(response.cookie!==undefined)set(response.cookie);
      return finish(response.status??200,response.value);
    }catch{return deny();}
  };
  const server=tls?https.createServer(tls,handler):http.createServer(handler);
  server.on("close",()=>registry.close());
  return {server,codes,sessions,registry};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  if(!process.stdout.isTTY)throw Error("Interactive console required");
  const folder=join(homedir(),".kinoko-56-test");
  if(!existsSync(folder)&&process.argv[2]!=="--init")
    throw Error("Ledger missing. Restore both database files. First use only: node serve.mjs --init");
  const {server}=laboratory(null,folder,(user,code)=>console.log(user,code));
  server.listen(8756,"127.0.0.1",()=>console.log("http://127.0.0.1:8756/   Synthetic only. Use latest code. Do not share."));
}
