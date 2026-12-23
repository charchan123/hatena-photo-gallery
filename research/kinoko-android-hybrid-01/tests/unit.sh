#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
d=app/src/main/java/jp/kinoko/hybrid
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
kotlinc "$d/Track.kt" "$d/Store.kt" tests/EngineTest.kt tests/ClockRegression.kt tests/Trace.kt -include-runtime -d "$tmp/tests.jar"
java -Xmx64m -cp "$tmp/tests.jar" jp.kinoko.hybrid.ClockRegressionKt
java -Xmx64m -cp "$tmp/tests.jar" jp.kinoko.hybrid.EngineTestKt
