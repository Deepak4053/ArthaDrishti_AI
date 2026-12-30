const $=id=>document.getElementById(id)
const money=n=>n.toLocaleString('en-IN',{style:'currency',currency:'INR'})
const pct=n=>(n>0?'+':'')+n.toFixed(2)+'%'
function show({provider,symbol,quote,history}){
  $('source').textContent=provider
  $('latest').textContent=symbol+' · '+(quote?money(quote.price):'Quote unavailable')
  $('asof').textContent=quote?quote.timestamp+' · '+pct(100*(quote.price/quote.previous-1))+
    ' vs previous close '+money(quote.previous):'No verified quote returned.'
  $('trend').removeAttribute('d')
  $('rows').replaceChildren()
  $('period').textContent=''
  $('daily').textContent='Daily history unavailable.'
  $('result').hidden=false
  if(history.length<2)return
  const s=stats(history)
  $('daily').textContent=s.date+' · Closed at '+money(s.price)+' ('+pct(s.daily)+
    ' from '+money(s.prev)+' on '+history.at(-2).date+').'
  const values=history.map(x=>x.price)
  const low=Math.min(...values),high=Math.max(...values)
  $('trend').setAttribute('d','M'+values.map((v,i)=>
    [i*700/(values.length-1),high===low?95:175-160*(v-low)/(high-low)].join(',')).join(' L'))
  $('period').textContent=history[0].date+' to '+s.date+' · '+history.length+' sessions · '+
    pct(s.change)+' return · '+s.dd.toFixed(2)+'% maximum drawdown · '+s.vol.toFixed(2)+'% daily volatility'
  for(const point of history.slice().reverse()){
    const row=document.createElement('p')
    row.textContent=point.date+' · '+money(point.price)
    $('rows').append(row)
  }
}
$('lookup').onsubmit=async e=>{
  e.preventDefault()
  $('result').hidden=true
  const symbol=code($('ticker').value.trim().toUpperCase())
  if(!/^[A-Z0-9][A-Z0-9&-]{0,19}$/.test(symbol)){
    $('status').textContent='Enter a valid equity symbol.'
    return
  }
  $('go').disabled=true
  $('status').textContent='Checking the latest quote and daily history…'
  try{
    const res=await fetch('/snapshot',{method:'POST',headers:{'Content-Type':'application/json','X-Research':'local'},
      body:JSON.stringify({symbol,months:Number($('months').value)}),signal:AbortSignal.timeout(65000)})
    const result=await res.json()
    if(!res.ok)throw Error(typeof result.detail==='string'?result.detail:'Lookup failed.')
    show(result)
    $('status').textContent=''
  }catch(err){$('status').textContent=err.message}
  finally{$('go').disabled=false}
}
