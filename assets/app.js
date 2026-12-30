'use strict';
const results=window.STOCK_RESULTS;
const $=id=>document.getElementById(id);
const labels={linear:'Linear Regression',lstm:'LSTM',naive:'Last-price baseline'};
let ticker='AAPL',model='lstm',period='all',hover=-1,chartPoints=[];
const USD=n=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2}).format(n);
const signed=n=>(n>=0?'+':'')+n.toFixed(2)+'%';
const month=d=>new Date(d+'T00:00:00').toLocaleDateString('en-US',{month:'short',year:'numeric'});
const entry=()=>results.tickers[ticker];
const put=(id,text)=>{$(id).textContent=text;};
const safe=(parent,tag,text,cls)=>{const el=document.createElement(tag);if(cls)el.className=cls;el.textContent=text;parent.appendChild(el);return el};
Object.entries(results.tickers).forEach(([key,val])=>{let o=document.createElement('option');o.value=key;o.textContent=key+' · '+val.name;$('ticker').appendChild(o)});
ticker=Object.hasOwn(results.tickers,ticker)?ticker:Object.keys(results.tickers)[0];$('ticker').value=ticker;
put('engine',results.backend==='tensorflow'?'TensorFlow snapshot':'NumPy LSTM snapshot');
put('dataSource',results.source+'. Four US equities, 240 monthly observations per ticker in the supplied dataset.');
function render(){
 const e=entry(), last=e.prices.at(-1), f=e.forecast[model], change=(f/last-1)*100, m=e.metrics[model], interval=e.intervals[model];
 put('last',USD(last));put('lastDate',month(e.dates.at(-1))+' · historical price');put('forecast',USD(f));put('r2',m.r2.toFixed(3));put('mae',USD(m.mae));put('maeNote',e.testCount+' holdout forecasts · '+m.mape.toFixed(1)+'% MAPE');
 for(const k of ['change','outlookChange']){$(k).textContent=signed(change)+' vs last observed price';$(k).className=k==='change'?'metric-foot '+(change>=0?'positive':'negative'):'forecast-change '+(change>=0?'positive':'negative');}
 put('chartTitle',ticker+' · '+e.name);put('chartSubtitle','Historical monthly price and '+labels[model]+' test forecasts');put('sampleCount',e.dates.length+' observations');put('forecastDate',month(e.forecastDate)+' · historical projection');put('outlook',USD(f));put('lower',USD(interval[0]));put('upper',USD(interval[1]));$('rangeDot').style.left=(Math.max(0,Math.min(1,(f-interval[0])/(interval[1]-interval[0]||1)))*100)+'%';
 put('selectedModel',labels[model]);put('testPeriod',month(e.testDates[0])+' – '+month(e.testDates.at(-1)));put('evalCount',e.testCount+' TEST MONTHS');
 const best=Object.keys(e.metrics).sort((a,b)=>e.metrics[b].r2-e.metrics[a].r2)[0];
 $('modelRows').replaceChildren();
 for(const key of ['linear','lstm','naive']){
   const x=e.metrics[key],tr=document.createElement('tr');if(key===model)tr.className='chosen-row';
   let td=safe(tr,'td',labels[key]);if(key===best)safe(td,'span','Best R²','best');
   for(const value of [x.r2.toFixed(3),USD(x.mae),USD(x.rmse),x.mape.toFixed(2)+'%',key==='naive'?'—':x.direction.toFixed(1)+'%'])safe(tr,'td',value);
   $('modelRows').appendChild(tr);
 }
 put('modelInsight',labels[best]+' has the highest price-level R² ('+e.metrics[best].r2.toFixed(3)+') for '+ticker+' on this holdout. '+(best==='naive'?'The learned models did not beat persistence on this metric.':'Compare with the last-price baseline before attributing predictive skill.')+' R² is not a probability of correct predictions.');
 hover=-1;$('tooltip').hidden=true;draw();
}
function draw(){
 const c=$('chart'), box=c.getBoundingClientRect();if(!box.width||!box.height)return;
 const scale=window.devicePixelRatio||1;c.width=Math.round(box.width*scale);c.height=Math.round(box.height*scale);
 const g=c.getContext('2d');g.scale(scale,scale);const e=entry(),w=box.width,h=box.height;
 const m={l:54,r:12,t:14,b:30},pw=w-m.l-m.r,ph=h-m.t-m.b;
 const start=period==='all'?0:period==='test'?e.testStart:Math.max(0,e.dates.length-12);
 const actual=e.prices.slice(start),n=actual.length,lookup=new Map(e.testDates.map((d,i)=>[d,e.predictions[model][i]]));
 const pred=e.dates.slice(start).map(d=>lookup.get(d));
 const vals=[...actual,...pred.filter(Number.isFinite)],minimum=Math.max(0,Math.min(...vals)*.94),maximum=Math.max(...vals)*1.08;
 const span=maximum-minimum||1,x=i=>m.l+i/(n-1||1)*pw,y=v=>m.t+(maximum-v)/span*ph;
 g.fillStyle='#f2f5fa';if(e.testStart-start<n){const begin=x(Math.max(0,e.testStart-start));g.fillRect(begin,m.t,w-m.r-begin,ph);}
 g.font='10px system-ui';g.textAlign='right';g.textBaseline='middle';g.fillStyle='#8290a4';g.strokeStyle='#e4eaf0';g.lineWidth=1;
 for(let k=0;k<=4;k++){const val=minimum+span*k/4,yy=y(val);g.beginPath();g.moveTo(m.l,yy);g.lineTo(w-m.r,yy);g.stroke();g.fillText('$'+(val>=100?Math.round(val):val.toFixed(1)),m.l-7,yy)}
 const count=w<480?4:6;g.textAlign='center';g.textBaseline='top';
 for(let k=0;k<count;k++){const i=Math.round(k*(n-1)/(count-1));const date=e.dates[start+i];g.fillText(period==='all'?date.slice(0,4):month(date),x(i),h-m.b+10);}
 function path(values,color,fill=false){g.beginPath();let running=false;values.forEach((v,i)=>{if(!Number.isFinite(v)){running=false;return}if(running)g.lineTo(x(i),y(v));else{g.moveTo(x(i),y(v));running=true}});if(fill){g.lineTo(x(values.length-1),m.t+ph);g.lineTo(x(0),m.t+ph);g.closePath();const grad=g.createLinearGradient(0,m.t,0,m.t+ph);grad.addColorStop(0,'#2861d622');grad.addColorStop(1,'#2861d602');g.fillStyle=grad;g.fill()}else{g.strokeStyle=color;g.lineWidth=2;g.lineJoin='round';g.stroke()}}
 path(actual,'#285fd6',true);path(actual,'#285fd6');g.setLineDash([5,3]);path(pred,'#0b987d');g.setLineDash([]);
 chartPoints=actual.map((v,i)=>({x:x(i),y:y(v),price:v,pred:pred[i],date:e.dates[start+i]}));
 if(hover>=0&&hover<n){let p=chartPoints[hover];g.strokeStyle='#96a4b7';g.setLineDash([3,3]);g.beginPath();g.moveTo(p.x,m.t);g.lineTo(p.x,h-m.b);g.stroke();g.setLineDash([]);g.beginPath();g.arc(p.x,p.y,4,0,Math.PI*2);g.fillStyle='#285fd6';g.fill();g.strokeStyle='white';g.stroke()}
}
$('chart').addEventListener('pointermove',event=>{const box=$('chart').getBoundingClientRect();const x=event.clientX-box.left;if(!chartPoints.length)return;hover=chartPoints.reduce((best,p,i)=>Math.abs(p.x-x)<Math.abs(chartPoints[best].x-x)?i:best,0);draw();const p=chartPoints[hover],tip=$('tooltip');tip.replaceChildren();safe(tip,'strong',month(p.date));safe(tip,'div','Actual: '+USD(p.price));if(Number.isFinite(p.pred))safe(tip,'div','Predicted: '+USD(p.pred));tip.hidden=false;tip.style.left=Math.max(4,Math.min(box.width-150,p.x+12))+'px';tip.style.top=Math.max(4,Math.min(box.height-75,p.y-45))+'px'});
$('chart').addEventListener('pointerleave',()=>{hover=-1;$('tooltip').hidden=true;draw()});
new ResizeObserver(draw).observe($('chart'));
$('ticker').addEventListener('change',e=>{ticker=e.target.value;render()});
$('model').addEventListener('change',e=>{model=e.target.value;render()});
$('ranges').addEventListener('click',e=>{const b=e.target.closest('[data-range]');if(!b)return;period=b.dataset.range;for(const a of $('ranges').children)a.classList.toggle('selected',a===b);render()});
$('export').addEventListener('click',()=>{const e=entry();const text='Date,Actual,Linear_Regression,LSTM,Last_Price\n'+e.testDates.map((d,i)=>[d,e.actual[i],e.predictions.linear[i],e.predictions.lstm[i],e.predictions.naive[i]].join(',')).join('\n');const url=URL.createObjectURL(new Blob([text],{type:'text/csv'}));const a=document.createElement('a');a.href=url;a.download=ticker+'_backtest.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)});
$('menu').onclick=()=>$('sidebar').classList.toggle('open');
document.querySelectorAll('.nav-link').forEach(a=>a.addEventListener('click',()=>{document.querySelectorAll('.nav-link').forEach(b=>b.classList.toggle('active',a===b));$('sidebar').classList.remove('open')}));
function evidence(){
 const e=entry(),m=e.metrics[model],best=Object.keys(e.metrics).sort((a,b)=>e.metrics[b].r2-e.metrics[a].r2)[0],f=e.forecast[model],band=e.intervals[model];
 return [
 {id:'E1',title:'Backtest scorecard',href:'#evaluation',terms:'best compare model performed performance metric score r2 r squared accuracy mae rmse mape direction baseline lstm linear result',text:'For '+ticker+', '+['linear','lstm','naive'].map(k=>labels[k]+' R² '+e.metrics[k].r2.toFixed(3)+', MAE '+USD(e.metrics[k].mae)).join('; ')+'. Highest price-level R²: '+labels[best]+'. These are '+e.testCount+' one-step holdout predictions.'},
 {id:'E2',title:'Forecast outlook',href:'#overview',terms:'forecast next predict price uncertainty interval band outlook estimate month risk future',text:'For '+ticker+' using '+labels[model]+', the forecast for '+month(e.forecastDate)+' is '+USD(f)+'; the last observed price is '+USD(e.prices.at(-1))+'. The validation-residual band is '+USD(band[0])+' to '+USD(band[1])+'. This is a historical projection, not a current forecast or guaranteed coverage interval.'},
 {id:'E3',title:'Temporal validation',href:'#methodology',terms:'leakage split validation training train scaling chronological preprocessing lookback test how avoid data future',text:'The final '+e.testCount+' observations ('+month(e.testDates[0])+' to '+month(e.testDates.at(-1))+') form the holdout. Earlier data provides '+e.trainCount+' training windows and '+e.validationCount+' validation windows. Feature and target scalers are fit on the training portion only. Each forecast uses the preceding 12 months; no observations from the target month enter its features.'},
 {id:'E4',title:'Data and features',href:'#methodology',terms:'data dataset source stocks csv historical missing values features stock ticker monthly real price company',text:'Dataset source: '+results.source+'. '+ticker+' has '+e.dates.length+' monthly price observations, '+month(e.dates[0])+' through '+month(e.dates.at(-1))+'. Missing prices are forward-filled where possible; nonpositive and leading missing prices are removed. Features are log returns, 3-month average return, 6-month volatility and 6-month momentum.'},
 {id:'E5',title:'Model architecture',href:'#methodology',terms:'architecture neural network training tensorflow numpy regression lstm long short memory machine learning deep learning works',text:'Linear Regression fits standardized next-month log returns from flattened 12-month feature windows. The LSTM has 12 recurrent units and a dense output, trained on the same input features using MSE and Adam. This saved snapshot used '+results.backend+'; the TensorFlow implementation is included in the Python pipeline. Predictions convert log returns back to prices.'},
 {id:'E7',title:'Power BI integration',href:'#business-intelligence',terms:'power bi powerbi business intelligence dax query etl data model star schema fact dimension reporting report kpi desktop free cost refresh',text:'StockScope exports six tables for Power BI Desktop: DimTicker, DimDate, DimModel, FactPrices, FactBacktest and FactForecast. The included Power Query M examples provide repeatable data import and typing. DAX measures calculate R², MAE, RMSE, MAPE and forecast KPIs in report filter context. Free local Desktop reporting is optional; the hosted dashboard requires no Power BI service or paid license. A PBIX file is not included.'},
 {id:'E6',title:'Limitations and interpretation',href:'#evaluation',terms:'r2 99 99% accuracy safe limitation limitations risk interpret invest buy sell trading signal guarantee high real realistic significance',text:'R² measures price-level fit, not the probability of a correct prediction. The selected '+labels[model]+' measured R² '+m.r2.toFixed(3)+' and MAPE '+m.mape.toFixed(2)+'%. High R² may reflect persistent price levels; a naive baseline is essential. The original 99% R² claim is not reproduced by this demo. This retrospective research does not estimate transaction costs, trading profitability or current market risk.'}
 ];
}
function retrieve(query){const tokens=query.toLowerCase().match(/[a-z0-9²]+/g)||[];return evidence().map(d=>{const terms=d.terms.split(' ');let score=tokens.reduce((sum,t)=>sum+(terms.includes(t)?3:0)+(d.title.toLowerCase().includes(t)?1:0),0);return {...d,score}}).sort((a,b)=>b.score-a.score).filter(d=>d.score>0).slice(0,3)}
function appendAnswer(text,sources){const message=document.createElement('div');message.className='message assistant';safe(message,'span','✧','bot-icon');const body=document.createElement('div');safe(body,'strong','StockScope assistant');safe(body,'p',text);if(sources.length){const row=document.createElement('div');row.className='sources';sources.forEach(d=>{const a=safe(row,'a',d.id+' · '+d.title,'source-chip');a.href=d.href});body.appendChild(row)}message.appendChild(body);$('chat').appendChild(message);$('chat').scrollTop=$('chat').scrollHeight}
const local=['localhost','127.0.0.1','::1'].includes(location.hostname);
$('llmToggle').disabled=!local;if(!local)put('llmNotice','For generated RAG answers, run the optional local companion server. The hosted demo uses offline evidence retrieval.');
$('llmToggle').onchange=()=>put('copilotMode',$('llmToggle').checked?'LOCAL LLM + RAG':'OFFLINE RETRIEVAL');
async function ask(q){
 if(!q.trim()||$('askButton').disabled)return;
 const message=document.createElement('div');message.className='message user';safe(message,'p',q);$('chat').appendChild(message);$('question').value='';$('chat').scrollTop=$('chat').scrollHeight;
 const docs=retrieve(q);
 if(!docs.length){appendAnswer('I could not find relevant evidence in this project. Try asking about model performance, the forecast, the dataset, or data leakage.',[]);return}
 let answer=docs.map(d=>'['+d.id+'] '+d.text).join('\n\n');
 if($('llmToggle').checked&&local){
   $('askButton').disabled=true;put('llmNotice','Generating a local answer from '+docs.length+' retrieved evidence cards…');
   try{const res=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q,sources:docs.map(({id,title,text})=>({id,title,text}))}),signal:AbortSignal.timeout(120000)});if(!res.ok)throw Error('Local service unavailable');const data=await res.json();if(!data.answer)throw Error('Empty response');answer=data.answer;put('llmNotice','Generated by local Ollama; verify claims against the cited evidence.')}
   catch(err){put('llmNotice','Local LLM unavailable. Showing retrieved source evidence instead.');}
   finally{$('askButton').disabled=false}
 }
 appendAnswer(answer,docs);
}
$('askForm').addEventListener('submit',e=>{e.preventDefault();ask($('question').value)});
document.querySelectorAll('[data-prompt]').forEach(b=>b.addEventListener('click',()=>ask(b.dataset.prompt)));
render();
