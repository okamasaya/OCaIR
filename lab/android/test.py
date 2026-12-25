from playwright.sync_api import sync_playwright,expect
import zipfile,json,base64
html=zipfile.ZipFile('Digloq-Lab-0.6.apk').read('assets/index.html')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium')
 p=b.new_page(offline=True,is_mobile=True,has_touch=True,viewport={'width':390,'height':844})
 p.set_default_timeout(4000)
 p.on('pageerror',lambda e: print(e))
 p.on('dialog',lambda d:d.accept())
 p.route('https://lab.invalid/index.html',lambda r:r.fulfill(body=html,content_type='text/html'))
 p.add_init_script("window.LabFiles={save:(name,data)=>top.saved=[name,data]}")
 p.goto('https://lab.invalid/index.html')
 f=p.frame_locator('#studio')
 f.locator('#practice').tap()
 expect(f.locator('#answer')).to_have_value('AB?012')
 p.screenshot(path='mobile.png')
 f.locator('#answer').fill('ABX012')
 f.locator('#learnEasy').tap()
 expect(f.locator('#answer')).to_have_value('ABX012')
 f.locator('#saveEasy').tap()
 p.wait_for_function('!!window.saved')
 name,data=p.evaluate('saved')
 raw=base64.b64decode(data)
 assert len(json.loads(raw)['entries'])==13
 f.locator('#undoEasy').tap()
 expect(f.locator('#answer')).to_have_value('AB?012')
 f.locator('#load').set_input_files(dict(name=name,mimeType='application/json',buffer=raw))
 expect(f.locator('#answer')).to_have_value('ABX012')
 p.locator('nav button').last.tap()
 for ext in ['csv','json']:
  p.locator('#'+ext).tap()
  p.wait_for_function("saved[0].endsWith('."+ext+"')")
  assert len(base64.b64decode(p.evaluate('saved[1]')))>100
 print('PASS')
