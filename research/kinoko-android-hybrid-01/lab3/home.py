"""Settings, lock, Home negative control on a disposable AVD without any trial APK."""
import subprocess as sp,time,observe,os
assert os.getenv("RUNNER_ENVIRONMENT")=="github-hosted"
def adb(*args):
    return sp.check_output(["adb","-s","emulator-5554",*args],text=True,timeout=300,stderr=sp.DEVNULL).strip()
def sh(*args):return adb('shell','-n',*args)
adb("wait-for-device")
assert adb("emu","avd","name").splitlines()[0]=="KinokoThree37"
for _ in range(90):
    if sh('getprop','sys.boot_completed')=='1':break
    time.sleep(3)
assert sh('getprop','ro.kernel.qemu')=='1' and sh('getprop','ro.build.version.sdk')=='37'
time.sleep(12)
assert 'jp.kinoko.' not in sh("pm","list","packages","jp.kinoko.")
print("PASS clean Android guest without application",flush=True)
try:
    sh("wm","dismiss-keyguard")
    pid=sh("pidof","system_server")
    # First reproduce without Settings in the foreground.
    for i in range(2):
        sh("input","keyevent","223");time.sleep(6)
        sh("input","keyevent","224");time.sleep(2)
        sh("wm","dismiss-keyguard");time.sleep(3)
        sh("input","keyevent","3");time.sleep(8)
        assert pid==sh("pidof","system_server")
        print("PASS launcher sleep wake Home",i+1,flush=True)
    for i in range(3):
        assert "Status: ok" in sh("am","start","-W","-a","android.settings.SETTINGS")
        time.sleep(6)
        sh("input","keyevent","223");time.sleep(6)
        sh("input","keyevent","224");time.sleep(2)
        sh("wm","dismiss-keyguard");time.sleep(3)
        sh("input","keyevent","3");time.sleep(8)
        print("guest image system_server stable",pid==sh("pidof","system_server"),flush=True)
        assert pid==sh("pidof","system_server")
        print("PASS Settings sleep wake Home",i+1,flush=True)
finally:
    observe.observe(sh,"com.android.settings")
