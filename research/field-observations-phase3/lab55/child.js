"use strict";
const Lab=window.name==="validator"?{...parent.bridge,store:{getItem:()=>null,setItem:()=>{},removeItem:()=>{}},flush:async()=>{},handoff:""}:parent.bridge;
if(!Lab)location.replace("/");
globalThis.NAV_DATA=Lab.data;
globalThis.NAV_REPRESENTATIVE_PHOTOS=NAV_DATA.sampleImage;
for(const name of ["pointerdown","keydown","input","scroll"])addEventListener(name,Lab.touch,true);
document.addEventListener("click",e=>{
  const link=e.target.closest("a[href]");
  if(!link)return;
  if(link.origin===location.origin&&["/index.html","/diary.html"].includes(link.pathname)){
    e.preventDefault();
    Lab.go(link.pathname==="/diary.html");
  }else if(!navigator.onLine){
    e.preventDefault();Lab.write("図鑑は通信が戻ってから開けます。");
  }
},true);
document.querySelectorAll("form,input,textarea").forEach(f=>f.autocomplete="off");
