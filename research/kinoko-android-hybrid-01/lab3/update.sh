#!/bin/bash
# Build a disposable v6 lookalike with the actual untagged event encoding.
# Never write a key or an old APK into the delivery folder.
set -euo pipefail
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cp -R app build_apk.py "$t/"
sed -i "s/'--version-code',7/'--version-code',6/;s/0.2.2-lab3/0.2.2-migrationfixture/" "$t/build_apk.py"
sed -i 's/out.writeLong(-3L); //' "$t/app/src/main/java/jp/kinoko/hybrid/Store.kt"
python3 "$t/build_apk.py" > "$t/log"
cp "$t/build/kinoko-lab03.apk" build/before.apk
python3 tests/check_update.py build/before.apk build/kinoko-lab03.apk
keytool -genkeypair -alias other -keyalg RSA -keysize 2048 -validity 2 -keystore "$t/other.p12" -storepass:file "$TRIAL_PASS_FILE" -dname CN=Disposable
"$BUILD_TOOLS"/apksigner sign --ks "$t/other.p12" --ks-pass "file:$TRIAL_PASS_FILE" --out build/other.apk build/kinoko-lab03.apk
