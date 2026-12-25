from pathlib import Path
import json
def read(p):return Path(p).read_text()
def quote(s):return json.dumps(s,ensure_ascii=False).replace('<',r'\u003c')
studio=read('studio.html').replace('<h1>',read('simple.html')+'<h1>',1).replace('</script>',read('bridge.js')+read('simple.js')+'</script>').replace('<a href="./" style="color:inherit">← OCaIR ホーム</a>','')
page=read('shell.html').replace('__DATA__',read('scores.json')).replace('__STUDIO__',quote(studio)).replace('__SPOT__',quote(read('spot.html'))).replace('__APP__',read('app.js'))
Path('Digloq-Lab-0.6.html').write_text(page)
