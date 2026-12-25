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
    import json
    p.on('dialog',lambda d:d.accept())
    reset()
    one=dict(mask=[False]*640,ratio=1)
    two=dict(mask=[True]*640,ratio=1)
    near=dict(mask=[True]+[False]*639,ratio=1)
    def load(entries,version=2):
        upload('#load','samples.json','application/json',
               json.dumps(dict(version=version,entries=entries)).encode())
    load([['A',one]],1)
    p.wait_for_selector('#tiles button')
    p.click('#trial')
    p.click('#read')
    assert '2種類' in p.inner_text('output') and not p.input_value('#result')
    assert p.evaluate('r=>matchLabel(r)',one) is None
    load([['A',[one,near]],['B',[two]]])
    p.wait_for_selector('#tiles button:nth-child(3)')
    assert p.evaluate('r=>matchLabel(r)',one)=='A'
    assert p.evaluate('r=>matchLabel(r)',two)=='B'
    p.click('#tiles button:nth-child(2)')
    assert p.evaluate('refs.get("A").length')==1
    p.click('#undoSample')
    assert p.evaluate('refs.get("A").length')==2
    load([['A',[one]],['B',[near]]])
    p.wait_for_selector('#tiles button:nth-child(3)',state='detached')
    assert p.evaluate('r=>matchLabel(r)',one) is None
    reset()
    p.click('#demo')
    p.click('#add')
    p.click('#add')
    assert p.locator('#tiles button').count()==12
    p.fill('#truth','1023456789AB')
    p.click('#add')
    assert p.locator('#tiles button').count()==14
    with p.expect_download() as download:
        p.click('#save')
    saved2=download.value.path().read_bytes()
    assert json.loads(saved2)['version']==2
    p.click('#undoSample')
    assert p.locator('#tiles button').count()==12
    assert p.is_disabled('#undoSample')
    upload('#load','v2.json','application/json',saved2)
    p.wait_for_selector('#tiles button:nth-child(14)')
    assert p.is_disabled('#undoSample')
    load([['A',[one,one]]])
    p.get_by_text('形式が不正',exact=False).wait_for()
    assert p.locator('#tiles button').count()==14
    load([['A',[dict(one,ratio=i+1) for i in range(8)]]])
    p.wait_for_selector('#tiles button:nth-child(9)',state='detached')
    p.click('#demo')
    p.click('#add')
    assert '8見本' in p.inner_text('output')
    assert p.evaluate('refs.size===12&&refs.get("A").length===8&&refs.has("B")')
    assert '11件' in p.inner_text('#plan') and 'A（保留）上限' in p.inner_text('#plan')
    p.click('#add')
    assert '登録済み 0件' in p.inner_text('#plan')
    p.click('#undoSample')
    assert p.evaluate('refs.size===1&&refs.get("A").length===8')
    p.evaluate("""()=>{
      show(sample('ABC'))
      const [a,b,c]=parts()
      commitRefs(new Map([['A',[{mask:a.mask,ratio:a.ratio+.001}]],['X',[b]]]))
      $('truth').value='ABC'
    }""")
    p.click('#preview')
    plan=p.inner_text('#plan')
    assert 'A（一致）対象外' in plan and '誤読 X→B' in plan and '追加予定 2件' in plan,plan
    assert p.evaluate('refs.size===2')
    p.fill('#truth','AB')
    assert not p.inner_text('#plan')
    p.click('#add')
    assert p.evaluate('refs.size===2') and '登録は行いません' in p.inner_text('#plan')
    p.fill('#result','A B')
    p.click('#useResult')
    assert p.input_value('#truth')=='AB'
    p.fill('#result','ABC')
    p.click('#useResult')
    assert p.input_value('#truth')=='ABC' and p.evaluate('refs.size===2')
    assert '追加予定 2件' in p.inner_text('#plan')
    p.click('#add')
    assert p.evaluate('refs.size===4&&refs.get("A").length===1')
    p.click('#undoSample')
    assert p.evaluate('refs.size===2&&!refs.has("B")&&!refs.has("C")')
    p.check('#includeCorrect')
    p.click('#add')
    assert p.evaluate('refs.get("A").length===2')
    assert p.evaluate("""()=>{
      const a=parts()[0], b={mask:a.mask,ratio:a.ratio+.001}
      const list=Array.from({length:7},(_,i)=>({...a,ratio:a.ratio+i+1}))
      commitRefs(new Map([['A',list]]))
      const result=planRegistration([a,a,b],'AAA',false)
      return result.added===1&&result.details[1].includes('重複')&&result.details[2].includes('上限')
    }""")
    p.click('#tiles button')
    p.evaluate('clearSession()')
    assert p.is_disabled('#undoSample') and p.evaluate('previous===null')
    assert not p.inner_text("#plan") and not p.is_checked("#includeCorrect")
    print('PASS distinct labels, ambiguity, v1/v2, duplicates, rollback, partial limit, failure-first, preview, clear')
    browser.close()
