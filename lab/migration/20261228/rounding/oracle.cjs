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

const readline=require('node:readline')
readline.createInterface({input:process.stdin}).on('line',line=>{
  const [width,height,s]=JSON.parse(line)
  const data=Buffer.from(s,'base64')
  const parts=glyphs({width,height,getContext:()=>({getImageData:()=>({data})})})
  console.log(JSON.stringify(parts.map(p=>[p.mask.map(Number).join(''),p.ratio])))
})
