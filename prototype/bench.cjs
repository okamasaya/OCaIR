const {createWorker}=require('tesseract.js')
const fs=require('fs')
async function bench(variant){
  const dir=fs.mkdtempSync(require("os").tmpdir()+"/ocair-")
  for(const code of ["jpn","eng"])fs.copyFileSync("node_modules/@tesseract.js-data/"+code+"/"+variant+"/"+code+".traineddata.gz",dir+"/"+code+".traineddata.gz")
  const start=performance.now()
  const w=await createWorker('jpn+eng',1,{langPath:dir,cacheMethod:'none'})
  await w.setParameters({tessedit_pageseg_mode:'7'})
  console.log(variant,'init ms',Math.round(performance.now()-start))
  for(const f of process.argv.slice(2)){
    const t=performance.now()
    const r=await w.recognize(f)
    console.log(f,JSON.stringify(r.data.text.trim()),Math.round(performance.now()-t))
  }
  await w.terminate()
  fs.rmSync(dir,{recursive:true})
}
bench('4.0.0_best_int').then(()=>bench('4.0.0'))
