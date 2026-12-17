// Fixed resource only. No directory browsing, telemetry or request logging.
import {createServer} from 'node:http';
import {readFileSync,existsSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {createInterface} from 'node:readline';
const page=readFileSync(new URL('./kinoko-gps-preview-v5921.html',import.meta.url));
const android=process.argv.includes('--android'),port=8592;
const endpoint='tcp:'+port, address='127.0.0.1:'+port;
const binary=new URL('./adb.exe',import.meta.url);
const adb=process.platform==='win32'&&existsSync(binary)?fileURLToPath(binary):'adb';
const run=(...args)=>spawnSync(adb,['-d',...args],{encoding:'utf8',timeout:10000,windowsHide:true});
let mapped=false;
function cleanup(){
 if(mapped){
  const r=run('reverse','--remove',endpoint);
  if(r.status!==0)console.error('USB接続を確認し、adb -d reverse --remove tcp:8592 を実行してください。');
  mapped=false
 }
}
process.on('exit',cleanup);
for(const sig of ['SIGINT','SIGTERM'])process.on(sig,()=>process.exit());
const server=createServer((request,response)=>{
 const ok=request.headers.host===address&&request.method==='GET'&&request.url==='/';
 response.writeHead(ok?200:404,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store',
 'Permissions-Policy':'geolocation=(self), camera=(), microphone=()','X-Frame-Options':'DENY',
 'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
 'Content-Security-Policy':"frame-ancestors 'none'","Connection":"close"});
 response.end(ok?page:'')
});
server.on('error',()=>{console.error('8592 番を使用できません。すでに起動中か確認してください。');process.exit(1)});
server.listen(port,'127.0.0.1',()=>{
 if(android){
  const state=run('get-state');
  if(state.status!==0||state.stdout.trim()!=='device'){
   console.error('ADBが見つからないか、USB端末が未承認・未接続・複数です。チェックリストをご覧ください。');process.exit(1)
  }
  if(run('reverse','--no-rebind',endpoint,endpoint).status!==0){
   console.error('転送設定を作成できませんでした。既存設定は上書きしません。');process.exit(1)
  }
  mapped=true;
  run('shell','am','start','-a','android.intent.action.VIEW','-d','http://'+address+'/','com.android.chrome')
 }
 console.log((android?'Android':'PC')+' のChromeで http://'+address+'/ を開いてください。');
 console.log('画面が表示されたら、ここで Enter を押して配信と転送を終了。再読込はできなくなります。');
 const input=createInterface({input:process.stdin});
 input.once('line',()=>input.close());input.once('close',()=>{cleanup();server.close();console.log('PCでの配信を終了しました。')})
})
