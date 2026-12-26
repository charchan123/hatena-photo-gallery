#!/bin/bash
set -euo pipefail
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
b="$BUILD_TOOLS"
javac -source 11 -target 11 -classpath "$PLATFORM_JAR" -d "$t" tests/peer/Peer.java
"$b"/d8 --lib "$PLATFORM_JAR" --min-api 36 --output "$t" "$t"/jp/kinoko/peer/Peer.class
"$b"/aapt2 link -I "$PLATFORM_JAR" --min-sdk-version 36 --target-sdk-version 36 -o "$t/test.apk" --manifest tests/peer/AndroidManifest.xml
(cd "$t" && zip -q test.apk classes.dex)
"$b"/zipalign 4 "$t/test.apk" "$t/aligned.apk"
"$b"/apksigner sign --ks "$TRIAL_KEYSTORE" --ks-pass "file:$TRIAL_PASS_FILE" --out build/peer-only.apk "$t/aligned.apk"
