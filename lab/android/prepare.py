import gzip
from pathlib import Path
import json
page=gzip.decompress(Path('Digloq-Lab-0.6.html.gz').read_bytes()).decode()
js=Path('mobile.js').read_text()
page=page.replace('<script>', '<script>'+js+'</script><script>',1)
for id in ['studio','spot']:
 key="$('"+id+"').srcdoc="
 start=page.index(key)+len(key)
 html,n=json.JSONDecoder().raw_decode(page[start:])
 html=html.replace('切り抜きや撮影','切り抜き').replace('<script>', '<script>'+js+'</script><script>',1)
 html=html.replace('切り抜きや撮影','切り抜き').replace('<label class=primary>撮影して読み取る','<label hidden style="display:none">撮影して読み取る').replace('accept=".json"','accept="application/json"')
 page=page[:start]+json.dumps(html,ensure_ascii=False).replace('<',r'\u003c')+page[start+n:]
assert page.count('LabFiles.save')==6
Path('index.html').write_text(page)
