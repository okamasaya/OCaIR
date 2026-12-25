let activeText='',example=false
const feedback=s=>$('feedback').textContent=s
function refreshEasy(){
 $('total').textContent=refs.size+'種類・'+[...refs.values()].reduce((n,a)=>n+a.length,0)+'件'
 $('undoEasy').disabled=!previous
 $('saveEasy').disabled=!refs.size
 $('again').disabled=!image
}
function validateEasy(){
 const t=$('answer').value
 $('copyEasy').disabled=!/^[A-Za-z0-9]{1,62}$/.test(t)
 $('learnEasy').disabled=!image||$('copyEasy').disabled||t.length!==activeText.length
}
function easyRead(){
 refreshEasy()
 const area=$('photo')
 area.replaceChildren()
 $('review').replaceChildren()
 const found=image?parts():[]
 if(image){
  const [x,y,w,h]=box||[0,0,c.width,c.height]
  const cv=document.createElement('canvas')
  cv.width=w;cv.height=h
  if(w&&h)cv.getContext('2d').drawImage(image,x,y,w,h,0,0,w,h)
  area.append(cv)
 }else area.textContent='ここに画像が表示されます'
 const pending=[]
 activeText=found.map((q,i)=>{
  const value=matchLabel(q),span=document.createElement('span')
  if(!value){pending.push(i+1);span.className='warn'}
  span.textContent=value||'?'
  $('review').append(span)
  return span.textContent
 }).join('')
 $('answer').value=activeText.slice(0,62)
 if(activeText.length>62)$('answer').value=''
 $('suggest').textContent=!image?'画像を開くと、読みにくい文字に「？」が付きます。':
 !found.length||found.length>62?'1行に分けられません。余白のある62文字以内の範囲を選び直してください。':
 refs.size<2?'最初に画像の文字をすべて入力して「見本に追加」を押してください。照合には2種類以上必要です。':
 pending.length?pending.join('、')+' 文字目を確認してください。'+(example?' 練習の正解は ABX012 です。':''):'すべてに候補があります。数字の0と英字Oなども確認してください。'
 feedback('コピーだけでは見本は変わりません。')
 validateEasy()
}
function eraseEasy(){
 $('answer').value='';activeText=''
 $('photo').replaceChildren()
 $('review').replaceChildren()
 $('suggest').textContent=''
 feedback('')
}
window.simpleMode=enabled=>{
 document.body.classList.toggle('easy',enabled)
 if(enabled){
  if(!activeText&&!$('answer').value)easyRead()
  refreshEasy()
 }else{
  example=false
  if($('answer').value&&!$('answer').value.includes('?'))$('result').value=$('answer').value
  eraseEasy()
  if(image)draw()
 }
 window.scrollTo(0,0)
}
$('answer').oninput=()=>{
 validateEasy()
 const t=$('answer').value
 feedback($('copyEasy').disabled?'「？」を置き換え、半角英数字で入力してください。':t.length!==activeText.length?'検出数と違うためコピーだけできます。':'コピーするか、今後の見本として追加できます。')
}
$('practice').onclick=()=>{
 if(image||refs.size){
  if(!confirm('練習には現在の画像・結果・登録見本を置き換えます。未保存の見本は失われます。続けますか？'))return
 }
 commitRefs(new Map(),false)
 show(sample('0123456789AB'))
 $('truth').value='0123456789AB'
 registration(true)
 previous=null
 $('undoSample').disabled=true
 show(sample('ABX012'));example=true;easyRead()
}
$('again').onclick=easyRead
$('copyEasy').onclick=async()=>{
 const t=$('answer').value
 if(!/^[A-Za-z0-9]{1,62}$/.test(t))return
 try{await navigator.clipboard.writeText(t);feedback('コピーしました。')}
 catch{$('answer').select();feedback('選択中の文字を手動でコピーしてください。')}
}
$('learnEasy').onclick=()=>{
 const text=$('answer').value,items=parts()
 if(!/^[A-Za-z0-9]{1,62}$/.test(text)||text.length!==items.length)return feedback('文字数を確認してください。')
 const plan=planRegistration(items,text,false)
 if(!plan.added)return feedback('追加はありません。一致・重複・上限の内訳は「認識・学習」で確認できます。')
 if(!confirm('今回の追加予定　'+plan.added+'件\n'+plan.details.join('\n')))return
 commitRefs(plan.next);easyRead()
 feedback(plan.added+'件を追加し、同じ画像で再確認しました。別の画像でも試してください。')
}
$('undoEasy').onclick=()=>{if(previous){commitRefs(previous,false);easyRead();feedback('直前の変更を戻しました。')}}
$('saveEasy').onclick=()=>$('save').click()
$('wipe').onclick=async()=>{await clearSession();example=false;easyRead();feedback('この画面の画像と結果を消去しました。見本と評価セットは残ります。')}
$('allClear').onclick=()=>parent.document.getElementById('reset').click()
for(const id of ['file','load']){
 const orig=$(id).onchange
 $(id).onchange=async e=>{
  if(!e.target.files.length)return
  const old=image,before=refs
  await orig(e)
  if(document.body.classList.contains('easy')){
   const msg=$('msg').textContent
   if(old!==image||before!==refs){example=false;easyRead()}
   if(id==='load'||old===image)feedback(msg)
  }
 }
}
for(const l of document.querySelectorAll('#simple label'))l.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();l.click()}}
