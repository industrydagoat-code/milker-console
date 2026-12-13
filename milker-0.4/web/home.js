"use strict";
const lastClose={};
let gear,homeSlot=null,comboText="",comboPageIndex=0;
const views12=["Classic","Broadcast","Tape left"]
function deskKey(){return "live12-"+(prefs.scene||0)}
function scene12(i){
 prefs.scene=+i;save();gear=null;homeSlot=null;$("main").innerHTML="";home()
}
function config8(){
 return gear??=Object.assign({order:["plot","prices","calls"],width:59,style:"BTC live",g:60,zoom:32},read(deskKey())||{})
}
function homeStyle(){
 let c=config8();return {...defaults,g:c.g,zoom:c.style==="BTC live"?320:["UP ask","DOWN ask","Kalshi ¢"].includes(c.style)?360:c.zoom,style:c.style,vol:false,ema:false,vwap:false,bands:false,body:72,wick:2}
}
function homeSet(k,v){config8()[k]=v;persist(deskKey(),gear);home()}
function homeArrange(){
 const c=config8(),el=$("stage")
 el.dataset.big=c.big===false?"no":"yes"
 el.style.setProperty("--left",c.width+"%");el.style.setProperty("--high",(c.high||53)+"%")
 c.order.forEach((k,i)=>{$("tile-"+k).style.gridArea="slot"+i})
 el.dataset.large=c.order[0];el.dataset.scene=prefs.scene||0
 requestAnimationFrame(draw)
}
function swapHome(k){
 if(!homeSlot){homeSlot=k;$("tile-"+k).classList.add("picked");toast("Tap another panel handle to swap");return}
 let o=config8().order,i=o.indexOf(k),j=o.indexOf(homeSlot)
 if(i>=0&&j>=0)[o[i],o[j]]=[o[j],o[i]]
 homeSlot=null;document.querySelectorAll(".picked,.target8").forEach(e=>e.classList.remove("picked","target8"))
 persist(deskKey(),gear);homeArrange()
}
function grip8(e,k){
 if(e.button!==0)return
 e.preventDefault();const g=e.currentTarget;g.setPointerCapture(e.pointerId);
 let target=null
 g.onpointermove=v=>{
  target?.classList.remove("target8");target=document.elementFromPoint(v.clientX,v.clientY)?.closest(".tile8");
  if(target)target.classList.add("target8")
 }
 g.onpointerup=()=>{if(target&&target.id!=="tile-"+k){homeSlot=k;swapHome(target.dataset.key)}else swapHome(k);target?.classList.remove("target8")}
 g.onpointercancel=()=>target?.classList.remove("target8")
}
function tile8(k,title,inside){
 return '<section class="tile8" id="tile-'+k+'" data-key="'+k+'"><button class="move8" title="Drag or tap two handles to swap" aria-label="Move '+title+'" onpointerdown="grip8(event,\''+k+'\')" onclick="if(event.detail===0)swapHome(\''+k+'\')">⠿ &nbsp;'+title+'</button>'+inside+'</section>'
}
function homeMenu(){
 modal("Open a page",'<div class="more8">'+pages.map((p,i)=>'<button onclick="go('+i+')">'+(i===0?"Live Desk":p)+'</button>').join("")+'</div><p>10-min review observes the existing wallets. It never creates a challenge or changes balances.</p><p>Workspace contains the full layouts, Dual View and detailed chart controls.</p>')
}
function home(){
 let c=config8(),a=coin(0),q=quote(a),m=D.markets[a],z=D.desk[a]||{}
 document.body.dataset.theme=prefs.theme;
 document.body.style.setProperty("--reading",(prefs.reading||17)+"px");
 if(!$("stage")){
   homeSlot=null;
   $("nav").innerHTML=`<button onclick="homeMenu()">☰ Pages</button><button onclick="go(12)">Workspace</button><button onclick="go(4)">Settings</button><button onclick="go(1)">Bots</button><button onclick="go(5)">$10 Challenge</button><button onclick="go(13)">Combos</button><button onclick="go(8)">Signals</button>`
   $("main").innerHTML='<div id="stage">'+tile8("plot","BTC chart",'<div id="plotTools"><select aria-label="Chart style" onchange="homeSet(\'style\',this.value)">'+options(["BTC live","BTC 5s","BTC 15s","BTC 30s","UP 10s","DOWN 10s","UP ask","DOWN ask","Kalshi ¢","Candles","Hollow","OHLC","Line","Area","Heikin-Ashi"],c.style)+'</select><select aria-label="Interval" onchange="homeSet(\'g\',+this.value)">'+Object.entries(periods).map(([k,g])=>'<option value="'+g+'" '+(g===c.g?"selected":"")+'>'+k+'</option>').join("")+'</select></div><div id="chartFrame"><canvas id="canvas0"></canvas></div><div id="strip13"><small id="read0"></small><button onclick="go(8)" id="confidence13" title="Forecast confidence uncalibrated. Bar shows historical direction accuracy after ten outcomes. Open Signals for all four records."></button></div><button id="desk12" class="call12" onclick="go(8)"></button>')+tile8("prices","Round",'<div id="price8"></div>')+tile8("calls","Live trade prints",'<div id="tape12"></div>')+'</div>';
   $("foot").innerHTML=`<select id="scene12" aria-label="Desk arrangement" onchange="scene12(this.value)">${views12.map((v,i)=>'<option value="'+i+'" '+(i===(prefs.scene||0)?'selected':'')+'>'+v+'</option>').join("")}</select>${magnifiers()}<button onclick="gear=null;persist(deskKey(),null);$('main').innerHTML='';home()">Reset</button><button class="readBack" onclick="readDesk()">Read status</button><span id="lag8"></span>`
   $("stage").insertAdjacentHTML("beforeend",'<button aria-label="Resize panels" id="divider12" onpointerdown="split12(event)"></button>')
   homeArrange()
 }
 const marketView=["UP ask","DOWN ask","Kalshi ¢","BTC live","BTC 5s","BTC 15s","BTC 30s","UP 10s","DOWN 10s"].includes(c.style)
 const controls=$("plotTools").querySelectorAll("select")
 controls[1].hidden=marketView
 $("tile-plot").querySelector(".move8").textContent=c.style==="Kalshi ¢"?"⠿ UP midpoint":(c.style.endsWith(" ask")||c.style.endsWith(" 10s"))?"⠿ "+c.style:"⠿ BTC / USD"
 $("speak").textContent=voiceLabel();
 $("run").textContent="v1.3.1 · PAPER";
 $("health").textContent=assets.filter(x=>status(x)==="LIVE").length+"/1 · Health";
 $("stage").dataset.fresh=status("BTC");$("strip").innerHTML=bitcoinBar()
 if(document.querySelector(".zoom10").dataset.size!==String(prefs.mag??1))document.querySelector(".zoom10").outerHTML=magnifiers()
 let live=status(a)==="LIVE",delta=now()-m.spotTime<=5&&m.spot!=null&&live&&q.strike!=null?m.spot-q.strike:null
 $("price8").innerHTML='<div class="ticker8"><b>'+a+'</b><b id="count8"></b></div><div class="spot8" title="Coinbase spot reference, not the Kalshi settlement index">'+usd(now()-m.spotTime<=5?m.spot:null)+'</div><div class="targetRow">Strike '+usd(q?.strike)+' · <b class="'+tone(delta)+'">'+(delta>0?"+":"")+usd(delta)+'</b></div><div class="sides8"><strong class="up">UP '+(live?ct(q.s):"—")+'</strong><strong class="dn">DOWN '+(live?ct(1000-q.b):"—")+'</strong></div>'
 $("confidence13").innerHTML=confidence13()
 $("desk12").innerHTML=signal12();$("desk12").title=audioReport();tape12()
 homeClock();draw()
}
function homeClock(){
 if(!$("count8")||!D)return
 const a=coin(0),q=quote(a),m=D.markets[a]
 const end=q?.end||lastClose[a]||0
 if(q)lastClose[a]=end
 $("count8").textContent=end>now()?remaining({end}):"—";
 const age=now()-(q?.ts||0)+Math.max(0,q?.lag||0),spot=now()-(m.spotTime||0);
 $("lag8").textContent=(err?"OFFLINE":q?"Kalshi "+Math.max(0,age).toFixed(1)+"s":"No quote")+" · "+(spot>5?"Spot stale":"Spot "+Math.max(0,Math.floor(spot))+"s");
 $("lag8").className=err||age>3||spot>5?"gold":"muted"
}
setInterval(()=>{
 homeClock()
 if($("stage")&&D&&$("stage").dataset.fresh!==status("BTC"))home()
},250)
function publicListings(){
 const c=allCombos||D.combo||{},items=(c.all||[]).filter(x=>(x.title+" "+x.ticker+" "+x.legs.flat().join(" ")).toLowerCase().includes(comboText.toLowerCase()))
 let i=Math.max(0,Math.min(comboPageIndex,Math.ceil(items.length/10)-1))
 return '<h2>Kalshi combos · all categories</h2><p>Public listings · '+(c.at?stamp(c.at)+" UTC":"scanning")+' · '+(c.error?esc(c.error):items.length+' matches in '+c.checked+' sampled markets')+'</p><div class="bar"><input placeholder="Filter listings" value="'+esc(comboText)+'" onchange="comboText=this.value;comboPageIndex=0;render()"><button onclick="comboPageIndex='+Math.max(0,i-1)+';render()">Previous</button> Page '+(i+1)+' <button onclick="comboPageIndex='+(i+1)+';render()">Next</button></div><p>Research only. Listed quotes may be delayed. These watches never debit wallets.</p>'+[0,3].map(k=>'<article class="box">Thing '+(k+1)+' · '+(k?"earliest close":"highest volume")+' watch · '+esc(c.picks?.[k?1:0]?.title||"Waiting")+'</article>').join("")+items.slice(i*10,i*10+10).map(x=>'<article class="box line"><h3>'+esc(x.title)+'</h3>'+row("Closes UTC",stamp(x.end))+row("YES bid / ask",x.bid+" / "+x.ask+" USD")+row("Volume",esc(x.volume))+'<button onclick="inspect10('+c.all.indexOf(x)+')">Track '+x.legs.length+' legs</button><details><summary>'+x.legs.length+' legs · '+esc(x.ticker)+'</summary>'+x.legs.map(([t,d])=>row(esc(t),esc(d))).join("")+'</details></article>').join("")
}
let allCombos=null,loadingAll=false
async function loadCombos(){
 if(loadingAll||frozen)return
 loadingAll=true
 try{const res=await fetch("/combos");if(!res.ok)throw Error();allCombos=await res.json();if(page==="Combos"&&!document.activeElement.matches("input:focus"))render()}catch{toast("Listings unavailable")}finally{loadingAll=false}
}
function readDesk(){
 const a=coin(0),q=quote(a),s=D.desk[a]||{},x=D.deskLog.find(v=>v.a===a && !["FINAL","MAJOR"].includes(v.kind));
 if(status(a)!=="LIVE")return say(a+". Waiting for a fresh quote.",true)
 const report=x&&now()-x.ts<20?x.words.join(" "):s.position?"Tracking paper position.":"Watching. No new qualifying move.";
 say(a+". "+report+" Up ask "+ct(q.s).replace("¢"," cents")+". Down ask "+ct(1000-q.b).replace("¢"," cents")+". "+Math.max(0,Math.floor(q.end-now()))+" seconds left.",true)
}

// Coordinates are saved with the selected template. No market state is stored here.
function fitPieces(boxes,first){
 const placed={},order=[first,...Object.keys(boxes).filter(k=>k!==first)]
 const overlap=(a,b)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y
 for(const k of order){
  let r={...boxes[k]},best=Infinity,spot
  for(let y=0;y<=Math.max(48,r.y+16);y++)for(let x=0;x+r.w<=12;x++){
   let d=Math.abs(x-r.x)+2*Math.abs(y-r.y)
   if(d>=best)continue
   let test={...r,x,y}
   if(!Object.values(placed).some(b=>overlap(test,b))){best=d;spot=test}
  }
  if(!spot)spot={...r,x:0,y:Math.max(...Object.values(placed).map(b=>b.y+b.h))}
  placed[k]=spot
 }
 return placed
}
function puzzle(){
 if(!L.tiles){
  let boxes={}
  const preset=[
   {chart:[0,0,7,7],bots:[7,0,5,3],flow:[7,3,5,4]},
   {bots:[0,0,5,4],chart:[5,0,7,8],vitals:[0,4,5,4]},
   {chart:[0,0,12,6],flow:[0,6,6,4],bots:[6,6,6,4]}
  ][T]
  for(let [k,[x,y,w,h]] of Object.entries(preset))boxes[k]={x,y,w,h}
  let y=[7,8,10][T],x=0
  for(let k of L.order){
    if(k in boxes)continue
    if(x+4>12){y+=5;x=0}
    boxes[k]={x,y,w:4,h:5};x+=4
  }
  L.tiles=boxes
 }
 return L.tiles
}
function styleBox(r){return 'grid-column:'+(r.x+1)+' / span '+r.w+'!important;grid-row:'+(r.y+1)+' / span '+r.h+'!important'}
function dragPiece(e,k,size=false){
 if(e.button!==0||!e.isPrimary)return
 e.preventDefault();e.stopPropagation()
 const g=$('puzzle'),node=$('p-'+k),rect=g.getBoundingClientRect(),dx=(rect.width+8)/12,dy=64
 const start=puzzle(),r=start[k],ox=e.clientX,oy=e.clientY+scrollY
 const target=e.currentTarget
 target.setPointerCapture(e.pointerId);lock=true;g.classList.add('editing');node.classList.add('moving')
 let plan=null
 function move(v){
  let x=Math.round((v.clientX-ox)/dx),y=Math.round((v.clientY+scrollY-oy)/dy)
  let box=size?{...r,w:Math.max(3,Math.min(12-r.x,r.w+x)),h:Math.max(2,Math.min(18,r.h+y))}:
   {...r,x:Math.max(0,Math.min(12-r.w,r.x+x)),y:Math.max(0,r.y+y)}
  const boxes=Object.fromEntries(Object.entries(start).filter(([id])=>$('p-'+id)))
  plan={...start,...fitPieces({...boxes,[k]:box},k)}
  for(let id in plan){let n=$('p-'+id);if(n)n.style.cssText=styleBox(plan[id])}
  requestAnimationFrame(draw)
 }
 function end(v){
  target.onpointerup=target.onpointermove=target.onpointercancel=target.onlostpointercapture=null
  lock=false
  if(v.type==='pointerup'&&plan)tweak(()=>L.tiles=plan)
  else render()
 }
 target.onpointermove=move;target.onpointerup=target.onpointercancel=target.onlostpointercapture=end
}
function piecesMenu(){
 modal("Choose your panels",'<p>Drag the title to move. Pull the corner to resize. Neighbors make room. Changes save with the selected template when Auto Save is on.</p><div class="more8">'+L.order.map(k=>'<button onclick="pieceToggle(\''+k+'\')">'+(L.hidden.includes(k)?'+ Add ':'− Remove ')+panels[k]+'</button>').join('')+'</div><button onclick="closeModal();tweak(()=>{L.tiles=null;L.hidden=[];L.fold=[]});">Reset grid</button>')
}
function pieceToggle(k){
 tweak(()=>{
  if(L.hidden.includes(k)){
   L.hidden=L.hidden.filter(x=>x!==k)
   let a=puzzle(),shown=Object.fromEntries(Object.entries(a).filter(([id])=>!L.hidden.includes(id)))
   L.tiles={...a,...fitPieces({...shown,[k]:{...a[k],x:0,y:0}},k)}
  }else L.hidden.push(k)
 })
 piecesMenu()
}
function magnify(n){
 prefs.mag=n; prefs.reading=[17,20,23][n];save();render()
}
function magnifiers(){
 return '<div class="zoom10" data-size="'+(prefs.mag??1)+'">'+[0,1,2].map(n=>'<button title="Text '+[17,20,23][n]+' px" class="'+((prefs.mag??1)===n?'on':'')+'" onclick="magnify('+n+')">A'+['','+','++'][n]+'</button>').join('')+'</div>'
}
let listings=false
function comboPage(){
 let toggle='<button onclick="listings=!listings;picked10=null;if(listings)loadCombos();render()">'+(listings?'← Paper positions':'Browse public listings →')+'</button>'
 if(listings&&picked10)return toggle+'<button onclick="picked10=null;render()">Back to listings</button><h2>'+esc(picked10.title)+'</h2><p>Public listing · no position. Each bar shows a bid in cents. Only official final results get a check mark.</p>'+legs10(picked10.legs)
 if(listings)return toggle+publicListings()
 return '<div class="bar"><h2>Combo positions · paper</h2>'+toggle+'</div><div class="pair">'+[0,3].map(i=>{
 let w=D.wallets[i],p=w.position?.a==="COMBO"?w.position:null
 return '<article class="box"><h2>'+esc(w.name)+'</h2>'+wl13(w)+row('Available',money(w.available))+row('Committed',money(w.committed))+(p?
 '<h3>Open · '+esc(p.ticker)+'</h3>'+legs10(p.legs)+ticket(w):
 '<h3>No open combo</h3><p>New multi-market entries paused during Bitcoin-only research.</p><button disabled>No cash out available</button>'+(w.study&&!w.study.done?'<h3>Prior study · no position</h3>'+ticket(w):''))+'</article>'
 }).join('')+'</div>'
}
let greeted=false,voiceHealth='',voiceAt=0
function voiceLabel(){
 return !armed?'Unmute':audio?.state==='running'?'Mute voice':'Sound pending'
}
function beginSound(){
 if(frozen||!armed)return
 try{
  audio??=new AudioContext()
  if(audio.state==='running'&&greeted)return
  audio.resume().then(()=>{
   if(!armed||greeted||audio.state!=='running')return
   greeted=true;$('speak').textContent=voiceLabel()
   speakCalls([{words:['WELCOME']}]).then(()=>{drainSpeech();announceFeed()})
  }).catch(()=>toast("Browser blocked audio"))
 }catch{toast("Check browser audio support")}
}
let lastOutage13=-Infinity,feedCandidate="",feedSince=0,lastSpeech="",lastSpeechTime=0
function announceFeed(){
 if(!D||!armed||!greeted||audio?.state!=='running')return
 let st=status("BTC"),live=st==="LIVE",gap=["THIN","NEW ROUND","BETWEEN ROUNDS"].includes(st)
 let key=live?"ONLINE":gap?"BOOK":voiceHealth?"PAUSED":"WAITING"
 if(!live&&voiceHealth==="WAITING"&&!gap)key="WAITING"
 let t=Date.now()
 if(key!==feedCandidate){feedCandidate=key;feedSince=t}
 if(key===voiceHealth)return
 if(voiceHealth&&(t-feedSince<(live?3000:6500)||t-voiceAt<12000))return
 if(!live&&["PAUSED","BOOK"].includes(voiceHealth))return
 voiceHealth=key;voiceAt=t
 if(!live&&key!=="WAITING"){
   if(t-lastOutage13<180000)return
   lastOutage13=t
 }
 if(t-lastSpeechTime>5000&&!speech12.length&&voiceEnd<=audio.currentTime+.1)speakCalls([{words:[key]}])
}
function signal12(){
 const z=D.desk?.BTC||{},r=D.deskLog?.find(x=>x.a==="BTC"&&x.words?.length)
 const fresh=status("BTC")==="LIVE",age=r?now()-r.ts:Infinity
 const recent=r&&age>=-1&&age<20&&(fresh||["EXIT","SETTLED","CAUTION","WARNING","REVERSAL"].includes(r.kind))
 const label=recent
  ?r.kind==="HOLD"?"Holding "+(r.words.at(-1)||"") +" paper position":["BUY","EXIT","SETTLED"].includes(r.kind)?"Paper "+r.words.slice(1).join(" "):r.words.slice(1).join(" ")
  :!fresh?status("BTC"):z.position?"Holding "+(z.position.side?"DOWN":"UP")+" paper position":"Watching"
 const gain=fresh&&z.mark!=null?"Exit "+money(z.mark):"Closed "+money(z.net||0)
 const tone12=label.includes("LOSS")||label.includes("DOWN")?"dn":label.includes("UP")||label.includes("PROFIT")?"up":""
 return '<span>Desk · paper<br>'+wl13(z,true)+'</span><strong class="'+tone12+'">'+esc(label)+'</strong><span>'+gain+'</span>'
}
function deskWidget(){
 const z=D.desk?.BTC||{}
 return '<button class="call12" onclick="go(8)">'+signal12()+'</button><p>'+esc(z.reason||"Watching for a qualifying move")+'</p><small>'+esc(audioReport())+'</small>'+journal()
}
function startup(){
 if(frozen)return
 prefs.voice=armed=true
 document.addEventListener('pointerdown',beginSound,true)
 document.addEventListener('keydown',beginSound,true)
 document.addEventListener('click',beginSound,true)
 beginSound()
 setInterval(announceFeed,1000)
 setInterval(drainSpeech,500)
 document.addEventListener("visibilitychange",()=>{if(!document.hidden){beginSound();drainSpeech()}})
}

function bitcoinBar(){
 let m=D.markets.BTC,q=quote('BTC'),ok=status('BTC')==='LIVE'
 const call=D.deskLog?.find(x=>x.a==="BTC"&&now()-x.ts<20&&x.words)
 const info=call&&ok?call.words.slice(1).join(" "):"15 min"
 return '<div class="btc10"><strong>Bitcoin</strong><span>'+esc(info)+'</span><b>Kalshi '+badge("BTC")+'</b>'+'<span>Asks '+(ok?'UP '+ct(q.s)+' · DOWN '+ct(1000-q.b):'· '+status("BTC"))+'</span><span>Coinbase '+esc(m.source||"")+' '+(now()-m.spotTime<=5?usd(m.spot):'· STALE')+'</span></div>'
}
let picked10=null,lastLegCheck=0
function legs10(legs){
 return legs.map(([k,d],i)=>{
   const v=D.legData?.[k],hit=v?.result?v.result===d:null
   const price=v&&now()-v.at<=12&&now()<v.end&&!err?v[d]:null
   const done=hit!==null,bar=done?(hit?100:0):price
   let label=done?(hit?'✓ Won':'✕ Lost'):price!=null?price+'¢ bid':v&&now()>=v.end?'Awaiting result':'No fresh bid'
   return '<article class="leg10"><div class="row"><b>Leg '+(i+1)+' · '+esc(d.toUpperCase())+'</b><strong class="'+(done?hit?'up':'dn':'gold')+'">'+label+'</strong></div>'+esc(v?.title||k)+(bar!=null?'<div class="meter10"><i style="width:'+bar+'%"></i></div>':'')+'<small>'+esc(k)+' · '+(done?'Finalized':price!=null?'Quote age '+Math.max(0,Math.floor(now()-v.at))+'s':'Unresolved')+'</small></article>'
 }).join('')
}
async function refreshLegs(){
 if(page!=='Combos'||!listings||!picked10||frozen||Date.now()-lastLegCheck<18000)return
 lastLegCheck=Date.now()
 try{let r=await fetch('/legs?ticker='+encodeURIComponent(picked10.ticker));if(!r.ok)throw Error()}catch{toast('Listing unavailable · refresh the list')}
}
setInterval(refreshLegs,3000)
function inspect10(i){
 picked10=(allCombos||D.combo).all[i];lastLegCheck=0;refreshLegs();render()
}
let pulse10=null,points10=[],pulseTicker=''
function acceptPulse(r){
 if(pulse10&&pulse10.now>=r.now)return
 pulse10=r
 const q=r.quote
 if(q){
   if(pulseTicker!==q.ticker){points10=[];pulseTicker=q.ticker}
   if(!points10.length||points10.at(-1)[0]<q.ts)points10.push([q.ts,q.b,q.s])
   if(points10.length>1500)points10.shift()
 }
}
async function quotes10(){
 try{
   if(!document.hidden&&D){
    const r=await fetch('/pulse',{cache:'no-store',signal:AbortSignal.timeout(1500)})
    if(!r.ok)throw Error()
    const next=await r.json(),prior=pulse10
    acceptPulse(next)
    if(page==='Terminal'&&(!prior||prior.quote?.ts!==next.quote?.ts||prior.error!==next.error))home()
   }
 }catch{if(pulse10&&D&&now()-pulse10.now>2)pulse10={now:now(),quote:null,error:'Connection interrupted'}}
 if(!frozen)setTimeout(quotes10,350)
}
if(!window.CAPTURE)setTimeout(quotes10,400)
function split12(e){
 if(e.button!==0)return
 e.preventDefault()
 const btn=e.currentTarget,stage=$('stage'),r=stage.getBoundingClientRect()
 btn.setPointerCapture(e.pointerId)
 btn.onpointermove=v=>{
  const pct=(v.clientX-r.x)/r.width*100
  if(prefs.scene===1)gear.high=Math.max(34,Math.min(60,100*(v.clientY-r.y)/r.height))
  else gear.width=Math.round(Math.max(43,Math.min(66,prefs.scene===2?100-pct:pct)))
  homeArrange()
 }
 btn.onpointerup=btn.onpointercancel=()=>{btn.onpointermove=null;persist(deskKey(),gear)}
}
function tape12(){
 let root=$("tape12")
 if(!root)return
 const m=D.markets.BTC,q=quote("BTC"),fresh=status("BTC")==="LIVE"
 const trades=m.prints.filter(v=>q&&v.ticker===q.ticker&&now()-v.ts<=60)
 const n=Math.max(0,Math.floor((root.clientHeight-33)/34))
 if(!trades.length||!fresh||!n){
  root.innerHTML='<div class="empty12">'+esc(!fresh?'Waiting for a fresh BTC contract':m.errors.tape||(!n?'Enlarge for trades':'Waiting for public trades'))+'</div>'
  return
 }
 const header='<div class="trade12"><span>UP book</span><span>Price</span><span>Qty</span><span>Age</span></div>'
 let rows=trades.slice(0,n),key=rows.map(v=>v.id+Math.floor(now()-v.ts)).join()
 if(root.dataset.key===key&&root.querySelector('.trade12'))return
 root.dataset.key=key
 root.innerHTML=header+rows.map((v,i)=>{
   const sale=v.side===1,px=sale?1000-v.p:v.p
   return '<button class="trade12" title="Public taker exposure in UP terms. Open for original side and cost."><b class="'+(sale?'dn':'up')+'">'+(sale?'▼ Sell':'▲ Buy')+'</b><b>'+ct(px)+'</b><span>'+v.q.toLocaleString("en-US",{maximumFractionDigits:2})+'</span><small>'+Math.max(0,Math.floor(now()-v.ts))+'s</small></button>'
 }).join('')
 root.querySelectorAll('button').forEach((b,i)=>b.onclick=()=>{
  const v=rows[i]
  modal('Kalshi · observed execution',row('Taker exposure',v.side?'DOWN':'UP')+row('Price',ct(v.p))+row('Quantity',v.q)+row('Taker stake',usd(v.p*v.q/1000))+row('Contract',esc(v.ticker))+'<p>Shown in UP terms. Buying DOWN at 40¢ is equivalent to selling UP at 60¢. Each print has both a buyer and a seller. No account identity or opening vs closing action is inferred.</p>')
 })
}

function wl13(z,short=false){
 const wins=z.wins||0,n=z.trades??z.n??0,loss=z.losses??(n?null:0)
 const even=loss===null?"—":n-wins-loss
 const summary=!n?"No closes":loss===null?"History incomplete":loss>wins?"More losses":wins>loss?"More wins":"Tied"
 const pnl=z.pnl??z.net??0
 return '<b class="up">W '+wins+'</b> · <b class="dn">L '+(loss??"—")+'</b> · BE '+even+(short?'':'<p>'+summary+' · Net '+money(pnl)+'</p>')
}
function confidence13(){
 const last=D.deskLog?.find(r=>r.a==="BTC"&&["BUY","SCOUT"].includes(r.kind))
 const label=last?last.words.slice(1).join(" "):"BUY UP"
 const [w,n]=D.directions?.[label]||[0,0]
 const pct=n>=10?Math.round(100*w/n):null
 const name=(last?"Last ":"")+label
 return '<b>Confidence —</b><i style="--fill13:'+(pct??0)+'%"></i><span>'+esc(name)+' · '+(pct===null?n+'/10 samples':pct+'% past · '+w+'/'+n)+'</span>'
}
