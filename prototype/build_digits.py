from pathlib import Path

s=Path('index.in.html').read_text()
s=s[:s.index('const bytes=')]+Path('digits.js').read_text()+'\nlet image,box,start,dirty=false\n'+s[s.index("function draw"):]
s=s[:s.index('    worker??=')]+"""    const text=readDigits(crop,templates($('select').value),Number($('#count').value))
    if(text===null){
      out.value=$('pre').textContent='';dirty=false
      return msg('要確認：桁数・書体・範囲を確認してください。')
    }
"""+s[s.index("    out.value=$('pre').textContent=text"):]
s=s[:s.index('<select')]+"""<select aria-label="見本の書体"><option value="monospace">等幅数字</option><option value="sans-serif">ゴシック系</option><option value="serif">明朝系</option></select>
<label>桁数 <input type=number id=count min=1 max=32 value=4 style="width:5em;font-size:16px"></label>
<button id=demo style="margin:12px 0">見本の 0012 を試す</button>
"""+s[s.index('<nav>'):]
s=s.replace('読み取る範囲を選ぶ','数字だけを読み取る').replace('画像上をドラッグすると範囲を指定できます。','単色背景で数字が離れた1行を余白つきで囲んでください。英字との混同に注意。')
s=s.replace("$('#file').onchange", """$('#demo').onclick=()=>{
  if(dirty&&!confirm('編集を破棄しますか？'))return
  image?.close?.();image=sample('0012',$('select').value);box=null
  c.width=image.width;c.height=image.height;c.hidden=false;draw()
  $('#count').value=4;$('#run').disabled=false;dirty=false
  out.value=$('pre').textContent='';msg('「認識する」を押してください。')
}
$('#file').onchange""").replace('image?.close()','image?.close?.()')
s=s.replace("認識に成功した場合、編集を置き換えますか？","前の結果を破棄して認識しますか？")
assert '@@' not in s
Path('digits.html').write_text(s)
