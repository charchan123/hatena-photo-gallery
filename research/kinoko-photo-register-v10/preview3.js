'use strict';
// Narrow, bounded reader for closed Preview 3 SQLite files. Never executes database SQL.
// Only ordinary UTF-8 table leaf/interior pages and short, wholly local records.
function preview3(buffer){
 const v=new DataView(buffer),utf=new TextDecoder('utf-8',{fatal:true});
 function check(x){if(!x)throw Error('Unsupported Preview 3 file')}
 const text=(a,b)=>utf.decode(new Uint8Array(buffer,a,b-a)),u=i=>v.getUint16(i),l=i=>v.getUint32(i);
 check(v.byteLength>=512&&v.byteLength<=67108864&&text(0,16)==='SQLite format 3\0');
 const size=u(16)===1?65536:u(16),pages=v.byteLength/size;
 check(size>=512&&!(size&(size-1))&&pages===l(28)&&v.getUint8(18)===1&&v.getUint8(19)===1&&v.getUint8(20)===0&&l(56)===1&&l(24)===l(92));
 const visited=new Set();
 function walk(page,fields,emit,depth=0){
  check(Number.isInteger(page)&&page>0&&page<=pages&&!visited.has(page)&&depth<20);visited.add(page);
  const start=(page-1)*size,end=start+size,h=start+(page===1?100:0),type=v.getUint8(h),num=u(h+3);
  check(type===5||type===13);let ptr=h+(type===5?12:8);
  check(ptr+num*2<=end);
  for(let i=0;i<num;i++){
   let at=start+u(ptr+2*i);check(at>=ptr+num*2&&at<end);
   if(type===5){check(at+4<=end);walk(l(at),fields,emit,depth+1);continue}
   function variable(){let a=0;for(let i=0;i<6;i++){check(at<end);let b=v.getUint8(at++);a=128*a+(b&127);if(b<128)return a}throw Error('Unsupported varint')}
   const bytes=variable();variable();const to=at+bytes;check(bytes<=size-35&&to<=end);
   const first=at,head=first+variable();check(head<=to);let serial=[];
   while(at<head){check(serial.length<32);serial.push(variable())}
   check(at===head);
   const row=[];
   for(let [k,t] of serial.entries()){
    check(t!==10&&t!==11);
    const n=t<10?[0,1,2,3,4,6,8,8,0,0][t]:Math.floor((t-12)/2);
    check(at+n<=to);
    if(fields.includes(k)){
     if(t===0)row[k]=null;
     else if(t>=13&&t%2)row[k]=text(at,at+n);
     else if(t>=1&&t<=6){let a=0n;for(let j=0;j<n;j++)a=a*256n+BigInt(v.getUint8(at+j));row[k]=a>BigInt(Number.MAX_SAFE_INTEGER)?a.toString():Number(a)}
     else if(t===8||t===9)row[k]=t-8;
     else check(false)
    }
    at+=n
   }
   check(at===to);emit(row)
  }
  if(type===5)walk(l(h+8),fields,emit,depth+1)
 }
 let root;walk(1,[0,1,3,4],([kind,name,_,r,sql])=>{
 if(kind==='table'&&name==='photos'){
 let columns=sql.slice(sql.indexOf('(')+1,sql.lastIndexOf(')')).split(',').map(s=>s.trim().split(/\s/)[0]).join(' ');
 check(/^path stem kind size mtime seen status sha lat lon alt date offset model format exif warning( subsec( hints)?)?$/.test(columns));root=r
 }});
 let rows=[],generation;
 walk(root,[0,2,5,6,7,11,12,13,17,18],a=>{
  check(rows.length<100000&&a[6]==='ok'&&a[5]!=null&&(!generation||generation===a[5]));
  generation=a[5];check(/^[0-9a-f]{64}$/.test(a[7])&&typeof a[0]==='string');
  rows.push({SourceFile:a[0],SHA256:a[7],DateTimeOriginal:a[11],OffsetTimeOriginal:a[12],Model:a[13],SubSecTimeOriginal:a[17],focus_hint:!!a[18]?.includes('FocusBracket')})
 });
 const result=manifest(JSON.stringify(rows));check(result.length===rows.length);return result
}
