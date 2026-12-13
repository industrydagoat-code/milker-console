const defaults = {
  g: 60,
  style: "Candles",
  height: 315,
  zoom: 82,
  body: 68,
  wick: 1,
  outline: 0,
  grid: true,
  vol: true,
  ema: true,
  sma: false,
  bands: true,
  vwap: true,
  strike: true,
  custom: false,
  bg: "#071321",
  green: "#13dd87",
  red: "#ff3636",
};
const periods = { "1m": 60, "5m": 300, "15m": 900, "1h": 3600, Ticks: 0 };
function transform(bars) {
  let prev;
  return bars.map(([t, l, h, o, c, v]) => {
    const close = (l + h + o + c) / 4,
      open = prev ? (prev[3] + prev[4]) / 2 : (o + c) / 2;
    return (prev = [t, Math.min(l, open), Math.max(h, open), open, close, v]);
  });
}
function indicators(bars) {
  let ema = 0,
    volume = 0,
    cost = 0;
  return bars.map(([t, l, h, o, c, v], i) => {
    let last = (n) =>
        bars.slice(Math.max(0, i - n + 1), i + 1).map((b) => b[4]),
      avg = (a) => a.reduce((x, y) => x + y, 0) / a.length;
    let mean = avg(last(20)),
      dev = Math.sqrt(avg(last(20).map((x) => (x - mean) ** 2)));
    ema = i ? ema + (2 * (c - ema)) / 21 : c;
    if (v) {
      volume += v;
      cost += (v * (l + h + c)) / 3;
    }
    return {
      ema: i >= 19 ? ema : null,
      sma: i >= 49 ? avg(last(50)) : null,
      vwap: volume ? cost / volume : null,
      upper: i >= 19 ? mean + 2 * dev : null,
      lower: i >= 19 ? mean - 2 * dev : null,
    };
  });
}
let cross = null;
function chart(j) {
  let el = $("canvas" + j);
  if (!el) return;
  let a = coin(j),
    cfg = page==="Terminal"?homeStyle():settings(j),
    z = D.markets[a],
    g = cfg.g;
  let raw = g
    ? z.bars[g] || []
    : z.ticks.map(([t, p]) => [t, p, p, p, p, null]);
  const sampled=/^(UP|DOWN|BTC) (5|10|15|30)s$/.test(cfg.style)
  const contract=["UP ask","DOWN ask","Kalshi ¢","UP 10s","DOWN 10s"].includes(cfg.style),metric=cfg.style==="Kalshi ¢"?"UP midpoint":cfg.style.replace(" 10s"," ask")
  if(contract){
    g=0
    raw=(points10.length?points10:D.trails[a]).filter(r=>!contract||r[0]<=now()&&now()<Math.floor(r[0]/900)*900+900).map(([t,b,s])=>[t,...Array(4).fill(metric==="UP ask"?s/10:metric==="DOWN ask"?(1000-b)/10:(b+s)/20),null])
  }else if(cfg.style==="Pulse"||cfg.style==="BTC live"||sampled){
    g=0;raw=z.ticks.map(([t,p])=>[t,p,p,p,p,null])
  }
  if(cfg.style==="BTC live"){
    const first=raw.at(0)?.[0]??now()
    let closes=(z.bars[60]||[]).filter(b=>b[0]+60<first&&b[0]+60>now()-900)
    raw=closes.map(b=>[b[0]+60,b[4],b[4],b[4],b[4],null]).concat(raw)
  }
  if(sampled){
    g=parseInt(cfg.style.split(" ")[1])
    raw=sampleBars(raw,g)
  }
  if(!contract&&!raw.length && page==="Terminal" && z.ticks.length){
    g=0;raw=z.ticks.map(([t,p])=>[t,p,p,p,p,null]);
  }
  let ha = cfg.style === "Heikin-Ashi" && g,
    arr = ha ? transform(raw) : raw;
  let bars = arr.slice(-cfg.zoom),
    studies = indicators(raw).slice(-cfg.zoom);
  let W = el.clientWidth,
    H = el.clientHeight,
    dpr = Math.min(2, devicePixelRatio || 1);
  if(W<96||H<58)return;
  if(el.width!==Math.round(W*dpr))el.width=Math.round(W*dpr)
  if(el.height!==Math.round(H*dpr))el.height=Math.round(H*dpr)
  let ctx = el.getContext("2d");
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);
  let ink = css("--muted"),
    up = cfg.custom ? cfg.green : css("--up"),
    dn = cfg.custom ? cfg.red : css("--dn"),
    ac = css("--ac");
  if (cfg.custom) {
    ctx.fillStyle = cfg.bg;
    ctx.fillRect(0, 0, W, H);
  }
  function text(s, x, y, color = ink) {
    ctx.fillStyle = color;
    ctx.font = (prefs.mag===2?15:prefs.mag===0?12:13)+"px monospace";
    ctx.fillText(s, x, y);
  }
  if (!bars.length) {
    $( "read"+j ).textContent=contract?"Kalshi · "+metric:"Coinbase · BTC/USD";text("Awaiting " + (contract?"Kalshi quotes for ":"")+a + " · " + (g ? "exchange bars" : "ticks"), 10, H / 2);
    return;
  }
  let strike = contract||status(a)!=="LIVE"?null:quote(a)?.strike,
    lo = Math.min(...bars.map((b) => b[1])),
    hi = Math.max(...bars.map((b) => b[2]));
  if(cfg.style==="BTC live"&&strike&&(strike>hi+Math.max(3,hi-lo)||strike<lo-Math.max(3,hi-lo)))strike=null
  if (cfg.strike && strike) {
    lo = Math.min(lo, strike);
    hi = Math.max(hi, strike);
  }
  let pad = (hi - lo) * 0.08 || hi * 0.0005;
  lo -= pad;
  hi += pad;
  let width = W - (prefs.mag===2?90:80),
    floor = H - (cfg.vol && g ? 58 : 24),
    timeMin = bars[0][0],
    duration = bars.at(-1)[0] - timeMin || 1;
  let dx = width / Math.max(g?8:1, g ? 1 + duration / g : bars.length);
  let X = (i) =>
      g
        ? dx * ((bars[i][0] - timeMin) / g + 0.5)
        : dx / 2 + ((width - dx) * (bars[i][0] - timeMin)) / duration,
    Y = (p) => 8 + ((floor - 8) * (hi - p)) / (hi - lo);
  function line(x, y, u, v, col, w = 1) {
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(u, v);
    ctx.strokeStyle = col;
    ctx.lineWidth = w;
    ctx.stroke();
  }
  let fmt = (p) => contract?p.toFixed(2)+"¢":p.toFixed(a === "XRP" ? 5 : 2);
  for (let i = 0; i <= 5; i++) {
    let p = lo + (i * (hi - lo)) / 5,
      y = Y(p);
    if (cfg.grid) line(0, y, width, y, css("--line"));
    text(fmt(p), width + 5, y + 4);
  }
  let lastTickX=-100
  for (
    let i = 0;
    i < bars.length;
    i += Math.max(1, Math.ceil(bars.length / Math.max(2, width / 85)))
  ) {
    if(X(i)-lastTickX<82)continue;lastTickX=X(i)
    if (cfg.grid) line(X(i), 0, X(i), H - 18, css("--line"));
    text(clock(bars[i][0]).slice(0, g ? 5 : 8), Math.max(0, X(i) - 14), H - 4);
  }
  function path(fn, col, fill = false) {
    ctx.beginPath();
    let start = true;
    bars.forEach((b, i) => {
      let p = fn(b, i);
      if (p == null) return;
      if (start || (cfg.style==="BTC live"&&i&&b[0]-bars[i-1][0]>65) || (contract&&i&&b[0]-bars[i-1][0]>3) || (g && i && b[0] - bars[i - 1][0] > g))
        ctx.moveTo(X(i), Y(p));
      else ctx.lineTo(X(i), Y(p));
      start = false;
    });
    ctx.strokeStyle = col;
    ctx.lineWidth = fill?2.7:1.8;
    ctx.stroke();
    if (fill && !contract && !bars.some((b,i)=>cfg.style==="BTC live"&&i&&b[0]-bars[i-1][0]>65) && !bars.some((b,i)=>g&&i&&b[0]-bars[i-1][0]>g)) {
      ctx.lineTo(X(bars.length - 1), floor);
      ctx.lineTo(X(0), floor);
      let grad = ctx.createLinearGradient(0, 0, 0, floor);
      grad.addColorStop(0, col + "70");
      grad.addColorStop(1, col + "04");
      ctx.fillStyle = grad;
      ctx.fill();
    }
  }
  if (g)
    for (const [k, c] of Object.entries({
      ema: "#5996ff",
      sma: "#b884fc",
      upper: "#238ca9",
      lower: "#238ca9",
      vwap: "#edaf3b",
    })) {
      if (cfg[k] || (["upper", "lower"].includes(k) && cfg.bands))
        path((b, i) => studies[i][k], c);
    }
  let maxV = Math.max(1, ...bars.map((b) => b[5] || 0)),
    linear = !g || ["Line", "Area"].includes(cfg.style);
  bars.forEach(([t, l, h, o, c, v], i) => {
    let x = X(i),
      col = c >= o ? up : dn,
      w = Math.max(1, (dx * cfg.body) / 100),
      y = Math.min(Y(o), Y(c)),
      height = Math.max(1, Math.abs(Y(o) - Y(c)));
    if (cfg.vol && g && v) {
      ctx.fillStyle = col + "88";
      ctx.fillRect(x - w / 2, H - 19, w, (-34 * v) / maxV);
    }
    if (linear) return;
    if(sampled){
      line(x,Y(h),x,Y(l),col,2)
      ctx.fillStyle=col
      let bodyWidth=Math.max(2,Math.min(34,w))
      ctx.fillRect(x-bodyWidth/2,y,bodyWidth,Math.max(height,2))
      if(i===bars.length-1&&t+g>now()){
        ctx.strokeStyle=ink;ctx.lineWidth=1;ctx.strokeRect(x-bodyWidth/2-2,y-2,bodyWidth+4,height+4)
      }
      return
    }
    line(x, Y(h), x, Y(l), col, cfg.wick);
    if (cfg.style === "OHLC") {
      line(x - w / 2, Y(o), x, Y(o), col);
      line(x, Y(c), x + w / 2, Y(c), col);
      return;
    }
    ctx.fillStyle = col;
    ctx.strokeStyle = col;
    if (cfg.style === "Hollow" && c >= o)
      ctx.strokeRect(x - w / 2, y, w, height);
    else if(ctx.roundRect){ctx.beginPath();ctx.roundRect(x-w/2,y,w,height,Math.min(3,w/3,height/3));ctx.fill()}else ctx.fillRect(x-w/2,y,w,height);
    if (cfg.outline) {
      ctx.strokeStyle = ink;
      ctx.lineWidth = cfg.outline;
      ctx.strokeRect(x - w / 2, y, w, height);
    }
  });
  if (linear) path((b) => b[4], ac, cfg.style === "Area" || !g);
  if (cfg.strike && strike) {
    ctx.setLineDash([4, 4]);
    line(0, Y(strike), width, Y(strike), css("--gold"));
    ctx.setLineDash([]);
    text("Target " + fmt(strike), 4, Y(strike) - 4, css("--gold"));
  }
  let idx = bars.length - 1;
  if (
    cross &&
    (L.sync || cross.j === j) &&
    cross.t >= timeMin &&
    cross.t <= bars.at(-1)[0] + g
  ) {
    idx = bars.reduce(
      (best, b, i) =>
        Math.abs(b[0] - cross.t) < Math.abs(bars[best][0] - cross.t) ? i : best,
      0,
    );
    line(X(idx), 0, X(idx), H - 18, ink);
    line(0, Y(bars[idx][4]), width, Y(bars[idx][4]), ink);
  }
  let [t, l, h, o, c, v] = bars[idx],
    partial = t + g > now();
  $("read" + j).textContent =
    (sampled?metric+" · ":"")+clock(t) +
    " " +
    (ha ? "HA · " : "") +
    (g
      ? "O " +
        fmt(o) +
        " H " +
        fmt(h) +
        " L " +
        fmt(l) +
        " C " +
        fmt(c) +
        (v == null ? "" : " V "+v.toFixed(3)) +
        (partial ? " · forming" : "")
      : (contract?"Kalshi · "+metric+" ":"Coinbase · $") + fmt(c));
  if(!contract&&(!z.spotTime||now()-z.spotTime>5))$("read"+j).textContent="Last observed · "+$("read"+j).textContent
  if(contract&&status(a)!=="LIVE")$("read"+j).textContent="Last observed · "+$("read"+j).textContent
  if(!contract&&g&&t+g<now()&&!cross)$("read"+j).textContent="Last bar · "+$("read"+j).textContent
  if (!cross) {
    let p = bars.at(-1)[4];
    const x=X(bars.length-1),y=Y(p)
    ctx.setLineDash([4,5]);line(0,y,width,y,ac);ctx.setLineDash([])
    ctx.beginPath();ctx.arc(x,y,5,0,Math.PI*2);ctx.fillStyle=ac;ctx.fill()
    ctx.fillStyle = ac;
    ctx.fillRect(width, Y(p) - 9, W-width, 17);
    text(fmt(p), width + 3, Y(p) + 3, css("--bg"));
  }
  el.onpointermove = (e) => {
    let x = e.clientX - el.getBoundingClientRect().left;
    let k = bars.reduce(
      (best, b, i) => (Math.abs(X(i) - x) < Math.abs(X(best) - x) ? i : best),
      0,
    );
    cross = { j, t: bars[k][0] };
    draw();
  };
  el.onpointerleave = () => {
    cross = null;
    draw();
  };
}
function draw() {
  if ((page === "Terminal"||page==="Workspace") && D) {
    chart(0);
    if (page==="Workspace"&&L.dual) chart(1);
  }
}
window.addEventListener("resize", draw);
document.addEventListener("fullscreenchange", draw);

function sampleBars(raw,seconds){
 const bins=[]
 for(const [t,,,,price] of raw){
   let start=Math.floor(t/seconds)*seconds, b=bins.at(-1)
   if(!b||b[0]!==start)bins.push([start,price,price,price,price,null])
   else{b[1]=Math.min(b[1],price);b[2]=Math.max(b[2],price);b[4]=price}
 }
 return bins
}
