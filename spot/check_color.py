"""Compare the current RGB envelope with nearest sample per pixel, in memory."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from check_limits import PROBE

EXTRA = """
    results.push(run('#00ff00', 40, 8), run('#0000ff', 40, 8))
    refs = [frame('#404040', 40, 8), frame('#c0c0c0', 40, 8)]
    base = refs[0]
    results.push(run('#808080', 40, 8))
    return results
"""
DISTANCE = """
   const i=4*(yy*w+xx)
   let diff=Infinity
   for(const a of samples){
    const d=Math.abs(a[i]-p[i])+Math.abs(a[i+1]-p[i+1])+Math.abs(a[i+2]-p[i+2])
    diff=Math.min(diff,d)
   }
"""
if __name__ == '__main__':
    html = Path(__file__).with_name('index.html').read_text(encoding='utf8')
    start = html.index('   let diff=0', html.index('function compare()'))
    end = html.index('   if(diff/3>limit)', start)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium')
        for mode, source in [('original', html), ('nearest', html[:start]+DISTANCE+html[end:])]:
            page = browser.new_page(offline=True)
            page.set_content(source)
            results = page.evaluate(PROBE.replace('return results', EXTRA))
            print(mode, results)
            count = ['変化を検出しませんでした' if n == 0 else f'要確認　{n} 区画に変化'
                     for n in [0,1,0,1,4,4]+([0,0,0,0] if mode=='original' else [4,0,0,4])]
            if results != count:
                raise SystemExit('Review changed outcomes')
            page.close()
        browser.close()
