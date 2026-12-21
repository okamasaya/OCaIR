// Fixed upright digits, one line, separated by at least one blank column.
function glyphs(canvas) {
  const {width:w,height:h}=canvas
  if(w<3||h<3)return []
  const data=canvas.getContext('2d').getImageData(0,0,w,h).data
  const gray=new Uint8Array(w*h)
  let lo=255,hi=0,border=0
  for(let i=0;i<gray.length;i++){
    const v=gray[i]=(data[i*4]*3+data[i*4+1]*6+data[i*4+2])/10
    lo=Math.min(lo,v);hi=Math.max(hi,v)
    if(i<w||i>=w*(h-1))border+=v
  }
  if(hi-lo<50)return []
  const mid=(hi+lo)/2,light=border/(2*w)>mid
  const ink=(x,y)=>light?gray[y*w+x]<mid:gray[y*w+x]>mid
  const parts=[]
  let left=-1,top=h,bottom=0
  for(let x=0;x<=w;x++){
    let active=false
    if(x<w)for(let y=0;y<h;y++)if(ink(x,y)){
      active=true;top=Math.min(top,y);bottom=Math.max(bottom,y+1)
    }
    if(active && left<0)left=x
    if(!active && left>=0){
      const height=bottom-top,width=x-left
      if(height<10||left===0||top===0||x===w||bottom===h)return []
      const mask=[]
      for(let j=0;j<32;j++)for(let k=0;k<20;k++)
        mask.push(ink(left+Math.floor((k+.5)*width/20),top+Math.floor((j+.5)*height/32)))
      parts.push({mask,ratio:width/height,height,top})
      left=-1;top=h;bottom=0
    }
  }
  return parts
}
function sample(text,font='monospace',size=48,dark=false){
  const el=document.createElement('canvas')
  el.width=(text.length+1)*size;el.height=size*2
  const g=el.getContext('2d')
  g.fillStyle=dark?'black':'white';g.fillRect(0,0,el.width,el.height)
  g.font=size+'px '+font;g.fillStyle=dark?'white':'black'
  g.fillText(text,size/2,size*1.4)
  return el
}
function templates(font){
  return Array.from('0123456789O',d=>glyphs(sample(d,font))[0])
}
function readDigits(canvas,refs,count){
  const parts=glyphs(canvas)
  if(!parts.length||parts.length!==count||refs.length!==11||refs.some(x=>!x))return null
  let result=''
  for(const p of parts){
    if(Math.abs(p.height-parts[0].height)>parts[0].height*.15||
       Math.abs(p.top-parts[0].top)>parts[0].height*.15)return null
    const scores=refs.map((r,d)=>({
      d,error:p.mask.reduce((n,v,i)=>n+(v!==r.mask[i]),0)/p.mask.length+Math.abs(p.ratio-r.ratio)*.35
    })).sort((a,b)=>a.error-b.error)
    if(scores[0].d>=10||scores[0].error>.16||scores[1].error-scores[0].error<.035)return null
    result+=scores[0].d
  }
  return result
}
