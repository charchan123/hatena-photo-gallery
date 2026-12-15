import test from "node:test";
import assert from "node:assert/strict";
import {backup,unpack} from "./vault.js";
test("random backup keys, independent salt/IV, subject and format binding",async()=>{
  const keys=new Set(),salts=new Set(),ivs=new Set();
  for(let i=0;i<100;i++){
    const {file,key}=await backup("family",{id:i}),document=JSON.parse(file);
    assert.equal((await unpack("family",key,document)).id,i);
    keys.add(key);salts.add(document.box.s);ivs.add(document.box.i);
    await assert.rejects(unpack("guest",key,document));
    assert.throws(()=>unpack("family",key,{...document,format:"other"}));
  }
  assert.ok([keys,salts,ivs].every(s=>s.size===100));
});
