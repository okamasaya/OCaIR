from pathlib import Path
from time import perf_counter
from playwright.sync_api import sync_playwright
from PIL import Image,ImageFont,ImageDraw
import tempfile

with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':390,'height':844},offline=True)
    page.on("dialog",lambda d:d.accept())
    page.on('pageerror',lambda err:print(str(err)[:200]))
    page.on('console',lambda m:print(m.text[:180]) if m.type=='error' else None)
    page.set_content(Path('OCaIR.html').read_text())
    page.select_option('select','7')
    for text in ['商品番号 0012','東京 ABC123','合計 980円','0123456789','注文番号 0056','']:
        font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',40)
        img=Image.new('RGB',(420,100),'white')
        ImageDraw.Draw(img).text((20,12),text,font=font,fill='black')
        path=Path(tmp)/'case.png'
        img.save(path)
        page.set_input_files('input',path)
        page.locator("p").filter(has_text="画像全体を選択中").wait_for()
        t=perf_counter()
        page.click('#run')
        page.locator("p").filter(has_text=__import__("re").compile("認識完了|見つかりません")).wait_for(timeout=120000)
        print(text,'=>',repr(page.input_value('textarea')),round((perf_counter()-t)*1000))
    browser.close()
