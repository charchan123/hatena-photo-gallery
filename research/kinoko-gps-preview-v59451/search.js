'use strict';
// Search is memory-only. Preserve the span of the original Unicode cluster
// through width, kana, case and combining-mark normalization.
const HistorySearch=(()=>{
 function mapped(value){
  const src=String(value),groups=[];let i=0;
  for(const ch of src){
   const tail=groups.at(-1);
   if(tail&&(/[\p{M}\uFF9E\uFF9F]/u.test(ch))){tail.text+=ch;tail.end+=ch.length}
   else groups.push({text:ch,start:i,end:i+ch.length});
   i+=ch.length;
  }
  const spans=[];let text='';
  for(const g of groups){
   const n=g.text.normalize('NFKC').replace(/[ぁ-ゖ]/g,c=>String.fromCharCode(c.charCodeAt(0)+96)).toLocaleLowerCase('ja');
   text+=n;for(let j=0;j<n.length;j++)spans.push(g);
  }
  return {text,spans};
 }
 const key=v=>mapped(v).text;
 function mark(node,value,query){
  const s=String(value),{text,spans}=mapped(s),ranges=[];
  if(query)for(let i=text.indexOf(query);i!==-1;i=text.indexOf(query,i+1)){
   const a=spans[i].start,b=spans[i+query.length-1].end,last=ranges.at(-1);
   if(last&&a<last[1])last[1]=Math.max(b,last[1]);else ranges.push([a,b]);
  }
  let pos=0;
  for(const [a,b] of ranges){node.append(document.createTextNode(s.slice(pos,a)));const m=document.createElement('mark');m.textContent=s.slice(a,b);node.append(m);pos=b}
  node.append(document.createTextNode(s.slice(pos)));return node;
 }
 const ids=['historyQuery','historyDate','historyKind','historyTimeRange','historyDistRange','historyMinTime','historyMaxTime','historyMinDist','historyMaxDist'];
 function clear(){for(const id of ids)$(id).value='';$('historyTimeCustom').hidden=$('historyDistCustom').hidden=true;$('historyFilterError').hidden=true;$('historyFilterError').textContent=''}
 function range(kind,mult){
  const choice=$('history'+kind+'Range').value;
  const custom=choice==='custom';$('history'+kind+'Custom').hidden=!custom;
  if(!choice)return [0,Infinity];
  const a=$('historyMin'+kind),b=$('historyMax'+kind);
  const [min,max]=custom?[a.value,b.value]:choice.split(',');
  if(custom&&(!a.validity.valid||!b.validity.valid))throw Error('範囲は0以上の数値で入力してください。');
  const lo=(min===''?0:Number(min))*mult,hi=max===''?Infinity:Number(max)*mult;
  if(!Number.isFinite(lo)||lo<0||hi<=lo||Number.isNaN(hi))throw Error('最小値より大きい最大値を指定してください。');
  return [lo,hi];
 }
 return Object.freeze({key,mark,clear,range,ids});
})();
