// Isolated Request/Response adapter. Bind only an in-memory issuer, device gate and fake objects.
// No deployment configuration. A fresh Access assertion is mandatory even after enrollment.
const origin="https://example.invalid";
const routes=new Set(["challenge","login","logout","proof","status","devices","revoke","manage","data"]
  .map(x=>"/api/"+x));
export function worker({access,gate,objects,allowed}){
  return async request=>{
    const headers=new Headers({"Cache-Control":"private, no-store","Content-Type":"application/json",
      "X-Content-Type-Options":"nosniff","Cross-Origin-Resource-Policy":"same-origin"});
    const deny=()=>new Response(null,{status:403,headers});
    try{
      const u=new URL(request.url),h=request.headers;
      if(!allowed()||u.origin!==origin||!routes.has(u.pathname)||request.url!==origin+u.pathname||
         h.get("Origin")!==origin||h.get("Content-Type")!=="application/json"||request.method!=="POST")return deny();
      const token=h.get("Cf-Access-Jwt-Assertion");
      const subject=await access.validate(token);
      const reader=request.body.getReader(),dec=new TextDecoder("utf-8",{fatal:true});
      let size=0,text="";
      for(;;){
        const {done,value}=await reader.read();
        if(done)break;
        if((size+=value.length)>4096){await reader.cancel();return deny();}
        text+=dec.decode(value,{stream:true});
      }
      const body=JSON.parse(text+dec.decode());
      if(subject!==body.user)return deny();
      const cookies=(h.get("Cookie")||"").split(/;\s*/).filter(s=>s.startsWith("__Host-lab56="));
      if(cookies.length>1)return deny();
      const sid=cookies[0]?.slice("__Host-lab56=".length);
      if(await access.validate(token)!==subject)return deny();
      const packet=await gate.handle(u.pathname,body,sid,origin,objects);
      if(packet.status)return deny();
      if(await access.validate(token)!==subject)return deny();
      packet.check?.();
      if(packet.cookie!==undefined)headers.set("Set-Cookie","__Host-lab56="+packet.cookie+
        "; Secure; HttpOnly; Path=/; SameSite=Strict"+(packet.cookie?"":"; Max-Age=0"));
      return Response.json(packet.value,{headers});
    }catch{return deny();}
  };
}
