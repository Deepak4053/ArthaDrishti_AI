const $ = id => document.getElementById(id)
const symbols = ['RELIANCE.NS','TCS.NS','HDFCBANK.NS','INFY.NS','ITC.NS']
const money = n => '₹' + n.toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})
const pct = n => (n>=0?'+':'') + n.toFixed(2)+'%'
const put = (id,s) => $(id).textContent=s
let token='', data=[], selected=0, version=0, tab=0
function sample(i,period){
  const count={'1mo':21,'3mo':63,'6mo':126,'1y':252}[period]
  let seed=i+1, value=[1330,3650,890,1640,440][i]
  const rows=[]
  for(let d=1;rows.length<252;d++){
    const day=new Date(Date.UTC(2025,0,d))
    if([0,6].includes(day.getUTCDay())) continue
    seed=seed*16807%2147483647
    value*=1+(seed/2147483647-.46-i*.02)*.036
    rows.push({date:day.toISOString().slice(0,10),price:+value.toFixed(2)})
  }
  return {chart_data:rows.slice(-count)}
}
async function api(path,body,key=token){
  const res=await fetch('/api/'+path,{method:body?'POST':'GET',
    headers:{'Content-Type':'application/json','X-Demo-Token':key},
    body:JSON.stringify(body),signal:AbortSignal.timeout(60000)})
  const json=await res.json()
  if(!res.ok) throw Error(typeof json.detail==='string'?json.detail:'Request unavailable.')
  return json
}
function row(parent,tag,items){
  const el=document.createElement(tag)
  el.className='row'
  for(const item of items){
    const span=document.createElement('span')
    span.textContent=item
    el.append(span)
  }
  $(parent).append(el)
  return el
}
function render(){
  const {chart_data:rows,analysis,ticker,change}=data[selected]
  const prices=rows.map(r=>r.price), high=Math.max(...prices), low=Math.min(...prices)
  put('symbol',ticker+' · NSE')
  put('price',money(prices.at(-1)))
  put('change',pct(change)+' over period')
  $('change').style.color=change<0?'#b54030':'#00775b'
  const path='M'+prices.map((p,i)=>[700*i/(prices.length-1),230-210*(p-low)/(high-low||1)].join(',')).join(' L')
  $('line').setAttribute('d',path)
  $('area').setAttribute('d',path+' L700 255 H0 Z')
  put('dates','')
  put('metrics','')
  for(const s of [rows[0].date,rows.at(-1).date]) $('dates').append(Object.assign(document.createElement('span'),{textContent:s}))
  for(const s of ['Start\n'+money(prices[0]),'High\n'+money(high),'Low\n'+money(low)]) $('metrics').append(Object.assign(document.createElement('span'),{textContent:s}))
  put('summary',analysis|| (token?'':'Illustrative series. ')+ticker+' moved '+pct(change)+' across '+rows.length+' observations. The closing range was '+money(low)+' to '+money(high)+'.')
  put('watch','')
  put('bars','')
  put('basis','Percentage change from the first close · '+$('period').selectedOptions[0].text+'. Bar length shows absolute movement.')
  data.forEach(({ticker,change},i)=>{
    const btn=row('watch','button',[ticker.split('.')[0],pct(change)])
    btn.classList.toggle('active',i===selected)
    btn.onclick=()=>{selected=i;render()}
    const bar=row('bars','div',[ticker,pct(change)])
    const meter=document.createElement('progress')
    meter.max=Math.max(1,...data.map(x=>Math.abs(x.change)))
    meter.value=Math.abs(change)
    meter.setAttribute('aria-label',ticker+' absolute change')
    if(change<0) meter.style.accentColor='#bb5945'
    bar.insertBefore(meter,bar.lastChild)
  })
}
async function load(key){
  const id=++version, period=$('period').value
  $('period').disabled=true
  put('status',key?'Fetching market data…':'')
  const results=await Promise.allSettled(symbols.map((ticker,i)=>key?api('market-intelligence',{ticker,period},key):sample(i,period)))
  if(id!==version) return
  $('period').disabled=false
  const next=results.flatMap((r,i)=>{
    if(r.status!=='fulfilled') return []
    const rows=r.value.chart_data
    return [{...r.value,ticker:symbols[i],change:100*(rows.at(-1).price/rows[0].price-1)}]
  })
  if(!next.length){
    $('period').value=data[0].period
    put('status',results[0].reason.message+' Previous data retained.')
    return
  }
  token=key
  selected=Math.max(0,next.findIndex(x=>x.ticker===data[selected]?.ticker))
  data=next
  data[0].period=period
  put('status',next.length<symbols.length?'Some symbols are unavailable.':'')
  put('mode',key?'● Live feed':'● Illustrative data')
  put('connect',key?'Disconnect':'Connect live')
  put('answer','')
  put('question','')
  render()
  if(tab===2) news()
}
async function news(){
  const id=version
  put('articles','')
  put('brief',token?'Loading headlines…':'Connect live to read sourced headlines. Sample mode does not generate news.')
  if(!token)return
  try{
    const res=await api('market-news')
    if(id!==version)return
    put('brief',res.news_brief)
    for(const [title,url] of Object.entries(res.articles)){
      $('articles').append(Object.assign(document.createElement('a'),{href:url,textContent:title,target:'_blank',rel:'noopener noreferrer'}))
    }
  }catch(e){if(id===version)put('brief',e.message)}
}
document.querySelectorAll('nav button').forEach((button,i)=>button.onclick=()=>{
  tab=i
  document.querySelectorAll('section').forEach((s,j)=>s.hidden=i!==j)
  document.querySelectorAll('nav button').forEach((b,j)=>b.classList.toggle('active',i===j))
  if(i===2)news()
})
$('ask').onsubmit=async e=>{
  e.preventDefault()
  if(!token)return put('answer','Connect live to ask ArthaGuru.')
  const id=version
  put('answer','Researching…')
  e.submitter.disabled=true
  try{
    const res=await api('document-chat',{question:$('question').value})
    if(id===version)put('answer',res.answer)
  }catch(err){if(id===version)put('answer',err.message)}
  finally{e.submitter.disabled=false}
}
const dialog=document.querySelector('dialog')
$('connect').onclick=()=>token?load(''):dialog.showModal()
$('close').onclick=()=>dialog.close()
dialog.onclose=()=>$('login').reset()
$('login').onsubmit=e=>{e.preventDefault();load(e.target.elements[0].value);dialog.close()}
$('period').onchange=()=>load(token)
load('')
