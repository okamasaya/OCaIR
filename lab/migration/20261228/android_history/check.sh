#!/bin/bash
set -eu
cd "$(dirname "$0")"
D=$(mktemp -d)
J=${JSON_JAR:-/tmp/dig-test-json.jar}
java -jar "${ECJ:-/tmp/sdk/ecj.jar}" -proc:none -1.8 -encoding UTF-8 -classpath "$J" -d "$D" Probe.java Check.java Exchange.java ReturnFile.java ReturnCheck.java
unzip -q Digloq-History-0.4.apk 'assets/*' -d "$D"
PYTHONPATH=.. python3 - "$D" <<'PY'
import sys
from pathlib import Path
from dataclasses import replace
from samples.transfer import decode
from samples.test_transfer import dataset
p=Path(sys.argv[1])
v=decode((p/'assets/full.json').read_bytes())
base=replace(v.edit(dataset(495)),name='テスト"1/2')
(p/'assets/long.json').write_bytes(base.encode())
(p/'lab-input.json').write_bytes(dataset(496))
PY
node - "$D" <<'JS'
const fs=require('fs'), root=process.argv[2]
const {entries}=JSON.parse(fs.readFileSync(root+'/lab-input.json'))
const refs=new Map(entries.map(([k,list])=>[k,list.map(({mask,ratio})=>({ratio,mask}))]))
fs.writeFileSync(root+'/lab-js.json', JSON.stringify({version:2,entries:[...refs]}))
JS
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
from samples.transfer import preview
for key,filename in [('local','return'),('long','js-return')]:
    original=decode((root/'assets'/(key+'.json')).read_bytes())
    raw=(root/(filename+'.json')).read_bytes()
    v=decode(raw)
    plan=preview(original,raw,dirty=False)
    assert v.encode()==raw and v.name==original.name and v.profile_id==original.profile_id
    assert v.samples==decode((root/'assets/full.json').read_bytes()).samples
    assert v.revision==original.revision+1 and v.ancestors==(original.revision_id,*original.ancestors[:99])
    assert (plan.relation,plan.action,plan.added,plan.removed)==('descendant','copy_preprocessing',1,0)
    print(key,'PC preview OK',len(v.ancestors),'ancestor(s)')
PY
