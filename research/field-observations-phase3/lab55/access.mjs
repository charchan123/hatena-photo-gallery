// Adapter contract only. No route, account, credentials or production bindings.
const utf=s=>new TextEncoder().encode(s);
const bytes=s=>{
  if(!/^[a-zA-Z0-9_-]+$/.test(s))throw Error("encoding");
  const b=Uint8Array.from(atob(s.replaceAll("-","+").replaceAll("_","/")),c=>c.charCodeAt(0));
  if(btoa(String.fromCharCode(...b)).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"")!==s)throw Error("canonical");
  return b;
};
const obj=s=>JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes(s)));
export async function identity(jwt,env,fetchKeys=fetch){
  if(!jwt||jwt.length>12000||!/^https:\/\/[a-z0-9-]+\.cloudflareaccess\.com$/.test(env.ISSUER)||
     !env.AUDIENCE||jwt.split(".").length!==3)throw Error("config");
  const [a,b,s]=jwt.split("."),head=obj(a);
  if(head.alg!=="RS256"||!head.kid||typeof head.kid!=="string"||head.crit||head.jku||head.jwk)throw Error("header");
  // Refetch trusted keyset per request for the lab. Never use a token-supplied URL.
  const response=await fetchKeys(env.ISSUER+"/cdn-cgi/access/certs",{redirect:"error",cache:"no-store"});
  if(!response.ok)throw Error("identity");
  const matches=(await response.json()).keys.filter(k=>k.kid===head.kid);
  const [jwk]=matches;
  if(matches.length!==1||jwk.kty!=="RSA"||jwk.alg&&jwk.alg!=="RS256"||jwk.use&&jwk.use!=="sig")throw Error("key");
  const pub=await crypto.subtle.importKey("jwk",jwk,{name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"},false,["verify"]);
  if(pub.algorithm.modulusLength<2048||!await crypto.subtle.verify(pub.algorithm,pub,bytes(s),utf(a+"."+b)))throw Error("signature");
  const claims=obj(b),now=Math.floor(Date.now()/1000);
  if(claims.iss!==env.ISSUER||!Array.isArray(claims.aud)||!claims.aud.includes(env.AUDIENCE)||
    !Number.isSafeInteger(claims.exp)||now>=claims.exp||!Number.isSafeInteger(claims.iat)||claims.iat>now||
    claims.nbf!==undefined&&(!Number.isSafeInteger(claims.nbf)||claims.nbf>now)||
    !claims.sub||typeof claims.sub!=="string"||claims.type!=="app")throw Error("claims");
  return claims.sub;
}
export async function handle(request,env,fetchKeys){
  const headers={"Cache-Control":"private, no-store","Content-Type":"application/json","X-Content-Type-Options":"nosniff"};
  const deny=()=>new Response(null,{status:403,headers});
  try{
    const u=new URL(request.url);
    if(u.protocol!=="https:"||u.origin!==env.ORIGIN||u.search||request.method!=="POST"||
      request.headers.get("Origin")!==u.origin||request.headers.get("Content-Type")!=="application/json")return deny();
    const sub=await identity(request.headers.get("Cf-Access-Jwt-Assertion"),env,fetchKeys);
    // A dedicated server-side registry must bind an unexpired device proof to the Access subject.
    const actor=await env.DEVICES.authorize(sub,request.headers.get("Cookie"));
    if(!actor||actor.sub!==sub||!["family","manager"].includes(actor.role)||!/^demo-[ab]$/.test(actor.partition))return deny();
    if(u.pathname==="/admin/status"&&actor.role==="manager")
      return new Response(JSON.stringify({revision:env.REVISION}),{headers});
    if(u.pathname!=="/private/data"||!["1","2"].includes(env.REVISION))return deny();
    const key=actor.partition+"/fixture-"+env.REVISION+".json";
    const data=await env.PRIVATE.get(key);
    if(!data||data.size>4000000)return deny();
    const body=await data.arrayBuffer();
    const sum=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",body)),x=>x.toString(16).padStart(2,"0")).join("");
    if(sum!==env.HASHES[key])return deny();
    return new Response(body,{headers});
  }catch{return deny();}
}
export default {fetch:(request,env)=>handle(request,env)};
