import zipfile,sys,subprocess,re,xml.etree.ElementTree as et,pathlib
apk,tools=sys.argv[1],pathlib.Path(sys.argv[2])
def run(exe,*args):return subprocess.check_output([str(tools/exe),*args,apk],text=True)
report=run('aapt','dump','badging')
assert set(re.findall(r"uses-permission: name='android.permission.([^']+)'",report))=={
    'ACCESS_COARSE_LOCATION','ACCESS_FINE_LOCATION','FOREGROUND_SERVICE','FOREGROUND_SERVICE_LOCATION','FOREGROUND_SERVICE_SPECIAL_USE','POST_NOTIFICATIONS','WAKE_LOCK'}
assert "sdkVersion:'30'" in report and "targetSdkVersion:'36'" in report
assert "jp.kinoko.hybrid.lab03" in report
assert 'v3 scheme (APK Signature Scheme v3): true' in run('apksigner','verify','--verbose','--min-sdk-version','30','--max-sdk-version','36')
run('zipalign','-c','4')
root=pathlib.Path(__file__).resolve().parents[1]/'app/src/main'
with zipfile.ZipFile(apk) as z:
    assert not z.testzip()
    for name in z.namelist():
        assert not name.lower().endswith(('.jks','.p12','.pem','.kmap','.so','.keystore','.jpg','.png','.txt.bak'))
        if name.startswith('assets/'):assert z.read(name)==(root/name).read_bytes()
print('PASS APK signature v3 API 30..36, alignment, ZIP, 7 permissions, ABI-neutral DEX, assets match')
manifest=et.parse(root/'AndroidManifest.xml')
ns='{http://schemas.android.com/apk/res/android}'
app=manifest.find('application')
assert app.get(ns+'allowBackup')=='false' and app.get(ns+'fullBackupContent')=='false'
assert app.find('service').get(ns+'exported')=='false' and not app.findall('receiver')
kt='\n'.join(p.read_text() for p in root.rglob('*.kt'))
for item in ['addJavascriptInterface','Log.','println(','START_STICKY','getLastKnownLocation','HttpURLConnection','android.webkit.GeolocationPermissions','startActivity(intent)']:
    assert item not in kt,item
for item in ['allowFileAccess=false','allowContentAccess=false','blockNetworkLoads=true','FLAG_SECURE','START_NOT_STICKY','noBackupFilesDir','if (t.real) return','check(!real)','setWebContentsDebuggingEnabled(false)']:
    assert item in kt,item
web='\n'.join(p.read_text() for p in (root/'assets').glob('*.js'))
for item in ['console.','localStorage','indexedDB','geolocation','WebSocket','innerHTML','XMLHttpRequest','eval(']:assert item not in web,item
assert web.count('fetch(')==1 and "fetch('area.kmap'" in web
print('PASS static checks: backup, no boot receiver, service private, no JS interface/logging/Web storage, synthetic-only writes')
assert "versionCode='7' versionName='0.2.2-lab3'" in report
assert "application-label:'探索ナビ 自動検証 3 試験版'" in report
assert 'clearFlags(' not in kt and 'FLAG_KEEP_SCREEN_ON' not in kt
assert 'if(t!=null && !t.real)box.setNeutralButton' in kt and kt.count('setPrimaryClip(')==1
assert 'lease.reconcile(!track.real && !track.paused && !track.ended && !interactive' in kt
assert 'setReferenceCounted(false)' in kt and 'PARTIAL_WAKE_LOCK' in kt
with zipfile.ZipFile(apk) as z:
    dex=z.read('classes.dex')
    assert all(x not in dex for x in [b'jp/kinoko/avd',b'setTestProviderLocation',b'addTestProvider',b'testlab03',b'LAB03 ',b'FrameworkTest',b'GapsKt',b'SYNTHETIC_FIXTURE',b'ClockRegression',b'BEGIN ' + b'PRIVATE KEY'])
print('PASS version, label, partial CPU policy, synthetic-only clipboard guard, secure mode and no test code markers')
for x in ['getTraceInputStream','getDescription(','getSerial(','ANDROID_ID','getAccounts(', 'ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS','setExactAndAllowWhileIdle','AlarmManager','Build.SERIAL']:
    assert x not in kt,x
for x in ['getHistoricalProcessExitReasons(null,0,16)','processStateSummary?.contentEquals','check(!track.real)','Store.expire','if (!track.real) Session.save','ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS']:
    assert x in kt,x
assert 'android.permission.INTERNET' not in report and 'android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS' not in report
print('PASS exit scope, no raw exit trace or device identifiers, diagnostic guards, no direct exemption or alarm')
