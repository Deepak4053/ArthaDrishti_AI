// TradingView owns the embedded views. Never read prices from a widget.
const listings=['RELIANCE','TCS','HDFCBANK','INFY','ICICIBANK','ITC','SBIN','LT']
const sectors=['Energy','Technology','Banking','Technology','Banking','Consumer','Banking','Industrials']
const marketNode=id=>document.getElementById(id)
function embed(id,type,config){
  const host=marketNode(id)
  const container=document.createElement('div')
  container.className='tradingview-widget-container'
  const body=document.createElement('div')
  body.className='tradingview-widget-container__widget'
  const link=document.createElement('a')
  link.className='tradingview-widget-copyright'
  link.href='https://www.tradingview.com/'
  link.target='_blank'
  link.rel='noopener noreferrer'
  link.textContent='Powered by TradingView'
  container.append(body,link)
  host.replaceChildren(container)
  const script=document.createElement('script')
  script.src='https://s3.tradingview.com/external-embedding/embed-widget-'+type+'.js'
  script.async=true
  script.textContent=JSON.stringify({locale:'en',...config})
  const failed=()=>{
    if(!container.isConnected)return
    container.replaceChildren(link)
    host.classList.add('unavailable')
    link.textContent='Widget unavailable · Open TradingView ↗'
    if(id==='chart'){
      link.href=marketNode('external').href
      marketNode('chartStatus').textContent=''
    }
  }
  host.classList.remove('unavailable')
  script.onerror=failed
  const timer=setTimeout(()=>{if(!container.querySelector('iframe'))failed()},15000)
  script.onload=()=>{
    if(id==='chart'&&container.isConnected)marketNode('chartStatus').textContent=''
    if(container.querySelector('iframe'))clearTimeout(timer)
  }
  container.append(script)
}
function openChart(symbol){
  marketNode('listing').textContent='BSE  /  '+symbol
  marketNode('company').textContent=companies[symbol]||symbol
  marketNode('external').href='https://www.tradingview.com/symbols/BSE-'+encodeURIComponent(symbol)+'/'
  marketNode('chartStatus').textContent='Loading daily chart…'
  for(const btn of marketNode('companies').children)btn.setAttribute('aria-pressed',String(btn.value===symbol))
  embed('chart','advanced-chart',{autosize:true,symbol:'BSE:'+symbol,interval:'D',timezone:'Asia/Kolkata',
    theme:'light',style:'1',allow_symbol_change:false,hide_side_toolbar:true,save_image:false,calendar:false})
}
function showNews(){
  if(!marketNode('headlines').children.length)
    embed('headlines','timeline',{feedMode:'market',market:'stock',displayMode:'regular',colorTheme:'light',width:'100%',height:470,isTransparent:false})
}
for(const [i,t] of listings.entries()){
  const b=document.createElement('button')
  b.value=t
  const badge=document.createElement('span')
  badge.textContent=t.slice(0,2)
  const label=document.createElement('span')
  label.textContent=companies[t]
  const sub=document.createElement('small')
  sub.textContent=t+' · '+sectors[i]
  label.append(sub)
  b.append(badge,label)
  b.onclick=()=>{openChart(t);if(innerWidth<850)marketNode('company').scrollIntoView({block:'center'})}
  marketNode('companies').append(b)
}
marketNode('lookup').onsubmit=e=>{
  e.preventDefault()
  const raw=marketNode('query').value.trim().toUpperCase().replace(/^BSE:/,'').replace(/\.BO$/,'')
  const match=Object.keys(companies).find(k=>companies[k].toUpperCase()===raw)
  const symbol=match||raw
  if(!/^[A-Z0-9][A-Z0-9&-]{0,19}$/.test(symbol)){
    marketNode('status').textContent='Enter a BSE ticker or a listed company name.'
    return
  }
  marketNode('status').textContent=''
  openChart(symbol)
  if(innerWidth<850)marketNode('company').scrollIntoView({block:'center'})
}
openChart('RELIANCE')
embed('tape','ticker-tape',{symbols:listings.map(t=>({proName:'BSE:'+t,title:t})),
  showSymbolLogo:true,displayMode:'regular',colorTheme:'light',isTransparent:false})
