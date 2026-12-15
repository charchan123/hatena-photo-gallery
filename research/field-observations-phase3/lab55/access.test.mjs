import test from "node:test";
import assert from "node:assert/strict";
import {generateKeyPairSync,sign,randomUUID,createHash} from "node:crypto";
import {handle} from "./access.mjs";
const pair=()=>generateKeyPairSync("rsa",{modulusLength:2048});
const a=pair(),b=pair(),now=Math.floor(Date.now()/1000),origin="https://synthetic.invalid";
let current=a,enabled=true,role="family";
const keys=async url=>{
  assert.equal(url,"https://demo.cloudflareaccess.com/cdn-cgi/access/certs");
  return Response.json({keys:[{kid:current===a?"a":"b",...current.publicKey.export({format:"jwk"})}]});
};
const principal=randomUUID(),cookie=randomUUID(),env={
  ORIGIN:origin,ISSUER:"https://demo.cloudflareaccess.com",AUDIENCE:randomUUID(),REVISION:"1",
  DEVICES:{authorize:async(sub,c)=>enabled&&sub===principal&&c===cookie&&{role,sub,partition:"demo-a"}},
  PRIVATE:{get:async k=>new Response(k)},HASHES:{}};
for(const i of [1,2]){
  const key="demo-a/fixture-"+i+".json";
  env.HASHES[key]=createHash("sha256").update(key).digest("hex");
}
function token(mod={},header={},key=a){
  const s=[{alg:"RS256",kid:key===a?"a":"b",...header},{iss:env.ISSUER,aud:[env.AUDIENCE],sub:principal,
    type:"app",iat:now,exp:now+120,...mod}].map(o=>Buffer.from(JSON.stringify(o)).toString("base64url")).join(".");
  return s+"."+sign("RSA-SHA256",Buffer.from(s),key.privateKey).toString("base64url");
}
async function call(jwt,path="/private/data",base=origin,c=cookie,site=origin){
  return handle(new Request(base+path,{method:"POST",headers:{Origin:site,"Content-Type":"application/json",
    Cookie:c,"Cf-Access-Jwt-Assertion":jwt}}),env,keys);
}
test("signed identity, rotation, partition and independent device gate",async()=>{
  const good=token();
  for(const bad of ["",token({exp:now}),token({iss:origin}),token({aud:["other"]}),token({nbf:now+80}),
    token({sub:randomUUID()}),token({},{alg:"none"}),token({},{kid:"a"},b),token({},{},b)])
    assert.equal((await call(bad)).status,403);
  for(const args of [["/admin/status"],["/private/data","https://other.invalid"],["/private/data?user=other"],
    [undefined,origin,""],[undefined,origin,cookie,"https://other.invalid"]])
    assert.equal((await call(good,...args)).status,403);
  for(const r of ["1","2","0","1"]){
    env.REVISION=r;
    const result=await call(good);
    assert.equal(result.headers.get("Cache-Control"),"private, no-store");
    assert.equal(result.status,r==="0"?403:200);
    if(r!=="0")assert.equal(await result.text(),"demo-a/fixture-"+r+".json");
  }
  current=b;assert.equal((await call(good)).status,403);
  const newer=token({},{},b);
  assert.equal((await call(newer)).status,200);
  role="manager";assert.equal((await call(newer,"/admin/status")).status,200);
  enabled=false;assert.equal((await call(newer)).status,403);
});
