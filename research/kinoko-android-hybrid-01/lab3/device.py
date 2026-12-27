"""Only a new disposable KinokoThree AVD. Never pass user serials or dump unfiltered OS logs."""
import sys,subprocess as sp,re,time,pathlib
serial,api=sys.argv[1:]
import os,json,datetime,radio,observe
plan="short" if os.environ.get("LAB_WINDOWS_SHORT")=="1" else pathlib.Path("lab3/request").read_text().strip().split()[0]
if os.getenv("LAB_LONG")=="1":
    assert plan=="stages" and api=="37"
    plan="fiveHours"
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def emit(kind,**data):
    print('LAB03 '+json.dumps(dict(sha=os.environ.get("SUBJECT"),api=api,kind=kind,utc=now(),**data),separators=(',',':')),flush=True)
emit("start",plan=plan)
if api not in ('30','36','37') or not re.fullmatch('emulator-[0-9]{4,5}',serial): raise SystemExit('AVD only')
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
adb('wait-for-device',timeout=300)
expect(adb('emu','avd','name').splitlines()[0]=='KinokoThree'+api,'dedicated AVD')
for _ in range(90):
    if sh('getprop','sys.boot_completed')=='1':break
    time.sleep(3)
expect(sh('getprop','sys.boot_completed')=='1' and sh('getprop','ro.build.version.sdk')==api and sh('getprop','ro.kernel.qemu')=='1','boot API '+api)
pkg='jp.kinoko.hybrid.lab03'
def install(apk):
    r=sp.run(['adb','-s',serial,'install','build/'+apk+'.apk'],timeout=120,capture_output=True,text=True)
    result=r.stdout+r.stderr
    if r.returncode:
        tags=re.findall('INSTALL_[A-Z_]+|SecurityException|ENOSPC|not enough space|insufficient storage|already exists|Failure|offline|Broken pipe|not found|not allowed|not running',result,re.I)
        print("install failure",tags,flush=True)
    return r.returncode==0 and "Success" in result
time.sleep(5)
print("guest image free KiB",sh("df","-k","/data").splitlines()[-1].split()[3],flush=True)
for attempt in range(35):
    if "package:android" in radio.attempt(sh,"pm","list","packages","android").splitlines():break
    time.sleep(3)
else:raise SystemExit("package service unavailable")
expect(True,"package service ready")
expect(pkg not in sh('pm','list','packages',pkg),'no previous installation')
for apk in [('before' if plan=='upgrade' else 'kinoko-lab03'),'avd-onlylab03']:
    if apk.startswith("avd"):
        expect("jp.kinoko.avd" not in sh("pm","list","instrumentation",pkg),"standalone has no test entry")
        expect("android.permission.INTERNET" not in sh("dumpsys","package",pkg).split("requested permissions:")[-1].split("install permissions:")[0],"no network permission")
    expect(install(apk),'install '+apk)
if plan=='regular':expect(install('peer-only'),'install separate foreground app without granting location')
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
def smoke(mode="run",minutes=5):
    return adb('shell','-n','am','instrument','-w','-e','phase',mode,'-e','minutes',str(minutes),'jp.kinoko.testlab03/jp.kinoko.avd.Smoke',timeout=minutes*60+185)
import concurrent.futures as cf
def stages(outcome):
    return re.findall(r'(?:failed|type)=([a-zA-Z ]+)',outcome)
def lps():
    if api=="30":return {"supported":"api-unavailable"}
    tail=sh("dumpsys","power").partition("Low Power Standby Controller:")[2]
    return dict(re.findall(r"\b(mIsActive|mIsEnabled|mSupportedConfig|mEnabledByDefaultConfig|mStandbyTimeoutConfig)=(true|false|[0-9]+)",tail))
import select
def sudden(action,restore):
    credential("locksettings","verify","--old")
    cmd=["adb","-s",serial,"shell","-n","am","instrument","-w","-e","phase",action,"jp.kinoko.testlab03/jp.kinoko.avd.Smoke"]
    p=sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.DEVNULL)
    data=b""
    end=time.monotonic()+90
    before=None
    while time.monotonic()<end:
        if not select.select([p.stdout],[],[],1)[0]:continue
        piece=os.read(p.stdout.fileno(),4096)
        if not piece:break
        data+=piece
        m=re.search(rb"snapshot=([0-9]+(?:,[0-9]+){5})[\r\n]",data)
        if m:
            before=list(map(int,m[1].split(b',')))
            break
    if not before:
        emit("snapshotMissing",action=action,errors=stages(data.decode(errors="ignore")))
        if p.poll() is None:p.terminate()
        sh("am","force-stop",pkg)
        return False
    emit("snapshot",action=action,values=before)
    if action in ("force","trim"):
        if action=="trim":
            try:sh("am","send-trim-memory",pkg,"RUNNING_CRITICAL")
            except sp.SubprocessError:emit("trimUnavailable")
        sh("am","force-stop",pkg)
    elif action=="restart":
        adb("reboot")
        time.sleep(9)
        adb("wait-for-device",timeout=90)
        for _ in range(80):
            if sh('getprop','sys.boot_completed')=='1':break
            time.sleep(2)
        expect(sh('getprop','sys.boot_completed')=='1',"reboot completed")
        wake()
    try:p.communicate(timeout=20)
    except sp.TimeoutExpired:p.kill(); p.communicate()
    time.sleep(2)
    fgs="isForeground=true" in sh("dumpsys","activity","services",pkg)
    lock=active_lock()
    credential("locksettings","verify","--old")
    out=smoke(restore)
    m=re.search(r'after=([0-9]+(?:,[0-9]+){4})',out)
    after=list(map(int,m[1].split(','))) if m else []
    delta=[before[i]-after[i] for i in range(3)] if after else []
    reason=re.findall(r'exitReason=(unknown|[0-9]+)',out)
    ok=bool(not fgs and lock=="absent" and "inspect=pass" in out and after and after[1]>=before[5] and after[2]==2)
    emit("recovery",action=action,operation=restore,before=before,after=after,delta=delta,ok=ok,exit=reason,errors=stages(out),fgs=fgs,lock=lock)
    return ok
def stress():
    ok=True
    credential("locksettings","verify","--old")
    out=smoke("renderer")
    emit("renderer",ok="renderer=pass" in out,errors=stages(out))
    if "renderer=pass" not in out:ok=False
    for action,op in [("force","continue"),("kill","close"),("service","inspect"),("trim","inspect"),("restart","inspect")]:
        ok=sudden(action,op) and ok
    for mode in ["damage","keyloss"]:
        credential("locksettings","verify","--old")
        out=smoke(mode)
        passed=("inspect=pass" if mode=="damage" else "keyloss=pass") in out
        emit(mode,ok=passed,errors=stages(out),values=re.findall(r"after=([0-9,]+)",out))
        ok=passed and ok
    return ok

def compare():
    try:
        sh("dumpsys","battery","unplug")
        sh("input","keyevent","223")
        time.sleep(3)
        phase=smoke("power")
        rows=re.findall(r"comparison=((?:none|bounded|renew|delivery)(?:,[0-9]+){6})",phase)
        emit("power",results=rows,lps=lps(),ok="power=pass" in phase,errors=stages(phase))
        return len(rows)==4 and "power=pass" in phase
    finally:
        sh("dumpsys","battery","reset")
        wake()

delivery=smoke("delivery")
emit("adapter",ok="delivery=pass" in delivery,errors=stages(delivery))
sh("am","force-stop",pkg)
# Only the disposable emulator GPS console. No phone, external service or route file.
for level in ("COARSE","FINE"):
    sh("pm","grant",pkg,"android.permission.ACCESS_"+level+"_LOCATION")
sh("cmd","location","set-location-enabled","true")
if api=="30": sh('appops','set',pkg,'android:mock_location','allow')
with cf.ThreadPoolExecutor(1) as pool:
    if plan in ("mixed","overlap"):
        peer="jp.kinoko.peer"
        expect(install("peer-only"),"install independent artificial listener")
        for level in ("COARSE","FINE"):sh("pm","grant",peer,"android.permission.ACCESS_"+level+"_LOCATION")
        # Before setting a disposable credential. All device state belongs to this fresh AVD.
    job=pool.submit(smoke,"provider")
    try:
        for _ in range(20):
            if job.done() or "isForeground=true" in sh("dumpsys","activity","services",pkg):break
            time.sleep(1)
        if plan=="overlap":
            expect("Status: ok" in sh("am","start","-W","-n",peer+"/.Peer"),"second location client")
        else:sh("input","keyevent","223")
        for i in range(6):
            if job.done(): break
            if api in ("36","37"):adb("emu","geo","fix","0.001","0.002","750","9","0")
            time.sleep(5.05)
    finally:
        sh("input","keyevent","224")
        sh("wm","dismiss-keyguard")
    provider=job.result()
    if plan=="overlap":
        try:count=int(sh("run-as",peer,"cat","files/count"))
        except (ValueError,sp.SubprocessError):count=0
        emit("overlap",peer=count,ok=count>=2 and "provider=pass" in provider)
        expect(count>=2,"two callbacks at separate uid")
        sh("am","force-stop",peer)
    print("AVD provider accepted two, no archive", "provider=pass" in provider,
          re.findall(r'(?:failed|type)=([a-zA-Z ]+)',provider),flush=True)
sh("am","force-stop",pkg)
def mixed():
    assert api=="37" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted"
    sh("appops","set",pkg,"android:mock_location","allow")
    sh('settings','put','system','screen_off_timeout','360000')
    with cf.ThreadPoolExecutor(1) as pool:
        guest=pool.submit(smoke,'mixed',30)
        for _ in range(35):
            if guest.done() or 'isForeground=true' in sh('dumpsys','activity','services',pkg):break
            time.sleep(1)
        started=time.monotonic()
        def at(sec):
            while not guest.done() and time.monotonic()-started<sec:time.sleep(1)
        try:
            def unfinished():
                if guest.done():
                    result=guest.result()
                    observe.observe(sh,pkg)
                    diag=radio.attempt(sh,"dumpsys","activity","exit-info",pkg)
                    events=radio.attempt(sh,"logcat","-b","crash","-d","-t","100","-s","AndroidRuntime:E")
                    classes=re.findall(r"\b(?:java[.]lang[.]|android[.]app[.])([A-Za-z]+(?:Error|Exception))",events)[:4]
                    exitcodes=re.findall(r"reason=([0-9]+)",diag)[:4]
                    emit("early",errors=stages(result)+classes,ok=False,span=int(time.monotonic()-started),exit=exitcodes,
                        fgs='isForeground=true' in radio.attempt(sh,'dumpsys','activity','services',pkg),
                        state="crash" if "crash" in result.lower() else "ended")
                    raise SystemExit("mixed stopped before final verification")
            at(4)
            unfinished()
            other='Status: ok' in sh('am','start','-W','-n',peer+'/.Peer')
            at(15)
            other=other and any(peer+"/" in row and "resumedactivity" in row.lower() for row in sh("dumpsys","activity","activities").splitlines())
            emit("switch",state="peer",ok=other)
            at(40)
            unfinished()
            radio.change(sh,emit,0,True,True)
            echo=bool(re.search(r"\b3 (?:packets )?received,",sh("ping","-c","3","127.0.0.1")))
            emit("loopback",match=echo)
            at(85)
            unfinished()
            radio.change(sh,emit,1,False,True)
            at(100)
            unfinished()
            try:count=int(sh("run-as",peer,"cat","files/count"))
            except (ValueError,sp.SubprocessError):count=0
            emit("overlap",peer=count,ok=count>=2)
            at(110)
            sh("dumpsys","battery","unplug")
            sh("input","keyevent","223")
            sequence=[(True,True),(False,True),(False,False),(True,False),(False,False),(False,True),(True,True)]
            observed=0
            for second in range(120,1561,60):
                at(second)
                if guest.done():break
                active="isForeground=true" in sh("dumpsys","activity","services",pkg)
                dark="mWakefulness=Asleep" in sh("dumpsys","power")
                emit("mixedSample",span=second,fgs=active,dark=dark,ok=active and dark)
                if active and dark:observed+=1
                if second in (120,240,360,480,600,720,840,960,1080,1200,1320,1440):
                    k=second//120
                    radio.change(sh,emit,k+1,*sequence[(k-1)%len(sequence)])
            at(1570)
            unfinished()
            sh("input","keyevent","224")
            sh("wm","dismiss-keyguard")
            sh("am","start","-W","-n",peer+"/.Peer")
            at(1690)
            unfinished()
            sh("am","start","-W","-n",pkg+"/jp.kinoko.hybrid.Main")
            outcome=guest.result()
            rows=re.findall(r"mixedStat=([0-9,]+)",outcome)
            passed='mixed=pass' in outcome
            emit("mixed",values=rows,ok=passed,errors=stages(outcome))
            return passed and other and observed==25 and count>=2
        finally:
            sh("dumpsys","battery","reset")
            radio.attempt(sh,"input","keyevent","224")
            radio.attempt(sh,"wm","dismiss-keyguard")
            radio.reset(sh)
            sh("settings","put","system","screen_off_timeout","60000")
mixed_ok=True
if plan=="mixed":
    mixed_ok=mixed()
    sh('am','force-stop',pkg)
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
            def capture(state):
                emit("idle",state=state,deep=idle("get","deep")=="IDLE",
                     exempt=pkg in idle("whitelist"),lps=lps(),lock=active_lock(),
                     fgs="isForeground=true" in sh("dumpsys","activity","services",pkg))
            if plan=="stress":
                time.sleep(6)
                capture("before")
            idle('force-idle','deep')
            time.sleep(5)
            print('during run / forced idle',sign,idle('get','deep')=='IDLE',
                  'exempt',pkg in idle('whitelist'),
                  'FGS','isForeground=true' in sh('dumpsys','activity','services',pkg),
                  'token',active_lock(),flush=True)
            if plan=="stress": capture("forced")
            idle('unforce')
            if plan=="stress":
                time.sleep(3)
                capture("recovered")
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
if plan=="upgrade":
    def replace(apk):
        return sp.run(["adb","-s",serial,"install","-r","build/"+apk+".apk"],capture_output=True,timeout=100,text=True)
    bad=replace("other")
    expect(bad.returncode!=0 and "INSTALL_FAILED_UPDATE_INCOMPATIBLE" in bad.stdout+bad.stderr,"reject mismatched signer")
    expect(replace("kinoko-lab03").returncode==0,"allow same signer v6 to v7")
    bad=replace("before")
    expect(bad.returncode!=0 and "INSTALL_FAILED_VERSION_DOWNGRADE" in bad.stdout+bad.stderr,"reject downgrade")
    credential('locksettings','verify','--old')
restored=smoke("recover")
print("exit history available","hasExit=true" in restored)
print("restore stage",re.findall(r'(?:failed|type)=([a-zA-Z ]+)',restored))
expect('restored=pass' in restored,'Keystore open after guest unlock and force stop, marks and report')
expect('isForeground=true' not in sh('dumpsys','activity','services',pkg),'no automatic restart')
def numbers(outcome):
    return {k:(v=="true" if v in ("true","false") else int(v)) for k,v in re.findall(r"\b([A-Za-z]+)=([0-9]+|true|false)\b",outcome) if k in {
        "points","segments","missing","marks","requests","releases","seconds","saved","match","failures","window","metres",
        "batteryStart","batteryEnd","thermalStart","thermalEnd","maxGap","offMs","lateMs","overMs","cpuMs","pssKiB","enable","disable","idle","standby","web","restoredPoints",
        "restoredMetres","restoredMarks","restoredSegments"}}
def timed(minutes):
    with cf.ThreadPoolExecutor(1) as pool:
        credential("locksettings","verify","--old")
        emit("timedStart",minutes=minutes)
        job=pool.submit(smoke,"regular" if plan=="regular" else "timed",minutes)
        for _ in range(40):
            if job.done() or 'isForeground=true' in sh('dumpsys','activity','services',pkg):break
            time.sleep(1)
        try:
            sh('dumpsys','battery','unplug')
            time.sleep(1)
            sh('input','keyevent','223')
            started=time.monotonic()
            observed=0
            interaction=0
            schedule=[(16,True,True),(48,False,True),(82,False,False),(118,True,False),(154,False,False),(187,False,True),(224,True,True)] if plan=='api' else []
            period=300 if minutes>=180 else 60
            if plan=="reconnect":schedule=[(10,True,True),(48,False,True),(94,True,True),(151,False,False),(204,False,True),(243,True,False)]
            routes=[]
            while not job.done() and time.monotonic()-started<minutes*60+100:
                time.sleep(10)
                span=int(time.monotonic()-started)
                if plan=="regular" and not job.done():
                    if interaction==0 and span>=45:
                        wake()
                        sh('settings','put','system','screen_off_timeout','180000')
                        ok='Status: ok' in sh('am','start','-W','-n','jp.kinoko.peer/.Peer')
                        emit('other',state='peer',span=span,ok=ok,fgs='isForeground=true' in sh('dumpsys','activity','services',pkg))
                        interaction=1
                    elif interaction==1 and span>=120:
                        sh('input','keyevent','223')
                        interaction=2
                    elif interaction==2 and span>=200:
                        wake()
                        result=sh("am","start","-W","-n",pkg+"/jp.kinoko.hybrid.Main")
                        emit("return",span=span,fgs='isForeground=true' in sh('dumpsys','activity','services',pkg),ok='Status: ok' in result)
                        interaction=3
                    elif interaction==3 and span>=250:
                        sh('input','keyevent','223')
                        interaction=4
                if schedule and span>=schedule[0][0] and not job.done():
                    _,wifi,data=schedule.pop(0)
                    routes.append(radio.change(sh,emit,len(routes),wifi,data,plan=="reconnect"))
                if span<15 or span//period>observed:
                    observed=span//period
                    emit("sample",minutes=minutes,span=span,lock=active_lock(),fgs='isForeground=true' in sh('dumpsys','activity','services',pkg))
            outcome=job.result()
            if "timed=pass" not in outcome:
                observe.observe(sh,pkg)
                emit('interruption',state="crash" if "crash" in outcome.lower() else "unknown",ok=False)
            if minutes==300:
                milestone=re.findall(r"threeHour=([0-9,]+)",outcome)
                sample=list(map(int,milestone[0].split(","))) if milestone else []
                stamp=(len(sample)==9 and 10800000<=sample[0]<10810000 and sample[1:5]==[2160,1,2,0]
                    and sample[5]>0 and sample[6:8]==[0,1] and sample[8]<=7500)
                emit("intermediate",minutes=180,values=sample,ok=stamp)
            m=numbers(outcome)
            after=active_lock()
            emit("timedEnd",minutes=minutes,metrics=m,lock=after,errors=stages(outcome))
            expect('timed=pass' in outcome,'stop marks save release')
        finally:
            sh('dumpsys','battery','reset')
            if plan=='api':radio.reset(sh)
            wake()
    credential("locksettings","verify","--old")
    confirm=smoke("verify")
    v=numbers(confirm)
    ok=('restored=pass' in confirm and m.get("match")==True and m.get("window")==minutes*12 and after=="absent"
        and v.get("web")==v.get("restoredPoints")==m.get("points") and v.get("restoredMarks")==2
        and v.get("restoredMetres")==m.get("metres") and v.get("restoredSegments")==1
        and "isForeground=true" not in sh("dumpsys","activity","services",pkg))
    if plan=="reconnect":
        emit("routes",ok=routes==["wifi","cell","wifi","offline","cell","wifi"],values=routes)
    emit("verify",minutes=minutes,metrics=v,ok=ok,errors=stages(confirm))
    return ok
def historical():
    sh("appops","set",pkg,"android:mock_location","allow")
    credential("locksettings","verify","--old")
    with cf.ThreadPoolExecutor(1) as pool:
        job=pool.submit(smoke,"queued")
        dark=False
        try:
            for _ in range(30):
                if job.done():break
                if "isForeground=true" in sh("dumpsys","activity","services",pkg):
                    time.sleep(1)
                    sh("input","keyevent","223")
                    time.sleep(2)
                    dark="mWakefulness=Asleep" in sh("dumpsys","power")
                    break
                time.sleep(1)
            out=job.result()
            ok="queued=pass" in out
            emit("providerHistory",ok=ok,dark=dark,values=re.findall(r"receipt=([0-9,]+)",out),errors=stages(out))
            return ok
        finally:
            wake()

def controlled():
    credential("locksettings","verify","--old")
    ok=True
    with cf.ThreadPoolExecutor(1) as pool:
        job=pool.submit(smoke,"controlled")
        for _ in range(40):
            if job.done() or 'isForeground=true' in sh('dumpsys','activity','services',pkg):break
            time.sleep(1)
        # Registration is allowed only in the visible Activity. Wait for the initial marks.
        time.sleep(5)
        begin=time.monotonic()
        def sample(state,exempt,deep):
            actual=idle("get","deep")=="IDLE"
            is_exempt=pkg in idle("whitelist")
            active='isForeground=true' in sh('dumpsys','activity','services',pkg)
            lock=active_lock()
            passed=active and actual==deep and is_exempt==exempt and lock in ("listed","disabled")
            emit("controlled",state=state,span=int(time.monotonic()-begin),exempt=is_exempt,deep=actual,lock=lock,fgs=active,lps=lps(),ok=passed)
            return passed
        try:
            idle("enable","deep")
            for sign in ("-","+"):
                idle("whitelist",sign+pkg)
                sh("dumpsys","battery","unplug")
                sh("input","keyevent","223")
                time.sleep(6)
                ok=sample("ordinary",sign=="+",False) and ok
                idle("force-idle","deep")
                time.sleep(10)
                ok=sample("forced",sign=="+",True) and ok
                idle("unforce")
                # Leave deep idle explicitly, with the same display state for the reading.
                idle("disable","deep")
                time.sleep(6)
                ok=sample("released",sign=="+",False) and ok
                sh("dumpsys","battery","reset")
                wake()
                idle("enable","deep")
        finally:
            idle("unforce")
            idle("enable","deep")
            sh("dumpsys","battery","reset")
        out=job.result()
        valid="controlled=pass" in out and active_lock()=="absent"
        emit("controlEnd",ok=valid,values=re.findall(r"counter=([0-9,]+)",out),errors=stages(out))
        return ok and valid

if plan=="upgrade":
    credential('locksettings','verify','--old')
    proof=smoke("proof")
    emit("migration",ok="fixture=pass" in proof,errors=stages(proof))
    expect("fixture=pass" in proof,"synthetic fields 120 fallback 117 wrong domain low capacity")
plans={"reconnect":[5],"overlap":[],"regular":[5],"qpr":[],"upgrade":[],"stages":[5,10,30,60],"mixed":[],"idle":[],"extended":[60],"api":[5],"stress":[], "short":[], "both":[10,30], "five":[5],"ten":[10],"half":[30],"hour":[60],"three":[180],"fiveHours":[300]}
ok=True
if plan=="stress":
    ok=compare()
    ok=stress() and ok
if plan in ("idle","extended"):
    ok=controlled()
    expect(ok,"independent control finished before timed stage")
for minutes in plans[plan]:
    ok=timed(minutes) and ok
    expect(ok, "window and recovery before next stage")
if plan=="api":ok=historical() and ok
expect("delivery=pass" in delivery,"Android adapter 60 180 600, stale, reorder, pause, end, WebView")
expect("provider=pass" in provider,"emulator GPS delivery and RAM-only guard")
expect(ok and mixed_ok,"all requested windows verified")
print("END. No physical suspend claim.")
