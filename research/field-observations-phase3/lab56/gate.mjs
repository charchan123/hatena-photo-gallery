// In-process imitation of Access. Never accept a caller-supplied assertion here.
import {randomBytes,generateKeyPairSync,sign,verify,createPublicKey,timingSafeEqual} from "node:crypto";
import {publicPart,accounts,requireOK,TTL} from "./registry.mjs";
import {identity} from "../lab55/access.mjs";

const random=(n=32)=>randomBytes(n).toString("base64url");
const encode=x=>Buffer.from(JSON.stringify(x)).toString("base64url");
export function issuer(){
  const policy={ISSUER:"https://synthetic.cloudflareaccess.com",AUDIENCE:random()};
  let key,kid;
  function rotate(){key=generateKeyPairSync("rsa",{modulusLength:2048});kid=random();}
  rotate();
  const certs=async()=>Response.json({keys:[{kid,...key.publicKey.export({format:"jwk"})}]});
  function issue(user){
    const now=Math.floor(Date.now()/1000);
    const header=encode({kid,alg:"RS256"});
    const claims=encode({iss:policy.ISSUER,aud:[policy.AUDIENCE],iat:now,exp:now+TTL/1000,
      sub:user,type:"app",jti:random()});
    const body=header+"."+claims;
    return body+"."+sign("sha256",Buffer.from(body),key.privateKey).toString("base64url");
  }
  return {rotate,issue,validate:jwt=>identity(jwt,policy,certs)};
}
export function limiter(n,period){
  let window=0,total=0;
  return (now=Date.now())=>{
    if(now>=window+period){window=now;total=0;}
    return ++total<=n;
  };
}
function signed(pub,signature,parts){
  requireOK(typeof signature==="string"&&/^[\w-]{86}$/.test(signature));
  const bytes=Buffer.from(signature,"base64url");
  requireOK(bytes.toString("base64url")===signature);
  const key=createPublicKey({key:JSON.parse(pub),format:"jwk"});
  requireOK(verify("sha256",Buffer.from(JSON.stringify(parts)),{key,dsaEncoding:"ieee-p1363"},bytes));
}

export function gate(registry,idp=issuer(),notify=()=>{}){
  const codes=new Map(),sessions=new Map(),challenges=new Map();
  const attempts=new Map();
  function renew(user){codes.set(user,random(12));notify(user,codes.get(user));}
  for(const u of Object.keys(accounts)){renew(u);attempts.set(u,limiter(12,60000));}
  function clean(){
    for(const map of [sessions,challenges])for(const [k,v] of map)if(v.until<=Date.now())map.delete(k);
  }
  function take(nonce,kind,user,device){
    const entry=challenges.get(nonce);
    challenges.delete(nonce);
    requireOK(entry&&entry.kind===kind&&entry.user===user&&entry.device===device&&entry.until>Date.now());
    return entry;
  }
  async function handle(path,body,sid,origin,resources){
    clean();
    const {user,device,code,key,signature,nonce,target,revision}=body;
    if(path==="/api/logout"){
      sessions.delete(sid);return {value:{},cookie:""};
    }
    requireOK(typeof user==="string"&&Object.hasOwn(accounts,user));
    if(path==="/api/challenge"){
      if(!attempts.get(user)())return {status:429};
      const input=Buffer.from(String(code)),known=Buffer.from(codes.get(user));
      requireOK(input.length===known.length&&timingSafeEqual(input,known)&&challenges.size<64);
      const row=registry.lookup(user,device);
      renew(user);
      const token=idp.issue(user);
      requireOK(await idp.validate(token)===user);
      const id=random();
      challenges.set(id,{kind:"enroll",user,device,token,epoch:row?.epoch??0,until:Date.now()+60000});
      return {value:{nonce:id}};
    }
    if(path==="/api/login"){
      const c=take(nonce,"enroll",user,device);
      requireOK(await idp.validate(c.token)===user&&Date.now()<c.until);
      const pub=publicPart(key);
      signed(pub,signature,["lab56",origin,user,device,nonce]);
      const active=registry.register(user,device,key,c.epoch);
      sessions.delete(sid);
      for(const [k,s] of sessions)if(s.device===device)sessions.delete(k);
      const ticket=random();
      sessions.set(ticket,{...active,token:c.token});
      return {cookie:ticket,value:{issued:active.issued,until:active.until}};
    }
    const s=sessions.get(sid);
    if(!s)return {status:401};
    requireOK(s.user===user&&s.device===device);
    const proof=path==="/api/proof"?null:take(nonce,"action",user,device);
    requireOK(await idp.validate(s.token)===user&&sessions.get(sid)===s);
    if(!proof){
      requireOK(challenges.size<64);
      registry.access(s,()=>true);
      const id=random();
      challenges.set(id,{kind:"action",user,device,sid,until:Date.now()+30000});
      return {value:{nonce:id}};
    }
    requireOK(proof.sid===sid&&Date.now()<proof.until);
    const pub=registry.access(s,d=>d.pub);
    signed(pub,signature,["request56",origin,user,device,nonce,path,target??null,revision??null]);
    if(path==="/api/devices")return {value:registry.list(s)};
    if(path==="/api/revoke"){
      registry.revoke(s,target);
      for(const [k,v] of sessions)if(v.device===target)sessions.delete(k);
      for(const [k,v] of challenges)if(v.device===target)challenges.delete(k);
      return {value:{}};
    }
    if(path==="/api/manage"){registry.release(s,revision);return {value:{}};}
    if(path==="/api/status")return registry.access(s,(_,cfg)=>({
      value:{version:cfg.revision,until:s.until,time:Date.now(),generation:s.generation}}));
    requireOK(path==="/api/data");
    const cfg=registry.access(s,(_,v)=>v);
    requireOK(cfg.revision!==0);
    const packet=await resources.read(s.user,cfg.revision);
    // Recheck after asynchronous object I/O. The response send is linearized by the caller.
    requireOK(await idp.validate(s.token)===s.user);
    return {value:packet,check:()=>{
      requireOK(sessions.get(sid)===s);
      registry.access(s,(_,v)=>requireOK(v.revision===cfg.revision&&v.seq===cfg.seq));
    }};
  }
  return {codes,sessions,handle};
}
