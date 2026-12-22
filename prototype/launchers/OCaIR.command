#!/bin/sh
set -eu
cd -P "$(dirname "$0")"
page="$PWD/OCaIR-PC.html"
if [ ! -r "$page" ]; then
  echo "ZIPをすべて展開し、OCaIR-PC.html と同じフォルダから起動してください。" >&2
  exit 1
fi
for app in "Google Chrome" "Microsoft Edge" "Safari"; do
  if open -a "$app" "$page" 2>/dev/null; then exit 0; fi
done
echo "OCaIR-PC.html をブラウザで開いてください。" >&2
exit 1
