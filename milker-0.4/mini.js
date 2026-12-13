"use strict";
const $=id=>document.getElementById(id),app=window.Telegram?.WebApp;
let a="BTC",view="Market",side="UP",data,received=0,busy=false,failed=false;
const esc=x=>String(x??"—").replace(/[&<>"']/g,c=>"&#"+c.charCodeAt(0)+";");
const money=x=>x==null?"—":(x<0?"−":"")+"$"+(Math.abs(x)/100).toFixed(2);
const price=x=>x==null?"—":"$"+x.toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:5});
const row=(k,v)=>'<div class="row"><small>'+esc(k)+'</small><strong>'+esc(v)+'</strong></div>';
const time=t=>new Date(1000*t).toISOString().slice(11,19);
function buttons(id,labels,sel,on){
 $(id).replaceChildren(...labels.map(x=>{
  let b=document.createElement("button");b.textContent=x;b.className=x===sel?"on":"";b.onclick=()=>{on(x);render()};return b
 }))
}
function current(){return data.now+(performance.now()-received)/1000}
function good(q){return !failed&&q.live&&current()<q.end&&current()-q.quoteTime<=10}
function plot(q){
 let c=$("chart"),ctx=c.getContext("2d"),pts=q.ticks.map(v=>v[1]);
 if(pts.length<2||!q.spot){ctx.fillStyle="#aec1d5";ctx.font="22px system-ui";ctx.fillText("Waiting for spot ticks",20,120);return}
 let lo=Math.min(...pts),hi=Math.max(...pts);
 ctx.beginPath();pts.forEach((p,i)=>ctx.lineTo(8+i*564/(pts.length-1),212-180*(p-lo)/(hi-lo||1)));
 ctx.strokeStyle=pts.at(-1)>=pts[0]?"#52e6aa":"#ff8995";ctx.lineWidth=4;ctx.stroke()
}
function render(){
 buttons("coins",Object.keys(data?.markets||{BTC:{}}),a,x=>{a=x;view="Market"});
 buttons("tabs",["Market","Signals","Bots","Challenge","Positions","Results","Brain","Health","Alerts"],view,x=>view=x);
 if(!data)return;
 const w=data.wallets,m=data.markets,q=m[a],active=good(q),wrap=x=>"<article>"+x+"</article>";
 let html="";
 if(view==="Market"){
  html=wrap('<div class="row"><b>'+a+' / USD</b><b id="time">—</b></div><div class="value">'+price(q.spot)+'</div><small>Coinbase · recent spot ticks</small><canvas width="580" height="230" id="chart"></canvas>'+row("Kalshi target",active?price(q.strike):"—")+row("Indicative gap",active&&q.gap!=null?(q.gap>0?"+":"")+price(q.gap):"—")+'<hr><div class="row"><button id="up" class="up">UP '+(active?q.up+"¢":"—")+'</button><button id="down" class="dn">DOWN '+(active?q.down+"¢":"—")+'</button></div>'+row(side+" ask · inspect only",active?(side==="UP"?q.up:q.down)+"¢":"Waiting for quote")+row("Desk exit net",active?money(q.mark):"—")+row("Closed net",money(q.net)));
 }else if(view==="Signals"||view==="Alerts"){
  html=(view==="Signals"?data.calls:data.alerts).map(x=>wrap("<small>"+time(x.ts)+" UTC</small><h3>"+esc(x.a)+" · "+esc(x.kind)+"</h3>"+esc(x.text))).join("")||wrap("No recorded events yet.");
 }else if(view==="Challenge"){
  const x=w[4];html=wrap("<h3>$10 Challenge</h3>"+row("Stage",x.mode)+row("Entry volume",money(x.volume)+" / $25")+row("Cash",money(x.available))+row("Saved",money(x.reserved))+row("Simulated credit",money(x.credit))+row("Run net",money(x.pnl)));
 }else if(view==="Brain"||view==="Health"){
  html=wrap(Object.entries(m).map(([k,x])=>row(k,view==="Health"?(good(x)?"Fresh · "+time(x.quoteTime):"Waiting / stale"):x.wins+" positive / "+x.n+" closed")).join("")+(view==="Brain"?"Confidence uncalibrated. Results describe closed paper units.":""));
 }else{
  html=w.filter((x,i)=>view!=="Bots"||i<4).map(x=>wrap("<h3>"+esc(x.name)+"</h3>"+row("Mode",x.mode)+row("Position",x.position||"Flat")+row("Net",money(x.pnl))+row("Available",money(x.available))+x.legs.map(l=>row(l.a+(l.side?" DOWN":" UP"),l.hit==null?"Watching":l.hit?"Correct":"Missed")).join(""))).join("")
 }
 $("main").innerHTML=html;
 if(view==="Market"){
  plot(q);$("up").onclick=()=>{side="UP";render()};$("down").onclick=()=>{side="DOWN";render()};tick()
 }
}
function tick(){
 if(!data||!$("time"))return;
 const q=data.markets[a],n=Math.max(0,Math.floor(q.end-current()));
 $("time").textContent=good(q)?Math.floor(n/60)+":"+String(n%60).padStart(2,"0"):"STALE / WAIT"
}
async function refresh(){
 if(busy)return;
 if(!app?.initData){$("sync").textContent="Open Milker from your paired Telegram private chat.";return}
 busy=true;
 try{
  let r=await fetch("/snapshot",{method:"POST",body:app.initData,cache:"no-store",signal:AbortSignal.timeout(6000)});
  if(r.status===403)throw Error("Access expired or denied. Reopen from your paired Telegram chat.");
  if(!r.ok)throw Error("Offline. Retrying.");
  data=await r.json();received=performance.now();failed=false;
  $("sync").className="";$("sync").textContent="Updated "+time(data.now)+" UTC · "+data.run;render()
 }catch(e){failed=true;data=null;$("main").replaceChildren();$("sync").className="bad";$("sync").textContent=e.message}
 finally{busy=false}
}
app?.ready();app?.expand();$("refresh").onclick=refresh;
setInterval(()=>{if(!document.hidden)refresh()},5000);setInterval(tick,500);
document.addEventListener("visibilitychange",()=>{if(!document.hidden)refresh()});refresh()
