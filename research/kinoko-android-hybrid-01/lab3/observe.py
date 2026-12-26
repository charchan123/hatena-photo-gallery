"""No raw traces. Keep an allowlist of system and application outcomes from the disposable guest."""
import re
from radio import attempt
def observe(sh,pkg):
    data=attempt(sh,'logcat','-d','-b','events','-t','2200')
    seen=set()
    for row in data.splitlines():
        label=next((s for s in ('am_crash','am_anr','am_proc_died','am_kill','am_wtf','watchdog','boot_progress_system_run') if s in row),None)
        subject=next((s for s in (pkg,'system_server','com.android.settings','com.android.launcher','com.android.systemui','webview','surfaceflinger') if s in row),None)
        if label and (subject or 'boot_progress' in label) and (label,subject) not in seen:seen.add((label,subject));print('guest image event',label,subject or 'framework',flush=True)
    dump=attempt(sh,'dumpsys','activity','exit-info',pkg)
    print("guest image exits",','.join(re.findall(r'\breason=([0-9]+)',dump)[:6]) or "unknown",flush=True)
    sample=attempt(sh,'logcat','-d','-b','crash','-t','500')
    types=set(re.findall(r'\b([A-Za-z]+(?:Error|Exception))\b',sample))
    print("guest image crash types",','.join(sorted(types)[:8]) or "unknown",flush=True)
    # Framework method names and fixed event types only. No full log messages.
    system=attempt(sh,'logcat','-d','-b','system','-b','crash','-b','main','-t','12000')
    sig=r'FATAL EXCEPTION IN SYSTEM PROCESS|Fatal signal [0-9]+|Watchdog killing|system_server has died|system_server died|OutOfMemoryError|SIGABRT|SIGSEGV|SIGKILL|DeadSystemException|SystemServerInitThreadPool'
    for token in sorted(set(re.findall(sig,system))):
        print("guest image indicator",token)
    methods=[]
    for line in system.splitlines():
        if not re.search(r' [FEW] ',line): continue
        groups=re.findall(r'(?:at |#\d+ pc .+? )((?:com[.]android[.]server|android[.]view|com[.]android[.]internal)[.a-zA-Z0-9_]+)\(',line)
        for name in groups:
            if name not in methods:methods.append(name)
    for item in methods[-16:]:print("guest image method",item)
    for name in ("system_server","surfaceflinger"):
        rows=attempt(sh,'dumpsys','activity','exit-info',name)
        found=re.findall(r'\breason=([0-9]+)',rows)[:3]
        if found:print("guest image process",name,','.join(found))
