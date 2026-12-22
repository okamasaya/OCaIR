#!/bin/sh
set -eu
cd -P "$(dirname "$0")"
page="$PWD/OCaIR-PC.html"
if [ ! -r "$page" ]; then
  echo "ZIPをすべて展開し、OCaIR-PC.html と同じフォルダから起動してください。" >&2
  exit 1
fi
for app in chromium chromium-browser google-chrome google-chrome-stable microsoft-edge firefox xdg-open; do
  if command -v "$app" >/dev/null 2>&1 && "$app" "$page"; then exit 0; fi
done
echo "OCaIR-PC.html をブラウザで開いてください。" >&2
exit 1
