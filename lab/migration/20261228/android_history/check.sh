#!/bin/bash
set -eu
cd "$(dirname "$0")"
D=$(mktemp -d)
J=${JSON_JAR:-/tmp/dig-test-json.jar}
java -jar "${ECJ:-/tmp/sdk/ecj.jar}" -proc:none -1.8 -encoding UTF-8 -classpath "$J" -d "$D" Probe.java Check.java Exchange.java
unzip -q Digloq-History-0.3.apk 'assets/*' -d "$D"
(cd "$D"; java -cp ".:$J" org.digloq.history.Check)
PYTHONPATH=.. python3 - "$D" <<'PY'
from pathlib import Path
import sys
from samples.transfer import decode
from samples.compact import compress
root=Path(sys.argv[1])
files=list(root.glob('*.v2'))
assert len(files)==9
for path in files:
    v=decode((root/'assets'/(path.stem+'.json')).read_bytes())
    assert compress(path.read_bytes())==v.samples
print('9 conversions matched full sample bytes')
PY
