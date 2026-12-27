#!/usr/bin/env bash
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]]
test "$(cat lab3/kit-request | cut -d ' ' -f 1)" = kit
test "$(git rev-parse HEAD:research/kinoko-android-hybrid-01/app)" = e4a7aff88695ed3c45e2bebf2691628cccd41651
test "$(git rev-parse HEAD)" = "$SUBJECT"
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
export BUILD_TOOLS="$ANDROID_HOME/build-tools/36.0.0"
export PLATFORM_JAR="$ANDROID_HOME/platforms/android-36/android.jar"
sdkmanager --install "platforms;android-36" "build-tools;36.0.0" >/dev/null
umask 077
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
export KOTLIN_HOME="$d/kotlinc" TRIAL_KEYSTORE="$d/avd.p12" TRIAL_PASS_FILE="$d/pass"
curl -fsSL --retry 2 https://github.com/JetBrains/kotlin/releases/download/v2.2.21/kotlin-compiler-2.2.21.zip -o "$d/k.zip"
echo "a623871f1cd9c938946948b70ef9170879f0758043885bbd30c32f024e511714  $d/k.zip" | sha256sum -c -
unzip -q "$d/k.zip" -d "$d"
openssl rand -hex 24 > "$TRIAL_PASS_FILE"
keytool -genkeypair -alias trial -keyalg RSA -keysize 3072 -validity 3650 -keystore "$TRIAL_KEYSTORE" -storepass:file "$TRIAL_PASS_FILE" -dname CN=Disposable
python3 build_apk.py > "$d/build"
python3 tests/audit.py build/kinoko-lab03.apk "$BUILD_TOOLS"
rm -f "$TRIAL_KEYSTORE" "$TRIAL_PASS_FILE"
unset TRIAL_KEYSTORE TRIAL_PASS_FILE
export PATH="$KOTLIN_HOME/bin:$PATH"
export CHROMIUM="$(command -v google-chrome)"
if ! fc-list :lang=ja | grep . >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq fonts-noto-cjk
fi
test -n "$(fc-list :lang=ja)"
python3 -m venv "$d/tools"
"$d/tools/bin/pip" -q install playwright==1.56.0 Markdown==3.8.2 Pillow==11.3.0
"$d/tools/bin/python" lab3/check.py unit panel audit schema bridge
"$d/tools/bin/python" lab3/summary.py
"$d/tools/bin/python" lab3/index_runs.py
"$d/tools/bin/python" lab3/align.py
git diff --exit-code -- app build_apk.py
if grep -q '^kit final' lab3/kit-request; then
    test -f lab3/run-51972109698-37.json
    test -f lab3/run-51972109698-long-37.json
fi
"$d/tools/bin/python" lab3/kit.py
cat build/delivery3/SHA256SUMS-lab03.txt
sha256sum build/delivery3/SHA256SUMS-lab03.txt
