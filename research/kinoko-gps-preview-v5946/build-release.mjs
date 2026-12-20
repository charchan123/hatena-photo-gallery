// Build reproducible shell metadata and server allowlist. No network, no user inputs.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const dir=new URL('./',import.meta.url);
const read=name=>readFileSync(new URL(name,dir));
const write=(name,data)=>writeFileSync(new URL(name,dir),data);
const sha=buf=>createHash('sha256').update(buf).digest('hex');
const files=['index.html','navigation.js','pwa.css','pwa.js','maps.css','map-store.js','map-render.js','map-ui.js','replay.js','history.css','vault.js','search.js','voice.js','ui451.js','improvements.css','field.js','field.css','manifest.webmanifest','icon-192.png','icon-512.png','icon-maskable.png'];
const assets=Object.fromEntries(files.map(name=>{const b=read(name);return [name,{bytes:b.length,sha256:sha(b)}]}));
const version=process.argv[2]||'5.9 Preview 4.6.1';
const changes=process.argv[3]||'表示領域に合わせて探索・再生の主要操作を確保。地図・暗号化履歴互換。実GPSは一時表示のみ。';
const template=read('sw-template.js').toString();
const build=sha(JSON.stringify({version,changes,assets,worker:sha(template)})).slice(0,24);
const release={version,build,changes,assets};
write('sw.js',template.replace('/*__RELEASE__*/',JSON.stringify(release)));
const list=Object.fromEntries([...files,'sw.js'].map(name=>{const b=read(name);return [name,{bytes:b.length,sha256:sha(b)}]}));
write('package-integrity.json',JSON.stringify({version,build,files:list},null,2)+'\n');
console.log(version+' / '+build);
