from pathlib import Path
from playwright.sync_api import sync_playwright
import base64
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for name in ['studio','camera']:
        p=browser.new_page(viewport={'width':390,'height':844},offline=True,has_touch=True)
        p.on('pageerror',lambda e:print(str(e)[:100]))
        p.set_content(Path(name+'.html').read_text())
        if name=='studio':
            p.tap('#demo')
            p.tap('#add')
            data=p.evaluate("()=>sample('AB0012').toDataURL().split(',')[1]")
            png=base64.b64decode(data)
        else:
            png=Path('case0.png').read_bytes()
        p.set_input_files('#camera',{'name':'photo.png','mimeType':'image/png','buffer':png})
        p.locator('output').filter(has_text='完了').wait_for(timeout=120000)
        result=p.input_value('#result')
        print(name,result,flush=True)
        assert result.replace(' ','')==('AB0012' if name=='studio' else '商品番号0012')
        p.set_input_files('#camera',[])
        assert p.input_value('#result')==result
        p.close()
    browser.close()
