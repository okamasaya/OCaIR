#!/bin/bash
set -eu
cd "$(dirname "$0")"
B=${BUILD_TOOLS:?}
J=${ANDROID_JAR:?}
D=$(mktemp -d)
mkdir "$D/assets" "$D/classes"
cp "${STUDIO_HTML:-../prototype/studio.html}" "$D/assets/studio.html"
python3 - "$D/assets/studio.html" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
start=s.index("  const a=document.createElement('a')",s.index("$('save').onclick"))
p.write_text(s[:start]+"  StudioExport.save(JSON.stringify({version:1,entries:[...refs]}))"+s[s.index("\n}",start):])
PY
java -jar "$ECJ" -proc:none -1.8 -encoding UTF-8 -bootclasspath "$J" -d "$D/classes" MainActivity.java ShotProvider.java
"$B/d8" --lib "$J" --min-api 26 --output "$D" "$D"/classes/org/ocair/studio/preview/*.class
"$B/aapt" package -f -M AndroidManifest.xml -I "$J" -A "$D/assets" -F "$D/base.apk"
(cd "$D" && zip -q base.apk classes.dex)
"$B/zipalign" -f 4 "$D/base.apk" "$D/aligned.apk"
if [[ -z "${PREVIEW_KEY:-}" ]]; then
keytool -genkeypair -alias preview -keystore "$D/temp.p12" -storepass changeit -keyalg RSA -keysize 2048 -validity 365 -dname CN=OCaIR-Preview
PREVIEW_KEY="$D/temp.p12"
fi
"$B/apksigner" sign --ks "$PREVIEW_KEY" --ks-pass pass:changeit --out OCaIR-preview.apk "$D/aligned.apk"
"$B/apksigner" verify --verbose OCaIR-preview.apk
"$B/aapt" dump permissions OCaIR-preview.apk
sha256sum OCaIR-preview.apk
