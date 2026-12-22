#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
d=app/src/main/java/jp/kinoko/hybrid
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
kotlinc "$d/Track.kt" "$d/Store.kt" tests/EngineTest.kt -include-runtime -d "$tmp/tests.jar"
java -Xmx64m -jar "$tmp/tests.jar"
