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
