"""Read fixed public AOSP release sources. Keep identifiers and public symbol counts only."""
import base64,hashlib,urllib.request,concurrent.futures
files={
"PowerManagerService":"services/core/java/com/android/server/power/PowerManagerService.java",
"LocationProviderManager":"services/core/java/com/android/server/location/provider/LocationProviderManager.java",
"ActiveServices":"services/core/java/com/android/server/am/ActiveServices.java",
"ApplicationExitInfo":"core/java/android/app/ApplicationExitInfo.java",
"LowPowerStandbyController":"services/core/java/com/android/server/power/LowPowerStandbyController.java"
}
checks=['mLowPowerStandbyActive','mWakeLock.acquire','WAKELOCK_TIMEOUT_MS','FOREGROUND_SERVICE_TYPE_LOCATION','REASON_EXCESSIVE_RESOURCE_USAGE','REASON_MEMORY_LIMIT_EXCEEDED','isEnabled','setWakeLockDisabledStateLocked','REASON_OTHER']
def check(pair):
    tag,name=pair
    for ref in ['refs/tags/'+tag,tag]:
        url='https://android.googlesource.com/platform/frameworks/base/+/'+ref+'/'+files[name]+'?format=TEXT'
        try:
            with urllib.request.urlopen(url,timeout=28) as r:
                data=base64.b64decode(r.read(3600000),validate=True)
            text=data.decode()
            if len(text)<2000 or 'class '+name not in text:continue
            print("AOSP",tag,name,hashlib.sha256(data).hexdigest(),*(f"{v}={text.count(v)}" for v in checks if v in text))
            for row in text.splitlines():
                if any(k in row for k in ['WAKELOCK_TIMEOUT_MS =','mWakeLock.acquire(','REASON_']) and ('WAKELOCK_TIMEOUT_MS' in row or '= 17;' in row):
                    print("SYMBOL",tag,name,row.strip()[:110])
            return True
        except Exception as e:
            why=type(e).__name__+str(getattr(e,'code',''))
    print('MISSING',tag,name,why)
    return False
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    result=list(pool.map(check,[(tag,name) for tag in ['android-16.0.0_r1','android-17.0.0_r2'] for name in files]))
    print("Retrieved",sum(result),"of",len(result))
