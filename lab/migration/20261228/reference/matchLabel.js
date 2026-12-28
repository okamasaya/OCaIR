function matchLabel(p){
  if(refs.size<2)return null
  const scores=[...refs].map(([label,list])=>({label,error:Math.min(...list.map(r=>
    p.mask.reduce((n,v,i)=>n+(v!==r.mask[i]),0)/640+.35*Math.abs(p.ratio-r.ratio)
  ))})).sort((a,b)=>a.error-b.error)
  if(scores[0].error>.14||scores[1].error-scores[0].error<.035)return null
  return scores[0].label
}
