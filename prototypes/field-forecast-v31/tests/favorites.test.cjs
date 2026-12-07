const test = require("node:test");
const assert = require("node:assert/strict");
const f = require("../favorites");
const m = require("../model");
const species = [{id:"shiitake",name:"シイタケ"}];
const photo = (url,extra={}) => ({
  observation_id:url,src:url,gallery_name:"シイタケ",mushroom_master_id:"shiitake",
  classification:{status:"confirmed_named_mushroom",subject_type:"mushroom",subject_state_status:"accepted_subject",
    taxonomy_match_type:"canonical_exact",taxonomy_canonical_name:"シイタケ"},...extra
});
const fixture="https://fixture.invalid/";
const portal = observations => ({version:1,production:{cutover_active:true},observations,
  subjects:[{gallery_name:"シイタケ",mushroom_master_id:"shiitake",taxonomy:{subject_type:"mushroom",canonical_name:"シイタケ"}}]});

test("verified mapping, normalizing query, excludes uncertain and duplicate observations",()=>{
  const rows=[photo(fixture+"a"),photo(fixture+"b"),photo(fixture+"c"),photo(fixture+"c?width=2"),
    photo(fixture+"denied",{retired:true}),photo(fixture+"gone",{deleted:true}),photo(fixture+"unknown",{classification:{}}),
    photo(fixture+"mixed",{multi_subject:true}),photo(fixture+"reset",{classification:{...photo("").classification,subject_state_status:"reset_by_rejected_boundary"}}),
    photo(fixture+"candidate",{classification:{...photo("").classification,status:"confirmed_mushroom_candidate_name"}})];
  const index=f.photoIndex(portal(rows),species);
  assert.deepEqual([...index.keys()],[fixture+"a",fixture+"b"]);
  const auto=raw=>[...f.automatic(JSON.stringify(raw),index)];
  assert.deepEqual(auto({[fixture+"a?width=10"]:true,[fixture+"b"]:true}),["shiitake"]);
  assert.deepEqual(auto({[fixture+"a"]:false,[fixture+"b"]:true}),["shiitake"]);
  assert.deepEqual(auto({[fixture+"a"]:false,[fixture+"b"]:false,[fixture+"c"]:true,[fixture+"gone"]:true}),[]);
  assert.deepEqual([...f.automatic("[broken",index)],[]);
});
test("explicit include/exclude take priority, reset restores automatic state, no photo writes",()=>{
  const photoRaw='{"https://fixture.invalid/a":true}';
  const values=new Map([[f.PHOTO_KEY,photoRaw]]);
  const s=f.createStore(()=>({getItem:key=>values.get(key)??null,setItem:(key,value)=>{
    assert.equal(key,f.KEY);
    values.set(key,value);
  }}),new Set(["shiitake"]));
  const auto=f.automatic(s.photos(),new Map([[fixture+"a","shiitake"]]));
  const active=(a=auto)=>f.active("shiitake",s.overrides,a);
  assert.equal(active(),true);
  s.set("shiitake","exclude"); assert.equal(active(),false);
  s.set("shiitake",null); assert.equal(active(),true);
  s.set("shiitake","include"); assert.equal(active(new Set()),true);
  const reload=f.createStore(()=>({getItem:key=>values.get(key)??null}),new Set(["shiitake"]));
  reload.refresh();
  assert.equal(reload.overrides.get("shiitake"),"include");
  assert.equal(values.get(f.PHOTO_KEY),photoRaw);
});
test("blocked reads/writes and corrupt data give an in-memory fallback",()=>{
  for(const storage of [()=>{throw Error("blocked");},()=>({getItem:()=>"{",setItem:()=>{throw Error("quota");}})]){
    const s=f.createStore(storage,new Set(["shiitake"]));
    s.refresh(); s.set("shiitake","include"); s.refresh();
    assert.equal(s.persistent,false);
    assert.equal(s.overrides.get("shiitake"),"include");
  }
});
test("filtering to zero does not erase pre-filter observation coverage",()=>{
  const frame=m.period("2026-12-06",0);
  const records=[{area:"22",i:0,date:"2025-12-01"},{area:"22",i:0,date:"2026-12-04"}];
  assert.equal(m.summarize(records,frame,"all",null,new Set()).supported,true);
  assert.equal(m.summarize(records,frame,"all",1,new Set([0])).primary,0);
  assert.equal(m.summarize(records,frame,"all",null,new Set([0])).primary,1);
});
