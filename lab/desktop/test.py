from playwright.sync_api import sync_playwright
from pathlib import Path
import json
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium')
 p=b.new_page(offline=True,viewport={'width':1330,'height':960})
 p.set_default_timeout(4000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('console',lambda x:print(x.text[:150]) if x.type=='error' else None)
 p.on('dialog',lambda d:d.accept())
 p.set_content(Path('Digloq-Lab-0.6.html').read_text())
 print(errors,p.evaluate('stats.map(s=>[s.good,s.bad])'))
 p.screenshot(path='home.png')
 f=p.frame_locator('#studio')
 f.locator('#practice').click()
 print(f.locator('#answer').input_value())
 assert f.locator('#answer').input_value()=='AB?012'
 assert f.locator('#copyEasy').is_disabled()
 p.screenshot(path='view.png')
 f.locator('#answer').fill('ABX012')
 f.locator('#learnEasy').click()
 assert f.locator('#answer').input_value()=='ABX012'
 f.locator('#undoEasy').click()
 assert f.locator('#answer').input_value()=='AB?012'
 f.locator('#wipe').click()
 assert f.locator('#answer').input_value()==''
 p.locator('nav button').nth(1).click()
 assert p.evaluate('stats.map(s=>[s.good,s.bad])')==[[1220,27],[1025,20],[995,0],[980,11],[947,0]]
 p.check('#reject');assert p.evaluate('stats[0].good===1179&&stats[0].bad===0')
 p.click('#standard');assert p.evaluate('stats[0].bad===20')
 def tab(i): p.locator('nav button').nth(i+1).click()
 tab(1)
 f=p.frame_locator('#studio')
 for id in ['demo','add','trial','read']:f.locator('#'+id).click()
 f.locator('#truth').fill('AB0012')
 p.click('#cal');p.click('#eval');print(p.inner_text('#msg'))
 assert p.evaluate('own.length')==1
 f.locator('#demo').click();p.click('#eval');p.click('#jump')
 assert p.evaluate('rows.length===1&&stats[0].good===1')
 tab(4)
 for fmt in ['csv','json']:
  with p.expect_download() as d:p.click('#'+fmt)
  text=d.value.path().read_text()
  assert 'data:image' not in text
  if fmt=='json':assert json.loads(text)['items'][0]['truth']=='0123456789AB'
 p.click('#drop');assert p.evaluate('!own.length&&!rows.length')
 tab(2);sp=p.frame_locator('#spot');sp.locator('#demo').click();assert '7 件' in sp.locator('#result').inner_text()
 tab(3);p.select_option('#source','demo');p.locator('#sweep button').nth(8).click()
 assert p.evaluate('stats[0].good===1356&&stats[0].bad===65')
 tab(0);p.set_viewport_size({'width':390,'height':844});assert p.evaluate('document.body.scrollWidth<=390')
 tab(-1)
 assert f.locator('body').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
 import base64
 from playwright.sync_api import expect
 png=f.locator('body').evaluate("()=>sample('AB0012').toDataURL().split(',')[1]")
 f.locator('#file').set_input_files({'name':'case.png','mimeType':'image/png','buffer':base64.b64decode(png)})
 expect(f.locator('#answer')).to_have_value('AB0012')
 assert not errors,errors
 print('PASS')
