"""Only a new disposable KinokoLab AVD. Never pass user serials or dump unfiltered OS logs."""
import sys,subprocess as sp,re,time,pathlib
serial,api=sys.argv[1:]
if api not in ('30','36') or not re.fullmatch('emulator-[0-9]{4,5}',serial): raise SystemExit('AVD only')
def adb(*cmd,timeout=45):
    return sp.check_output(['adb','-s',serial,*cmd],timeout=timeout,text=True,stderr=sp.DEVNULL).strip()
def sh(*args):return adb('shell','-n',*args)
def expect(ok,msg):
    print(('PASS ' if ok else 'FAIL ')+msg,flush=True)
    if not ok:raise SystemExit(1)
adb('wait-for-device',timeout=100)
expect(adb('emu','avd','name').splitlines()[0]=='KinokoLab'+api,'dedicated AVD')
for _ in range(90):
    if sh('getprop','sys.boot_completed')=='1':break
    time.sleep(3)
expect(sh('getprop','sys.boot_completed')=='1' and sh('getprop','ro.build.version.sdk')==api and sh('getprop','ro.kernel.qemu')=='1','boot API '+api)
pkg='jp.kinoko.hybrid.preview022'
expect(pkg not in sh('pm','list','packages',pkg),'no previous installation')
for apk in ['kinoko-hybrid-022','avd-only022']:
    expect('Success' in adb('install','build/'+apk+'.apk',timeout=90),'install '+apk)
if int(api)>=33:sh('pm','grant',pkg,'android.permission.POST_NOTIFICATIONS')
sh('wm','dismiss-keyguard')
expect('Status: ok' in sh('am','start','-W','-n',pkg+'/jp.kinoko.hybrid.Main'),'launch')
if int(api)>=33:expect('android.permission.POST_NOTIFICATIONS: granted=true' in sh('dumpsys','package',pkg),'notification permission')
def smoke():
    return adb('shell','-n','am','instrument','-w','jp.kinoko.test022/jp.kinoko.avd.Smoke',timeout=240)
import concurrent.futures as cf
with cf.ThreadPoolExecutor(1) as pool:
    job=pool.submit(smoke)
    for _ in range(65):
        if job.done():break
        if 'isForeground=true' in sh('dumpsys','activity','services',pkg):break
        time.sleep(1)
    print('observed foreground', 'isForeground=true' in sh('dumpsys','activity','services',pkg),flush=True)
    # Capture only a boolean. Never keep raw dumpsys output.
    try:
        sh('input','keyevent','223')
        time.sleep(6)
        print('during screen off / request observed', 'Kinoko:OfflineSimulation' in sh('dumpsys','power'),flush=True)
    finally:
        sh('input','keyevent','224')
        sh('wm','dismiss-keyguard')
    outcome=job.result()
    for step in re.findall(r'pass=([a-z ]+)',outcome):print('STEP',step)
    expect('synthetic=pass' in outcome,'synthetic FGS, WebView, discovery, hidden, pause, end')
    print('checkpoint present', 'hasCheckpoint=true' in outcome)
sh('am','force-stop',pkg)
expect(not sh('pidof '+pkg+' || true'),'force stop')
try:
    sh('dumpsys','battery','unplug')
    for sign in ('-','+'):
        sh('cmd','deviceidle','whitelist',sign+pkg)
        sh('input','keyevent','223')
        sh('cmd','deviceidle','force-idle','deep')
        state=sh('cmd','deviceidle','get','deep')
        print('idle control after stop',sign,state=='IDLE','whitelisted',pkg in sh('cmd','deviceidle','whitelist'))
        sh('cmd','deviceidle','unforce')
        sh('input','keyevent','224')
finally:
    for command in [('cmd','deviceidle','unforce'),('cmd','deviceidle','whitelist','-'+pkg),('dumpsys','battery','reset'),('input','keyevent','224')]:
        try:sh(*command)
        except Exception:print('cleanup failed; discard emulator')
print('END. Native credential restore and physical suspend untested.')
