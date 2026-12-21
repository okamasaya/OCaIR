#!/bin/sh
set -eu
dir=$(mktemp -d)
for lang in jpn eng; do
  gzip -dc "node_modules/@tesseract.js-data/$lang/4.0.0_best_int/$lang.traineddata.gz" > "$dir/$lang.traineddata"
done
for file in case*.png; do
  echo "$file"
  tesseract "$file" stdout --tessdata-dir "$dir" -l jpn+eng --oem 1 --psm 7
done
