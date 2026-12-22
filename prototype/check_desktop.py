from pathlib import Path
from playwright.sync_api import sync_playwright
from openpyxl import load_workbook
import csv
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(offline=True)
    p.set_default_timeout(90000)
    p.on('pageerror',lambda e:print(str(e)[:150]))
    p.on('dialog',lambda d:d.accept())
    p.set_content(Path('OCaIR-PC.html').read_text())
    p.click('#demo')
    p.select_option('#layout','7')
    p.click('#run')
    p.locator('output').filter(has_text='完了').wait_for()
    print(p.evaluate('rows.map(r=>r.text)'),flush=True)
    assert p.evaluate("rows.every(r=>r.state==='認識済')")
    values=['0012','改行\n記号,"<&','=1+1']
    for i,value in enumerate(values):
        p.locator('#list button').nth(i).click()
        p.fill('#edit',value)
    for ext in ['xlsx','csv']:
        with p.expect_download() as d:
            p.click('#'+ext)
        with d.value.path().open('rb') as f:
            if ext=='xlsx':
                sheet=load_workbook(f).active
                assert [sheet['D'+str(i)].value for i in range(2,5)]==values
                assert sheet['D4'].data_type=='s'
            else:
                import io
                assert [r[3] for r in list(csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig')))[1:]]==values[:2]+["'=1+1"]
        print('PASS',ext,flush=True)
    p.set_input_files('#region',{'name':'r.json','mimeType':'application/json','buffer':b'{"region":[0,0,500,100]}'})
    p.locator('#area').filter(has_text='範囲外').wait_for()
    p.click('#retry')
    assert p.input_value('#edit')=='=1+1'
    p.click('#reset')
    p.select_option('#fix','bw')
    p.click('#retry')
    p.locator('#msg').filter(has_text='処理 1枚 ／ 要確認 0枚').wait_for()
    p.click('#clear')
    p.locator('#msg').filter(has_text='破棄しました').wait_for()
    assert p.evaluate('!rows.length&&!worker&&!source&&!urls.size')
    print('PASS region, retry, clear')
    browser.close()
