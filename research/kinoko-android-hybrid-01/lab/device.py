"""Only a new disposable KinokoLab AVD. Never pass user serials or dump unfiltered OS logs."""
import sys,subprocess as sp,re,time,pathlib
serial,api=sys.argv[1:]
if api not in ('30','36') or not re.fullmatch('emulator-[0-9]{4,5}',serial): raise SystemExit('AVD only')
def adb(*cmd,timeout=45):
    return sp.check_output(['adb','-s',serial,*cmd],timeout=timeout,text=True,stderr=sp.DEVNULL).strip()
def sh(*args):return adb('shell','-n',*args)
def idle(*args):return sh('dumpsys','deviceidle',*args)
def active_lock():
    # Only current partial locks. The historical wake log contains the same tag.
    lines=sh('dumpsys','power').splitlines()
    rows=[v for v in lines if v.strip().startswith('PARTIAL_WAKE_LOCK') and 'Kinoko:OfflineSimulation' in v]
    if rows:return "disabled" if all("DISABLED" in v.upper() for v in rows) else "listed"
    if any("Wake Locks: size=" in v for v in lines):return "absent"
    return "unknown"
def expect(ok,msg):
    print(('PASS ' if ok else 'FAIL ')+msg,flush=True)
    if not ok:raise SystemExit(1)
adb('wait-for-device',timeout=100)
expect(adb('emu','avd','name').splitlines()[0]=='KinokoLab'+api,'dedicated AVD')
for _ in range(90):
    if sh('getprop','sys.boot_completed')=='1':break
    time.sleep(3)
expect(sh('getprop','sys.boot_completed')=='1' and sh('getprop','ro.build.version.sdk')==api and sh('getprop','ro.kernel.qemu')=='1','boot API '+api)
pkg='jp.kinoko.hybrid.lab02'
expect(pkg not in sh('pm','list','packages',pkg),'no previous installation')
for apk in ['kinoko-lab02','avd-onlylab02']:
    expect('Success' in adb('install','build/'+apk+'.apk',timeout=90),'install '+apk)
if int(api)>=33:sh('pm','grant',pkg,'android.permission.POST_NOTIFICATIONS')
sh('wm','dismiss-keyguard')
expect('Status: ok' in sh('am','start','-W','-n',pkg+'/jp.kinoko.hybrid.Main'),'launch')
if int(api)>=33:expect('android.permission.POST_NOTIFICATIONS: granted=true' in sh('dumpsys','package',pkg),'notification permission')
# Disposable, isolated guest only. Fresh random credential never printed or retained.
import secrets
pin=str(100000+secrets.randbelow(900000))
def credential(*args):
    try:return sh(*args,pin)
    except Exception:raise SystemExit("guest credential command unavailable") from None
def wake():
    sh('input','keyevent','224')
    time.sleep(1)
    sh('wm','dismiss-keyguard')
    time.sleep(1)
    credential('input','text')
    sh('input','keyevent','66')
    time.sleep(1)
def smoke(mode="run"):
    return adb('shell','-n','am','instrument','-w','-e','phase',mode,'jp.kinoko.testlab02/jp.kinoko.avd.Smoke',timeout=410)
import concurrent.futures as cf
# Only the disposable emulator GPS console. No phone, external service or route file.
for level in ("COARSE","FINE"):
    sh("pm","grant",pkg,"android.permission.ACCESS_"+level+"_LOCATION")
sh("cmd","location","set-location-enabled","true")
if api=="30": sh('appops','set',pkg,'android:mock_location','allow')
with cf.ThreadPoolExecutor(1) as pool:
    job=pool.submit(smoke,"provider")
    try:
        for _ in range(20):
            if job.done() or "isForeground=true" in sh("dumpsys","activity","services",pkg):break
            time.sleep(1)
        sh("input","keyevent","223")
        for i in range(6):
            if job.done(): break
            if api=="36":adb("emu","geo","fix","0.001","0.002","750","9","0")
            time.sleep(6)
    finally:
        sh("input","keyevent","224")
        sh("wm","dismiss-keyguard")
    provider=job.result()
    print("AVD provider accepted two, no archive", "provider=pass" in provider,
          re.findall(r'(?:failed|type)=([a-zA-Z ]+)',provider),flush=True)
sh("am","force-stop",pkg)
expect('error' not in credential('locksettings','set-pin').lower(),'new empty AVD test credential')
with cf.ThreadPoolExecutor(1) as pool:
    job=pool.submit(smoke)
    for _ in range(65):
        if job.done():break
        if 'isForeground=true' in sh('dumpsys','activity','services',pkg):break
        time.sleep(1)
    print('observed foreground', 'isForeground=true' in sh('dumpsys','activity','services',pkg),flush=True)
    time.sleep(6)  # finish the WebView reload while visible
    # Capture only a boolean. Never keep raw dumpsys output.
    try:
        idle('enable','deep')
        sh('dumpsys','battery','unplug')
        sh('input','keyevent','223')
        for sign in ('-','+'):
            idle('whitelist',sign+pkg)
            idle('force-idle','deep')
            time.sleep(5)
            print('during run / forced idle',sign,idle('get','deep')=='IDLE',
                  'exempt',pkg in idle('whitelist'),
                  'FGS','isForeground=true' in sh('dumpsys','activity','services',pkg),
                  'token',active_lock(),flush=True)
            idle('unforce')
        print('during screen off / request observed', active_lock(),flush=True)
    finally:
        idle('unforce')
        sh('dumpsys','battery','reset')
        wake()
    outcome=job.result()
    print("held after stop", active_lock(),flush=True)
    for step in re.findall(r'pass=([a-z ]+)',outcome):print('STEP',step)
    print("synthetic counts",re.findall(r"(points|segments|missing)=([0-9]+)",outcome))
    print("stage",re.findall(r'(?:failed|type)=([a-zA-Z ]+)',outcome),flush=True)
    expect('synthetic=pass'  in outcome,'synthetic FGS, WebView, discovery, hidden, pause, end')
    expect('hasCheckpoint=true' in outcome,'encrypted save')
sh('am','force-stop',pkg)
expect(not sh('pidof '+pkg+' || true'),'force stop')
sh('input','keyevent','223')
time.sleep(2)
wake()
credential('locksettings','verify','--old')
restored=smoke("recover")
print("exit history available","hasExit=true" in restored)
print("restore stage",re.findall(r'(?:failed|type)=([a-zA-Z ]+)',restored))
expect('restored=pass' in restored,'Keystore open after guest unlock and force stop, marks and report')
expect('isForeground=true' not in sh('dumpsys','activity','services',pkg),'no automatic restart')
# Test the unchanged five-minute mode in elapsed time, no virtual clock.
with cf.ThreadPoolExecutor(1) as pool:
    credential("locksettings","verify","--old")
    job=pool.submit(smoke,"timed")
    for _ in range(35):
        if job.done() or 'isForeground=true' in sh('dumpsys','activity','services',pkg):break
        time.sleep(1)
    try:
        sh('dumpsys','battery','unplug')
        sh('input','keyevent','223')
        started=time.monotonic()
        while not job.done() and time.monotonic()-started<355:
            time.sleep(10)
            span=int(time.monotonic()-started)
            if span<15 or span%60<11:
                print('window seconds',span,'lock',active_lock(),'FGS','isForeground=true' in sh('dumpsys','activity','services',pkg),flush=True)
        outcome=job.result()
        print('timed metrics',re.findall(r"(points|segments|missing|marks|requests|releases|seconds|saved|match)=([0-9]+|true|false)",outcome))
        print('timed stage',re.findall(r'(?:failed|type)=([a-zA-Z ]+)',outcome))
        print('active after auto stop',active_lock())
        expect('timed=pass' in outcome,'timed stop, two marks, save and release')
    finally:
        sh('dumpsys','battery','reset')
        wake()
confirm=smoke("verify")
expect('restored=pass' in confirm,'encrypted five minute result recovered')
expect('provider=pass' in provider,'emulator GPS delivery and RAM-only guard')
print("END. No physical suspend claim.")
