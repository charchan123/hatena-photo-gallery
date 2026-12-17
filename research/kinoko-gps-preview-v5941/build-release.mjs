// Build reproducible shell metadata and server allowlist. No network, no user inputs.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const dir=new URL('./',import.meta.url);
const read=name=>readFileSync(new URL(name,dir));
const write=(name,data)=>writeFileSync(new URL(name,dir),data);
const sha=buf=>createHash('sha256').update(buf).digest('hex');
const files=['index.html','pwa.css','pwa.js','manifest.webmanifest','icon-192.png','icon-512.png','icon-maskable.png'];
const assets=Object.fromEntries(files.map(name=>{const b=read(name);return [name,{bytes:b.length,sha256:sha(b)}]}));
const version=process.argv[2]||'5.9 Preview 4.1';
const changes=process.argv[3]||'PC切断後のオフライン起動基盤、ホーム画面追加、更新確認・破損検知。地図取得は停止。';
const template=read('sw-template.js').toString();
const build=sha(JSON.stringify({version,changes,assets,worker:sha(template)})).slice(0,24);
const release={version,build,changes,assets};
write('sw.js',template.replace('/*__RELEASE__*/',JSON.stringify(release)));
const list=Object.fromEntries([...files,'sw.js'].map(name=>{const b=read(name);return [name,{bytes:b.length,sha256:sha(b)}]}));
write('package-integrity.json',JSON.stringify({version,build,files:list},null,2)+'\n');
console.log(version+' / '+build);
