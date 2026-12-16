// Local R2 substitute. Only pins generated with this synthetic installation are trusted.
import {readFile} from "node:fs/promises";
import {hash,requireOK,accounts} from "./registry.mjs";
import {pins} from "./pins.mjs";
export async function read(user,revision){
  requireOK(Object.hasOwn(accounts,user)&&[1,2].includes(revision));
  const name=user+"-"+revision+".json";
  requireOK(Object.hasOwn(pins,name));
  const raw=await readFile(new URL("./private/"+name,import.meta.url));
  requireOK(raw.length<=4000000&&hash(raw)===pins[name]);
  const value=raw.toString("utf8"),doc=JSON.parse(value);
  requireOK(doc.account===user&&doc.revision===revision&&doc.source==="lab54");
  return {value,hash:pins[name]};
}
