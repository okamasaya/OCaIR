window.captureCase=()=>{
 const truth=$('truth').value
 if(!image||!refs.size||!truth.match(/^[A-Za-z0-9]{1,62}$/))throw Error('見本・入力画像・正解欄を確認してください。')
 const [x,y,w,h]=box||[0,0,c.width,c.height]
 if(w*h===0)throw Error('範囲を選び直してください。')
 const crop=document.createElement('canvas')
 crop.width=w;crop.height=h
 crop.getContext('2d').drawImage(image,x,y,w,h,0,0,w,h)
 const thumb=crop.toDataURL()
 releaseCanvas(crop)
 const items=parts()
 const partsOut=items.length!==truth.length?[]:items.map(p=>{
 const scores=[...refs].map(([label,list])=>[label,Math.min(...list.map(r=>p.mask.reduce((n,v,i)=>n+(v!==r.mask[i]),0)/640+.35*Math.abs(p.ratio-r.ratio)))]).sort((a,b)=>a[1]-b[1])
 const [pred,d]=scores[0],second=scores[1]?.[1]??d
 return {pred,x:[d,second,second-d],reject:(scores.find(a=>a[0]==='O')?.[1]??Infinity)-d<.035}
 })
 return {parts:partsOut,thumb,truth,rev:revision,font:'手動',hasO:refs.has('O')}
}
