from pathlib import Path
from base64 import b64encode
from html import escape
import json
ocr=Path('OCaIR.html').read_text()
engine=ocr[ocr.index('const bytes='):ocr.index('function draw')]
page=Path('desktop.in.html').read_text()
cases=[b64encode(Path(f'case{i}.png').read_bytes()).decode() for i in range(3)]
for k,v in {'ZIP':Path('node_modules/fflate/umd/index.js').read_text(),'OCR':engine,'EXPORT':Path('desktop_export.js').read_text(),'CASES':json.dumps(cases)[1:-1]}.items():
    page=page.replace('/*'+k+'*/',v)
licenses=[Path('node_modules/fflate/LICENSE'),Path('node_modules/tesseract.js/LICENSE.md'),Path('node_modules/tesseract.js-core/LICENSE'),*Path('node_modules/tesseract.js/dist').glob('*.LICENSE.txt')]
notice='<details><summary>fflate・Tesseract.js・Core ライセンス</summary><pre>'+escape('\n'.join(p.read_text() for p in licenses))+'</pre></details>'
Path('OCaIR-PC.html').write_text(page.replace('</main>','</main>'+notice))
