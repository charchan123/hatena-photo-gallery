#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
d=app/src/main/java/jp/kinoko/hybrid
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
kotlinc "$d/Track.kt" "$d/Lease.kt" lab/Replay.kt -include-runtime -d "$t/replay.jar"
java -Xmx64m -jar "$t/replay.jar"
