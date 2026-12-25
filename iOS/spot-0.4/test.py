from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil
page=Path(__file__).parent/'DigloqSpot.swiftpm'/'Page.swift'
html=page.read_text().split('###"""\n')[1].split('\n"""###')[0]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'))
 for w,h in [(375,812),(820,1180),(1180,820)]:
  p=b.new_page(offline=True,viewport=dict(width=w,height=h),has_touch=True,is_mobile=True)
  errors=[]; requests=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('request',lambda r:requests.append(r.url))
  p.on('dialog',lambda d:d.accept())
  p.set_content(html)
  p.locator('summary').last.tap()
  p.tap('#check')
  report=p.inner_text('#report')
  print(w,report)
  assert report.count('✓')==4
  assert p.evaluate('!base&&!target&&!refs.length&&!out.width&&!ref.width')
  p.tap('#demo');p.tap('#diff');p.tap('#run')
  assert p.is_disabled('#check')
  before=p.inner_text('#result')
  p.tap('#accept')
  assert '検出しません' in p.inner_text('#result')
  p.tap('#undo')
  assert p.inner_text('#result')==before
  p.evaluate('target=copy(base);invalidate();render()')
  p.tap('#run')
  assert p.is_hidden('#accept') and '登録済み' in p.inner_text('#explain')
  p.evaluate('target=surface(100,100);invalidate();render()')
  p.tap('#run')
  assert '縦横比' in p.inner_text('#error') and p.is_hidden('#accept')
  p.tap('#clear')
  assert p.evaluate('!base&&!target&&!refs.length&&!out.width&&!ref.width&&document.body.scrollWidth<=innerWidth')
  assert not errors and not requests,(errors,requests)
  import json
  p.tap('#demo');p.tap('#diff');p.tap('#run');p.tap('#accept')
  p.locator('summary').first.tap()
  def download(selector):
   with p.expect_download(timeout=5000) as event:p.tap(selector)
   return event.value.path().read_bytes()
  assert p.is_disabled('#pack')
  p.locator('#tiles input').nth(1).tap()
  second=download('#pack')
  p.tap('#noneRefs')
  assert p.is_disabled('#pack')
  p.locator('#tiles input').first.tap()
  first=download('#pack')
  p.tap('#allRefs')
  pack=download('#pack')
  both=json.loads(pack)
  assert json.loads(second)['images']==both['images'][1:] and json.loads(second)['box'] is None
  assert json.loads(first)['images']==both['images'][:1] and json.loads(first)['box']==both['box']
  assert p.evaluate('refs.length===2')
  settings=download('#settings')
  assert set(json.loads(settings))=={'kind','schemaVersion','type','mode','sensitivity'}
  assert len(json.loads(pack)['images'])==2
  def load(data):
   p.set_input_files('#load',dict(name='test.json',mimeType='application/json',buffer=data))
   p.locator('#load:enabled').wait_for(state='attached')
  p.tap('#clear');p.tap('#search');p.tap('#demo')
  load(second)
  assert p.is_disabled('#pack') and p.evaluate('!box&&refs.length===1')
  p.tap('#run');assert '検出しません' in p.inner_text('#result')
  load(first)
  p.tap('#run');assert p.inner_text('#result')==before
  load(pack)
  assert p.evaluate("mode==='diff'&&refs.length===2&&box.join()==='12,24,96,96'")
  p.tap('#run')
  assert '検出しません' in p.inner_text('#result')
  p.tap('#undo');assert before==p.inner_text('#result')
  p.tap('#search');p.tap('#run')
  assert '7 件' in p.inner_text('#result')
  for data in [b'{',b'{}',pack.replace(b'"schemaVersion":1',b'"schemaVersion":9'),pack.replace(b'"width":480',b'"width":9000'),pack.replace(b'[12,24',b'[-1,24')]:
   load(data)
   assert '変更していません' in p.inner_text('#note')
   assert '7 件' in p.inner_text('#result')
  load(settings)
  assert p.evaluate("mode==='diff'&&refs.length===1&&!!target")
  assert not errors and not requests,(errors,requests)
  p.tap('#clear')
  assert not p.locator('#tiles canvas').count() and p.evaluate('!chosen.size&&!shown.length')
  assert p.evaluate('document.body.scrollWidth<=innerWidth')
  p.evaluate('base=surface(100,100);refs=[base,surface(97,100),surface(103,100)];render();chooseAll(true)')
  assert not p.is_disabled('#pack')
  p.locator('#tiles input').first.tap()
  assert p.is_disabled('#pack') and '縦横比' in p.inner_text('#pickInfo')
  assert p.evaluate('document.body.scrollWidth<=innerWidth')
  assert not errors and not requests
  print('JSON PASS',len(pack))
  p.close()
 b.close()
