// Single-host synthetic registry. Attached rollback journals commit both files as one unit.
import {DatabaseSync} from "node:sqlite";
import {createPublicKey,createHash,randomUUID} from "node:crypto";
import {join} from "node:path";
import {existsSync,mkdirSync} from "node:fs";

export const TTL=12*3600000;
export const accounts=Object.freeze({family:"reader",guest:"reader",manager:"manager"});
export const hash=b=>createHash("sha256").update(b).digest("hex");
export function requireOK(ok){if(!ok)throw Error("denied");}
export function publicPart(jwk){
  requireOK(jwk?.kty==="EC"&&jwk.crv==="P-256"&&!Object.hasOwn(jwk,"d"));
  const point={kty:"EC",crv:"P-256",x:jwk.x,y:jwk.y};
  const pub=createPublicKey({key:point,format:"jwk"});
  const canonical=pub.export({format:"jwk"});
  requireOK(canonical.x===jwk.x&&canonical.y===jwk.y);
  return JSON.stringify(point);
}
const validID=id=>typeof id==="string"&&/^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(id);
export class Registry{
  constructor(root){
    const file=join(root,"registry.sqlite"),guard=join(root,"witness.sqlite");
    const first=!existsSync(root);
    if(first)mkdirSync(root,{mode:0o700});
    else requireOK(existsSync(file)&&existsSync(guard));
    this.db=new DatabaseSync(file,{allowExtension:false});
    try{
      const db=this.db;
      db.exec("PRAGMA busy_timeout=3000; PRAGMA trusted_schema=OFF; PRAGMA journal_mode=DELETE; PRAGMA synchronous=FULL");
      db.prepare("ATTACH DATABASE ? AS witness").run(guard);
      db.exec("PRAGMA witness.journal_mode=DELETE; PRAGMA witness.synchronous=FULL");
      if(first){
        db.exec(`BEGIN IMMEDIATE;
          CREATE TABLE settings(id INTEGER PRIMARY KEY CHECK(id=1),identity TEXT,seq INTEGER,revision INTEGER CHECK(revision IN (0,1,2))) STRICT;
          CREATE TABLE devices(id TEXT PRIMARY KEY,owner TEXT NOT NULL,pub TEXT UNIQUE NOT NULL,
            role TEXT NOT NULL,registered INTEGER NOT NULL,lastAuth INTEGER NOT NULL,expires INTEGER NOT NULL,
            generation INTEGER UNIQUE NOT NULL,epoch INTEGER NOT NULL,revoked INTEGER NOT NULL DEFAULT 0,
            revokedAt INTEGER, CHECK((revoked=1 AND revokedAt IS NOT NULL) OR (revoked=0 AND revokedAt IS NULL))) STRICT;
          CREATE INDEX by_owner ON devices(owner,revoked);
          CREATE TABLE audit(seq INTEGER PRIMARY KEY,action TEXT,actor TEXT,target TEXT,at INTEGER) STRICT;
          CREATE TABLE witness.head(id INTEGER PRIMARY KEY CHECK(id=1),seq INTEGER,digest TEXT) STRICT;`);
        db.prepare("INSERT INTO settings VALUES(1,?,0,1)").run(randomUUID());
        db.prepare("INSERT INTO witness.head VALUES(1,0,?)").run(this.fingerprint());
        db.exec("COMMIT");
      }
      this.read(()=>true);
    }catch(e){this.close();throw e;}
  }
  close(){this.db.close();}
  one(sql,...args){return this.db.prepare(sql).get(...args);}
  get(id){return this.one("SELECT * FROM devices WHERE id=?",id);}
  config(){return this.one("SELECT * FROM settings WHERE id=1");}
  fingerprint(){
    const contents=[this.config(),this.db.prepare("SELECT * FROM devices ORDER BY id").all(),
      this.db.prepare("SELECT * FROM audit ORDER BY seq").all()];
    return hash(JSON.stringify(contents));
  }
  transaction(work,action,actor,target,now){
    const db=this.db;
    db.exec("BEGIN IMMEDIATE");
    try{
      const cfg=this.config(),w=this.one("SELECT * FROM witness.head WHERE id=1");
      requireOK(w.seq===cfg.seq&&w.digest===this.fingerprint());
      const seq=cfg.seq+1;
      const result=work(seq,cfg);
      requireOK(!(result instanceof Promise));
      if(action){
        db.prepare("UPDATE settings SET seq=?").run(seq);
        db.prepare("INSERT INTO audit VALUES(?,?,?,?,?)").run(seq,action,actor,target,now);
        db.prepare("DELETE FROM audit WHERE seq<=?").run(seq-128);
        db.prepare("UPDATE witness.head SET seq=?,digest=?").run(seq,this.fingerprint());
      }
      db.exec("COMMIT");
      return result;
    }catch(e){db.exec("ROLLBACK");throw e;}
  }
  read(work){return this.transaction(work);}
  lookup(user,id){
    requireOK(Object.hasOwn(accounts,user)&&validID(id));
    return this.read(()=>{
      const row=this.get(id);
      requireOK(!row||row.owner===user&&!row.revoked);
      return row;
    });
  }
  register(user,id,key,expectedEpoch,now=Date.now()){
    requireOK(Object.hasOwn(accounts,user)&&validID(id));
    const pub=publicPart(key);
    return this.transaction(seq=>{
      const d=this.get(id),until=now+TTL;
      if(d){
        requireOK(d.owner===user&&!d.revoked&&d.pub===pub&&d.epoch===expectedEpoch&&d.lastAuth<=now);
        this.db.prepare("UPDATE devices SET lastAuth=?,expires=?,epoch=epoch+1 WHERE id=?").run(now,until,id);
      }else{
        requireOK(expectedEpoch===0);
        this.db.prepare("INSERT INTO devices VALUES(?,?,?,?,?,?,?,?,1,0,NULL)")
          .run(id,user,pub,accounts[user],now,now,until,seq);
      }
      const row=this.get(id);
      return {user,device:id,issued:now,until,generation:row.generation,epoch:row.epoch};
    },expectedEpoch?"reauth":"enroll",user,id,now);
  }
  authorized(s,now){
    const d=this.get(s.device);
    requireOK(d&&d.owner===s.user&&d.role===accounts[s.user]&&!d.revoked&&d.epoch===s.epoch&&
      d.generation===s.generation&&d.expires===s.until&&d.expires>now&&now>=d.lastAuth);
    return d;
  }
  access(s,work,now=Date.now()){
    return this.read((_,cfg)=>work(this.authorized(s,now),cfg));
  }
  list(s){
    return this.access(s,()=>this.db.prepare(
      "SELECT id,registered,lastAuth,expires,generation FROM devices WHERE owner=? AND revoked=0 ORDER BY generation"
    ).all(s.user));
  }
  revoke(s,id,now=Date.now()){
    requireOK(validID(id));
    this.transaction(()=>{
      this.authorized(s,now);
      const result=this.db.prepare("UPDATE devices SET revoked=1,revokedAt=?,epoch=epoch+1,expires=0 WHERE id=? AND owner=? AND revoked=0")
        .run(now,id,s.user);
      requireOK(result.changes===1);
    },"revoke",s.user,id,now);
  }
  release(s,revision,now=Date.now()){
    requireOK([0,1,2].includes(revision));
    this.transaction(()=>{
      requireOK(this.authorized(s,now).role==="manager");
      this.db.prepare("UPDATE settings SET revision=?").run(revision);
    },"version-"+revision,s.user,s.device,now);
  }
}
