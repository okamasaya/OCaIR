let spotPage = ###"""
<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline';script-src 'unsafe-inline';img-src blob: data:; connect-src 'none'">
<title>Digloq Spot</title>
<style>
*{box-sizing:border-box}body{background:#f6f5fc;color:#28223e;font:15px/1.6 system-ui,sans-serif;margin:auto;max-width:760px;padding:16px}header,nav,.line{display:flex;align-items:center;justify-content:space-between;gap:8px}h1{font-size:24px;letter-spacing:-1px;margin:0}h1 b{color:#6744d3}small{color:#605976;font-size:12px}.badge{background:#cdf4df;color:#154936;border-radius:20px;padding:4px 10px}nav{padding:4px;background:#e6e2f4;border-radius:13px;margin:18px 0 12px}button,.file{display:block;flex:1;text-align:center;padding:12px 5px;background:white;border:1px solid #d5d0e5;color:inherit;font:600 14px/1.4 system-ui,sans-serif;border-radius:10px;cursor:pointer;min-height:46px}nav button{background:none;border:0;color:#53486f}nav button[aria-pressed=true]{background:#fff;box-shadow:0 2px 5px #28204522;color:#5634bf}button:disabled{opacity:.5}article{background:white;border-radius:16px;padding:14px;margin:12px 0;border:1px solid #e3dfed}.primary{background:#6744d3;color:white;border-color:#6744d3}h2{margin:0 0 9px;font-size:16px}p{margin:6px 0 12px}canvas{display:block;width:100%;height:auto;border-radius:9px;background:#25233a;max-width:100%;margin:10px auto}#ref{touch-action:none;cursor:crosshair}#out{margin-bottom:6px}#ref,#out{max-height:none}input[type=range]{width:100%;accent-color:#6842d9;height:28px}input[type=file]{position:absolute;width:1px;height:1px;opacity:0}.file:focus-within{outline:3px solid #ee8946}#result{font-size:19px;font-weight:bold;color:#5738bc}#error{background:#ffeadb;color:#8c3416;border-radius:8px}#error:not(:empty){padding:10px}summary{font-weight:bold;cursor:pointer}details{margin:16px 0}#tip{font-size:14px}#outbox{scroll-margin-top:12px}.action{border:0;background:none;color:#5b40ae;padding:5px;min-height:40px;flex:none}.line{flex-wrap:wrap}button[hidden],[hidden]{display:none!important}footer{color:#605976;font-size:12px;text-align:center;margin:18px 0}
#tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:8px;margin:10px 0}
#tiles label{background:white;border:2px solid #ded8ef;border-radius:12px;padding:8px;cursor:pointer}
#tiles label:has(:checked){border-color:#6744d3;background:#eee9ff}
#tiles canvas{height:95px;object-fit:contain;margin:6px 0 0}
#tiles input{accent-color:#6744d3;width:20px;height:20px;vertical-align:middle}
</style>
<header><h1>Digloq <b>Spot</b></h1><small class="badge">● 端末内で処理</small></header>
<nav><button id="search" aria-pressed="true">似たものを探す</button><button id="diff" aria-pressed="false">いつもと比べる</button></nav>
<p id="tip"></p>
<div class="line"><button id="demo">練習画像で試す</button><button class="action" id="clear">すべて消す</button></div>
<details><summary>見本と設定の持ち出し　／　JSON</summary>
<p>チェックした画像の全体を保存します。選択は今の判定に影響しません。見本を追加・変更すると選択は解除されます。</p>
<div class="line"><button id="allRefs">全選択</button><button id="noneRefs">選択解除</button></div>
<div id="tiles"></div><p id="pickInfo" role="status"></p>
<div class="line" style="flex-wrap:wrap"><button id="settings">設定だけ保存</button>
<button id="pack">見本付きで保存</button>
<label class="file">JSONを開く<input id="load" type="file" accept=".json,application/json"></label></div>
<p id="note" role="status"></p></details>
<div role="alert" id="error"></div>
<article><h2 id="heading">1　見本を選ぶ</h2>
<div class="line"><label class="file">見本の画像を開く<input type="file" id="base" accept="image/jpeg,image/png,image/webp"></label><button id="reset" hidden>範囲を選び直す</button></div>
<canvas id="ref" hidden></canvas><small id="hint">JPEG・PNG・WebP ／ 1枚20MBまで</small>
</article>
<article id="outbox"><h2>2　調べる画像</h2><div class="line"><label class="file">別の画像を開く<input type="file" id="target" accept="image/jpeg,image/png,image/webp"></label><button id="same">見本と同じ画像</button></div>
<div class="line" style="margin-top:15px"><label id="slabel" for="slider">一致の厳しさ</label><b id="amount"></b></div><input type="range" min="35" max="98" value="72" id="slider">
<button style="width:100%" class="primary" id="run">探す</button>
<div id="result" role="status"></div>
<canvas id="out" hidden></canvas><small id="explain"></small>
<button id="undo" hidden>直前の正常見本を取り消す</button>
<button id="accept" style="width:100%;margin-top:12px" hidden>この画像も正常な見本に追加</button></article>
<details><summary>できること・苦手なこと</summary><p>似たものを探す場合は、物体の周りを少し含め、四角く囲みます。向きが同じで大きさの近いものが対象です。表示する数は候補の数です。</p><p>比較では最初の画像と同じ構図で撮影してください。8枚までの正常画像から、各位置で許容する色の範囲を学びます。位置ずれ、影や照明の変化にも反応します。微細な欠陥の判定や安全確認には使えません。</p><p>画像は縮小してメモリ内だけで扱います。終了・再読み込みで見本と判定は消えます。ファイル選択画面は端末内の画像を選んでください。OSによる履歴やクラウド同期は別途ご確認ください。</p></details>
<details><summary>動作チェック（画像不要）</summary>
<p>画像を開く前に実行できます。練習データだけを使い、終了後に消去します。</p>
<button id="check">4項目をテスト</button>
<p id="report" role="status" style="white-space:pre-wrap"></p></details>
<footer>SPOT 0.4　／　実験版　・　自動保存なし</footer>
<script>
'use strict'
const $=id=>document.getElementById(id),ref=$('ref'),out=$('out')
let loading=false
let mode='search',base=null,target=null,refs=[],box=null,start=null,ticket=0,last=null
const cap=(x,a,b)=>Math.max(a,Math.min(b,x))
function surface(w,h){let c=document.createElement('canvas');c.width=w;c.height=h;return c}
function copy(img,w=img.width,h=img.height){
 const c=surface(w,h),g=c.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,w,h);g.drawImage(img,0,0,w,h);return c
}
function paint(canvas,img){canvas.hidden=!img;canvas.width=img?img.width:0;canvas.height=img?img.height:0;if(img)canvas.getContext('2d').drawImage(img,0,0)}
function showError(t=''){$('error').textContent=t}
function invalidate(){last=null;showError();$('result').textContent=$('explain').textContent='';$('accept').hidden=true;paint(out,target)}
function annotate(c,b,color){
 const g=c.getContext('2d'),w=Math.max(1,c.width/210)
 g.lineWidth=w+2;g.strokeStyle='#202033';g.strokeRect(...b)
 g.lineWidth=w;g.strokeStyle=color;g.strokeRect(...b)
}
let shown=[],chosen=new Set()
function selected(){return refs.filter(c=>chosen.has(c))}
function syncSelection(){
 const list=selected()
 $('pack').disabled=loading||!!start||!list.length
 $('pack').textContent='選んだ '+list.length+' 枚を保存'
 $('pickInfo').textContent=!refs.length?'見本を登録すると、保存する画像を選べます。':
   !list.length?'保存したい見本にチェックを入れてください。':
   '保存対象　'+list.map(c=>'#'+(refs.indexOf(c)+1)).join('、')+
   (list[0]!==base?'。最初の選択画像が新しい基準になります。検索枠は引き継ぎません。':
   box?'。基準画像の検索枠も含みます。':'。検索枠は未設定です。')
 if(list.some(c=>Math.abs(c.width/c.height/(list[0].width/list[0].height)-1)>.035)){
  $('pack').disabled=true
  $('pickInfo').textContent='選んだ見本の縦横比が離れすぎています。基準画像を含めるか、別々に保存してください。'
 }
 $('allRefs').disabled=!refs.length
 $('noneRefs').disabled=!list.length
}
function gallery(){
 if(shown.length!==refs.length||refs.some((c,i)=>shown[i]!==c)){
  chosen.clear()
  shown=refs.slice()
  $('tiles').replaceChildren()
  $('note').textContent=''
  refs.forEach((c,i)=>{
   const label=document.createElement('label'),check=document.createElement('input')
   check.type='checkbox'
   check.onchange=()=>{
    if(check.checked)chosen.add(c);else chosen.delete(c)
    syncSelection()
   }
   const scale=Math.min(1,220/Math.max(c.width,c.height))
   const thumb=copy(c,Math.round(c.width*scale),Math.round(c.height*scale))
   label.append(check,' #'+(i+1)+(i===0?' 基準':' 見本'),thumb)
   $('tiles').append(label)
  })
 }
 syncSelection()
}
function chooseAll(value){
 chosen.clear()
 $('tiles').querySelectorAll('input').forEach((el,i)=>{
  el.checked=value
  if(value)chosen.add(refs[i])
 })
 syncSelection()
}
$('allRefs').onclick=()=>chooseAll(true)
$('noneRefs').onclick=()=>chooseAll(false)
function render(){
 const find=mode==='search'
 $('undo').hidden=find||refs.length<2
 gallery()
 $('settings').disabled=$('load').disabled=loading
 $('check').disabled=!!(base||target||loading)

 $('search').setAttribute('aria-pressed',find);$('diff').setAttribute('aria-pressed',!find)
 $('tip').textContent=find?'探したいものを指で囲むと、似た形の場所を緑の枠で示します。':'同じ位置から撮った正常な見本を登録し、変化した場所をオレンジで示します。'
 $('heading').textContent=find?'1　見本を選んで囲む':'1　正常な見本　'+refs.length+' / 8 枚'
 $('slabel').textContent=find?'一致の厳しさ':'変化への感度'
 $('amount').textContent=$('slider').value+' / 100'
 $('run').textContent=find?'似たものを探す':'違いを調べる'
 $('reset').hidden=$('same').hidden=!find
 $('same').disabled=$('reset').disabled=!base
 $('run').disabled=!base||!target||(find&&!box)
 $('hint').textContent=!base?'JPEG・PNG・WebP ／ 1枚20MBまで':find?(box?'緑の枠が見本です。ドラッグで変更できます。':'指で斜めにドラッグして、物体を囲んでください。'):'最初の見本を表示中。見本の変更で追加学習もリセットします。'
 ref.style.touchAction=find?'none':'auto';paint(ref,base);if(find&&box)annotate(ref,box,'#5cffaa')
}
function clearAll(){$("note").textContent="";ticket++;loading=false;base=target=box=start=null;refs=[];invalidate();render()}
$('clear').onclick=clearAll
for(const id of ['search','diff'])$(id).onclick=()=>{if(mode===id)return;mode=id;start=null;invalidate();render()}
$('reset').onclick=()=>{box=null;invalidate();render()}
$('same').onclick=()=>{target=base;invalidate();render()}
$('slider').oninput=()=>{invalidate();render()}
for(const id of ['base','target'])$(id).onchange=async e=>{
 const f=e.target.files[0];e.target.value='';if(!f)return
 if(f.size>20000000||!['image/jpeg','image/png','image/webp'].includes(f.type))return showError('20MB以下のJPEG・PNG・WebPを選んでください。')
 if(id==='base'&&refs.length>1&&!confirm('登録した正常見本を置き換えますか？'))return
 loading=true;render()
 const token=++ticket,url=URL.createObjectURL(f),im=new Image()
 try{
  await new Promise((ok,fail)=>{im.onload=ok;im.onerror=fail;im.src=url})
  if(token!==ticket)return
  const w=im.naturalWidth,h=im.naturalHeight,k=Math.min(1,640/Math.max(w,h))
  if(Math.min(w,h)*k<32||w*h>32000000)throw Error()
  const c=copy(im,Math.round(w*k),Math.round(h*k))
  if(id==='base'){if(target===base)target=null;base=c;refs=[c];box=null;start=null}
  else target=c
  invalidate();render()
 }catch{if(token===ticket)showError('画像を読み込めません。32メガピクセル以下で、極端に細長くない画像を選んでください。')}
 finally{if(token===ticket){loading=false;render()}URL.revokeObjectURL(url);im.src=''}
}
function pos(e){const b=ref.getBoundingClientRect();return [Math.round(cap((e.clientX-b.left)/b.width,0,1)*ref.width),Math.round(cap((e.clientY-b.top)/b.height,0,1)*ref.height)]}
ref.onpointerdown=e=>{if(mode!=='search'||!base||!e.isPrimary)return;ref.setPointerCapture(e.pointerId);start=pos(e);box=null;invalidate();render()}
ref.onpointermove=e=>{if(!start||!e.isPrimary)return;const [x,y]=pos(e),[u,v]=start;box=[Math.min(u,x),Math.min(v,y),Math.abs(x-u),Math.abs(y-v)];paint(ref,base);annotate(ref,box,'#5cffaa')}
ref.onpointerup=e=>{if(!start||!e.isPrimary)return;ref.onpointermove(e);start=null;if(!box||Math.min(box[2],box[3])<12){box=null;showError('もう少し大きく囲んでください。')}render()}
ref.onpointercancel=()=>{start=box=null;render()}
function rgb(c){return c.getContext('2d').getImageData(0,0,c.width,c.height).data}
function search(){
 const [left,top,w,h]=box,W=target.width,H=target.height
 const a=rgb(base),p=rgb(target),N=10,count=N*N,pattern=[]
 function lum(buf,i){return (buf[i]+2*buf[i+1]+buf[i+2])*.25}
 let mean=0,power=0
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){
  const i=4*((top+Math.floor((y+.5)*h/N))*base.width+left+Math.floor((x+.5)*w/N))
  const v=lum(a,i);mean+=v;power+=v*v;pattern.push(v)
 }
 mean/=count;power-=count*mean*mean
 if(power<16*count)return showError('見本に模様が少ないため、輪郭や背景も含めて囲んでください。')
 const found=[],threshold=+$('slider').value/100
 let fits=false
 for(const scale of [.75,.9,1,1.1,1.25]){
  const width=Math.round(w*scale),height=Math.round(h*scale)
  if(width>W||height>H)continue
  fits=true
  const offsets=[]
  for(let y=0;y<N;y++)for(let x=0;x<N;x++)offsets.push(4*(Math.floor((y+.5)*height/N)*W+Math.floor((x+.5)*width/N)))
  const step=Math.max(2,Math.floor(Math.min(width,height)/12))
  function score(x,y){
   const start=(y*W+x)*4
   let sum=0,q=0,d=0
   for(let j=0;j<count;j++){const v=lum(p,start+offsets[j]);sum+=v;q+=v*v;d+=v*pattern[j]}
   const energy=q-sum*sum/count
   if(energy<16*count)return
   const s=(d-mean*sum)/Math.sqrt(power*energy)
   if(s>=threshold)found.push({s,b:[x,y,width,height]})
  }
  for(let y=0;y<=H-height;y+=step)for(let x=0;x<=W-width;x+=step)score(x,y)
  if(scale===1&&target===base)score(left,top)
 }
 if(!fits)return showError('見本が対象画像より大きすぎます。囲む範囲を小さくしてください。')
 const keep=[]
 for(const item of found.sort((a,b)=>b.s-a.s)){
  const [x,y,w,h]=item.b
  if(keep.some(({b:[u,v,a,b]})=>Math.abs(x+w/2-u-a/2)<(w+a)*.32&&Math.abs(y+h/2-v-b/2)<(h+b)*.32))continue
  keep.push(item);annotate(out,item.b,'#53ffaf');if(keep.length===100)break
 }
 $('result').textContent='候補 '+keep.length+' 件'+(keep.length===100?'（表示上限）':'')
 $('explain').textContent='形と明暗の並びで検索。候補が少ないときは厳しさを下げてください。見本と同じ画像では見本自体も含みます。'
}
function duplicate(image){
 const pixels=rgb(image)
 return refs.some(c=>{
  if(c===image)return true
  if(c.width!==image.width||c.height!==image.height)return false
  const a=rgb(c)
  for(let i=0;i<a.length;i++)if(a[i]!==pixels[i])return false
  return true
 })
}
function compare(){
 const W=160,H=Math.round(W*base.height/base.width)
 if(Math.abs(target.width/target.height/(base.width/base.height)-1)>.035)return showError('画像の縦横比が違います。同じ向き・構図の画像を選んでください。')
 const w=Math.min(240,W),h=Math.min(320,H),samples=refs.map(c=>rgb(copy(c,w,h))),p=rgb(copy(target,w,h))
 const limit=8+(100-Number($('slider').value))*1.2
 const g=out.getContext('2d');let count=0
 for(let y=0;y<h;y+=4)for(let x=0;x<w;x+=4){
  let changed=0
  for(let yy=y;yy<Math.min(y+4,h);yy++)for(let xx=x;xx<x+4;xx++){
   let diff=0
   for(let k=0;k<3;k++){
    const i=4*(yy*w+xx)+k;let lo=255,hi=0
    for(const a of samples){lo=Math.min(lo,a[i]);hi=Math.max(hi,a[i])}
    diff+=Math.max(0,lo-p[i],p[i]-hi)
   }
   if(diff/3>limit)changed++
  }
  if(changed>=4){
   count++;g.fillStyle='rgba(255,103,22,.52)';g.fillRect(x*out.width/w,y*out.height/h,4*out.width/w,4*out.height/h)
  }
 }
 $('result').textContent=count?'要確認　'+count+' 区画に変化':'変化を検出しませんでした'
 $('explain').textContent='オレンジは色の違いです。物体の個数や不良の確定を示すものではありません。'
 if(duplicate(target))$('explain').textContent+=' 登録済みの画像です。'
 else if(refs.length>=8)$('explain').textContent+=' 正常見本は8枚までです。'
 else{last=target;$('accept').hidden=false}
 return count
}
$('run').onclick=()=>{invalidate();if(mode==='search')search();else compare()}
$('accept').onclick=()=>{
 if(!last||last!==target||refs.includes(last)||refs.length>=8)return
 if(!confirm('この画像全体を正常として追加しますか？異常が含まれると次回から見逃す場合があります。'))return
 const before=$('result').textContent
 refs.push(last);invalidate();render();compare()
 $('explain').textContent='追加前は「'+before+'」。今の画像を正常に含めた結果です。別の画像でも確認してください。'
}
$('undo').onclick=()=>{
 if(refs.length<2||mode!=='diff')return
 refs.pop();invalidate();render()
 if(target)compare()
 $('explain').textContent+=' 直前の追加を取り消しました。'
}
function sample(change){
 const c=surface(480,288),g=c.getContext('2d')
 g.fillStyle='#243643';g.fillRect(0,0,480,288)
 for(let j=0;j<2;j++)for(let i=0;i<4;i++){
  const x=60+120*i,y=72+144*j
  g.fillStyle='#17212e';g.fillRect(x-48,y-54,96,108)
  if(change&&i===2&&j===1)continue
  for(const [r,color] of [[38,'#798897'],[33,'#d9dee8'],[24,'#243643'],[18,change&&i===1&&!j?'#ff7939':'#95eab9']]){
   g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,7);g.fill()
  }
 }
 return c
}
$('demo').onclick=()=>{
 if(base&&!confirm('練習用に現在の画像と見本を置き換えますか？'))return
 clearAll();base=sample(false);refs=[base];target=sample(true);box=[12,24,96,96];$('slider').value=72;render();$('run').click()
}
$('check').onclick=()=>{
 if(base||target||loading)return
 const savedMode=mode,level=$('slider').value,lines=[]
 function record(ok,text){lines.push((ok?'✓ ':'要確認　')+text)}
 try{
  mode='search';$('demo').click()
  record($('result').textContent==='候補 7 件','検索　'+$('result').textContent)
  $('diff').click()
  const before=compare()
  record(before>0,'比較　'+before+' 区画')
  refs.push(target);invalidate()
  record(compare()===0,'正常登録後の変化なし')
  render();$('undo').click()
  record(refs.length===1&&last===target&&compare()===before,'取消後に変化が復帰')
 }catch{lines.push('処理を完了できませんでした')}
 finally{
  mode=savedMode;$('slider').value=level;clearAll()
  $('report').textContent='Spot 0.4 ／ 練習データの結果\n'+lines.join('\n')
 }
}
render()
const notice=t=>$('note').textContent=t
function encode(c){
 const data=rgb(c)
 let bytes=''
 for(let i=0;i<data.length;i+=16384)bytes+=String.fromCharCode(...data.subarray(i,i+16384))
 return {width:c.width,height:c.height,rgba:btoa(bytes)}
}
function decode(item){
 const {width:w,height:h,rgba}=item
 if(![w,h].every(v=>Number.isInteger(v)&&v>=32&&v<=640)||
    typeof rgba!=='string'||rgba.length!==4*Math.ceil(w*h*4/3))throw Error()
 const bytes=atob(rgba)
 if(bytes.length!==w*h*4)throw Error()
 const c=surface(w,h),g=c.getContext('2d'),d=g.createImageData(w,h)
 for(let i=0;i<bytes.length;i++){
  d.data[i]=bytes.charCodeAt(i)
  if(i%4===3&&d.data[i]!==255)throw Error()
 }
 g.putImageData(d,0,0)
 return c
}
function profile(full){
 const p={schemaVersion:1,kind:'spot',type:full?'examples':'settings',
  mode:mode==='diff'?'normal':'template',sensitivity:Number($('slider').value)}
 if(full){
  const list=selected()
  p.images=list.map(encode)
  p.box=list[0]===base?box:null
 }
 return p
}
function save(full){
 if(full&&(!selected().length||!confirm($('pickInfo').textContent+'\n枠の外も含む画像全体を復元できるJSONです。保存しますか？')))return
 try{
  const data=JSON.stringify(profile(full))
  const bridge=window.webkit?.messageHandlers?.spotSave
  if(bridge){bridge.postMessage(data);notice('保存先を選択してください。');return}
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([data],{type:'application/json'}))
  a.download='Spot-'+(full?'examples':'settings')+'-'+Date.now()+'.json'
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
  notice('ダウンロードを要求しました。保存先をご確認ください。')
 }catch{notice('書き出せませんでした。見本は保持しています。')}
}
$('settings').onclick=()=>save(false)
$('pack').onclick=()=>save(true)
function restore(p){
 if(p.schemaVersion!==1||p.kind!=='spot'||!['examples','settings'].includes(p.type)||
    !['template','normal'].includes(p.mode)||!Number.isInteger(p.sensitivity)||
    p.sensitivity<35||p.sensitivity>98)throw Error()
 const full=p.type==='examples'
 let next=[]
 if(full){
  if(!Array.isArray(p.images)||!p.images.length||p.images.length>8)throw Error()
  next=p.images.map(decode)
  const b=next[0]
  for(let i=1;i<next.length;i++){
   const c=next[i]
   if(Math.abs(c.width/c.height/(b.width/b.height)-1)>.035||
     p.images.slice(0,i).some(t=>t.width===c.width&&t.height===c.height&&t.rgba===p.images[i].rgba))throw Error()
  }
  if(p.box!==null){
   if(!Array.isArray(p.box)||p.box.length!==4||!p.box.every(Number.isInteger))throw Error()
   const [x,y,w,h]=p.box
   if(x<0||y<0||w<12||h<12||x+w>b.width||y+h>b.height)throw Error()
  }
 }
 const label=p.mode==='normal'?'いつもと比べる':'似たものを探す'
 const action=full?'見本 '+next.length+' 枚で現在の見本を置き換えます。調べる画像は保持します。':'モードと感度だけを変更します。'
 if(!confirm(label+' ／ 感度 '+p.sensitivity+'\n'+action+' 判定結果はクリアされます。'))return notice('読み込みを取り消しました。')
 if(full){refs=next;base=refs[0];box=p.box}
 mode=p.mode==='normal'?'diff':'search';start=null
 $('slider').value=p.sensitivity
 invalidate();render()
 notice(full?'見本 '+refs.length+' 枚を復元しました。':'設定を適用しました。')
}
$('load').onchange=async e=>{
 const f=e.target.files[0];e.target.value=''
 if(!f||loading)return
 if(f.size>18000000)return notice('18 MB以下のJSONを選んでください。')
 const id=++ticket
 loading=true;render()
 try{
  const text=await f.text()
  if(id===ticket)restore(JSON.parse(text))
 }catch{if(id===ticket)notice('形式・版・画像を確認してください。現在の内容は変更していません。')}
 finally{if(id===ticket){loading=false;render()}}
}
</script></html>

"""###
