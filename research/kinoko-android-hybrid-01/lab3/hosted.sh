#!/usr/bin/env bash
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted && "$API" =~ ^(30|36|37)$ ]]
test -c /dev/kvm
if ! test -w /dev/kvm; then sudo setfacl -m "u:$(id -u):rw" /dev/kvm; fi
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
export BUILD_TOOLS="$ANDROID_HOME/build-tools/36.0.0"
export PLATFORM_JAR="$ANDROID_HOME/platforms/android-36/android.jar"
if grep -q "^references " lab3/request; then
  sdkmanager --list | awk '{print $1}' | grep -E "^(platforms|system-images);android-37" | sort -u
  python3 lab3/source_check.py
  exit
fi
image="system-images;android-$API;default;x86_64"
if [[ "$API" = 37 ]]; then
  available=$(sdkmanager --list | awk '{print $1}' | grep -E '^system-images;android-37([.]0)?;(default|google_apis);x86_64$' | sort -u)
  echo "$available"
  image=$(echo "$available" | grep -F ';default;' | head -n1 || true)
  if [[ -z "$image" ]]; then image=$(echo "$available" | head -n1); fi
  test -n "$image"
fi
if grep -qE "^(api|qpr|regular|mixed|home|reconnect) " lab3/request; then image="system-images;android-37.2;default;x86_64"; test "$API" = 37; fi
echo "Chosen image $image"
sdkmanager --install "$image" "emulator" "platforms;android-36" "build-tools;36.0.0" > /dev/null
emulator -accel-check
avd=KinokoThree$API
export ANDROID_AVD_HOME="$RUNNER_TEMP/labavds"
mkdir -p "$ANDROID_AVD_HOME"
echo no | avdmanager create avd -n "$avd" -p "$ANDROID_AVD_HOME/$avd.avd" -k "$image"
printf '\ndisk.dataPartition.size=6144M\nhw.wifi=yes\nhw.bluetooth=yes\nhw.keyboard=yes\nhw.lcd.width=480\nhw.lcd.height=900\nhw.lcd.density=240\n' >> "$ANDROID_AVD_HOME/$avd.avd/config.ini"
umask 077
d=$(mktemp -d)
export KOTLIN_HOME="$d/kotlinc" TRIAL_KEYSTORE="$d/avd.p12" TRIAL_PASS_FILE="$d/pass"
trap 'adb -s emulator-5554 emu kill >/dev/null 2>&1 || true; rm -rf "$d"' EXIT
adb start-server
emulator -avd "$avd" -memory 4096 -partition-size 6144 -cores 2 -port 5554 -no-audio -no-window -no-boot-anim -no-snapshot -no-metrics -gpu swiftshader -show-kernel -accel on -camera-front none -camera-back none >"$d/boot" 2>&1 &
if grep -q "^home " lab3/request; then python3 lab3/home.py; exit; fi
curl -fsSL --retry 2 https://github.com/JetBrains/kotlin/releases/download/v2.2.21/kotlin-compiler-2.2.21.zip -o "$d/k.zip"
echo "a623871f1cd9c938946948b70ef9170879f0758043885bbd30c32f024e511714  $d/k.zip" | sha256sum -c -
unzip -q "$d/k.zip" -d "$d"
openssl rand -hex 24 > "$TRIAL_PASS_FILE"
keytool -genkeypair -alias trial -keyalg RSA -keysize 3072 -validity 30 -keystore "$TRIAL_KEYSTORE" -storepass:file "$TRIAL_PASS_FILE" -dname CN=Disposable
python3 build_apk.py > "$d/build"
python3 tests/audit.py build/kinoko-lab03.apk "$BUILD_TOOLS"
unzip -p build/kinoko-lab03.apk classes.dex | sha256sum | awk '{print "guest image DEX",$1}'
bash tests/avd/build.sh
if grep -q "^upgrade " lab3/request; then bash lab3/update.sh; fi
if grep -qE "^(overlap|mixed|regular) " lab3/request; then bash tests/peer/build.sh; fi
df -h .
echo "AVD screen-off tests use only artificial data"
if ! timeout 19900 python3 lab3/device.py emulator-5554 "$API"; then
  adb -s emulator-5554 logcat -b crash -d -t 160 2>/dev/null | grep -oE "FATAL EXCEPTION IN SYSTEM PROCESS|[a-zA-Z.]+(Exception|Error)\b|com.android.server.[a-zA-Z.]+\(" | head -22 || true
  grep -iE 'panic|failed to mount|init:.*(reboot|critical)|^ERROR|^WARNING|watchdog|kernel version|boot completed|^FATAL' "$d/boot" | tail -n25 | cut -c1-160 || :
  exit 1
fi
