import {test} from "node:test";
import assert from "node:assert/strict";
import {randomUUID,generateKeyPairSync,sign} from "node:crypto";
import {join} from "node:path";
import {tmpdir} from "node:os";
import {mkdtempSync,rmSync} from "node:fs";
import {Registry} from "./registry.mjs";
import {gate,issuer} from "./gate.mjs";
const origin="https://example.invalid";
function setup(t){
  const tmp=mkdtempSync(join(tmpdir(),"gates-")),db=new Registry(join(tmp,"ledger"));
  const access=issuer(),app=gate(db,access);
  t.after(()=>{db.close();rmSync(tmp,{recursive:true,force:true});});
  return {app,db,access};
}
async function login(app,user="family",pair=generateKeyPairSync("ec",{namedCurve:"P-256"}),device=randomUUID()){
  const key=pair.publicKey.export({format:"jwk"});
  const signature=parts=>sign("sha256",Buffer.from(JSON.stringify(parts)),{key:pair.privateKey,dsaEncoding:"ieee-p1363"}).toString("base64url");
  const call=(endpoint,args={},sid,store)=>app.handle("/api/"+endpoint,{user,device,...args},sid,origin,store);
  const code=app.codes.get(user);
  const {value:{nonce}}=await call("challenge",{code});
  await assert.rejects(call("challenge",{code}));
  const input={key,nonce,signature:signature(["lab56",origin,user,device,nonce])};
  const session=(await call("login",input)).cookie;
  await assert.rejects(call("login",input));
  const proof=async(endpoint,fields={})=>{
    const {value:{nonce}}=await call("proof",{},session);
    return {...fields,nonce,signature:signature(["request56",origin,user,device,nonce,"/api/"+endpoint,fields.target??null,fields.revision??null])};
  };
  const use=async(endpoint,fields,store)=>call(endpoint,await proof(endpoint,fields),session,store);
  return {device,use,call,proof,session,pair};
}
test("single use and privilege boundaries with signed synthetic Access identities",async t=>{
  const {app,access}=setup(t);
  const [a,b]=await Promise.all([login(app),login(app,"guest")]);
  const p=await a.proof("status");
  await a.call("status",p,a.session);
  await assert.rejects(a.call("status",p,a.session));
  await assert.rejects(a.call("status",{},a.session));
  await assert.rejects(a.call("status",await a.proof("status"),b.session));
  await assert.rejects(a.call("devices",await a.proof("status"),a.session));
  await assert.rejects(a.use("manage",{revision:0}));
  await assert.rejects(a.use("revoke",{target:b.device}));
  await assert.rejects(login(app,"family",undefined,a.device));
  await b.use("devices");
  access.rotate();
  await assert.rejects(b.use("status"));
});
test("revocation wins against delayed object read and a pending login",async t=>{
  const {app,db,access}=setup(t);
  const a=await login(app),b=await login(app),guest=await login(app,"guest");
  const pending=(await a.call("challenge",{code:app.codes.get("family")})).value.nonce;
  const earlier=await a.proof("status");
  let release,started;
  const io=new Promise(ok=>release=ok),start=new Promise(ok=>started=ok);
  const delayed=a.use("data",{}, {read:()=>{started();return io;}});
  await start;await b.use("revoke",{target:a.device});release({});
  const result=await delayed;
  assert.throws(result.check);
  const signed=sign("sha256",Buffer.from(JSON.stringify(["lab56",origin,"family",a.device,pending])),
    {key:a.pair.privateKey,dsaEncoding:"ieee-p1363"}).toString("base64url");
  await assert.rejects(a.call("login",{nonce:pending,key:a.pair.publicKey.export({format:"jwk"}),signature:signed}));
  assert.equal((await a.call("status",earlier,a.session)).status,401);
  await assert.rejects(login(app,"family",a.pair,a.device));
  const replaced=gate(db,access);
  await assert.rejects(login(replaced,"family",a.pair,a.device));
  await login(replaced,"family",b.pair,b.device);
  await guest.use("status");
});
test("unknown device, rate limit and unavailable identity verifier",async t=>{
  const {app,access}=setup(t);
  const a=await login(app);
  access.validate=async()=>{throw Error("offline");};
  await assert.rejects(a.use("status"));
  // Two attempts were consumed during enrollment and code replay.
  for(let i=0;i<10;i++)await assert.rejects(a.call("challenge",{code:"invalid"}));
  assert.equal((await a.call("challenge",{code:"invalid"})).status,429);
  assert.equal((await a.call("proof")).status,401);
});

import {worker} from "./worker.mjs";
test("isolated Worker requires Access subject AND action proof and checks after object read",async t=>{
  const {app,access}=setup(t);
  const a=await login(app);
  let change=false,reads=0;
  const fetch=worker({access,gate:app,allowed:()=>true,objects:{async read(user,revision){
    reads++;if(change)access.rotate();return {user,revision};
  }}});
  const jwt=access.issue("family");
  const request=(token,proof,extra={})=>fetch(new Request(origin+"/api/data",{
    method:"POST",headers:{Cookie:"__Host-lab56="+a.session,Origin:origin,
      "Content-Type":"application/json","Cf-Access-Jwt-Assertion":token,...extra},
    body:JSON.stringify({user:"family",device:a.device,...proof})}));
  const proof=await a.proof("data");
  for(const tok of ["",jwt.slice(0,-4),access.issue("guest")])assert.equal((await request(tok,proof)).status,403);
  assert.equal((await request(jwt,proof,{Origin:"https://wrong.invalid"})).status,403);
  assert.equal((await request(jwt,{})).status,403);
  assert.equal(reads,0);
  const ok=await request(jwt,proof);
  assert.equal(ok.headers.get("Cache-Control"),"private, no-store");
  assert.deepEqual(await ok.json(),{user:"family",revision:1});
  assert.equal((await request(jwt,proof)).status,403);
  change=true;
  assert.equal((await request(jwt,await a.proof("data"))).status,403);
  assert.equal(reads,2);
});
