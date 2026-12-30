const $ = id => document.getElementById(id)
let imported=null
const symbols = ['RELIANCE.NS','TCS.NS','HDFCBANK.NS','INFY.NS','ITC.NS']
const money = n => '₹' + n.toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})
const pct = n => (n>=0?'+':'') + n.toFixed(2)+'%'
const put = (id,s) => $(id).textContent=s
let token='', data=[], selected=0, version=0, tab=0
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
  put('answer','')
  const {chart_data:rows,analysis,ticker,change}=data[selected]
  const prices=rows.map(r=>r.price), high=Math.max(...prices), low=Math.min(...prices)
  research()
  put('symbol',nameOf(ticker)+' · '+ticker+' · NSE')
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
  put('summary',analysis|| (token?'Yahoo Finance · ':'Imported CSV · ')+ticker+' moved '+pct(change)+' across '+rows.length+' observations. The closing range was '+money(low)+' to '+money(high)+'.')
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
  if(!key){
    token=''
    data=[]
    if(!imported) selected=0
    $('period').disabled=false
    put('answer','')
    put('question','')
    put('brief','')
    put('articles','')
    if(!imported){
      put('mode','BSE · End of day')
      put('connect','Private access')
      setView(false)
      return
    }
    setView(true)
  }
  if(imported&&!key){
    const count={'1mo':21,'3mo':63,'6mo':126,'1y':252}[period]
    data=imported.map(x=>{
      const chart_data=x.chart_data.slice(-count)
      return {ticker:x.ticker,chart_data,change:stats(chart_data).change,period}
    })
    selected=Math.min(selected,data.length-1)
    token=''
    $('period').disabled=false
    put('mode','● Imported CSV')
    put('connect','Reset data')
    put('brief','')
    put('articles','')
    put('answer','')
    render()
    return
  }
  const results=await Promise.allSettled(symbols.map(ticker=>api('market-intelligence',{ticker,period},key)))
  if(id!==version) return
  $('period').disabled=false
  const next=results.flatMap((r,i)=>{
    if(r.status!=='fulfilled') return []
    const rows=r.value.chart_data
    return [{...r.value,ticker:symbols[i],change:100*(rows.at(-1).price/rows[0].price-1)}]
  })
  if(!next.length){
    $('period').value=data[0]?.period||period
    put('status',results[0].reason.message)
    return
  }
  imported=null
  setView(true)
  token=key
  selected=Math.max(0,next.findIndex(x=>x.ticker===data[selected]?.ticker))
  data=next
  data[0].period=period
  put('status',next.length<symbols.length?'Some symbols are unavailable.':'')
  put('mode','NSE · Yahoo Finance')
  put('connect','Disconnect')
  put('answer','')
  put('question','')
  render()
  if(tab===2) news()
}
async function news(){
  const id=version
  put('articles','')
  put('brief',token?'Loading headlines…':'Headlines by TradingView. Private access adds an AI news brief when configured.')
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
  put('title',['Market overview','Compare stocks','Market news','ArthaGuru Copilot','Company reports'][i])
  document.querySelectorAll('section').forEach((s,j)=>s.hidden=i!==j)
  document.querySelectorAll('nav button').forEach((b,j)=>b.classList.toggle('active',i===j))
  if(i===2){showNews();news()}
})
$('ask').onsubmit=async e=>{
  e.preventDefault()
  const q=$('question').value.trim()
  if(!data.length&&/selected|this stock|compare|rank|best/i.test(q))return put('answer','Import prices or connect a private feed to analyse stocks.')
  const response=explain(q,data,selected,$('goal').value)
  if(response)return put('answer',!data.length?response:$('mode').textContent+' · '+$('goal').selectedOptions[0].text+'\n'+response)
  if(!token)return put('answer','Try a watchlist symbol, P/E, volatility, dividends or drawdown. Use private access for broader AI questions.')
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
$('connect').onclick=()=>{if(token||imported){imported=null;symbols.splice(5);load('')}else dialog.showModal()}
$('close').onclick=()=>dialog.close()
dialog.onclose=()=>$('login').reset()
$('login').onsubmit=e=>{e.preventDefault();load(e.target.elements[0].value);dialog.close()}
$('period').onchange=()=>load(token)
function setView(hasData){
  $('public').hidden=hasData
  $('private').hidden=!hasData
  $('empty').hidden=hasData
  $('comparison').hidden=!hasData
  $('import').open=false
  if(!hasData){put('watch','');put('table','');put('bars','')}
}
$('bring').onclick=()=>{
  document.querySelector('nav button').click()
  $('import').open=true
  $('csv').focus()
}
load('')
function research(){
  const list=data.map(x=>({...stats(x.chart_data),ticker:x.ticker,prior:x.chart_data.at(-2).date}))
  const active=list[selected]
  const current=list.filter(x=>x.date===active.date&&x.prior===active.prior).sort((a,b)=>b.daily-a.daily)
  const source=$('mode').textContent
  put('session',active.date+' · '+nameOf(active.ticker)+' '+pct(active.daily))
  const rising=current.filter(x=>x.daily>0).length
  const falling=current.filter(x=>x.daily<0).length
  put('daily',source+' · '+money(active.prev)+' on '+active.prior+' → '+money(active.price)+' on '+active.date+
    '. Across '+current.length+' matching stocks, '+rising+' rose and '+falling+' fell.'+
    (current.length>1?' Best move '+code(current[0].ticker)+' '+pct(current[0].daily)+'. Weakest '+code(current.at(-1).ticker)+' '+pct(current.at(-1).daily)+'.':'')+
    (token&&Date.now()-Date.parse(active.date)>4*86400000?' Data may be stale.':''))
  put('verdict',source+' · '+comparison(data,$('goal').value))
  put('table','')
  row('table','div',['NSE','Return','Drawdown','Volatility'])
  for(const x of list)row('table','div',[code(x.ticker),pct(x.change),x.dd.toFixed(2)+'%',x.vol.toFixed(2)+'%'])
}
$('goal').onchange=research
for(const [ticker,name] of Object.entries(companies)){
  $('names').append(Object.assign(document.createElement('option'),{value:ticker,label:name}))
}
$('find').onsubmit=async e=>{
  e.preventDefault()
  const q=$('search').value.trim().toUpperCase()
  const t=Object.keys(companies).find(k=>companies[k].toUpperCase()===q)||code(q)
  const ticker=t+'.NS',index=data.findIndex(x=>x.ticker===ticker)
  if(index>=0){selected=index;render();put('status','');return}
  if(!token)return put('status','Use private access or import a CSV with this symbol to add it.')
  if(!/^[A-Z0-9][A-Z0-9&-]{0,15}$/.test(t)||symbols.length>=12)return put('status','Use a valid NSE symbol. Maximum 12 live stocks.')
  const id=version
  try{
    const result=await api('market-intelligence',{ticker,period:$('period').value})
    if(id!==version||data.some(x=>x.ticker===ticker))return
    if(!symbols.includes(ticker))symbols.push(ticker)
    selected=data.push({...result,ticker,change:stats(result.chart_data).change})-1
    put('status','')
    render()
  }catch(err){put('status',err.message)}
}
$('csv').onchange=async e=>{
  const file=e.target.files[0]
  e.target.value=''
  if(!file)return
  try{
    if(file.size>1048576)throw Error('Choose a CSV under 1 MB.')
    imported=csvSeries(await file.text())
    selected=0
    load('')
  }catch(err){put('status',err.message)}
}
