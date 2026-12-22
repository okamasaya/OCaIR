"""Run build_studio.py and build.py first."""
from pathlib import Path
from html import escape

studio=Path('studio.html').read_text()
ocr=Path('OCaIR.html').read_text()
engine=ocr[ocr.index('const bytes='):ocr.index('let image, box')]+ocr[ocr.index('async function init'):ocr.index('function draw')]
engine+="""
let worker
async function stopEngine(){
  const old=worker
  worker=null
  if(old)await old.terminate()
}
async function recognizeText(){
  const area=box||[0,0,c.width,c.height]
  if(!area[2]||!area[3])return statusText('範囲を広げてください。')
  const crop=document.createElement('canvas')
  crop.width=area[2];crop.height=area[3]
  const ctx=crop.getContext('2d')
  ctx.fillStyle='white';ctx.fillRect(0,0,crop.width,crop.height)
  ctx.drawImage(image,...area,0,0,crop.width,crop.height)
  const controls=document.querySelectorAll('input,button,textarea,select')
  controls.forEach(el=>el.disabled=true)
  c.style.pointerEvents='none'
  statusText('日本語・英数字を読み取り中…')
  try{
    worker??=await init()
    await worker.setParameters({tessedit_pageseg_mode:'6'})
    const text=(await worker.recognize(crop)).data.text.trim()
    $('result').value=text
    statusText(text?'読取完了。結果を確認してください。':'文字が見つかりません。範囲を囲んで再読取してください。')
  }catch{
    statusText('OCRを起動できません。WebViewの更新を確認してください。')
  }finally{
    releaseCanvas(crop)
    controls.forEach(el=>el.disabled=false)
    c.style.pointerEvents=''
  }
}
"""
studio=studio.replace('/*ENGINE*/',engine).replace("script-src 'unsafe-inline'", "script-src 'unsafe-inline' 'wasm-unsafe-eval' blob:; worker-src blob:; img-src data: blob:; connect-src data: blob:")
studio=studio[:studio.index('<small id=hint>')]+'''<select id=mode aria-label="認識方法" style="font:inherit;width:100%;padding:10px"><option value="ocr">日本語・英数字 OCR</option><option value="template">登録した見本で照合</option></select>'''+studio[studio.index('</small>',studio.index('<small id=hint>'))+8:]
notices=[Path('node_modules/tesseract.js/LICENSE.md'),Path('node_modules/tesseract.js-core/LICENSE'),*Path('node_modules/tesseract.js/dist').glob('*.LICENSE.txt')]
studio+='\n<details><summary>Tesseract.js / Tesseract Core / 日英モデル・ライセンス</summary><pre style="white-space:pre-wrap">'+escape('\n'.join(f.read_text() for f in notices))+'</pre></details>'
Path('camera.html').write_text(studio)
