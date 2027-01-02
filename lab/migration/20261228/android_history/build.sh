#!/bin/bash
set -eu
cd "$(dirname "$0")"
B=${BUILD_TOOLS:-/tmp/sdk/android-15}
J=${ANDROID_JAR:-/tmp/sdk/android-35/android.jar}
D=$(mktemp -d)
mkdir "$D/assets" "$D/classes"
PYTHONPATH=.. python3 fixtures.py "$D/assets"
java -jar "${ECJ:-/tmp/sdk/ecj.jar}" -proc:none -1.8 -encoding UTF-8 -classpath "$J" -d "$D/classes" MainActivity.java Probe.java Exchange.java ReturnFile.java
"$B/d8" --lib "$J" --min-api 26 --output "$D" "$D"/classes/org/digloq/history/*.class
"$B/aapt" package -f -M AndroidManifest.xml -I "$J" -A "$D/assets" -F "$D/base.apk"
(cd "$D" && zip -q base.apk classes.dex)
"$B/zipalign" -f 4 "$D/base.apk" "$D/aligned.apk"
export KEY_PASS=$(openssl rand -hex 16)
keytool -genkeypair -keyalg RSA -keysize 2048 -validity 3650 -alias preview -keystore "$D/preview.p12" -storepass:env KEY_PASS -dname "CN=Digloq Lab Test"
"$B/apksigner" sign --ks "$D/preview.p12" --ks-pass env:KEY_PASS --out Digloq-History-0.4.apk "$D/aligned.apk"
"$B/apksigner" verify --verbose Digloq-History-0.4.apk
"$B/aapt" dump permissions Digloq-History-0.4.apk
sha256sum Digloq-History-0.4.apk
