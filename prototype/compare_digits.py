from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':390,'height':844},offline=True)
    page.set_content(Path('digits.html').read_text())
    page.click('#demo')
    page.click('#run')
    assert page.input_value('textarea')=='0012'
    cases=page.evaluate("""()=>{
      const refs=templates('monospace')
      return ['0012','9876','3456','0000','1209','7843','5531','9264','','12A4','O123','12.3','123','12345'].map((s,i)=>{
        const img=sample(s,'monospace',[48,40,56,36][i%4],i===4)
        const t=performance.now()
        const result=readDigits(img,refs,4)
        return [s,result,performance.now()-t,img.toDataURL()]
      })
    }""")
    print([r[:3] for r in cases],flush=True)
    assert all(r[1]==r[0] for r in cases[:8])
    assert all(r[1] is None for r in cases[8:])
    page=browser.new_page(viewport={'width':390,'height':844},offline=True)
    page.set_content(Path('OCaIR.html').read_text())
    page.evaluate("""async()=>{worker=await init();await worker.setParameters({tessedit_pageseg_mode:'7'})}""")
    for label,guess,ms,url in cases:
        raw,time=page.evaluate("""async url=>{
          const img=new Image();img.src=url;await img.decode()
          const el=document.createElement('canvas')
          el.width=img.width;el.height=img.height;el.getContext('2d').drawImage(img,0,0)
          const t=performance.now()
          const text=(await worker.recognize(el)).data.text.trim()
          return [text,performance.now()-t]
        }""",url)
        print(repr(label),guess,round(ms,2),repr(raw),round(time,2),flush=True)
    browser.close()
