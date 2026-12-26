#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
d=app/src/main/java/jp/kinoko/hybrid
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
kotlinc "$d/Track.kt" "$d/Store.kt" "$d/Checkpoint.kt" tests/LongTrial.kt tests/Delayed.kt tests/EngineTest.kt tests/ClockRegression.kt tests/Trace.kt "$d/Lease.kt" tests/LeaseTest.kt tests/SleepBaseline.kt "$d/RunStats.kt" tests/Gaps.kt tests/CheckpointTest.kt tests/ProcessTest.kt -include-runtime -d "$tmp/tests.jar"
java -Xmx64m -cp "$tmp/tests.jar" jp.kinoko.hybrid.ClockRegressionKt
java -Xmx64m -cp "$tmp/tests.jar" jp.kinoko.hybrid.DelayedKt
java -Xmx64m -cp "$tmp/tests.jar" jp.kinoko.hybrid.LongTrialKt
java -Xmx64m -cp "$tmp/tests.jar" jp.kinoko.hybrid.EngineTestKt
java -Xmx64m -cp "$tmp/tests.jar" jp.kinoko.hybrid.LeaseTestKt
java -Xmx64m -cp "$tmp/tests.jar" jp.kinoko.hybrid.SleepBaselineKt
java -Xmx64m -cp "$tmp/tests.jar" jp.kinoko.hybrid.GapsKt
java -Xmx64m -cp "$tmp/tests.jar" jp.kinoko.hybrid.CheckpointTestKt
java -Xmx64m -cp "$tmp/tests.jar" jp.kinoko.hybrid.ProcessTestKt
