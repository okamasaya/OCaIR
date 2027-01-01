#!/bin/bash
set -eu
cd "$(dirname "$0")"
D=$(mktemp -d)
J=${JSON_JAR:-/tmp/dig-test-json.jar}
java -jar "${ECJ:-/tmp/sdk/ecj.jar}" -proc:none -1.8 -encoding UTF-8 -classpath "$J" -d "$D" Probe.java Check.java
unzip -q Digloq-History-0.2.apk 'assets/*' -d "$D"
(cd "$D"; java -cp ".:$J" org.digloq.history.Check)
cat "$D/assets/plans.json"
