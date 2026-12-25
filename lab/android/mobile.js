(()=>{
 const blobs=new Map()
 const create=URL.createObjectURL.bind(URL), revoke=URL.revokeObjectURL.bind(URL)
 URL.createObjectURL=b=>{const url=create(b);blobs.set(url,b);return url}
 URL.revokeObjectURL=u=>{blobs.delete(u);revoke(u)}
 const click=HTMLAnchorElement.prototype.click
 HTMLAnchorElement.prototype.click=function(){
   const blob=blobs.get(this.href)
   if(!blob||!this.download)return click.call(this)
   const name=this.download,reader=new FileReader()
   reader.onload=()=>LabFiles.save(name,reader.result.split(',')[1])
   reader.onerror=()=>alert('保存データを準備できませんでした')
   reader.readAsDataURL(blob)
 }
 document.addEventListener('click',e=>{
  const a=e.target.closest('a[download]')
  if(a&&a.href.startsWith('data:image/png;base64,')){
   e.preventDefault()
   LabFiles.save('crop.png',a.href.split(',')[1])
  }
 },true)
})()
