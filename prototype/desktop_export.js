function table(){
  return [['画像名','状態','認識原文','編集結果','補正/配置/範囲'],...rows.map(r=>[r.name,r.state,r.raw,r.text,r.config])]
}
function csv(t){
  return '\uFEFF'+t.map(row=>row.map(v=>'"'+(/^[\s\uFEFF]*[=+@-]/.test(v)?"'":'')+v.replaceAll('"','""')+'"').join(',')).join('\r\n')
}
function excel(t){
  const ns='http://schemas.openxmlformats.org/',main=ns+'spreadsheetml/2006/main',rels=ns+'officeDocument/2006/relationships'
  const link=(kind,path)=>'<Relationships xmlns="'+ns+'package/2006/relationships"><Relationship Id="rId1" Type="'+rels+'/'+kind+'" Target="'+path+'"/></Relationships>'
  function escape(v){
    if(v.length>32767)throw Error('Excelのセル上限を超えています。CSVを選んでください。')
    return v.replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g,'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
  }
  const data=t.map(row=>'<row>'+row.map(v=>'<c t="inlineStr"><is><t xml:space="preserve">'+escape(v)+'</t></is></c>').join('')+'</row>').join('')
  const files={
    '[Content_Types].xml':'<Types xmlns="'+ns+'package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
    '_rels/.rels':link('officeDocument','xl/workbook.xml'),
    'xl/workbook.xml':'<workbook xmlns="'+main+'" xmlns:r="'+rels+'"><sheets><sheet name="OCR" sheetId="1" r:id="rId1"/></sheets></workbook>',
    'xl/_rels/workbook.xml.rels':link('worksheet','worksheets/sheet1.xml'),
    'xl/worksheets/sheet1.xml':'<worksheet xmlns="'+main+'"><cols><col min="1" max="2" width="22" customWidth="1"/><col min="3" max="5" width="48" customWidth="1"/></cols><sheetData>'+data+'</sheetData></worksheet>'
  }
  return fflate.zipSync(Object.fromEntries(Object.entries(files).map(([k,v])=>[k,fflate.strToU8(v)])))
}
const urls=new Set()
function download(ext){
  if(!rows.length)return msg('画像を追加してください。')
  try{
    const t=table(),a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([ext==='csv'?csv(t):excel(t)]))
    urls.add(a.href);a.download='OCaIR.'+ext;a.click()
    setTimeout(()=>{URL.revokeObjectURL(a.href);urls.delete(a.href)},30000)
    msg('ダウンロードを開始しました。保存後に内容を確認してください。')
  }catch(e){msg(e.message)}
}
$('xlsx').onclick=()=>download('xlsx')
$('csv').onclick=()=>download('csv')
$('clear').onclick=async()=>{
  if(!confirm('出力を確認しましたか？ すべての画像と編集内容を破棄します。'))return
  lock(true);version++;source?.close();source=roi=drag=null
  rows=[];current=-1;c.width=c.height=0;c.hidden=true;$('empty').hidden=false
  const editHandler=$('edit').oninput;$('edit').replaceWith($('edit').cloneNode(false))
  $('edit').oninput=editHandler
  for(const u of urls)URL.revokeObjectURL(u)
  urls.clear();draw();refresh()
  const old=worker;worker=null
  try{if(old)await old.terminate();msg('作業データを破棄しました。')}
  finally{lock(false)}
}
