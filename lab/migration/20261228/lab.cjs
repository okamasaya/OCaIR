const fs=require('node:fs')
const source=fs.readFileSync(__dirname+'/reference/matchLabel.js','utf8')
const cases=JSON.parse(fs.readFileSync(0,'utf8'))
// Run the original decision unchanged. Capture its local scores in a second run.
const original=new Function('refs','p',source+';return matchLabel(p)')
const trace=new Function('refs','p',source.replace('if(scores[0].error>', 'return scores; if(scores[0].error>')+';return matchLabel(p)')
function unpack([hex,ratio]){
 const mask=Array.from(Buffer.from(hex,'hex')).flatMap(b=>Array.from({length:8},(_,i)=>!!(b&(128>>i))))
 if(mask.length!==640) throw Error('mask')
 return {mask,ratio}
}
console.log(JSON.stringify(cases.map(c=>{
 const refs=new Map(c.refs.map(([key,samples])=>[key,samples.map(unpack)]))
 const item=unpack(c.input)
 const decision=original(refs,item)??'?'
 const scores=trace(refs,item)??[...refs].map(([label,list])=>({label,error:Math.min(...list.map(r=>item.mask.filter((x,i)=>x!==r.mask[i]).length/640+.35*Math.abs(item.ratio-r.ratio)))}))
 return {decision,scores:scores.map(s=>[s.label,s.error])}
})))
