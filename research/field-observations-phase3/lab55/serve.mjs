// Loopback simulation only. No external packages, identity provider or production mode.
import http from 'node:http';
import https from 'node:https';
import {readFileSync} from 'node:fs';
import {randomBytes,createHash,createPublicKey,verify,timingSafeEqual} from 'node:crypto';
import {pathToFileURL} from 'node:url';
const bytes=name=>readFileSync(new URL(name,import.meta.url));
const token=()=>randomBytes(32).toString('base64url');
const hash=b=>createHash('sha256').update(b).digest('hex');
const ttl=12*3600000;
export function laboratory(tls){
  const codes=new Map(['family','guest','manager'].map(u=>[u,randomBytes(9).toString('base64url')]));
  const devices=new Map(),sessions=new Map(),challenges=new Map();
  const sw=bytes('personal/sw.js'), manifest=JSON.parse(sw.toString().match(/const files=(.*);/)[1]);
  const assets=new Map([['/sw.js',sw]]);
  for(const [name,d] of Object.entries(manifest)){
    const b=bytes('personal'+name);
    if(hash(b)!==d)throw Error('invalid shell');
    assets.set(name,b);
  }
  const files=[1,2].map(n=>bytes('synthetic'+n+'.json'));
  const report=JSON.parse(bytes('report.json'));
  if(files.some((b,i)=>hash(b)!==report.digests[i]))throw Error('invalid synthetic data');
  let version=1;
  const cookie=tls?'__Host-lab55':'lab55';
  const handler=async(req,res)=>{
    const host='127.0.0.1:'+server.address().port;
    const origin=(tls?'https':'http')+'://'+host;
    const finish=(status,obj={},mime='application/json')=>{
      res.writeHead(status,{'Content-Type':mime,'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
        'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; object-src 'none'; form-action 'none'; frame-ancestors 'self'",
        'Permissions-Policy':'geolocation=(), camera=(), microphone=()','Referrer-Policy':'no-referrer',
        'Cross-Origin-Resource-Policy':'same-origin'});
      res.end(Buffer.isBuffer(obj)?obj:JSON.stringify(obj));
    };
    const deny=()=>finish(403);
    try{
      if(req.headers.host!==host||req.headers.origin&&req.headers.origin!==origin)return deny();
      const path=req.url==='/'?'/index.html':req.url;
      if(req.method==='GET'&&assets.has(path))return finish(200,assets.get(path),{
        js:'text/javascript',html:'text/html',css:'text/css',png:'image/png',jpg:'image/jpeg',
        webp:'image/webp',svg:'image/svg+xml',webmanifest:'application/manifest+json'
      }[path.split('.').pop()]||'application/octet-stream');
      if(req.method!=='POST'||req.headers.origin!==origin||req.headers['content-type']!=='application/json')return deny();
      let raw='';
      for await(const chunk of req){raw+=chunk;if(raw.length>4096)return deny();}
      const {user,device,code,key,signature,nonce,target,revision}=JSON.parse(raw);
      const now=Date.now();
      for(const map of [sessions,challenges])for(const [id,a] of map)if(a.until<=now)map.delete(id);
      const sid=req.headers.cookie?.split('; ').find(s=>s.startsWith(cookie+'='))?.slice(cookie.length+1);
      const session=sessions.get(sid);
      const set=value=>res.setHeader('Set-Cookie',cookie+'='+value+'; Path=/; HttpOnly; SameSite=Strict'+(tls?'; Secure':'')+(value?'':' ; Max-Age=0'));
      if(path==='/api/logout'){sessions.delete(sid);set('');return finish(200);}
      if(!codes.has(user)||typeof device!=='string'||!/^[-0-9a-f]{36}$/.test(device))return deny();
      const current=devices.get(device);
      if(current&&(current.revoked||current.user!==user))return deny();
      if(path==='/api/challenge'){
        const c=Buffer.from(String(code)),expected=Buffer.from(codes.get(user));
        if(c.length!==expected.length||!timingSafeEqual(c,expected)||challenges.size>=32)return deny();
        const id=token();
        challenges.set(id,{user,device,until:now+60000});
        return finish(200,{nonce:id});
      }
      if(path==='/api/login'){
        const c=challenges.get(nonce);challenges.delete(nonce);
        if(!c||c.sid||c.user!==user||c.device!==device)return deny();
        if(!current&&(key.kty!=='EC'||key.crv!=='P-256'||key.d))return deny();
        const pub=current?.pub||createPublicKey({key,format:'jwk'});
        if(!verify('sha256',Buffer.from(JSON.stringify(['lab55',origin,user,device,nonce])),
          {key:pub,dsaEncoding:'ieee-p1363'},Buffer.from(signature,'base64url')))return deny();
        devices.set(device,{user,pub,registered:current?.registered||now});
        const id=token(),until=now+ttl;
        sessions.delete(sid);
        sessions.set(id,{user,device,until});set(id);
        return finish(200,{issued:now,until});
      }
      if(!current||!session||session.user!==user||session.device!==device)return finish(401);
      if(path==='/api/proof'){
        if(challenges.size>=32)return deny();
        const id=token();
        challenges.set(id,{user,device,sid,until:now+30000});
        return finish(200,{nonce:id});
      }
      const proof=challenges.get(nonce);challenges.delete(nonce);
      if(!proof||proof.sid!==sid||proof.device!==device||proof.user!==user||
        !verify('sha256',Buffer.from(JSON.stringify(['request55',origin,user,device,nonce,path,target??null,revision??null])),
          {key:current.pub,dsaEncoding:'ieee-p1363'},Buffer.from(signature,'base64url')))return deny();
      if(path==='/api/devices')return finish(200,Array.from(devices,([id,d])=>
        d.user===user&&!d.revoked?{id,registered:d.registered}:null).filter(Boolean));
      if(path==='/api/revoke'&&devices.get(target)?.user===user){
        devices.get(target).revoked=true;
        for(const [k,v] of sessions)if(v.device===target)sessions.delete(k);
        return finish(200);
      }
      if(path==='/api/manage'&&user==='manager'&&[0,1,2].includes(revision)){
        version=revision;return finish(200);
      }
      if(path==='/api/status')return finish(200,{version,until:session.until,time:now});
      if(path==='/api/data'&&version){
        const value=JSON.stringify({...JSON.parse(files[version-1]),account:user});
        return finish(200,{value,hash:hash(value)});
      }
      return deny();
    }catch{return deny();}
  };
  const server=tls?https.createServer(tls,handler):http.createServer(handler);
  return {server,codes,sessions,devices};
}
if(import.meta.url===pathToFileURL(process.argv[1]).href){
  if(!process.stdout.isTTY)throw Error('Interactive console required');
  const {server,codes}=laboratory();
  server.listen(8755,'127.0.0.1',()=>{
    console.log('http://127.0.0.1:8755/   Synthetic data only. Temporary test codes (do not share)');
    for(const [u,c] of codes)console.log(u,c);
  });
}
