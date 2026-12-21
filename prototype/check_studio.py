from pathlib import Path
from playwright.sync_api import sync_playwright
import base64

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':390,'height':844},offline=True,has_touch=True)
    def reset():
        p.goto('about:blank')
        p.set_content(Path('studio.html').read_text())
    reset()
    for button in ['demo','add','trial','read']:
        p.tap('#'+button)
    assert p.input_value('#result')=='AB0012',p.inner_text('output')
    with p.expect_download() as download:
        p.tap('#save')
    saved=download.value.path().read_bytes()
    reset()
    def upload(selector,name,mime,data):
        p.set_input_files(selector,{'name':name,'mimeType':mime,'buffer':data})
    upload('#load','ok.json','application/json',saved)
    p.wait_for_selector('#tiles button')
    upload('#load','bad.json','application/json',b'{}')
    p.get_by_text('形式が不正',exact=False).wait_for()
    assert p.locator('#tiles button').count()==12
    for label,expected in [('B0021A','B0021A'),('ABX','')]:
        data=p.evaluate("s=>sample(s).toDataURL().split(',')[1]",label)
        upload('#file','test.png','image/png',base64.b64decode(data))
        p.get_by_text('画像全体を選択中').wait_for()
        p.tap('#read')
        assert p.input_value('#result')==expected,p.inner_text('output')
    print('PASS demo, export, reload, invalid import, PNG input, unknown X')
    browser.close()
