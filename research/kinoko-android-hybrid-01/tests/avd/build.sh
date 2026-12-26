#!/bin/bash
# Only for disposable emulator tests. Sign both apps using the same test key.
set -eu
cd "$(dirname "$0")/../.."
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
b="${BUILD_TOOLS:-$ANDROID_HOME/build-tools/36.0.0}"
j="${PLATFORM_JAR:-$ANDROID_HOME/platforms/android-36/android.jar}"
k=$KOTLIN_HOME/bin/kotlinc
"$k" -cp "$j" app/src/main/java -d "$d/main.jar"
"$k" -cp "$j:$d/main.jar" tests/avd/Smoke.kt tests/avd/Proof.kt -d "$d/smoke.jar"
"$b"/d8 --lib "$j" --classpath "$d/main.jar" --classpath "$KOTLIN_HOME/lib/kotlin-stdlib.jar" --min-api 30 --output "$d" "$d/smoke.jar"
"$b"/aapt2 link -I "$j" --min-sdk-version 30 --target-sdk-version 36 -o "$d/test.apk" --manifest tests/avd/AndroidManifest.xml
(cd "$d" && zip -q test.apk classes.dex)
"$b"/zipalign 4 "$d/test.apk" "$d/aligned.apk"
mkdir -p build
"$b"/apksigner sign --ks "$TRIAL_KEYSTORE" --ks-pass "file:$TRIAL_PASS_FILE" --out build/avd-onlylab03.apk "$d/aligned.apk"
