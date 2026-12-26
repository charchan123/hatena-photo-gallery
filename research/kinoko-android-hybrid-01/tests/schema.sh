#!/bin/bash
# Only generated Demo events. Neither a live Track nor a disk import is accepted.
set -eu
cd "$(dirname "$0")/.."
d=app/src/main/java/jp/kinoko/hybrid
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
sed 's/class Store(/class Before(/;s/out.writeLong(-3L); //' "$d/Store.kt" > "$t/Before.kt"
sed 's/class Store(/class Future(/;s/out.writeLong(-3L);/out.writeLong(-4L);/' "$d/Store.kt" > "$t/Future.kt"
kotlinc "$d"/{Track,Store,Checkpoint,RunStats}.kt "$t"/{Before,Future}.kt tests/Upgrade.kt -include-runtime -d "$t/test.jar"
java -Xmx64m -jar "$t/test.jar"
