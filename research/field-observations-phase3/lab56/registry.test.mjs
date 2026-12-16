import {test} from "node:test";
import assert from "node:assert/strict";
import {join} from "node:path";
import {tmpdir} from "node:os";
import {mkdtempSync,rmSync,copyFileSync} from "node:fs";
import {randomUUID,generateKeyPairSync} from "node:crypto";
import {Registry,TTL} from "./registry.mjs";
const key=()=>generateKeyPairSync("ec",{namedCurve:"P-256"}).publicKey.export({format:"jwk"});
const setup=t=>{
  const tmp=mkdtempSync(join(tmpdir(),"registry-")),root=join(tmp,"db");
  t.after(()=>rmSync(tmp,{force:true,recursive:true}));
  return {tmp,root,db:new Registry(root)};
};
test("reopen, enrollment generation, revocation, separate authority and recovery",t=>{
  const {db,root,tmp}=setup(t),pub=key();
  const a=db.register("family",randomUUID(),pub,0),b=db.register("family",randomUUID(),key(),0);
  const other=db.register("guest",randomUUID(),key(),0);
  const admin=db.register("manager",randomUUID(),key(),0);
  assert.throws(()=>db.release(a,0));
  assert.throws(()=>db.revoke(admin,a.device));
  assert.throws(()=>db.revoke(a,other.device));
  db.release(admin,0);
  db.close();
  const file=join(root,"registry.sqlite"),old=join(tmp,"prior"),latest=join(tmp,"latest");
  copyFileSync(file,old);
  const next=new Registry(root);
  assert.equal(next.list(a).length,2);
  assert.equal(next.access(admin,(_,cfg)=>cfg.revision),0);
  next.release(admin,1);
  next.revoke(b,a.device);
  next.close();
  const again=new Registry(root);
  assert.throws(()=>again.register("family",a.device,pub,a.epoch));
  assert.throws(()=>again.register("family",randomUUID(),pub,0));
  assert.throws(()=>again.access(a,()=>true));
  assert.equal(again.list(b).length,1);
  assert.throws(()=>again.access(b,()=>true,b.issued+TTL));
  again.close();
  copyFileSync(file,latest);copyFileSync(old,file);
  assert.throws(()=>new Registry(root));
  copyFileSync(latest,file);
  const recovered=new Registry(root);
  assert.throws(()=>recovered.lookup("family",a.device));
  recovered.close();rmSync(join(root,"witness.sqlite"));
  assert.throws(()=>new Registry(root));
});
test("parallel writers, stale login, transaction abort and fail closed",t=>{
  const {db,root}=setup(t),pub=key();
  const s=db.register("family",randomUUID(),pub,0);
  const concurrent=new Registry(root);
  const newer=concurrent.register("family",s.device,pub,1);
  assert.throws(()=>db.register("family",s.device,pub,1));
  assert.throws(()=>db.list(s));
  db.db.exec("CREATE TEMP TRIGGER interrupted BEFORE UPDATE ON witness.head BEGIN SELECT RAISE(ABORT,'storage'); END");
  assert.throws(()=>db.revoke(newer,s.device));
  assert.equal(concurrent.list(newer).length,1);
  concurrent.revoke(newer,s.device);
  assert.throws(()=>db.list(newer));
  db.close();concurrent.close();
});

import {execFile} from "node:child_process";
import {promisify} from "node:util";
test("fresh processes race for one epoch, then restart with a revoked identity",async t=>{
  const {db,root}=setup(t),pub=key(),id=randomUUID();
  db.register("guest",id,pub,0);
  db.close();
  const run=async op=>{
    const src=`
      import {Registry} from "${new URL("./registry.mjs",import.meta.url).href}";
      const db=new Registry(${JSON.stringify(root)}),id="${id}";
      try{
        if("${op}"==="revoke"){
          const d=db.get(id);
          db.revoke({device:id,user:d.owner,generation:d.generation,epoch:d.epoch,until:d.expires},id);
        }else db.register("guest",id,${JSON.stringify(pub)},1);
        console.log("ok");
      }catch(e){if(e.message!=="denied")throw e;console.log("denied");}
      finally{db.close();}
    `;
    return (await promisify(execFile)(process.execPath,["--input-type=module","-e",src])).stdout.trim();
  };
  assert.deepEqual((await Promise.all([run("reauth"),run("reauth")])).sort(),["denied","ok"]);
  assert.equal(await run("revoke"),"ok");
  const fresh=new Registry(root);
  assert.ok(fresh.get(id).revoked);
  assert.throws(()=>fresh.register("guest",id,pub,fresh.get(id).epoch));
  fresh.close();
});
