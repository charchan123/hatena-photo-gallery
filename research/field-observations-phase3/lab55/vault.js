// All byte strings in envelopes are canonical unpadded base64url.
const subtle=crypto.subtle, utf=s=>new TextEncoder().encode(s), json=JSON.stringify;
const random=n=>crypto.getRandomValues(new Uint8Array(n));
const encode=b=>{
  let s="";
  for(let i=0;i<b.length;i+=16384)s+=String.fromCharCode(...b.subarray(i,i+16384));
  return btoa(s).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"");
};
function decode(s,n){
  if(typeof s!=="string"||!/^[\w-]+$/.test(s))throw Error("format");
  const b=Uint8Array.from(atob(s.replaceAll("-","+").replaceAll("_","/")),c=>c.charCodeAt(0));
  if(encode(b)!==s||(n&&n!==b.length))throw Error("format");
  return b;
}
const format="kinoko/synthetic/55/1";
const derive=async(secret,salt,use,pass)=>{
  const k=await subtle.importKey("raw",pass?utf(secret):secret,pass?"PBKDF2":"HKDF",false,["deriveKey"]);
  const spec=pass?{name:"PBKDF2",iterations:600000}:{name:"HKDF",info:use};
  return subtle.deriveKey({...spec,salt,hash:"SHA-256"},k,{name:"AES-GCM",length:256},false,["encrypt","decrypt"]);
};
// Independent subkey and IV per operation, including retries after aborted writes.
async function codec(secret,context,pass,message,box){
  const aad=utf(json([format,...context])),salt=box?decode(box.s,32):random(32);
  const key=await derive(secret,salt,aad,pass);
  const iv=box?decode(box.i,12):random(12);
  const params={name:"AES-GCM",iv,additionalData:aad,tagLength:128};
  if(box){
    if(Object.keys(box).sort().join()!=="c,i,s")throw Error("shape");
    return JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(await subtle.decrypt(params,key,decode(box.c))));
  }
  if(message===undefined)throw Error("missing");
  return {s:encode(salt),i:encode(iv),c:encode(new Uint8Array(await subtle.encrypt(params,key,utf(json(message)))))};
}
export async function digest(s){
  return Array.from(new Uint8Array(await subtle.digest("SHA-256",utf(s))),x=>x.toString(16).padStart(2,"0")).join("");
}
export async function backup(user,body){
  const key=random(32);
  return {key:encode(key),file:json({format,box:await codec(key,["backup",user],false,body)})};
}
export function unpack(user,key,value){
  if(value.format!==format||Object.keys(value).sort().join()!=="box,format")throw Error("format");
  return codec(decode(key,32),["backup",user],false,undefined,value.box);
}
function database(){
  return new Promise((ok,no)=>{
    const req=indexedDB.open("field-lab55",1);
    req.onupgradeneeded=()=>["state","mark","data"].forEach(s=>req.result.createObjectStore(s));
    req.onerror=()=>no(req.error);
    req.onsuccess=()=>ok(req.result);
  });
}
function transaction(db,user,previous,next,data,include=false){
  return new Promise((ok,no)=>{
    const t=db.transaction(data||include?["state","mark","data"]:["state","mark"],
      next?"readwrite":"readonly",{durability:"strict"});
    const s=t.objectStore("state"),m=t.objectStore("mark");
    const head=s.get(user),mark=m.get(user),pack=include?t.objectStore("data").get(user):null;
    t.onabort=()=>no(t.error||Error("conflict"));
    t.oncomplete=()=>ok([head.result,pack?.result]);
    mark.onsuccess=()=>{
      const row=head.result;
      if(row?.seq!==mark.result||next&&(row?.seq!==previous?.seq||row?.device!==previous?.device)){
        t.abort();return;
      }
      if(next){
        try{
          s.put(next,user);m.put(next.seq,user);
          if(data)t.objectStore("data").put(data,user);
        }catch(error){t.abort();no(error);}
      }
    };
  });
}
export async function openVault(user,phrase,create){
  const db=await database();
  let [head,pack]=await transaction(db,user,null,null,null,true);
  const device=head?.device??crypto.randomUUID();
  const label=["device",user,device];
  if(!head&&(!create||pack))throw Error("register");
  const root=head?decode(await codec(phrase,label,true,undefined,head.wrap),32):random(32);
  const stateTag=seq=>["state",user,device,seq];
  const read=row=>codec(root,stateTag(row.seq),false,undefined,row.body);
  let state=head?await read(head):{items:{},branches:[],seen:0};
  let data=head?await codec(root,["data",user,device,state.hash],false,undefined,pack):null;
  if(head&&(head.format!==format||state.hash!==await digest(json(data))||state.binding!==await digest(json(head.wrap))))throw Error("pack");
  async function commit(change,replacement,newPhrase){
    const candidate={...state,...change,seen:change.issued??Math.max(Date.now(),state.seen)};
    let fresh;
    if(replacement){
      candidate.hash=await digest(json(replacement));
      fresh=await codec(root,["data",user,device,candidate.hash],false,replacement);
    }
    const seq=(head?.seq||0)+1;
    const wrap=(!head||newPhrase)?await codec(newPhrase||phrase,label,true,encode(root)):head.wrap;
    candidate.binding=await digest(json(wrap));
    const next={device,format,wrap,seq,body:await codec(root,stateTag(seq),false,candidate)};
    // Before commit check decryption. Then wait for strict transaction completion and a separate read.
    if(json(await read(next))!==json(candidate))throw Error("verification");
    await transaction(db,user,head,next,fresh);
    const [saved,copy]=await transaction(db,user,null,null,null,!!fresh);
    if(json(saved)!==json(next)||json(await read(saved))!==json(candidate)||
       fresh&&json(await codec(root,["data",user,device,candidate.hash],false,undefined,copy))!==json(replacement))
      throw Error("reload");
    head=saved;state=candidate;
    if(fresh)data=replacement;
    phrase="";
  }
  let chain=Promise.resolve(),count=0;
  function save(...args){
    count++;
    const job=chain.catch(()=>{}).then(()=>commit(...args)).finally(()=>count--);
    chain=job;
    return job;
  }
  return {device,user,save,get state(){return state;},get data(){return data;},
    get pending(){return count>0;},flush:()=>chain};
}
