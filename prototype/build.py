from pathlib import Path
from base64 import b64encode
import sys

root = Path("node_modules")
def encode(name):
    return b64encode((root / name).read_bytes()).decode()

variant = "4.0.0" if "--large" in sys.argv else "4.0.0_best_int"
html = Path("index.in.html").read_text()
for key, path in {
    "MAIN": "tesseract.js/dist/tesseract.min.js",
    "WORKER": "tesseract.js/dist/worker.min.js",
    "CORE": "tesseract.js-core/tesseract-core-lstm.wasm.js",
    **{lang: f"@tesseract.js-data/{lang}/{variant}/{lang}.traineddata.gz"
       for lang in ("jpn", "eng")}
}.items():
    html = html.replace("@@" + key + "@@", encode(path))
Path("OCaIR.html").write_text(html)
