"""Offline adapter tests. Android file picker and clipboard are simulated."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from zipfile import ZipFile
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for name in ['studio','camera']:
        with ZipFile('OCaIR-0.3-'+name+'.apk') as z:
            html=z.read('assets/studio.html').decode()
        page=browser.new_page(viewport={'width':390,'height':844},offline=True)
        errors=[];requests=[]
        page.on('pageerror',lambda e:errors.append(str(e)[:120]))
        page.on('request',lambda r:requests.append(r.url[:80]) if r.url.startswith('http') else None)
        page.on('dialog',lambda d:d.accept())
        page.evaluate("""()=>{
          window.urls=new Set()
          const make=URL.createObjectURL.bind(URL),release=URL.revokeObjectURL.bind(URL)
          URL.createObjectURL=b=>{const u=make(b);urls.add(u);return u}
          URL.revokeObjectURL=u=>{urls.delete(u);release(u)}
          window.StudioExport={consumed:()=>!window.fail,saveText:t=>window.saved=t}
          Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>{
            if(window.denied)throw Error()
            window.clip=t
          }}})
        }""")
        page.set_content(html,timeout=120000)
        page.set_default_timeout(120000)
        for k in ['demo','add','trial','read']:
            page.click('#'+k)
        assert page.input_value('#result')=='AB0012'
        page.fill('#result','確認0012')
        page.evaluate('window.denied=true')
        page.click('#finish')
        assert page.input_value('#result')=='確認0012'
        page.click('#write')
        assert page.evaluate("saved==='確認0012' && waiting && $('result').disabled")
        page.evaluate('savedText(false)')
        assert page.input_value('#result')=='確認0012'
        page.click('#write')
        page.evaluate('window.fail=true; savedText(true)')
        assert page.is_visible('#cleanup')
        page.evaluate('window.fail=false')
        page.click('#cleanup')
        assert not page.is_visible('#cleanup')
        empty="!image && !box && !c.width && !c.height && !$('result').value && !$('truth').value && refs.size===12 && !busy"
        assert page.evaluate(empty)
        page.evaluate('window.denied=false')
        page.click('#trial')
        page.click('#read')
        page.click('#finish')
        assert page.evaluate(empty+" && clip==='AB0012'")
        page.click('#trial')
        page.click('#discard')
        assert page.evaluate(empty)
        print(name,'PASS copy, denial, save, cancellation, cleanup retry, discard',flush=True)
        if name=='camera':
            for i in range(2):
                page.set_input_files('#camera',str(Path('case0.png').resolve()))
                page.locator('output').filter(has_text='読取完了').wait_for()
                assert page.input_value('#result').replace(' ','')=='商品番号0012'
                page.click('#finish')
                page.locator('output').filter(has_text='作業データ').wait_for()
                assert page.evaluate(empty+" && !worker && urls.size===0")
                print('OCR cycle',i+1,'PASS', flush=True)
        print('http requests',requests,'errors',errors,flush=True)
        assert not requests and not errors
        page.close()
    browser.close()
