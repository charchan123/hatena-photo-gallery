'use strict';
const check=v=>{if(!v)throw Error('invalid')},$=id=>document.getElementById(id);
let draw,k,point,r;
for(let id of ['motosu','asagiri','summit','fuji','valley','lake'])$('region').add(new Option(MAPS[id].title,id));
function update(){
 const m=MAPS[k],z=+$('zoom').value;
 r=+$('radius').value;
 const lat=KN.latlon(0,(m.y+m.h*point[1]/1024)/2**m.z)[0],w=40075016.686*Math.cos(lat*Math.PI/180)/2**z;
 const n=(Math.ceil(2*r/w)+1)**2;
 const edge=Math.min(point[0],point[1],1024-point[0],1024-point[1])*m.w/1024*w*2**(z-m.z);
 $('estimate').textContent=(r>=100&&r<=5000?'最大約 '+n+'枚　'+(n*50/1024).toFixed(2)+' MiB（50 KiB/枚と仮定）'+(edge<r?'　図外を含む可能性あり':''):'半径は100〜5000m')+' ／ 実際の保存　Z'+m.z+'・'+(m.bytes/1024).toFixed(0)+' KiB';
 draw?.()
}
function start(){
 k=$('region').value;point=[512,512];$('result').textContent='';
 draw=Terrain.board($('testmap'),k,{markers:()=>r>=100&&r<=5000?[{points:[point],map:k,kind:'circle',radius:r,draft:true}]:[],choose:v=>{point=v;update()}});update()
}
$('region').onchange=start;$('radius').oninput=$('zoom').onchange=update;
$('save').onclick=async()=>{
 try{let name=k,b=await Terrain.verify(name);if(name!==k)return;
 let u=URL.createObjectURL(b),a=document.createElement('a');a.href=u;a.download='trial-'+name+'.kmap';a.click();setTimeout(()=>URL.revokeObjectURL(u),30000);$('result').textContent='照合済み。ダウンロード先で保存を確認してください。'}
 catch{$('result').textContent='照合できません。保存を中止しました。'}
};start()
