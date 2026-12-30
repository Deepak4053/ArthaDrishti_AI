const companies={
 RELIANCE:'Reliance Industries', TCS:'Tata Consultancy Services',
 HDFCBANK:'HDFC Bank', INFY:'Infosys', ITC:'ITC', SBIN:'State Bank of India',
 ICICIBANK:'ICICI Bank', BHARTIARTL:'Bharti Airtel', WIPRO:'Wipro',
 LT:'Larsen & Toubro', TATAMOTORS:'Tata Motors', SUNPHARMA:'Sun Pharma',
 AXISBANK:'Axis Bank', MARUTI:'Maruti Suzuki', HINDUNILVR:'Hindustan Unilever'
}
const code=t=>t.replace(/\.NS$/,'')
const nameOf=t=>companies[code(t)]||code(t)
function stats(rows){
 const p=rows.map(r=>r.price),last=p.at(-1)
 let peak=p[0],dd=0
 const moves=[]
 p.forEach((n,i)=>{
   peak=Math.max(peak,n)
   dd=Math.max(dd,100*(1-n/peak))
   if(i)moves.push(100*(n/p[i-1]-1))
 })
 const mean=moves.reduce((a,b)=>a+b,0)/moves.length
 const vol=Math.sqrt(moves.reduce((s,x)=>s+(x-mean)**2,0)/Math.max(1,moves.length-1))
 return {daily:moves.at(-1),dd,vol,price:last,prev:p.at(-2),first:p[0],change:100*(last/p[0]-1),date:rows.at(-1).date}
}
function csvSeries(text){
 const lines=text.trim().split(/\r?\n/)
 if(lines.shift().toLowerCase().replace(/\s/g,'')!=='date,ticker,close')throw Error('Expected header date,ticker,close')
 const groups=new Map()
 for(const [i,line] of lines.entries()){
   const cols=line.split(',').map(s=>s.trim())
   const [date,t,raw]=cols, price=Number(raw)
   if(cols.length!==3||!/^\d{4}-\d\d-\d\d$/.test(date)||!Number.isFinite(Date.parse(date))||
    new Date(date).toISOString().slice(0,10)!==date||Date.parse(date)>Date.now()+19800000||
    !/^[A-Z0-9][A-Z0-9&-]{0,19}(\.NS)?$/i.test(t)||!/^\d+(\.\d+)?$/.test(raw)||!(price>=.01&&price<1e9))
      throw Error('Check date, NSE symbol and positive close on line '+(i+2))
   const ticker=code(t.toUpperCase())+'.NS'
   if(!groups.has(ticker))groups.set(ticker,new Map())
   const g=groups.get(ticker)
   if(g.has(date))throw Error('Duplicate date for '+ticker)
   g.set(date,price)
 }
 if(!groups.size||groups.size>15)throw Error('Use 1–15 companies.')
 return Array.from(groups,([ticker,g])=>{
   if(g.size<2)throw Error('Include at least two closes per company.')
   return {ticker,chart_data:[...g].sort(([a],[b])=>a.localeCompare(b)).map(([date,price])=>({date,price}))}
 })
}
function comparison(items,metric){
 if(items.length<2)return 'Add a second company to compare.'
 const dates=x=>x.chart_data.map(r=>r.date).join(',')
 if(items.some(x=>dates(x)!==dates(items[0])))return 'Comparison paused. Use the same trading dates for all companies.'
 const n=items[0].chart_data.length
 if(n<20)return 'Include at least 20 matching observations per company to rank them.'
 const label={change:'highest return',dd:'smallest maximum drawdown',vol:'lowest daily volatility'}[metric]
 const ranked=items.map(x=>({...stats(x.chart_data),ticker:x.ticker})).sort((a,b)=>(metric==='change'?-1:1)*(a[metric]-b[metric]))
 const [x,y]=ranked
 const fmt=v=>v.toFixed(2)+'%'
 if(fmt(x[metric])===fmt(y[metric]))return 'No clear leader for '+label+' at two decimal places.'
 const risk=x.dd>y.dd?'Its worst peak-to-trough decline was larger than '+code(y.ticker)+'’s.':
 x.change<y.change?'It earned a lower return than '+code(y.ticker)+'.':'Other periods may produce a different ranking.'
 return nameOf(x.ticker)+' had the '+label+' across '+items.length+' companies and '+n+' closes through '+x.date+'. '+fmt(x[metric])+' versus '+fmt(y[metric])+' for '+nameOf(y.ticker)+'. '+risk+
 '\nBefore investing, check earnings growth, cash flow, debt and valuation against sector peers. Price history alone cannot identify the best future investment.'
}
const lessons=[
 [/drawdown/i,'Maximum drawdown measures the largest fall from an earlier peak to a later low. A fall from ₹100 to ₹75 is a 25% drawdown.'],
 [/volatility/i,'Daily volatility measures how widely daily returns vary around their average. It counts both gains and losses.'],
 [/\bp\/?e\b|price.to.earnings/i,'P/E divides the share price by earnings per share. At ₹500 with ₹25 of annual earnings per share, P/E is 20. Compare similar businesses and check whether earnings are sustainable.'],
 [/dividend/i,'A dividend is a distribution to shareholders. Annual dividends of ₹5 on a ₹100 share give a 5% yield. Future payments can change.'],
 [/market cap/i,'Market capitalisation is the share price multiplied by outstanding shares. Share price alone cannot tell you which company is larger.'],
 [/nifty/i,'Nifty 50 tracks 50 companies listed on the NSE. Its movement reflects the weighted performance of those shares.'],
 [/sensex/i,'Sensex tracks 30 major companies listed on the BSE. A rising index does not mean every share rose.'],
 [/\bsip\b/i,'A systematic investment plan invests a fixed sum at regular intervals. It spreads purchases over time and still carries market risk.'],
 [/\b(stock|share)s?\b/i,'A share represents ownership in a company. Returns can come from price changes and dividends, and shareholders can lose capital.']
]
function explain(q,items,selected,metric){
 const matches=items.filter(x=>q.toUpperCase().split(/[^A-Z0-9&-]+/).includes(code(x.ticker))||q.toLowerCase().includes(nameOf(x.ticker).toLowerCase()))
 if(/best|compare|leader|rank|invest in|buy|sell/i.test(q)){
   if(matches.length===1)return 'Choose two companies from the watchlist for a comparison. A single price series cannot establish suitability.'
   return comparison(matches.length>=2?matches:items,metric)
 }
 if(/^(what (is|are)|define|explain)/i.test(q)&&!matches.length){
   const lesson=lessons.find(([r])=>r.test(q))
   if(lesson)return lesson[1]
 }
 if(matches.length||/selected|this stock/i.test(q)){
   return (matches.length?matches:[items[selected]]).map(x=>{
     const s=stats(x.chart_data)
     return nameOf(x.ticker)+' · '+s.date+'\nClose '+money(s.price)+' vs '+money(s.prev)+' previously ('+pct(s.daily)+'). Period return '+pct(s.change)+'. Largest decline from a peak '+s.dd.toFixed(2)+'%.'+
     (/why|reason/i.test(q)?' Prices alone cannot establish a cause. Check dated company announcements and news.':'')
   }).join('\n\n')
 }
 return ''
}
if(typeof module!=='undefined')module.exports={stats,csvSeries,comparison}
