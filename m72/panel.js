const $=id=>document.getElementById(id), put=(id,text)=>$(id).textContent=text, fmt=(v,n=2)=>Number.isFinite(v)?v.toFixed(n):'—'
const titles=['Overview','Live inspection','Rover controls','GPS mission planner','Fault history','Inspection reports','Hardware','System diagnostics','Fault details']
const paths=['M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z','M2 5h14v14H2zM16 10l6-4v12l-6-4','M4 4v16M12 4v16M20 4v16M1 9h6M9 15h6M17 8h6','M12 22S4 14 4 9a8 8 0 0 1 16 0c0 5-8 13-8 13M15 9a3 3 0 1 0-6 0a3 3 0 1 0 6 0','M3 5v6h6M4 10a9 9 0 1 1 1 8M12 7v6l4 2','M5 2h10l5 5v15H5zM14 2v6h6M9 12h7M9 16h7','M5 5h14v14H5zM9 9h6v6H9zM9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3','M2 12h5l3-8 4 16 3-8h5']
const labels=['Cracks','Flakings','Shellings','Spallings','Squats'],colors=['#087b71','#4e7cc7','#a86520','#8866b2','#c44c51']
const client=crypto.randomUUID(),cache={},historyLog=[],streams=['left','right'],lastGood={left:0,right:0},file=(m,n)=>'/file/'+m+'/'+n
let s={},page=0,manual=false,hold=null,pending=null,planned=null,planID=0,records=[],offset=0,lastList='',beatBusy=false,selection=null,feedState='Waiting',cachedKey='',seenSession='',freshAt=0
const safe=t=>String(t??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const note=t=>{$('note').hidden=!t;put('note',t)}
$('nav').innerHTML=paths.map((d,i)=>(['OPERATIONS','','','','RECORDS','','SYSTEM',''][i]?'<div>'+['OPERATIONS','','','','RECORDS','','SYSTEM',''][i]+'</div>':'')+`<button data-tab="${i}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>${titles[i]}</button>`).join('')
function tab(i){
 release();page=i;note('');put('title',titles[i]);$('side').classList.remove('open');$('menu').setAttribute('aria-expanded','false')
 document.querySelectorAll('[data-pages]').forEach(e=>e.hidden=!e.dataset.pages.split(' ').includes(String(i)))
 document.querySelectorAll('nav button').forEach((e,j)=>e.setAttribute('aria-current',j===(i===8?4:i)?'page':'false'))
 $('openPlan').hidden=i===3;$('layout').className='layout'+(i===1?' live':'')
 if(i===4)historyRows()
 if(i===5)report()
 window.scrollTo(0,0)
}
document.addEventListener('click',e=>{let b=e.target.closest('[data-tab]');if(b)tab(+b.dataset.tab)})
$('menu').onclick=()=>$('menu').setAttribute('aria-expanded',$('side').classList.toggle('open'))
async function send(op,data={}){
 const r=await fetch('/command',{method:'POST',headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(700),body:JSON.stringify({op,client,session:s.session,epoch:s.epoch,issued:Date.now()/1000,...data})})
 const q=await r.json()
 if(!r.ok)throw Error(q.error||'Request rejected')
 return q
}
function feedback(op,stage,text=''){
 const msg=op+' · '+stage+(text?' · '+text:'')
 put('feedback',(stage==='Executed'?'Last command · ':'')+msg);$('feedback').className=['Rejected','Timed out','Interrupted'].includes(stage)?'bad':''
 historyLog.unshift(new Date().toLocaleTimeString()+'  '+msg);historyLog.length=Math.min(historyLog.length,32)
}
function matches(p){
 switch(p.op){
 case 'shutdown':return s.shutdown
 case 'reset':return s.state==='Idle'&&!s.active
 case 'estop':return s.state==='Latched'&&s.target===0&&s.speed<.003
 case 'stop':return s.state==='Idle'&&!s.active&&s.speed<.003
 case 'speed':return s.limit===p.data.speed
 case 'pause':return s.state==='Paused'&&s.speed<.003
 case 'start':case 'resume':return s.state==='Auto'&&!!s.target&&s.speed>.002
 case 'forward':case 'reverse':return s.state==='Manual'&&s.speed>.002&&(p.op==='reverse'?s.target<0:s.target>0)
 }
}
function observe(){
 const p=pending,a=s.ack
 if(!p)return
 if(p.seq&&(a?.seq===p.seq||p.renewals?.has(a?.seq))&&a.op===p.op&&p.session===s.session){
  if(a.result!=='Accepted'){feedback(p.op,'Rejected',a.result);pending=null;cancelHold();controls();return}
  if(!p.accepted){feedback(p.op,'Accepted',a.ms+' ms');p.accepted=true;return}
  if(matches(p)&&(s.online||p.op==='shutdown')){feedback(p.op,'Executed',a.ms+' ms ack');pending=null;controls();return}
  if(s.state==='Idle'&&['start','forward','reverse','resume'].includes(p.op)){feedback(p.op,'Interrupted',s.reason);pending=null;cancelHold();return}
 }
 if(performance.now()-p.at>1900){feedback(p.op,'Timed out',p.accepted?'execution unconfirmed':'no matching acknowledgement');pending=null;release();controls()}
}
async function cmd(op,data={}){
 if(!['estop','stop'].includes(op)&&(!s.control||pending))return
 note('')
 let p={op,data,at:performance.now(),session:s.session}
 pending=p;feedback(op,'Submitted');controls()
 try{
  let r=await send(op,data)
  if(p!==pending)return
  p.seq=r.seq;feedback(op,'Awaiting acknowledgement',r.seq)
 }catch(e){
  if(p!==pending)return
  pending=null;feedback(op,e.name==='TimeoutError'?'Timed out':'Rejected',e.message);cancelHold()
 }
 controls()
}
function cancelHold(){if(hold)clearInterval(hold.timer);hold=null}
function release(){if(hold){cancelHold();cmd('stop')}}
for(const op of ['stop','pause','resume','reset','shutdown'])$(op).onclick=()=>{cancelHold();cmd(op)}
$('panic').onclick=()=>{cancelHold();cmd('estop')}
$('start').onclick=()=>cmd('start',{A:pair('pa'),B:pair('pb')})
$('speed').oninput=e=>put('limit',fmt(+e.target.value/100)+' m/s')
$('speed').onchange=e=>cmd('speed',{speed:+e.target.value/100})
$('auto').onclick=()=>{manual=false;controls()}
$('manual').onclick=()=>{manual=true;controls()}
function begin(b){
 if(hold||b.disabled||pending)return
 const op=b.dataset.hold,epoch=s.epoch
 let h=hold={op,epoch,busy:false}
 cmd(op,{epoch})
 h.timer=setInterval(async()=>{
  if(!s.control||epoch!==s.epoch||!hold||document.hidden){release();return}
  if(h.busy)return
  h.busy=true
  try{
   let r=await send(op,{epoch})
   if(hold===h&&pending?.op===op)(pending.renewals??=new Set()).add(r.seq)
  }catch(e){if(hold===h){release();note('Hold interrupted · '+e.message)}}
  finally{h.busy=false}
 },155)
}
for(const b of document.querySelectorAll('[data-hold]')){
 b.onpointerdown=e=>{if(e.button===0&&!b.disabled){b.setPointerCapture(e.pointerId);begin(b)}}
 b.onpointercancel=b.onpointerup=b.onlostpointercapture=b.onblur=release
 b.onkeydown=e=>{if([' ','Enter'].includes(e.key)){e.preventDefault();if(!e.repeat)begin(b)}}
 b.onkeyup=e=>{if([' ','Enter'].includes(e.key))release()}
}
window.addEventListener('blur',release)
document.addEventListener('visibilitychange',()=>document.hidden?release():heartbeat())
function controls(){
 const off=!s.control||!!pending,rest=s.speed<.003,idle=s.state==='Idle'&&!s.active&&rest,armed=s.state==='Latched'
 if(s.active)manual=s.state==='Manual'
 $('auto').className=manual?'':'selected';$('manual').className=manual?'selected':''
 $('auto').disabled=$('manual').disabled=off||!idle
 $('manualBox').hidden=!manual;$('autoBox').hidden=manual
 put('mode',manual?'Manual':'Autonomous')
 $('speed').disabled=off||armed||!!hold
 $('start').disabled=off||manual||!idle||!planned
 $('pause').disabled=off||s.state!=='Auto'
 $('resume').disabled=off||s.state!=='Paused'||!rest
 $('stop').disabled=!s.online||armed||(!s.active&&!hold&&!pending&&rest)
 $('reset').disabled=off||!armed||!rest||s.active
 $('shutdown').disabled=off||s.active||!rest
 for(let b of document.querySelectorAll('[data-hold]'))b.disabled=hold?b.dataset.hold!==hold.op:off||!idle
 for(let id of ['pa','pb','current','pin','validate'])$(id).disabled=!s.online||!!s.active
 let help=!s.online?'No fresh telemetry':armed?'Reset when stationary. Start separately.':!s.control?s.connection:s.state==='Paused'?'Stopped · explicit Resume required':manual?'Manual · hold to move':s.active?'Autonomous inspection':!planned?'Validate a route to start':'Autonomous · route validated'
 put('help',help);put('driveHelp',help)
}
async function heartbeat(){
 if(beatBusy||document.hidden||!s.online)return
 beatBusy=true
 try{await send('beat')}
 catch(e){s.control=false;release();controls();put('link',e.message==='Another console has control'?'Observer':'Heartbeat missed');$('link').className='pill bad'}
 finally{beatBusy=false}
}
function health(k,msg){
 let el=$(k).parentElement.querySelector('figcaption')
 el.textContent=(k==='left'?'Left':'Right')+' · '+msg;el.className=msg.startsWith('#')?'ok':''
}
async function preview(){
 try{
  if(page>2||document.hidden)return
  let start=performance.now(),res=await fetch('/stereo',{cache:'no-store',signal:AbortSignal.timeout(900)})
  if(!res.ok)throw Error()
  let p=await res.json()
  feedState=p.inference
  await Promise.all(streams.map(async k=>{
   let a=p[k],im=$(k)
   if(a.health!=='live'){health(k,a.health);im.style.opacity=.35;return}
   try{
    let next=new Image();next.src='data:image/jpeg;base64,'+a.jpeg;await next.decode()
    if(next.naturalWidth!==640||next.naturalHeight!==480)throw Error()
    if(p.age*1000+performance.now()-start>=1200){health(k,'stale');return}
    if(im.dataset.frame!==p.session+'/'+p.seq){im.src=next.src;im.dataset.frame=p.session+'/'+p.seq;lastGood[k]=start-p.age*1000}
    im.style.opacity=1;health(k,'#'+p.seq+' · '+p.inference)
   }catch(e){health(k,'decode error')}
  }))
 }catch(e){streams.forEach(k=>health(k,'HTTP unavailable'))}
 finally{setTimeout(preview,180)}
}
setInterval(()=>{observe();for(let k of streams)if(performance.now()-lastGood[k]>1200){$(k).style.opacity='.35';if($(k).parentNode.querySelector('figcaption').className==='ok')health(k,'stale')}},200)
const pair=id=>$(id).value.split(',').map(x=>x.trim()?Number(x):NaN)
async function plan(){
 const id=++planID;planned=null;controls()
 try{let q=await send('plan',{A:pair('pa'),B:pair('pb')});if(id!==planID)return;planned=q;note('')}
 catch(e){if(id===planID)note(e.message)}
 draw();controls()
}
for(const id of ['pa','pb'])$(id).oninput=()=>{planID++;planned=null;draw();controls()}
$('validate').onclick=plan
$('current').onclick=()=>{$('pa').value=s.position.join(', ');plan()}
$('track').onclick=e=>{
 if(!s.online||s.active)return
 let r=$('track').getBoundingClientRect(),t=Math.max(.006,Math.min(.994,((e.clientX-r.left)/r.width-.04)/.92))
 $($('pin').value).value=s.origin.map((x,i)=>(x+(s.end[i]-x)*t).toFixed(9)).join(', ');plan()
}
function draw(){
 if(!s.origin)return
 const x=p=>{let i=Math.abs(s.end[0]-s.origin[0])>Math.abs(s.end[1]-s.origin[1])?0:1;return 40+920*(p[i]-s.origin[i])/(s.end[i]-s.origin[i])}
 let r=s.active?s.route:planned, m=s.metrics, route=s.route
 let tags='<path d="M40 49H960M40 57H960" stroke="#9baeb1" stroke-width="3"/>'
 for(let i=0;i<=10;i++)tags+='<text x="'+(40+i*92)+'" y="94" text-anchor="middle" font-size="13">'+i*10+' m</text>'
 if(r){tags+='<path d="M'+x(r.A)+' 53H'+x(r.B)+'" stroke="#008476" stroke-width="7"/>';for(let n of ['A','B'])tags+='<text fill="#074e54" font-size="18" x="'+x(r[n])+'" y="'+(n==='B'&&r.length<3?45:24)+'">'+n+'</text>'}
 for(let f of cache[s.mission]||[])tags+='<circle fill="#d25d22" cx="'+(40+9.2*f.chainage)+'" cy="'+(f.side==='left'?37:69)+'" r="6"><title>'+f.label+'</title></circle>'
 if(s.online&&s.position)tags+='<circle cx="'+x(s.position)+'" cy="53" r="11" stroke="white" stroke-width="3"/>'
 $('track').innerHTML=tags
 let msg=r?r.direction+' · '+fmt(r.length,3)+' m · approx. '+Math.ceil(r.length/s.limit)+' simulated s · heading '+fmt((s.heading+(r.direction==='Reverse'?180:0))%360,1)+'°':'No validated automatic route'
 const preview=(s.active?'Mission · ':'Draft · ')+msg
 put('estimate',preview);put('routeText',preview)
 const has=m?.progress!=null
 $('progress').value=has?m.progress:0
 put('percent',has?fmt(m.progress,2)+'% position':'—')
 put('direction',[route?.direction,m?.status].filter(Boolean).join(' · '))
 let lines=[]
 if(has){
  lines.push('A  '+fmt(route.start,3)+' m   ·   '+route.A.join(', '),
             'B  '+fmt(route.end,3)+' m   ·   '+route.B.join(', '),
             fmt(route.length,3)+' m planned   ·   '+(m.displacement>0?'+':'')+fmt(m.displacement,3)+' m from A (axis)',
             fmt(m.remaining,3)+' m to B'+(m.overshoot>0?' · passed B':''),
             'Verified stereo coverage   '+fmt(m.covered_m,3)+' m  ('+fmt(m.coverage,2)+'%)')
 }
 if(m?.travel!=null){
  lines.push('Cumulative travel   '+fmt(m.travel,3)+' m',
             'Elapsed   '+fmt(m.wall_seconds,1)+' s wall clock'+(has?'   ·   ETA '+(s.online&&m.eta_sim!=null?fmt(m.eta_sim,1)+' s simulated':'—'):''))
 }
 put('travel',lines.join('\n')||'Awaiting mission')
}
function actions(r){
 let key=safe(r.fault_id)
 return `<a href="${safe(r.map)}" target="_blank" rel="noopener">Map ↗</a> <button data-copy="${key}">Copy</button> <button data-share="${key}">Share</button>`
}
document.addEventListener('click',async e=>{
 let b=e.target.closest('[data-share],[data-copy],[data-fault]')
 if(!b)return
 let r=records.find(a=>a.fault_id===(b.dataset.share||b.dataset.copy||b.dataset.fault));if(!r)return
 if(b.dataset.fault){
  tab(8);$('detail').innerHTML=`<div class="line"><h2>${safe(r.label)} · ${fmt(r.confidence*100,1)}%</h2><button data-tab="4">← History</button></div><p>${safe(r.fault_id)} · Mission ${safe(r.mission)} · ${safe(r.date)}</p><img src="${file(r.mission,r.evidence)}" alt="Annotated ${safe(r.label)}"><p>${safe(r.side)} rail · ${fmt(r.chainage,3)} m · ${safe(r.source)} · ${r.latitude}, ${r.longitude} · Accuracy ${r.accuracy==null?'unknown':r.accuracy+' m'}</p>${actions(r)}`
  return
 }
 let coordinates=r.latitude+', '+r.longitude,text=b.dataset.share?r.source+' · '+r.label+' · '+coordinates+' '+r.map:coordinates
 try{if(b.dataset.share&&navigator.share)await navigator.share({text});else{await navigator.clipboard.writeText(text);note('Copied to clipboard')}}catch(e){if(e.name!=='AbortError')prompt('Copy location',text)}
})
function historyRows(){
 const k=$('kind').value,q=$('search').value.toLowerCase()
 let list=records.filter(r=>(!k||r.label===k)&&JSON.stringify(r).toLowerCase().includes(q)).sort((a,b)=>[b.date.localeCompare(a.date),a.date.localeCompare(b.date),b.confidence-a.confidence,a.chainage-b.chainage][$('order').selectedIndex])
 let pages=Math.max(1,Math.ceil(list.length/8))
 offset=Math.max(0,Math.min(offset,pages-1))
 $('prev').disabled=!offset;$('next').disabled=offset===pages-1;put('pg',(offset+1)+' / '+pages+' · '+list.length+' faults')
 $('rows').innerHTML=list.slice(offset*8,offset*8+8).map(r=>`<tr><td><button data-fault="${safe(r.fault_id)}"><img alt="Fault preview" loading="lazy" src="${file(r.mission,r.evidence)}">Details</button><small>${safe(r.fault_id)}</small></td><td><b>${safe(r.label)}</b><br>${fmt(r.confidence*100,1)}%</td><td>${r.latitude}<br>${r.longitude}</td><td>${safe(r.source)}<br>${r.accuracy==null?'Unknown':r.accuracy+' m'}</td><td>${safe(r.side)}<br>${fmt(r.chainage,3)} m</td><td>${r.date.slice(0,10)}<br>${r.date.slice(11,19)}</td><td>${actions(r)}</td></tr>`).join('')||'<tr><td colspan=7>No matching faults</td></tr>'
}
for(let k of labels)$('kind').add(new Option(k,k))
for(let k of ['search','order','kind'])$(k).oninput=()=>{offset=0;historyRows()}
$('prev').onclick=()=>{offset--;historyRows()};$('next').onclick=()=>{offset++;historyRows()}
async function report(){
 let m=$('reports').value
 if(!m){put('summary','Waiting for completed reports');return}
 $('exports').innerHTML=['pdf','csv','json'].map(n=>`<a class="btn" download href="${file(m,'report.'+n)}?download">Download ${n.toUpperCase()}</a>`).join(' ')
 $('pdf').src=file(m,'report.pdf')
 try{
  let a=await (await fetch(file(m,'mission.json'))).json()
  if($('reports').value===m)put('summary',[a.mode,a.status,a.reason,fmt(a.distance,3)+' m travelled',...(a.metrics?.coverage!=null?[fmt(a.route.length,3)+' m planned',fmt(a.metrics.coverage,2)+'% verified coverage']:[]),...labels.map(k=>k+' '+(cache[m]||[]).filter(r=>r.label===k).length)].join(' · '))
 }catch{put('summary','Report unavailable')}
}
$('reports').onchange=report
async function refreshHistory(q){
 let changed=false
 for(let m of new Set([q.mission,...q.history].filter(Boolean))){
  if(!cache[m]||m===q.mission&&cache[m].length!==(q.confirmed||0)){
   let r=await fetch(file(m,'records.json'),{cache:'no-store',signal:AbortSignal.timeout(1200)})
   if(r.ok){cache[m]=await r.json();changed=true}
  }
 }
 if(changed){records=Object.values(cache).flat();historyRows()}
 if(lastList!==q.ready.join()){
  let id=$('reports').value;lastList=q.ready.join();$('reports').replaceChildren(...q.ready.map(m=>new Option(m,m)))
  if(q.ready.includes(id))$('reports').value=id
  if(page===5)report()
 }
}
const cards=a=>a.map(([k,v,u])=>`<div class="metric">${safe(k)}<b>${safe(v)} <em>${safe(u||'')}</em></b></div>`).join('')
function render(){
 const live=s.online, active=live&&s.active, state=live?s.state:'Offline', current=s.mission, list=cache[current]||[], counts=labels.map(k=>list.filter(r=>r.label===k).length)
 put('link',s.connection);$('link').className='pill '+(s.control?'good':live?'':'bad')
 put('state',state);$('state').className=state==='Latched'||!live?'bad':state==='Paused'?'':'good'
 const error=s.error?.session===s.session?s.error?.error:null
 let reason=!live?error||s.offlineReason||(s.shutdown?'Controller shut down':'Telemetry unavailable or expired'):s.reason
 if(live&&state==='Paused'&&s.reason==='Communication lost')reason+=s.control?' · link restored, press Resume':' · waiting for operator'
 put('reason',reason||'Awaiting controller')
 if(live&&document.activeElement!==$('speed')&&pending?.op!=='speed'){$('speed').value=s.limit*100;put('limit',fmt(s.limit)+' m/s')}
 $('metrics').innerHTML=cards([['Commanded speed',live?fmt(s.target,3):'—','m/s'],['Actual speed',live?fmt(s.speed,3):'—','m/s'],['Inference',live?fmt(s.fps,1):'—','FPS'],['Processing',live?fmt(s.ms,1):'—','ms'],[active?'Confirmed faults':'Last mission faults',s.confirmed??'—']])
 put('missionTitle',active?'Active mission':live?'Last mission':'Last known mission');put('mission',current||'No inspection yet')
 put('location',live&&s.position?s.position.join(', ')+' · '+fmt(s.track_position,3)+' / 100 m':'Position unavailable');$('map').hidden=!live
 if(live)$('map').href=s.fix.map
 put('ai',!live?'AI offline':s.fps>0?'AI processing':'AI idle')
 put('perf',live?'ROI '+(s.roi?'enabled':'off')+' · GPU '+s.temp+' °C':'Feeds unavailable')
 put('counts','Raw boxes '+(s.raw??'—')+'   /   Spatial rejects '+(s.rejected??'—')+'   /   Confirmed '+(s.confirmed??'—'))
 $('classes').innerHTML=labels.map((k,i)=>`<div style="--c:${colors[i]}">${k}<b>${current&&cache[current]?counts[i]:'—'}</b></div>`).join('')
 for(let id of streams){let b=$(id).nextElementSibling;b.hidden=!$('roi').checked||!s.bounds||!live
 if(s.bounds){b.style.left=s.bounds[0]/6.4+'%';b.style.right=(100-s.bounds[1]/6.4)+'%'}}
 $('diag').innerHTML=cards([['Controller',state],['Heartbeat age',live?fmt(s.beatAge,2):'—','s'],['GPS fix',live?s.fix.fix:'Unavailable'],['AI',live?(s.fps?'Processing':'Idle'):'Offline'],['ROI',live&&s.roi?'Calibrated':'Unavailable'],['GPU',live?s.temp:'—','°C']])
 put('logs',[s.model,s.gpu,s.session,'Last controller response · '+(s.ack?.result||'—')+' '+(s.ack?.op||''),error,...(s.errors||[]).map(e=>'Export failed · '+e),...(s.log||[]).slice().reverse().map(e=>e.time.slice(11,19)+'  '+e.state+'  '+e.reason),...historyLog].filter(Boolean).join('\n'))
 draw();controls()
}
$('roi').onchange=render
let loading=false
async function poll(){
 try{
  let r=await fetch('/state',{headers:{'X-Console':client},cache:'no-store',signal:AbortSignal.timeout(850)})
  if(!r.ok)throw Error('HTTP '+r.status)
  let q=await r.json()
  if(q.online&&q.session!==seenSession){
   cancelHold();seenSession=q.session;manual=false;planned=null;s=q
   $('pa').value=q.position.join(', ');$('pb').value=q.limitB.join(', ');plan()
  }
  s=q
  if(!s.control&&hold)release()
  if(!loading){loading=true;refreshHistory(q).catch(()=>note('History temporarily unavailable')).finally(()=>loading=false)}
 }catch(e){
  s={...s,online:false,control:false,connection:'Dashboard disconnected',offlineReason:e.message}
  release()
 }finally{observe();render();setTimeout(poll,170)}
}
tab(0);poll();preview();setInterval(heartbeat,250)

