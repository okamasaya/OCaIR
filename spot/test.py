from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(offline=True,viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('dialog',lambda d:d.accept())
 p.set_content(Path('index.html').read_text())
 p.tap('#demo');print(p.inner_text('#result'))
 p.tap('#diff');p.tap('#run');print(p.inner_text('#result'))
 assert '要確認' in p.inner_text('#result')
 p.evaluate('window.scrollTo(0,0)')
 p.screenshot(path='../spot-preview.png',full_page=True)
 p.tap('#accept');p.tap('#run');assert '検出しません' in p.inner_text('#result')
 p.tap('#clear');assert p.evaluate('!refs.length&&!base&&!target&&!ref.width&&!out.width')
 p.tap('#search')
 if len(sys.argv)>1:
  p.set_input_files('#base',sys.argv[1]);p.locator('#ref').wait_for()
  p.tap('#same')
  p.locator('#ref').scroll_into_view_if_needed()
  r=p.locator('#ref').bounding_box()
  p.mouse.move(r['x']+128*r['width']/384,r['y']+24*r['height']/303);p.mouse.down()
  p.mouse.move(r['x']+182*r['width']/384,r['y']+78*r['height']/303);p.mouse.up()
  print(p.evaluate('box'))
  for value in [72,65,60,55,50,45]:
   p.evaluate("x=>{$('slider').value=x;$('slider').oninput()}",value)
   p.tap('#run');print(value,p.inner_text('#result'))
   if value==60:p.locator('#out').screenshot(path='/tmp/found.png')
 assert not errors,errors
 assert p.evaluate('document.body.scrollWidth<=innerWidth')
 print('PASS')
 b.close()
