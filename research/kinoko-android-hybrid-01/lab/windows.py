"""Dedicated Windows test account only. No device or runner registration. Python 3.11+."""
import argparse, tempfile, os, pathlib, subprocess as sp, shutil, sys, secrets, zipfile
P=pathlib.Path
home=P(__file__).resolve().parents[1]
def run(*args,**kw):
    return sp.run(list(map(str,args)),check=True,text=True,timeout=kw.pop('timeout',360),**kw)
def entry():
    ap=argparse.ArgumentParser()
    ap.add_argument('action',choices=['check','install-sdk','test'])
    ap.add_argument('--api',choices=['30','36'],default='30')
    ap.add_argument('--isolated',action='store_true')
    x=ap.parse_args()
    if sys.platform!='win32':sys.exit('Windows host required')
    import ctypes
    if ctypes.windll.shell32.IsUserAnAdmin():sys.exit('Use a non-admin isolated lab user')
    if x.action!='check' and not x.isolated:sys.exit('Dedicated guest/workstation only. Review isolation first.')
    sdk=P(os.environ['ANDROID_HOME']).resolve()
    kt=P(os.environ['KOTLIN_HOME']).resolve()
    tools=sdk/'cmdline-tools/latest/bin'
    b=sdk/'build-tools/36.0.0'
    jar=sdk/'platforms/android-36/android.jar'
    emu=sdk/'emulator/emulator.exe'
    image='system-images;android-'+x.api+';default;x86_64'
    os.environ.update(PATH=str(sdk/'platform-tools')+os.pathsep+os.environ['PATH'],
                      BUILD_TOOLS=str(b),PLATFORM_JAR=str(jar))
    os.chdir(home)
    os.environ["LAB_WINDOWS_SHORT"]="1"
    if x.action=='install-sdk':
        # Only constant package names, use trusted SDK paths and complete licenses interactively.
        run(tools/'sdkmanager.bat','platform-tools','emulator','platforms;android-36',
            'build-tools;36.0.0',image,timeout=1800)
        return
    print('Windows',sys.getwindowsversion().build,'space GiB',shutil.disk_usage(home).free//2**30)
    run('java','-version')
    for file in [emu,b/'aapt2.exe',jar,kt/'lib/kotlin-compiler.jar',sdk/P(*image.split(';'))/'system.img']:
        if not file.is_file():sys.exit('Missing '+file.name)
    run(emu,'-accel-check')
    if x.action=='check':return
    if run('adb','devices',capture_output=True).stdout.strip().splitlines()[1:]:sys.exit('Detach ALL devices first')
    with tempfile.TemporaryDirectory(prefix='klab-') as td:
        d=P(td)
        avd='KinokoLab'+x.api
        os.environ.update(ANDROID_AVD_HOME=td,TRIAL_KEYSTORE=str(d/'k.p12'),TRIAL_PASS_FILE=str(d/'pwd'))
        (d/'pwd').write_text(secrets.token_hex(32))
        run('keytool','-genkeypair','-alias','trial','-keyalg','RSA','-keysize','3072','-validity','30',
            '-keystore',d/'k.p12','-storepass:file',d/'pwd','-dname','CN=Disposable')
        run(sys.executable,'build_apk.py',stdout=sp.DEVNULL)
        def compile_to(name,src,cp):
            run('java','-Xmx768m','-cp',kt/'lib/*','org.jetbrains.kotlin.cli.jvm.K2JVMCompiler',
                '-kotlin-home',kt,'-cp',cp,'-d',d/name,src)
        compile_to('main.jar','app/src/main/java',jar)
        compile_to('smoke.jar','tests/avd/Smoke.kt',str(jar)+';'+str(d/'main.jar'))
        run('java','-cp',b/'lib/d8.jar','com.android.tools.r8.D8','--lib',jar,'--classpath',d/'main.jar',
            '--classpath',kt/'lib/kotlin-stdlib.jar','--min-api','30','--output',d,d/'smoke.jar')
        run(b/'aapt2.exe','link','-I',jar,'--min-sdk-version','30','--target-sdk-version','36',
            '-o',d/'t.apk','--manifest','tests/avd/AndroidManifest.xml')
        with zipfile.ZipFile(d/'t.apk','a') as z:z.write(d/'classes.dex','classes.dex')
        run(b/'zipalign.exe','4',d/'t.apk',d/'aligned.apk')
        run('java','-jar',b/'lib/apksigner.jar','sign','--ks',d/'k.p12','--ks-pass','file:'+str(d/'pwd'),
            '--out','build/avd-onlylab02.apk',d/'aligned.apk')
        run(tools/'avdmanager.bat','create','avd','-n',avd,'-k',image,'-p',d/(avd+'.avd'),input='no\n')
        with (d/(avd+'.avd')/'config.ini').open('a') as f:
            f.write('\nhw.keyboard=yes\nhw.lcd.width=480\nhw.lcd.height=900\nhw.lcd.density=240\n')
        child=sp.Popen([str(emu),'-avd',avd,'-port','5554','-no-window','-gpu','swiftshader',
            '-accel','on','-no-audio','-no-metrics','-no-snapshot','-no-boot-anim','-camera-back','none','-camera-front','none'],
            stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        try:
            run(sys.executable,'lab/device.py','emulator-5554',x.api,timeout=800)
        finally:
            if child.poll() is None:
                info=sp.run(['adb','-s','emulator-5554','emu','avd','name'],capture_output=True,text=True,timeout=10)
                if info.stdout.splitlines()[:1]==[avd]:
                    sp.run(['adb','-s','emulator-5554','emu','kill'],timeout=10)
                try:child.wait(timeout=20)
                except sp.TimeoutExpired:child.terminate()
if __name__=='__main__':entry()
