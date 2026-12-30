const stopWords=new Set('what was were how is are from that with have this company report does for and the about its did has why much year show tell me please'.split(' '))
function terms(text){
 return (text.toLowerCase().match(/[\p{L}\p{N}]+/gu)||[]).filter(t=>t.length>1&&!stopWords.has(t))
}
function passages(pages,q){
 const keys=[...new Set(terms(q))].slice(0,20)
 if(!keys.length)return []
 const candidates=[]
 pages.forEach((page,i)=>{
   const sentences=page.split(/(?<=[.!?])\s+/)
   for(const sentence of sentences){
     for(let offset=0;offset<sentence.length;offset+=380){
       const body=sentence.slice(offset,offset+480)
       const words=new Set(terms(body))
       const score=keys.filter(k=>words.has(k)).length
       if(score>=Math.max(1,Math.ceil(keys.length*.5)))candidates.push({page:i+1,body,score})
     }
   }
 })
 return candidates.sort((a,b)=>b.score-a.score).slice(0,3)
}
if(typeof module!=='undefined')module.exports={passages}
else {
 let pages=[],controller
 function clearDoc(){
   controller?.abort()
   pages=[]
   $('pdf').value=''
   $('docQ').value=''
   put('evidence','')
   put('reader','Choose a text PDF to begin.')
 }
 $('forget').onclick=clearDoc
 $('pdf').onchange=async e=>{
   const file=e.target.files[0]
   clearDoc()
   if(!file)return
   if(file.size>5242880)return put('reader','Choose a PDF under 5 MB.')
   controller=new AbortController()
   const current=controller
   put('reader','Reading text…')
   try{
     const res=await fetch('/api/report',{method:'POST',body:file,headers:{'Content-Type':'application/pdf'},signal:current.signal})
     const result=await res.json()
     if(!res.ok)throw Error(result.detail)
     if(controller!==current||current.signal.aborted)return
     pages=result.pages
     put('reader',file.name+' · '+pages.length+' pages · '+pages.filter(Boolean).length+' with text')
   }catch(err){if(!current.signal.aborted)put('reader',err.message)}
 }
 $('docForm').onsubmit=e=>{
   e.preventDefault()
   if(!pages.length)return put('evidence','Choose a PDF first.')
   const found=passages(pages,$('docQ').value)
   put('evidence',found.length?'Closest passages · verify figures in the original PDF\n\n'+found.map(x=>'Page '+x.page+'\n'+x.body).join('\n\n'):'No matching evidence. Try a specific phrase from the report.')
 }
}
