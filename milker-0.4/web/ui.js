"use strict";
const $ = (id) => document.getElementById(id),
  css = (k) => getComputedStyle(document.body).getPropertyValue(k).trim();
const assets = ["BTC"],
  colors = ["#ff9a28", "#a1aebf", "#8990ff", "#b277ff"],
  logos = ["₿", "X", "◆", "≋"];
const pages = [
    "Terminal",
    "Bots",
    "Brain & Intelligence",
    "Alerts",
    "Settings", "$10 Challenge", "Opportunities", "Risk Radar", "Signals v3", "Performance", "Research", "10-min review", "Workspace", "Combos",
  ],
  templates = ["Milker Classic", "Milker Command Center", "Milker Fusion"],
  themes = ["Dark", "Light", "Quantum", "Milker X"];
const panels = {
  changes: "Confidence evidence",
  vitals: "Market vitals",
  chart: "BTC · USD",
  flow: "Live trade prints",
  alerts: "Bitcoin alerts",
  radar: "Market radar",
  bots: "Live Desk · callouts",
  brain: "Shared Brain",
  risk: "Risk monitor",
  levels: "Key levels",
  watch: "Whale watch",
};
const layouts = [
  {
    vitals: 3,
    chart: 6,
    flow: 3,
    alerts: 4,
    watch: 3,
    brain: 3,
    risk: 2,
    radar: 3,
    bots: 3,
    levels: 3,
    changes: 3,
  },
  {
    alerts: 4,
    radar: 4,
    bots: 4,
    brain: 3,
    chart: 6,
    vitals: 3,
    watch: 3,
    flow: 4,
    levels: 3,
    risk: 2,
    changes: 3,
  },
  {
    radar: 4,
    chart: 8,
    vitals: 3,
    flow: 3,
    bots: 3,
    alerts: 3,
    risk: 3,
    brain: 3,
    levels: 3,
    watch: 3,
    changes: 3,
  },
];
let D,
  err = "",
  received = 0,
  page = "Terminal",
  undo = [],
  timer,
  records = [],
  recordRun = "",
  requesting = false,
  noticeTS = 0,
  alertAsset = "",
  level = 1,
  filters = { bot: "", asset: "", action: "", days: "" },
  story = 0,
  lock = false;
let frozen = !!window.CAPTURE;
let key =
  "milker.04." +
  (innerWidth < 700 ? "mobile" : innerWidth <= 1050 ? "tablet" : "desktop");
function read(k) {
  try {
    return JSON.parse(localStorage.getItem(key + k));
  } catch {
    return null;
  }
}
function persist(k, v) {
  try {
    localStorage.setItem(key + k, JSON.stringify(v));
  } catch {
    toast("Storage unavailable");
  }
}
let armed=false,sequence=0,voiceSources=[],voiceEnd=0;
const clips=new Map();
let prefs = read("prefs") || {
  theme: "Quantum",
  template: 0,
  auto: true,
  sound: false,
  notify: false,
  quiet: 0,
  resume: 0,
  priority: 1,
};
let T = +prefs.template;
function freshLayout() {
  return {
    widths: { ...layouts[T] },
    order: Object.keys(layouts[T]),
    hidden: [],
    fold: [],
    charts: {},
    dual: false,
    sync: true,
    primary: "BTC",
    secondary: "BTC",
    leg: 100,
  };
}
let L = read(T) || read("default" + T) || freshLayout();
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const options = (arr, sel) =>
  arr
    .map(
      (v, i) =>
        `<option value="${esc(v)}" ${String(v) == String(sel) ? "selected" : ""}>${esc(v)}</option>`,
    )
    .join("");
const color = (a) => colors[assets.indexOf(a)],
  coin = (j) => "BTC",
  settings = (j) =>
    (L.charts[j + coin(j)] ??= { ...defaults, g: j ? 300 : 60 });
const now = () => D.now + (frozen ? 0 : (Date.now() - received) / 1000),
  clock = (t) => new Date(1000 * t).toISOString().slice(11, 19),
  stamp = (t) =>
    new Date(1000 * t).toISOString().slice(5, 19).replace("T", " ");
const money = (c) =>
    c == null ? "—" : (c < 0 ? "−" : "") + "$" + (Math.abs(c) / 100).toFixed(2),
  usd = (p) =>
    p == null
      ? "—"
      : "$" +
        p.toLocaleString("en-US", {
          minimumFractionDigits: 2,
          maximumFractionDigits: p < 10 ? 5 : 2,
        }),
  ct = (m) => (m == null ? "—" : +(m / 10).toFixed(2) + "¢");
const tone = (n) => (n > 0 ? "up" : n < 0 ? "dn" : "muted"),
  tag = (a) => `<b style="color:${color(a)}">${a || "ALL"}</b>`;
const row = (a, b, c = "") =>
  `<div class="row"><span class="muted">${a}</span><b class="${c}">${b}</b></div>`;
const meter = (v, col = "var(--ac)") =>
  `<div class="meter"><i style="width:${Math.max(0, Math.min(100, v))}%;background:${col}"></i></div>`;
const empty = (s) => `<div class="empty">${s}</div>`;
const table = (headers, rows) =>
  `<div class="scroll"><table><thead><tr>${headers.map((x) => "<th>" + x + "</th>").join("")}</tr></thead><tbody>${rows.join("")}</tbody></table></div>`;
const tr = (arr, action = "") =>
  `<tr ${action ? 'data-click tabindex="0" onclick="' + action + '" onkeydown="if(event.key===\'Enter\')this.click()"' : ""}>${arr.map((x) => "<td>" + x + "</td>").join("")}</tr>`;
const pretty = (v) => "<pre>" + esc(JSON.stringify(v, null, 2)) + "</pre>";
const side = (d) =>
  d == null ? "—" : d ? '<b class="dn">DOWN</b>' : '<b class="up">UP</b>';
const printOutcome = (d) =>
  d == null
    ? "—"
    : d
      ? '<b class="dn">TAKER NO · DOWN exposure</b>'
      : '<b class="up">TAKER YES · UP exposure</b>';
function toast(s) {
  $("toast").textContent = s;
  $("toast").hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => ($("toast").hidden = true), 2600);
}
function modal(title, html) {
  $("title").textContent = title;
  $("body").innerHTML = html;
  $("modal").showModal();
}
function closeModal() {
  $("modal").close();
}
function save() {
  persist("prefs", prefs);
  if (prefs.auto) persist(T, L);
}
function tweak(fn) {
  undo.push(structuredClone(L));
  if (undo.length > 30) undo.shift();
  fn();
  save();
  render();
}
function choose(i) {
  T = i;
  prefs.template = i;
  L = read(T) || read("default" + T) || freshLayout();
  undo = [];
  save();
  render();
}
function go(p) {
  if(pages[p]!==page){filters.bot="";listings=false}
  page = pages[p];
  if(page==="Combos")loadCombos();
  closeModal();
  render();
  window.scrollTo(0, 0);
  if (needsRecords()) loadRecords();
}
function market(a, j = 0) {
  closeModal();
  page = j || page==="Workspace"?"Workspace":"Terminal";
  tweak(() => {
    if (j) {
      L.secondary = a;
      L.dual = true;
    } else L.primary = a;
    L.hidden = L.hidden.filter((k) => k != "chart");
    L.fold = L.fold.filter((k) => k != "chart");
  });
}
function quote(a) {
  if(a==="BTC"&&pulse10&&!document.hidden&&now()-pulse10.now<=2)return pulse10.quote;
  if(a==="BTC"&&D.latestBook!==undefined)return D.latestBook;
  return D.frame.quotes[a];
}
function status(a) {
  const q = quote(a);
  return frozen
    ? "CAPTURE"
    : err || D.error
      ? "DISCONNECTED"
      : !q
        ? (pulse10?.error==="thin book"?"THIN":D.frame.health[a]?.error==="rollover"?"NEW ROUND":D.frame.health[a]?.error==="thin book"?"THIN":D.frame.health[a]?.error==="no active market"?"BETWEEN ROUNDS":"WAITING")
        : now() >= q.end || now() - q.ts + Math.max(q.lag, 0) > 3
          ? "STALE"
          : "LIVE";
}
function badge(a) {
  return `<b class="${status(a) === "LIVE" ? "up" : "gold"}">● ${status(a)}</b>`;
}
function remaining(q) {
  if (!q) return "—";
  let s = Math.max(0, Math.ceil(q.end - now()));
  return [Math.floor(s / 60), s % 60]
    .map((x) => String(x).padStart(2, "0"))
    .join(":");
}
function spark(values, c = "var(--ac)", h = 45) {
  if (values.length < 2) return empty("Collecting samples");
  const min = Math.min(...values),
    delta = Math.max(...values) - min || 1;
  return `<svg height="${h}" viewBox="0 0 280 50" preserveAspectRatio="none"><polyline fill="none" stroke="${c}" stroke-width="2" points="${values.map((v, i) => [(280 * i) / (values.length - 1), 47 - (44 * (v - min)) / delta].join(",")).join(" ")}"/></svg>`;
}
function bar(q) {
  if (!q) return empty("Waiting for two-sided pricing");
  return `<div class="quote" style="font-size:${L.leg}%"><div class="up">UP ASK<strong>${ct(q.s)}</strong>Bid ${ct(q.b)}</div><div class="dn">DOWN ASK<strong>${ct(1000 - q.b)}</strong>Bid ${ct(1000 - q.s)}</div></div>`;
}
function vitals(a) {
  const q = quote(a),
    z = D.markets[a],
    h = D.trails[a],
    diff = z.spot && q?.strike ? z.spot - q.strike : null;
  const y = q?.y.reduce((s, r) => s + r[1], 0),
    n = q?.n.reduce((s, r) => s + r[1], 0);
  return `<div class="row">${tag(a)} / USD ${badge(a)}</div>
 <div class="row"><div><div class="big">${usd(z.spot)}</div><small>Coinbase · ${z.source || "waiting"} ${z.spotTime ? clock(z.spotTime) : ""} ${now() - z.spotTime > 15 ? "STALE" : ""}</small></div><div class="clock">${remaining(q)}</div></div>
 ${spark(
   z.ticks.slice(-90).map((t) => t[1]),
   color(a),
   46,
 )}
 ${row("Strike reference", usd(q?.strike))}${row("Spot gap", diff == null ? "—" : (diff < 0 ? "−" : "+") + usd(Math.abs(diff)), tone(diff))}
 ${bar(q)}
 <small>${esc(q?.ticker || D.frame.health[a]?.error || "Finding contract")}</small>
 <div class="line">${row("Spread", q ? ct(q.s - q.b) : "—")}${row("Top 5 size · UP / DOWN", q ? Math.floor(y) + " / " + Math.floor(n) : "—")}</div>
 ${q ? meter((100 * y) / (y + n), "var(--up)") : ""}
 <div class="line">${row("UP midpoint · ¢", q ? ct((q.s + q.b) / 2) : "—")}${spark(
   h.map((x) => x[1] + x[2]),
   "var(--ac)",
   39,
 )}</div>
 <small>Market price · model unvalidated</small>`;
}
function chartPanel(j) {
  let a = coin(j),
    z = D.markets[a],
    c = settings(j),
    bars = z.bars[c.g] || [],
    missing = bars.slice(1).filter((b, i) => b[0] - bars[i][0] > c.g).length;
  return `<div class="data"><div class="bar"><b>${j ? '<select aria-label="Second market" onchange="market(this.value,1)">' + options(assets, a) + "</select>" : tag(a)} / USD</b>
 <div class="tabs">${Object.entries(periods)
   .map(
     ([k, g]) =>
       `<button class="${c.g === g ? "on" : ""}" onclick="change(${j},'g',${g})">${k}</button>`,
   )
   .join("")}</div>
 <button onclick="studio(${j})">Customize chart</button><button aria-label="Zoom in" onclick="zoom(${j},-15)">+</button><button aria-label="Zoom out" onclick="zoom(${j},15)">−</button></div>
 <div id="read${j}" class="read"></div><canvas class="chart" id="canvas${j}" style="height:${c.height}px"></canvas>
 <div class="bar"><small>Coinbase ${z.source || "waiting"} · ${c.g ? c.style + " · " + missing + " gaps" : "Ticks"} ${now() - z.spotTime > 15 ? "· STALE" : ""} ${c.g && bars.length && bars.at(-1)[0] + c.g < now() ? "· DELAYED BAR" : ""}</small><small>${c.g ? [c.ema ? "EMA20" : "", c.sma ? "SMA50" : "", c.bands ? "BB20" : "", c.vwap ? "est. VWAP" : ""].filter(Boolean).join(" · ") : ""}</small></div>
 ${j ? bar(quote(a)) : ""}</div>`;
}
function charts() {
  let a = coin(0),
    q = quote(a),
    h = D.trails[a];
  return `<div class="${L.dual ? "pair" : ""}">${chartPanel(0)}${L.dual ? chartPanel(1) : ""}</div>
 <div class="pair line">${[0, 1]
   .map(
     (d) =>
       `<div>${row(side(d) + " · bid", q ? ct(d ? 1000 - q.s : q.b) : "—")}${spark(
         h.map((x) => (d ? 1000 - x[2] : x[1])),
         d ? "var(--dn)" : "var(--up)",
         32,
       )}</div>`,
   )
   .join("")}</div>`;
}
function tape(a) {
  let q = quote(a),
    z = D.markets[a];
  return `<div class="bar">${tag(a)} ${badge(a)}</div>
 <p>Live Kalshi trade prints · taker exposure, not order-book quotes ${now()-z.tapeTime>20?"· Waiting for recent trades":""}</p>
 ${table(
   ["UTC", "Taker exposure", "Trade price · implied %", "Contracts", "Price × quantity"],
   z.prints
     .slice(0, 7)
     .map((v, i) =>
       tr(
         [clock(v.ts), printOutcome(v.side), `${ct(v.p)} · ~${(v.p / 10).toFixed(1)}%`, v.q, usd((v.p * v.q) / 1000)],
         `printInfo('${a}',${i})`,
       ),
     ),
 )}
 <small>Price × quantity is gross contract notional, not verified trader spend or fees. Kalshi’s public print reports taker exposure, not whether the taker bought YES or sold NO (or bought NO or sold YES). Implied % is price-based, not a forecast.</small>
 ${z.prints.length ? "" : empty(esc(z.errors.tape || "No recent trades observed"))}
 <button onclick="preview()">Paper trading cost preview</button>`;
}
function printInfo(a, i) {
  let v = D.markets[a].prints[i],
    cost = (v.p * v.q) / 1000;
  modal(
    "Observed execution · " + a,
    row("Reported taker exposure", printOutcome(v.side)) +
    row("Trade price · price-implied percentage", `${ct(v.p)} · ~${(v.p / 10).toFixed(1)}%`) +
      row("Contracts", v.q) +
    row("Gross contract notional · price × quantity", usd(cost)) +
      pretty(v) +
    "The public print reports the taker's YES/NO exposure, price and quantity. Kalshi's public trade record does not distinguish equivalent order actions (buy YES vs sell NO; buy NO vs sell YES), and it does not identify a trader. Price × quantity is gross contract notional, not verified net spend or fees. The price-implied percentage is not a forecast.",
  );
}
function whales() {
  let list = assets
    .flatMap((a) => D.markets[a].prints.map((v, i) => ({ v, a, i })))
    .filter((x) => x.v.p * x.v.q >= 1000 * D.thresholds[0])
    .sort((x, y) => y.v.ts - x.v.ts);
  return (
    "<small>Sampled · ≥ $" +
    D.thresholds.join(" / $") +
    "</small>" +
    (list.length
      ? list
          .slice(0, 4)
          .map(
            ({ v, a, i }) =>
              `<button class="feed" onclick="printInfo('${a}',${i})"><span class="row">${tag(a)} ${side(v.side)} <b>${usd((v.p * v.q) / 1000)}</b> <small>${clock(v.ts)}</small></span></button>`,
          )
          .join("")
      : empty("No qualifying recent prints"))
  );
}
function preview() {
  let a = coin(0),
    q = quote(a);
  if (!frozen && status(a) !== "LIVE")
    return modal("Paper preview", "Book is not fresh");
  if (!q) return modal("Paper preview", "No quote");
  modal(
    "Cost preview · " + a + " · " + clock(q.ts),
    [0, 1]
      .map((d) => {
        let p = Math.ceil((d ? 1000 - q.b : q.s) / 10) + 1,
          f = Math.ceil((7 * p * (100 - p)) / 10000);
        return row(
          side(d),
          !q.fee || p >= 100 || (d ? q.y : q.n)[0][1] < 1
            ? "Unavailable"
            : money(p) + " + " + money(f) + " modeled fee",
        );
      })
      .join("") +
      "One contract at displayed ask rounded up, plus 1¢ stress. No action is submitted.",
  );
}
function notices(n = 100) {
  let list = D.alerts
    .map((r, i) => ({ r, i }))
    .filter(
      ({ r }) =>
        n < 100 || ((!alertAsset || r.a === alertAsset) && r.priority >= level),
    )
    .slice(0, n);
  return (
    list
      .map(
        ({ r, i }) =>
          `<button class="feed" onclick="evidenceAlert(${i})"><div class="row">${tag(r.a)}<b class="${r.priority === 3 ? "gold" : ""}">${esc(r.kind)}</b> <small>${clock(r.ts)}</small></div>${esc(r.text)}</button>`,
      )
      .join("") || empty("No alerts in this filter")
  );
}
function evidenceAlert(i) {
  let r = D.alerts[i];
  modal(
    r.a + " · " + r.kind,
    `<div class="bar"><button onclick="market('${r.a}')">Open ${r.a}</button><button onclick="market('${r.a}',1)">Open in Dual View</button></div><p>${esc(r.text)} · ${stamp(r.ts)} UTC</p>${pretty(r.evidence)}`,
  );
}
function radar() {
  return assets
    .map(
      (a) =>
        `<button class="feed" onclick="market('${a}')"><div class="row">${tag(a)} ${usd(D.markets[a].spot)} ${badge(a)} <small>${remaining(quote(a))}</small></div>${diagnosis(a)}</button>`,
    )
    .join("");
}
function summary() {
  return `<small>Spot change · bp since prior scan</small>${assets.map((a) => row(tag(a), D.moves[a] ?? "—", tone(D.moves[a]))).join("")}<button onclick="go(2)">Evidence & memory →</button>`;
}
function risk() {
  let w = D.wallets;
  return (
    row("Open", w.filter((x) => x.position).length + " / 5") +
    row("At risk", money(w.reduce((v, x) => v + x.committed, 0))) +
    row("Max per entry", "10%") +
    row("Rollback", "15¢ / 90s") +
    row("Orders", "Disabled", "gold")
  );
}
function levels(a) {
  let r = (D.markets[a].bars[60] || []).slice(-15);
  return r.length
    ? row("Last " + r.length + " × 1m", "Coinbase") +
        row("High", usd(Math.max(...r.map((b) => b[2]))), "up") +
        row("Low", usd(Math.min(...r.map((b) => b[1]))), "dn") +
        row("Target", usd(quote(a)?.strike))
    : empty("No bars");
}
function activity() {
  return (
    D.events
      .map((e, i) => ({ e, i }))
      .filter((x) => !["SKIP", "HOLD"].includes(x.e.action))
      .slice(0, 4)
      .map(
        ({ e, i }) =>
          `<button class="feed" onclick="eventDetails(D.events[${i}])"><div class="row">${D.wallets[e.i].name} ${e.a==="COMBO"?"COMBO":tag(e.a)} <b>${e.action}</b> ${money(e.net)}</div></button>`,
      )
      .join("") || empty("No recent paper actions")
  );
}
function desk() {
  if(!L.deskPinned12){
    let existing=!!L.tiles,boxes=puzzle()
    L.hidden=L.hidden.filter(k=>k!=="bots")
    if(existing)L.tiles=fitPieces({...boxes,bots:{x:8,y:0,w:4,h:4}},"bots")
    L.deskPinned12=true
    save()
  }
  let a = coin(0),
    content = {
      changes: confidence,
      vitals: () => vitals(a),
      chart: charts,
      flow: () => tape(a),
      alerts: () => notices(5),
      radar,
      bots: deskWidget,
      brain: summary,
      risk,
      levels: () => levels(a),
      watch: whales,
    };
  return (
    `<div class="bar puzzleTools"><button onclick="piecesMenu()">＋ Panels</button>${magnifiers()}<button onclick="if(undo.length){L=undo.pop();save();render()}">Undo</button><span>Drag titles · resize corners</span><button onclick="go(0)">Live Desk</button></div><section id="puzzle">`+
    L.order.filter(k=>!L.hidden.includes(k))
      .map(k=>`<article class="panel" id="p-${k}" style="${styleBox(puzzle()[k])}">
      <div class="top"><button class="handle10" onpointerdown="dragPiece(event,'${k}')">⠿ ${panels[k]}</button>
      ${k==="chart"?'<button onclick="tweak(()=>L.dual=!L.dual)">'+(L.dual?'Single':'Dual')+'</button>':''}
      <button aria-label="Expand" onclick="expandPanel('${k}')">↗</button><button aria-label="Remove" onclick="tweak(()=>L.hidden.push('${k}'))">×</button></div>
      <div class="pad" id="part-${k}">${content[k]()}</div><button class="corner10" aria-label="Resize ${panels[k]}" onpointerdown="dragPiece(event,'${k}',true)">◢</button></article>`)
      .join("") +
    "</section>"
  );
}
function expandPanel(k) {
  if (document.fullscreenElement) document.exitFullscreen();
  else
    $("p-" + k)
      .requestFullscreen()
      .catch(() => toast("Fullscreen unavailable"));
}
function dropPanel(e, k) {
  e.preventDefault();
  lock = false;
  let v = e.dataTransfer.getData("text/plain");
  if (L.order.includes(v))
    tweak(() => {
      let a = L.order.indexOf(v),
        b = L.order.indexOf(k);
      [L.order[a], L.order[b]] = [k, v];
    });
}
function fold(k) {
  tweak(
    () =>
      (L.fold = L.fold.includes(k)
        ? L.fold.filter((x) => x !== k)
        : L.fold.concat(k)),
  );
}
function change(j, k, v) {
  tweak(() => (settings(j)[k] = v));
}
function zoom(j, n) {
  change(j, "zoom", Math.min(180, Math.max(15, settings(j).zoom + n)));
}
function check(label, val, fn) {
  return `<label>${label}<input type="checkbox" ${val ? "checked" : ""} onchange="${fn}"></label>`;
}
function studio(j) {
  let s = settings(j);
  modal(
    "Customize chart · " + coin(j),
    `<label>Style<select onchange="change(${j},'style',this.value)">${options(["Candles", "Hollow", "OHLC", "Heikin-Ashi", "Line", "Area"], s.style)}</select></label>
 ${[
   ["height", 220, 600],
   ["body", 15, 98],
   ["wick", 1, 5],
   ["outline", 0, 3],
   ["zoom", 15, 180],
 ]
   .map(
     ([k, l, h]) =>
       `<label>${k}<input type="range" min="${l}" max="${h}" value="${s[k]}" oninput="change(${j},'${k}',+this.value)"></label>`,
   )
   .join("")}
 <div class="pair">${Object.entries({
   grid: "Grid",
   vol: "Volume",
   ema: "EMA 20",
   sma: "SMA 50",
   bands: "Bollinger 20",
   vwap: "Estimated VWAP",
   strike: "Target",
   custom: "Custom colors",
 })
   .map(([k, v]) => check(v, s[k], `change(${j},'${k}',this.checked)`))
   .join("")}</div>
 ${["bg", "green", "red"].map((k) => `<label>${k}<input type="color" value="${s[k]}" onchange="change(${j},'${k}',this.value)"></label>`).join("")}
 <p>Heikin-Ashi is transformed. Studies use raw bars. VWAP uses typical price × reported volume. Partial volume can lag until REST refresh. Tick mode uses sampled prices.</p>
 <button onclick="tweak(()=>L.charts[${j}+coin(${j})]={...defaults});studio(${j})">Reset</button> <button onclick="closeModal()">Done</button>`,
  );
}
function layout(k = "") {
  if(page==="Workspace"){piecesMenu();return}
  modal(
    "Custom layout",
    `<p>Drag the dotted handle onto another panel to swap positions. Set widths in twelfths for desktop. Smaller screens reflow automatically.</p>
 ${L.order
   .map(
     (
       v,
       i,
     ) => `<div class="row ${k === v ? "accent" : ""}"><span>${panels[v]}</span>
 <div class="tabs"><button onclick="move(${i},-1)">↑</button><button onclick="move(${i},1)">↓</button>
 <select aria-label="Width" onchange="tweak(()=>L.widths['${v}']=+this.value)">${options([2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], L.widths[v])}</select>
 <button onclick="tweak(()=>L.hidden=L.hidden.includes('${v}')?L.hidden.filter(x=>x!=='${v}'):L.hidden.concat('${v}'));layout()">${L.hidden.includes(v) ? "Show" : "Hide"}</button></div></div>`,
   )
   .join("")}
 <label>Quote size<input type="range" min="75" max="150" value="${L.leg}" onchange="tweak(()=>L.leg=+this.value)"></label>
 ${check("Synchronized crosshair", L.sync, "tweak(()=>L.sync=this.checked)")}
 <div class="bar"><button onclick="if(undo.length){L=undo.pop();save();render();layout()}">Undo</button>
 <button onclick="tweak(()=>L=read('default'+T)||freshLayout());layout()">Restore default</button>
 <button onclick="tweak(()=>L=freshLayout());layout()">Factory reset</button><button onclick="closeModal()">Done</button></div>`,
  );
}
function move(i, d) {
  if (L.order[i + d])
    tweak(() => L.order.splice(i + d, 0, L.order.splice(i, 1)[0]));
  layout();
}
function snapshots() {
  let snaps = read("snaps") || [];
  modal(
    "Workspace snapshots",
    `<label>Name<input id="snap" maxlength="36" placeholder="My workspace"></label><button onclick="snap()">Save snapshot</button>${snaps.map((s, i) => `<div class="row">${esc(s.name)} · ${templates[s.t]} <button onclick="restore(${i})">Load</button></div>`).join("")}`,
  );
}
function snap() {
  let name = $("snap").value.trim();
  if (name) {
    persist(
      "snaps",
      [{ name, t: T, l: L }, ...(read("snaps") || [])].slice(0, 30),
    );
    snapshots();
  }
}
function restore(i) {
  let s = read("snaps")[i];
  T = prefs.template = s.t;
  L = s.l;
  undo = [];
  save();
  closeModal();
  render();
}
function health() {
  modal(
    "System health · UTC",
    `<p>${frozen ? "Recorded capture" : esc(err || D.error || "Connected to local service")} · ${stamp(D.now)} · ${D.paper ? "paper simulation" : "monitor only"}</p>
 ${table(
   ["Asset", "Book", "Age", "HTTP", "Clock Δ*", "Errors", "WS age", "Gaps"],
   assets.map((a) => {
     let h = D.frame.health[a] || {},
       z = D.markets[a];
     return tr([
       tag(a),
       badge(a),
       h.last ? (now() - h.last).toFixed(1) + "s" : "—",
       h.ms ? h.ms + "ms" : "—",
       h.lag ?? "—",
       h.errors ?? 0,
       z.seen ? (now() - z.seen).toFixed(1) + "s" : "—",
       z.gaps,
     ]);
   }),
 )}
 <p>* Receipt minus HTTP Date in seconds includes transit and coarse timestamp precision. Kalshi books are REST snapshots. Coinbase is a separate reference.</p>
 ${row("Spot stream", esc(D.ws))}${row("WS reconnects", D.reconnects)}${row("REST requests", D.requests)}${row("Local database + WAL", (D.bytes / 1048576).toFixed(2) + " MB")}${row("Process started", stamp(D.started))}${row("Run", D.run)}
 <h3>Live diagnostics</h3>
 ${row("Kalshi",esc(pulse10?.host||"Connecting"))}
 ${row("Host switches",pulse10?.switches||0)}
 ${row("Last feed issue",esc(pulse10?.lastProblem||"None"))}
 ${row("Coinbase spot age",D.markets.BTC.spotTime?Math.max(0,now()-D.markets.BTC.spotTime).toFixed(1)+"s":"Waiting")}
 ${row("Last desk event",esc(D.deskLog?.[0]?.words?.join(" ")||"No event"))}
 ${row("Audio completed",esc(played13||"None this session"))}
 <p>Voice · ${esc(audioReport())}</p><p>Quote feed · ${esc(pulse10?.error||D.frame.health.BTC?.error||status("BTC"))}</p><p>External routes</p>${pretty(Object.keys(D.delivery).length ? D.delivery : "Disabled")}
 ${pretty(Object.fromEntries(assets.map((a) => [a, { ...D.frame.health[a], bars: D.markets[a].barTime, errors: D.markets[a].errors }])))}
 ${D.wallets.map((w) => row(w.name, esc(w.last))).join("")}`,
  );
}
function botCards(challenge=false) {
  return (
    '<div class="cards">' +
    D.wallets.filter(w=>challenge?w.i===4:w.i!==4)
      .map((w) => {
        let p = w.position,
          stale =
            p && !priceValid(p);
        return `<div class="box"><div class="row"><h3>${w.name}</h3>${w.asset==="COMBO"?"COMBO":tag(w.asset)}</div>${wl13(w)}<small>${w.version} · ${p?.mode ?? w.mode}</small>
 <div class="big">${money(w.available)}</div><small>Available paper cash</small>
 ${row("Committed", money(w.committed))}${row("Saved", money(w.reserved))}${row("Exit equity", stale ? "—" : money(w.equity))}${row("24h closed P&L", money(w.day), tone(w.day))}${row("Run net", money(w.pnl), tone(w.pnl))}
 <div class="line">${p ? (p.legs?"COMBO YES":side(p.side)) + " × 1 · " + money(p.cost) + "<br>" + esc(p.ticker) + row("Exit after fee", !stale && w.exit ? money(w.exit[0] - w.exit[1]) : "—") : "No open position"}</div>
 ${ticket(w)}<p>${esc(w.last)}</p>${w.i===1||w.i===2?row("Recorded scalp net",money(w.recoveryNet||0)):""}
 ${w.i === 4 ? row("Volume", money(w.volume) + " / $25") + meter(w.volume / 25)+row("Volume remaining",money(Math.max(0,2500-w.volume)))+row("Paid fees",money(w.fees))+row("Closed positions",w.trades)+row("Largest drawdown",money(w.drawdown)) + row("Credit awarded", money(w.credit)) + row("Stage net", money(w.stageNet)) + row("Credit spendable", money(w.credit ? w.available : 0)) + '<button onclick="storyOpen()">Story replay</button>' : ""}</div>`;
      })
      .join("") +
    "</div>"
  );
}
function selectFilter(k, opts) {
  return `<select aria-label="Filter ${k}" onchange="filters.${k}=this.value;render()"><option value="">All ${k}</option>${options(opts, filters[k])}</select>`;
}
function filtered() {
  return records.filter(
    (e) =>
      (page!=="Bots" || e.i<4) && (page!=="$10 Challenge" || e.i===4) &&
      (!filters.bot || D.wallets[e.i].name === filters.bot) &&
      (!filters.asset || e.a === filters.asset) &&
      (!filters.action ||
        e.action === filters.action ||
        (e.position?.mode ?? e.mode).toLowerCase().includes(filters.action.toLowerCase())) &&
      (!filters.days || e.ts >= now() - filters.days * 86400),
  );
}
function download(data, name) {
  let a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(data)], { type: "application/json" }),
  );
  a.download = name + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
function filterBar() {
  return `<div class="bar"><div class="tabs">${selectFilter(
    "bot",
    D.wallets.filter(w=>page!=="Bots"||w.i<4).map((w) => w.name),
  )}${selectFilter("asset", assets)}${selectFilter("action", ["WATCH", "PROPOSE", "BUY", "REJECT", "HOLD", "SELL", "SETTLE", "SCORE", "SKIP", "CREDIT", "Scalp", "Combo"])}${selectFilter("days", [1, 7, 30])}</div><button onclick="download(filtered(),'milker-'+D.run)">Export filtered JSON</button></div>`;
}
function historyTable() {
  let rows = filtered();
  return (
    `<small>${rows.length} records · latest 500 shown · all amounts simulated · UTC</small>` +
    table(
      [
        "Time",
        "Bot",
        "Market",
        "Action",
        "Side",
        "Entry / exit",
        "Fees",
        "Net",
        "Cash",
        "Mode",
        "Reason",
      ],
      rows
        .slice(-500)
        .reverse()
        .map((e) =>
          tr(
            [
              stamp(e.ts),
              D.wallets[e.i].name,
              e.a==="COMBO"?"COMBO":tag(e.a),
              e.action,
              side(e.side ?? e.position?.side),
              money(e.price ?? e.position?.cost),
              money(e.fee),
              money(e.net),
              money(e.balance),
              e.position?.mode ?? e.mode,
              esc(e.reason),
            ],
            `eventDetails(records.find(e=>e.rowid===${e.rowid}))`,
          ),
        ),
    )
  );
}
async function eventDetails(e) {
  let html =
    "<p>Paper · " +
    stamp(e.ts) +
    " UTC · " +
    esc(e.reason) +
    "</p>" +
    pretty(e);
  modal("Decision evidence", html);
  let f = frozen
    ? window.CAPTURE.frames[e.ts]
    : await fetch("/evidence?ts=" + e.ts).then((r) => r.json());
  if ($("title").textContent !== "Decision evidence") return;
  let q = f?.quotes?.[e.a];
  let history =
    f?.prior ||
    Object.values(window.CAPTURE?.frames || {})
      .filter((x) => x.ts <= e.ts && x.ts >= e.ts - 90)
      .map((x) => x.quotes);
  let pts = history
    .map((x) => x[e.a])
    .filter((r) => r && r.ticker === q?.ticker);
  let graphic = q
    ? bar(q) +
      "<small>UP midpoint · previous 90 seconds through decision</small>" +
      spark(
        pts.map((r) => (r.b + r.s) / 20),
        color(e.a),
        85,
      )
    : "";
  $("body").innerHTML =
    graphic +
    html +
    "<h3>Recorded observation · prices in mills</h3>" +
    pretty(f || "Unavailable in this capture");
}
function bots() {
  return `<div class="row"><h2>Things 1–4 · paper wallets</h2><small>Run ${D.run} · ${D.paper ? "Simulation" : "Paused"}</small></div>${botCards()}
 ${recovery()}<section class="box line"><h2>Paper decisions &amp; trade history</h2>${filterBar()}${historyTable()}</section>`;
}
let play,
  storyData = [];
function storyOpen() {
  storyData = records.filter((e) => e.i === 4);
  if (!storyData.length)
    return modal("Challenge story", "No challenge events yet.");
  story = 0;
  modal(
    "Challenge story · paper only",
    `<div class="bar"><button onclick="story=0;scene()">Rewind</button><button onclick="clearInterval(play);play=setInterval(()=>{if(story+1>=storyData.length)clearInterval(play);else {story++;scene()}},500)">Play</button><button onclick="clearInterval(play)">Pause</button><button onclick="download(storyData,'challenge-'+D.run)">Export</button></div><input id="scrub" type="range" min="0" max="${storyData.length - 1}" value="0" oninput="story=+this.value;scene()"><div id="scene"></div>`,
  );
  scene();
}
function scene() {
  let e = storyData[story];
  $("scrub").value = story;
  $("scene").innerHTML =
    `<p>${story + 1} / ${storyData.length} · ${stamp(e.ts)} UTC</p><h2>${e.action} · ${e.reason}</h2>${row("Available", money(e.balance))}${row("Volume", money(e.volume))}${meter(e.volume / 25)}${row("Saved", money(e.reserved))}${row("Simulated credit", money(e.credit))}${row("Closed net", money(e.total))}<button onclick="clearInterval(play);eventDetails(storyData[story])">Open market evidence</button>${pretty(e)}`;
}
$("modal").onclose = () => clearInterval(play);
function performance() {
  const subset = filtered();
  return table(
    [
      "Bot",
      "Closed",
      "W / L",
      "Fees",
      "Buy cost",
      "Net",
      "Max drawdown",
      "Hits / scored",
      "UP false positives",
      "Missed DOWN→UP",
    ],
    D.wallets.map((w) => {
      let r = subset.filter((e) => e.i === w.i),
        closed = r.filter((e) => e.net != null),
        scores = r.filter((e) => e.action === "SCORE");
      let v = 0,
        peak = 0,
        dd = 0;
      for (let e of closed) {
        v += e.net;
        peak = Math.max(peak, v);
        dd = Math.max(dd, peak - v);
      }
      return tr([
        w.name,
        closed.length,
        closed.filter((e) => e.net > 0).length +
          " / " +
          closed.filter((e) => e.net < 0).length,
        money(r.reduce((s, e) => s + (e.fee || 0), 0)),
        money(
          r.reduce((s, e) => s + (e.action === "BUY" ? e.position.cost : 0), 0),
        ),
        money(v),
        money(dd),
        scores.filter((e) => e.hit).length + " / " + scores.length,
        scores.filter((e) => !e.side && !e.hit).length,
        scores.filter((e) => e.side && !e.hit).length,
      ]);
    }),
  );
}
async function research(k) {
  let x = frozen
    ? window.CAPTURE[k]
    : await fetch("/" + k).then((r) => r.json());
  if (k === "runs")
    modal(
      "Archive · runs and backups kept separate",
      table(
        ["Source", "Trades", "Peak", "End"],
        Object.entries(x).map(([key, r]) => tr([esc(key), r.n, r.peak, r.end])),
      ) + pretty(x),
    );
  else if (k === "trial" && x.coverage) {
    const rows = Object.entries(x.results);
    const total=(r,key)=>r.reduce((s,w)=>s+w[key],0);
    const fmt = {auto:"Autonomous", assigned:"Rotating assignment", frozen:"Frozen ranks"};
    modal("Forward test · 5 windows · 12 Dec 2026",
      "<p>15:00–16:15 Chicago · " + x.finalized + " finalized markets. These results use a separate set of paper wallets, each initialized with $10.</p>" +
      table(["Selection","Closed net","Fees","Watch hits","Scored"],rows.map(([k,r])=>tr([fmt[k],money(total(r,'net')),money(total(r,'fees')),total(r,'hits'),total(r,'n')]))) +
      "<h3>Autonomous wallets</h3>" + table(["Bot","Cash","Net","Fees","First directions"],x.results.auto.map(w=>tr([w.bot,money(w.available),money(w.net),money(w.fees),w.hits+" / "+w.n]))) +
      "<p>96 simulated trades · 28 wins · 68 losses · no open positions. The challenge recorded $11.41 volume and no credit. Thing 3 entered three reversal scalps with a combined loss of $0.24.</p>" +
      "<h3>Fresh books per window</h3>" +
      table(["UTC start",...assets,"All four / scans"],Object.entries(x.coverage).map(([t,r])=>tr([t,...assets.map(k=>r.assets[k].accepted),r.all_four+" / "+r.scans]))) +
      "<p>The longest single-asset gap was 150.6 seconds. First-direction watches and closed trades measure different results. No group reached the ten observations needed to adjust the ranking.</p><details><summary>Recorded summary</summary>"+pretty(x)+"</details>");
  }
  else if (k === "studies")
    modal(
      "BTC v0.3 · archived research",
      `<p>8/18 UP vs 16/19 DOWN. The same 37 rounds settled DOWN 26 times. A constant DOWN baseline had 26 matches versus 24 directional matches. Small single-session sample, no reliable directional edge.</p>` +
        pretty(x),
    );
  else
    modal(
      k === "trial"
        ? (x.last<x.end?"Partial forward observations":"Forward observations") + " · " + stamp(x.begin) + " through " + stamp(x.last) + " UTC"
        : "100 synchronized historical windows",
      `<p>One first direction per bot per window. Correlated observations. Candle replays prohibit fills without size.</p>${Object.entries(
        x.results,
      )
        .map(
          ([policy, r]) =>
            "<h3>" +
            policy +
            "</h3>" +
            table(
              ["Bot", "Hits", "Scored", "Closed net", "Fees"],
              r.map((w) =>
                tr([w.bot, w.hits, w.n, money(w.net), money(w.fees)]),
              ),
            ),
        )
        .join("")}` + pretty(x),
    );
}
function brain() {
  return `<h2>Brain & Intelligence</h2>${insights()}<div class="pair"><section class="box"><h3>Shared Brain · descriptive research</h3>
 <p>${Object.keys(D.shared).length} strategy / asset / side groups. Each bot uses its own previously resolved studies. First watches are scored only after official resolution. Calibration unvalidated.</p>
 <div class="bar"><button onclick="modal('Strategy memory',pretty(D.wallets.map(w=>[w.name,w.memory])))">Individual memory</button><button onclick="modal('Shared outcomes',pretty(D.shared))">Shared outcomes</button></div>
 <h3 class="line">Spot return correlation · last 60 matched scans</h3>${
   Object.entries(D.correlation)
     .map(([k, v]) => row(k, v))
     .join("") || empty("Need six aligned samples")
 }</section>
 <section class="box"><h3>Experiments & archive</h3><button onclick="comparison()">Peer test & missed alternatives</button><p>Autonomous asset choice vs rotating assignment vs frozen ranks. Each simulation starts separately. Look at errors and blocked proposals alongside scores.</p>
 <div class="tabs"><button onclick="research('historical')">Historical</button><button onclick="research('trial')">Forward test</button><button onclick="research('runs')">Original runs</button><button onclick="research('studies')">UP / DOWN audit</button>${frozen ? "" : '<a href="/archive" target="_blank" rel="noopener">v0.3 replay</a>'}</div>
 <p class="muted">M2.0 live · bounded memory changes ranking after ten comparable resolutions. No automatic strategy promotion. Independent combo studies use real 15-minute leg outcomes.</p></section></div>
 <section class="box line">${filterBar()}${performance()}<p>Closed net includes both fees. Buy cost excludes fees. Directional studies are separate from fills. Time and action filters can omit other legs.</p>${historyTable()}</section>`;
}
async function loadRecords() {
  if (requesting || !D) return;
  if (frozen) {
    records = window.CAPTURE.records;
    return;
  }
  requesting = true;
  try {
    if (recordRun !== D.run) {
      records = [];
      recordRun = D.run;
    }
    let batch;
    do {
      batch = await fetch(
        "/records?after=" + (records.at(-1)?.rowid || 0),
      ).then((r) => r.json());
      records.push(...batch);
    } while (batch.length === 2000);
    if (
      !lock &&
      !$("modal").open &&
      !document.activeElement.matches("select:focus,input:focus") &&
      needsRecords()
    )
      render();
  } catch (e) {
    toast("History unavailable");
  } finally {
    requesting = false;
  }
}
function alertPage() {
  return `<div class="pair"><section class="box"><h2>Alert Board · UTC</h2><div class="bar"><select onchange="alertAsset=this.value;render()"><option value="">All markets</option>${options(assets, alertAsset)}</select><select onchange="level=+this.value;render()">${[1, 2, 3].map((n) => `<option value="${n}" ${n == level ? "selected" : ""}>Priority ≥ ${n}</option>`).join("")}</select></div>${notices()}</section><div><section class="box">${radar()}</section><section class="box line"><h2>Whale watch</h2>${whales()}</section></div></div>`;
}
function pref(k, v) {
  prefs[k] = v;
  save();
  render();
}
function controls() {
  return `<div class="pair"><section class="box"><h2>Workspace</h2><label>Text size <select onchange="pref('reading',+this.value)">${options([15,16,18,20],prefs.reading||16)}</select></label><div class="tabs"><button onclick="layout()">Custom layout</button><button onclick="snapshots()">Snapshots</button><button onclick="health()">System health</button></div>
 ${check("Compact density", prefs.compact, "pref('compact',this.checked)")}${check("Reduced motion", prefs.reduce, "pref('reduce',this.checked)")}${check("Auto save layout", prefs.auto, "pref('auto',this.checked)")}
 <p>Quantum is a visual theme. All workspaces share one service. Market data is collected even when a panel is hidden. Saved settings are local to this browser and device size.</p>
 <h3>Data & simulation</h3><p>UTC clocks. Kalshi REST order books and sampled public trades. Coinbase spot is distinct from each contract’s CF Benchmarks reference. Book size changes do not identify traders. Fills model one unit, stress and fees.</p>
 <p>Stake tiers ${D.thresholds.join(" / ")} USD · set MILKER_TIERS at launch. No account credentials or order execution.</p></section>
 <section class="box"><h2>Live Desk voice</h2><p>${esc(audioReport())}</p><button onclick="testRoute13()">Test EXIT DOWN LOSS</button><label>Voice level <select onchange="pref('loudness',+this.value)">${options([40,60,80,100],prefs.loudness||100)}</select>%</label><label>Voice <select onchange="pref('speech',this.value)">${options(["Bundled","Device"],prefs.speech||"Bundled")}</select></label><button onclick="toggleVoice()">${voiceLabel()}</button> <button onclick="testVoice()">Test voice</button><button onclick="testCalls()">Demo callouts</button><p>Only Live Desk speaks. All fresh desk events use voice. The priority filter and quiet schedule below apply to desktop notifications only. Voice starts automatically. If sound is pending, interact anywhere on the desk. Quiet hours use UTC. For Discord and Telegram run <code>python3 ~/Milker-StartFix.zip --alerts</code> in Terminal, then restart.</p>
 ${check("Sound", prefs.sound, "pref('sound',this.checked);if(this.checked)beep()")}
 <button onclick="permission()">${prefs.notify ? "Disable" : "Enable"} desktop notifications</button> <button onclick="beep()">Test tone</button>
 ${[
   ["quiet", "Desktop quiet start · UTC", 24],
   ["resume", "Desktop quiet end · UTC", 24],
   ["priority", "Desktop priority", 3],
 ]
   .map(
     ([k, label, n]) =>
       `<label>${label}<select onchange="pref('${k}',+this.value)">${options(
         Array.from({ length: n }, (_, i) => (n === 3 ? i + 1 : i)),
         prefs[k],
       )}</select></label>`,
   )
   .join("")}
 <p>Equal hours disable quiet time. An active, supported tab is required. Captures never deliver alerts. External routes use separate server settings.</p>
 <div class="line"><button onclick="health()">Check delivery status</button></div></section></div>`;
}
let audio;
startup();
function beep() {
  try {
    audio ??= new AudioContext();
    audio.resume();
    let o = audio.createOscillator(),
      g = audio.createGain();
    g.gain.value = 0.10;
    o.frequency.value = 720;
    o.connect(g).connect(audio.destination);
    o.start();
    o.stop(audio.currentTime + 0.16);
  } catch {
    toast("Audio unavailable");
  }
}
async function permission() {
  if (!("Notification" in window)) return toast("Unsupported browser");
  pref(
    "notify",
    !prefs.notify && (await Notification.requestPermission()) === "granted",
  );
}
const heard12=new Set(),speech12=[]
let handling12=false,played13="",playedAt13=0
function audioReport(){
 return voiceLabel()==="Unmute"?"Muted":audio?.state!=="running"?"Browser audio pending":speech12.length?"Queued · "+speech12.length:played13&&lastSpeech===played13?"Played · "+played13:lastSpeech?"Scheduled · "+lastSpeech:"Ready · waiting for a desk event"
}
function notify(){
 if(frozen)return
 const h=new Date().getUTCHours(),q=+prefs.quiet||0,b=+prefs.resume||0
 const scheduled=q<=b?h>=q&&h<b:h>=q||h<b
 for(let r of [...(D.deskLog||[])].reverse()){
  if(r.a!=="BTC"||!r.words?.length)continue
  const id=JSON.stringify([D.run,r.ts,r.kind,r.words,r.text])
  if(heard12.has(id))continue
  heard12.add(id)
  if(heard12.size>300)heard12.delete(heard12.values().next().value)
  if(now()-r.ts>20||now()-r.ts< -2)continue
  if(armed&&prefs.voice&&!(r.kind==="WARNING"&&r.text.includes("Price feed unavailable")))speech12.push(r)
  if(!scheduled&&r.priority>=(+prefs.priority||1)){
   if(prefs.sound&&!armed)beep()
   if(prefs.notify&&window.Notification?.permission==="granted")try{new Notification("BTC · "+r.kind,{body:r.text})}catch{}
  }
 }
 drainSpeech()
}
async function drainSpeech(){
 if(handling12||!D||frozen||!armed||!prefs.voice||!speech12.length)return
 if(!greeted||audio?.state!=="running"){if(!document.hidden&&audio?.state==="suspended")audio.resume().catch(()=>{});return}
 while(speech12.length&&now()-speech12[0].ts>=20)speech12.shift()
 if(!speech12.length)return
 handling12=true
 const rows=speech12.slice()
 try{
  if(await speakCalls(rows)){
    speech12.splice(0,rows.length);lastSpeech=rows.at(-1).words.join(" ");lastSpeechTime=Date.now()
  }
 }finally{handling12=false}
}
function render() {
  if(!D)return;
  document.body.dataset.mag=prefs.mag??1;
  document.body.classList.toggle("liveHome",page==="Terminal")
  if(page==="Terminal"){home();return}
  const previous=new Map(Array.from(document.querySelectorAll("[data-motion]"),e=>[e.dataset.motion,e.textContent]));
  if (!D) return;
  document.body.style.setProperty("--reading",(prefs.reading||20)+"px");
  $("speak").textContent=voiceLabel();
  document.body.dataset.theme = prefs.theme;
  document.body.className =
    (prefs.compact ? "compact " : "") + (prefs.reduce ? "reduce" : "");
  $("run").textContent =
    (frozen ? "FROZEN · " : "") +
    (D.paper ? "PAPER ONLY" : "MONITOR ONLY") +
    " · BTC";
  document.body.classList.toggle("focused",!!prefs.focusDesk&&page==="Terminal");
  let live = assets.filter((a) => status(a) === "LIVE").length;
  $("health").innerHTML = frozen
    ? "Frozen capture"
    : `<span class="${live === 1 ? "up" : "gold"}">● ${err ? "DISCONNECTED" : live + "/1 LIVE"}</span> · Health`;
  const navX=$("nav").scrollLeft;
  $("nav").innerHTML =
    pages
      .map(
        (p, i) =>
          `<button class="${page === p ? "on" : ""}" onclick="go(${i})">${i===0?"Live Desk":i===2?"Intelligence":p}</button>`,
      )
      .join("") +
    `<span class="grow"></span><select aria-label="Template" id="template" onchange="choose(templates.indexOf(this.value))">${options(templates, templates[T])}</select><select aria-label="Theme" id="theme" onchange="pref('theme',this.value)">${options(themes, prefs.theme)}</select>`;
  $("nav").scrollLeft=navX;
  $("strip").innerHTML =
    assets
      .map(
        (a, i) =>
          `<button class="asset ${coin(0) === a ? "on" : ""}" style="--coin:${color(a)}" onclick="market('${a}')"><b class="icon">${logos[i]}</b><b>${a}</b><span>${usd(D.markets[a].spot)}</span><small>${badge(a)}</small>${deskLabel(a)}</button>`,
      )
      .join("") +
    `<button onclick="go(3)">Alerts · ${D.alerts.length}</button>`;
  $("strip").innerHTML=bitcoinBar();
  const padOffsets=Object.fromEntries([...document.querySelectorAll("#puzzle .pad")].map(n=>[n.id,[n.scrollLeft,n.scrollTop]]));
  let old = [...document.querySelectorAll(".scroll")].map((x) => [
    x.scrollTop,
    x.scrollLeft,
  ]);
  if (document.fullscreenElement && document.fullscreenElement.id.startsWith("p-")) {
    const id = document.fullscreenElement.id.slice(2);
    let temp = document.createElement("div");
    temp.innerHTML = desk();
    const node = temp.querySelector("#part-" + id);
    if (node && $("part-" + id)) $("part-" + id).innerHTML = node.innerHTML;
  } else
    $("main").innerHTML = [desk, bots, brain, alertPage, controls, challenge, opportunities, riskPage, signals, results, studies, timed,desk,comboPage][
      pages.indexOf(page)
    ]();
  for(const [id,xy] of Object.entries(padOffsets))$(id)?.scrollTo(...xy);
  document.querySelectorAll(".scroll").forEach((x, i) => {
    if (old[i]) x.scrollTo(old[i][1], old[i][0]);
  });
  $("foot").innerHTML =
    `<button onclick="layout()">Custom layout</button><button onclick="persist('default'+T,L);persist(T,L);toast('Default saved')">Save Default</button><button onclick="pref('auto',!prefs.auto)">Auto Save · ${prefs.auto ? "ON" : "OFF"}</button><button onclick="snapshots()">Snapshots</button><span class="grow"></span>${frozen ? "Recorded " + stamp(D.now) : clock(now())} UTC · v1.3`;
  if(!prefs.reduce&&!matchMedia("(prefers-reduced-motion: reduce)").matches){
    for(const el of document.querySelectorAll("[data-motion]")){
      const old=previous.get(el.dataset.motion);
      if(old&&old!==el.textContent)el.animate([{opacity:.6,transform:"translateY(3px)"},{opacity:1,transform:"translateY(0)"}],{duration:280,easing:"ease-out"});
    }
  }
  draw();
}
function refreshWorkspace(){
 const t=document.createElement("template")
 t.innerHTML=desk()
 for(const next of t.content.querySelectorAll(".pad[id]")){
   let old=$(next.id)
   if(!old)continue
   const x=old.scrollLeft,y=old.scrollTop
   for(const canvas of next.querySelectorAll("canvas[id]")){
     let live=$(canvas.id)
     if(live)canvas.replaceWith(live)
   }
   old.replaceChildren(...next.childNodes)
   old.scrollTo(x,y)
 }
 $("strip").innerHTML=bitcoinBar()
 $("health").textContent=status("BTC")+" · Health"
 $("speak").textContent=voiceLabel()
 draw()
}
async function poll() {
  try {
    let next;const sent=Date.now();
    if (frozen) next = window.CAPTURE.state;
    else {
      let res = await fetch("/state", { signal: AbortSignal.timeout(4500) });
      if (!res.ok) throw Error("Service unavailable");
      next = await res.json();
    }
    if (!next.frame) throw Error("Starting");
    if(!frozen) next.now+=Math.min(2,(Date.now()-sent)/2000);
    D=next;received=Date.now();err="";
    notify();
    if(page==="Terminal"||(!lock&&!$("modal").open&&!document.activeElement.matches("input:focus,select:focus"))){
      if(page==="Workspace"&&$("puzzle"))refreshWorkspace()
      else render()
    }
    if(page==="Combos"&&listings&&D.combo?.at!==allCombos?.at)loadCombos()
    if (needsRecords() && !frozen)
      loadRecords();
  } catch (e) {
    
    err = String(e);
    if (D) {if(!lock)try{render()}catch(problem){console.warn(problem)}}
    else $("main").textContent = "Waiting for Milker · " + err;
  }
  if (!frozen) setTimeout(poll, 1000);
}
document.addEventListener("change", (e) => {
  if (e.target.tagName === "SELECT") e.target.blur();
});
if (frozen) records = window.CAPTURE.records;
poll();
function compareTable(rows) {
  return table(
    [
      "Bot",
      "Scored",
      "Chosen hits",
      "Peer hits",
      "Changed",
      "Helped",
      "Hurt",
      "Missed alternative",
    ],
    rows.map((r, i) =>
      tr([
        D.wallets[i].name,
        r.n,
        r.actual,
        r.peer,
        r.changed,
        r.improved,
        r.harmed,
        r.missed,
      ]),
    ),
  );
}
async function comparison() {
  let x = frozen
    ? window.CAPTURE.comparison
    : await fetch("/comparison").then((r) => r.json());
  let local = frozen
    ? D.lab?.results || []
    : await fetch("/experiments").then((r) => r.json());
  modal(
    "Peer experiment · P1",
    `<p>For each first watch, try a different ranking based on earlier peer studies. Ten prior distinct resolved tickers required per market and direction. No paper wallet changes. Missed means at least one alternative direction matched while the selection missed. This says nothing about liquidity or profit.</p>
 <h3>Historical · 100 shared windows</h3>${compareTable(x.counts)}
 <h3>Current run</h3>${D.lab?.counts ? compareTable(D.lab.counts) : empty("No resolved comparisons in this capture")}
 <h3>Recent comparisons · bot IDs start at zero</h3>${pretty((local.length ? local : x.comparisons).slice(-12))}`,
  );
}
function resizePanel(e, k) {
  e.preventDefault();
  lock = true;
  let start = e.clientX,
    base = L.widths[k],
    el = $("p-" + k),
    unit = document.querySelector(".grid").clientWidth / 12,
    next = base;
  function move(ev) {
    next = Math.max(
      2,
      Math.min(12, base + Math.round((ev.clientX - start) / unit)),
    );
    el.style.setProperty("--span", next);
    el.classList.toggle("wide",next>5);
    draw();
  }
  document.addEventListener("pointermove", move);
  function end() {
    document.removeEventListener("pointermove", move);
    lock = false;
    document.removeEventListener("pointercancel",end);document.removeEventListener("pointerup",end);
    tweak(() => (L.widths[k] = next));
  }
  document.addEventListener("pointerup", end, { once: true });
  document.addEventListener("pointercancel", end, {once:true});
}
function bookMoves(a) {
  let q = quote(a),
    h = D.trails[a];
  if (!q || h.length < 2) return empty("Waiting for two books");
  let prev = h.at(-2);
  return (
    row("UP Δ", ct(q.b - prev[1]), tone(q.b - prev[1])) +
    row("DOWN Δ", ct(prev[2] - q.s), tone(prev[2] - q.s)) +
    "<small>Bid changes since " +
    clock(prev[0]) +
    ". Not trades.</small>"
  );
}

function needsRecords(){return [1,2,5,6,8,9,11].includes(pages.indexOf(page))}
function say(text,test=false){
 if(!window.speechSynthesis||!window.SpeechSynthesisUtterance){toast("Speech unavailable in this browser. Try Chromebook Chrome.");return false}
 if(test)speechSynthesis.cancel();
 let u=new SpeechSynthesisUtterance(text);u.lang="en-US";u.rate=1.08;u.volume=(prefs.loudness||100)/100;
 u.onerror=e=>{if(!["canceled","interrupted"].includes(e.error))toast("Voice error · "+e.error)};
 speechSynthesis.resume();speechSynthesis.speak(u);return true
}
function toggleVoice(){
 if(armed&&$("speak").textContent==="Sound pending"){beginSound();return}
 if(armed){speech12.length=0;stopAudio();armed=false;pref("voice",false)}
 else {armed=true;greeted=false;voiceHealth="";pref("voice",true);beginSound()}
}
function diagnosis(a){
 const h=D.frame.health[a]||{}, retry=Math.ceil((h.retry||0)-now());
 if(status(a)==="LIVE")return "";
 return '<small>'+esc(h.error||D.error||"Refreshing market data")+(retry>0?" · retry in "+retry+"s":" · checking")+(h.last?" · last valid "+clock(h.last):"")+"</small>"
}
function magnet(e,k){
 e.preventDefault();e.stopPropagation();
 const handle=e.currentTarget;handle.setPointerCapture(e.pointerId);lock=true;
 let target=null;
 handle.onpointermove=v=>{
   target?.classList.remove("landing");
   target=document.elementFromPoint(v.clientX,v.clientY)?.closest("article.panel");
   target?.classList.add("landing");
   if(v.clientY<60||v.clientY>innerHeight-60)window.scrollBy(0,v.clientY<60?-24:24);
 };
 handle.onlostpointercapture=()=>{lock=false;target?.classList.remove("landing")};
 handle.onpointercancel=()=>{lock=false;target?.classList.remove("landing")};
 handle.onpointerup=()=>{lock=false;if(target){
   target.classList.remove("landing");
   let i=L.order.indexOf(k),j=L.order.indexOf(target.id.slice(2));
   if(j>=0&&j!==i)tweak(()=>{[L.order[i],L.order[j]]=[L.order[j],L.order[i]]})
 }};
}
function confidence(){
 return '<p>Confidence uncalibrated · meter shows resolved sample coverage, not odds.</p>'+D.wallets.map(w=>{
 let best=Object.entries(w.memory).sort((a,b)=>b[1][1]-a[1][1])[0];
 let [hits,n]=best?.[1]||[0,0];
 return row(w.name,n+" / 10")+meter(n*10)+"<small>"+(best?esc(best[0].replace(/([01]) /,(_,i)=>+i?" DOWN ":" UP "))+" · "+hits+" correct":"Awaiting outcomes")+"</small>"
 }).join("")
}
function recovery(){
 const c=D.combo||{};
 return '<section class="box line"><h3>Fixed assignments · no recovery switch</h3><p>Things 1 and 4 study trend and impulse combinations. Things 2 and 3 scalp momentum and reversals. Existing positions finish under their original entry rules.</p>'+
 row("Public combo sample",c.error?esc(c.error):c.at?c.checked+" checked · "+c.matches.length+" 15m matches · "+clock(c.at)+" UTC":"Scanning")+
 '<small>Open multivariate markets sampled across categories. A leg study has no price or payout. Paper entries require a matching listed combo with verified fee model and market depth.</small>'+(c.matches?.length?pretty(c.matches):"")+"</section>"
}
function insights(){
 return '<div class="cards">'+D.wallets.map(w=>{
 let history=Object.entries(w.costHistory||{}),sum=history.flatMap(x=>x[1]).reduce((n,r)=>n+r[1],0);
 let e=D.events.find(x=>x.i===w.i&&x.rank);
 let penalty=e?.rank.find(x=>x.a===e.a)?.penalty;
 return '<section class="box"><h3>'+w.name+'</h3><b>'+esc(w.position?.mode||w.mode)+'</b><p>'+esc(w.last)+'</p>'+row("Run net",money(w.pnl),tone(w.pnl))+row("Recent group net",money(sum))+row("Latest rank penalty",penalty==null?"—":penalty.toFixed(1))+'</section>'
 }).join("")+'</div><p>Each asset, direction and mode retains the latest 30 paper entry windows with closed trades since this upgrade. After ten completed windows, a negative net and losses in most windows reduce ranking by up to ten points. This never raises the stake. Improvement is unproven.</p><section class="box">'+confidence()+'</section>'
}
function challenge(){
 return '<h2>$10 Challenge · independent paper mission</h2><p>Reach $25 in eligible entry volume. After closing the position, bank the remaining balance and unlock one simulated $25 credit. Positive credit-stage results go to savings.</p>'+botCards(true)+'<section class="box line"><h3>Challenge activity</h3><button onclick="filters={bot:\'\',asset:\'\',action:\'\',days:\'\'};render()">Clear filters</button>'+historyTable()+'</section>'
}
function opportunities(){return '<h2>Opportunities · paper candidates</h2><div class="pair"><section class="box">'+radar()+'</section><section class="box">'+whales()+'</section></div><section class="box line">'+decisionRows(["WATCH","PROPOSE","REJECT"])+'</section>'}
function decisionRows(actions){
 return table(["UTC","Bot","Asset","Action","Side","Reason"],records.map((e,i)=>({e,i})).filter(x=>actions.includes(x.e.action)).slice(-100).reverse().map(({e,i})=>tr([clock(e.ts),D.wallets[e.i].name,e.a==="COMBO"?"COMBO":tag(e.a),e.action,side(e.side??e.position?.side),esc(e.reason)],"eventDetails(records["+i+"])")))
}
function riskPage(){return '<h2>Risk Radar</h2><div class="pair"><section class="box">'+risk()+radar()+'</section><section class="box">'+notices(8)+'</section></div>'+recovery()}
function directional12(){
 return '<section class="box"><h2>Direction at settlement</h2>'+["BUY UP","BUY DOWN","SCOUT UP","SCOUT DOWN"].map(k=>{
  let [h,n]=D.directions?.[k]||[0,0]
  return row(k,(n>=10?Math.round(100*h/n)+"% · ":"")+h+" / "+n+" correct")
 }).join("")+'<p>Each side is measured against final outcomes from this version. Forecast confidence remains uncalibrated.</p></section>'
}
function signals(){return '<section class="box">'+deskWidget()+'</section>'+directional12()+ '<h2>Signals v3 · desk journal</h2>'+deskConfidence()+'<h3>Separate bot history</h3><div class="pair"><section class="box">'+confidence()+'</section><section class="box">'+activity()+'</section></div><section class="box line">'+decisionRows(["WATCH","BUY","SELL","SETTLE","SCORE"])+'</section>'}
function results(){return '<h2>Performance · simulated</h2><p>Closed trades only · BE means break-even. Net includes modeled fees.</p><div class="cards">'+D.wallets.map(w=>'<article class="box"><h3>'+esc(w.name)+'</h3>'+wl13(w)+'</article>').join("")+'</div>'+deskConfidence()+'<section class="box">'+filterBar()+performance()+historyTable()+'</section>'}
function studies(){return '<section class="box"><h2>Research</h2><div class="bar"><button onclick="research(\'historical\')">100 historical windows</button><button onclick="research(\'trial\')">Forward test</button><button onclick="research(\'runs\')">Original runs</button><button onclick="research(\'studies\')">UP / DOWN audit</button><button onclick="comparison()">Peer experiment</button><a href="/archive" target="_blank" rel="noopener">v0.3 recorded replay</a></div></section>'+recovery()}
function timed(){
 let start=read("ten"+D.run),left=start?Math.max(0,Math.ceil(start+600-now())):0;
 let rows=records.filter(e=>start&&e.ts>=start&&e.ts<start+600);
 return '<section class="box"><h2>10-minute review · existing wallets only</h2><p>Tracks a timed segment of the five running wallets. No extra fills or resets. Net includes trades closed during the segment, including earlier positions. Data gaps remain gaps.</p>'+
 (left?'<div class="big">'+Math.floor(left/60)+':'+String(left%60).padStart(2,"0")+'</div>':'<button onclick="persist(\'ten\'+D.run,now());render()">Record next 10 minutes</button>')+
 (start?'<p>Start '+stamp(start)+' UTC · '+rows.length+' logged events</p>'+table(["Wallet","Buys","Closed","Realized net"],D.wallets.map(w=>{
 let r=rows.filter(e=>e.i===w.i),done=r.filter(e=>e.net!=null);
 return tr([w.name,r.filter(e=>e.action==="BUY").length,done.length,money(done.reduce((n,e)=>n+e.net,0))])
 }))+'<button onclick="exportTen()">Export segment</button>':"")+'</section>'
}
function exportTen(){let s=read("ten"+D.run);download(records.filter(e=>e.ts>=s&&e.ts<s+600),"segment-"+D.run)}

function stopAudio(){
 ++sequence;
 for(const s of voiceSources){try{s.stop()}catch{}}
 voiceSources=[];voiceEnd=0;window.speechSynthesis?.cancel()
}
async function speakCalls(calls){
 if(!armed||!calls.length)return;
 const words=calls.flatMap(r=>r.words),epoch=sequence;
 if(prefs.speech==="Device"&&window.speechSynthesis){
   return say(words.map(k=>({WELCOME:"Welcome to the Quantum Computing Milker",ONLINE:"Bitcoin quotes live",WAITING:"Waiting for fresh Bitcoin quotes",BOOK:"Waiting for both sides of the Bitcoin contract",PAUSED:"Bitcoin contract feed delayed"}[k]||k)).join(". "));
 }
 try{
  audio??=new AudioContext();await audio.resume();
  const buffers=await Promise.all(words.map(k=>{
   if(!clips.has(k)){
    const bytes=Uint8Array.from(atob(window.deskClips[k]),c=>c.charCodeAt(0));
    clips.set(k,audio.decodeAudioData(bytes.buffer));
   }
   return clips.get(k)
  }));
  if(epoch!==sequence||!armed||audio.state!=="running")return false;
  if(voiceEnd>audio.currentTime+.5 && calls.some(x=>["REVERSAL","EXIT","BUY"].includes(x.kind)))stopAudio();
  let start=Math.max(audio.currentTime+.03,voiceEnd);
  for(const [index,b] of buffers.entries()){
   let src=audio.createBufferSource(),gain=audio.createGain();
   gain.gain.value=(prefs.loudness||100)/100;
   src.buffer=b;src.connect(gain).connect(audio.destination);
   const audioGeneration=sequence
   src.onended=()=>{
    voiceSources=voiceSources.filter(v=>v!==src)
    if(index===buffers.length-1&&calls.at(-1).kind&&audioGeneration===sequence){
       played13=calls.at(-1).words.join(" ");playedAt13=Date.now()
       $("speak").title=audioReport()
    }
   };
   voiceSources.push(src);src.start(start);start+=b.duration+.085
  }
  voiceEnd=start+.18;return true
 }catch{toast("Audio unavailable · check Chrome sound permissions");return say(words.join(" "))}
}
function testVoice(){stopAudio();armed=true;speakCalls([{words:["TEST"]}])}
function deskLabel(a){
 const s=D.desk?.[a]||{},q=quote(a),valid=status(a)==="LIVE";
 const open=s.position&&valid&&q?.ticker===s.position.ticker;
 const recent=valid&&now()-s.time<20;
 const txt=open?"OPEN "+(s.position.side?"DOWN":"UP"):recent?s.last+" "+(s.side||""):"Watching";
 return '<div class="deskline" data-motion="desk'+a+'"><strong>'+txt+'</strong> <b class="'+tone(open?s.mark:0)+'">'+(open&&s.mark!=null?money(s.mark)+" exit net":money(s.net??0)+" closed")+'</b></div>'
}
function latestCall(){
 let r=D.deskLog?.[0];
 return r?esc(r.a+" · "+r.kind+" · "+r.text)+" · "+clock(r.ts)+" UTC":"Desk · collecting evidence for the first call"
}
function journal(){
 return (D.deskLog||[]).map((r,i)=>({r,i})).slice(0,16).map(({r,i})=>
 '<button class="feed" onclick="deskEvidence('+i+')">'+tag(r.a)+' <b>'+r.kind+'</b> · '+clock(r.ts)+'<br>'+esc(r.text)+'</button>').join("")||empty("Waiting for desk signals")
}
function deskConfidence(){
 return '<h3>Live Desk · closed paper units</h3><p>Realized net includes modeled fees. Bars show progress to ten closes, not forecast probabilities. Confidence remains uncalibrated.</p>'+assets.map(a=>{
 const s=D.desk?.[a]||{};
 return row(tag(a),(s.wins||0)+" positive / "+(s.n||0)+" closed · "+money(s.net||0))+meter((s.n||0)*10,color(a))
 }).join("")
}
function priceValid(p){
 const q=p.legs?D.frame.comboBooks?.[p.ticker]:quote(p.a);
 return !frozen&&!err&&!D.error&&q&&q.ticker===p.ticker&&now()<q.end&&now()-q.ts<=10&&now()-q.ts+Math.max(0,q.lag||0)<=12
}
function ticket(w){
 const p=w.position,study=w.study;
 let valid=p&&priceValid(p)&&w.exit,net=valid?w.exit[0]-w.exit[1]-w.committed:null;
 let out='';
 if(study&&!p){
  out+='<h3>Leg tracker · '+(study.entered?"priced entry recorded":"unpriced study")+'</h3>';
  for(let l of study.legs){
   let q=quote(l.a),ok=status(l.a)==="LIVE"&&q?.ticker===l.ticker;
   const v=ok?(l.side?1000-q.s:q.b):null;
   out+='<div data-motion="leg'+w.i+l.a+'">'+row(tag(l.a)+" "+side(l.side),l.hit!=null?(l.hit?"Correct":"Missed"):ok?ct(v)+" bid":"Pending",l.hit==null?"":l.hit?"up":"dn")+"</div>";
   if(ok)out+=meter(v/10,color(l.a))
  }
  out+=row("All legs correct",(w.studyScore?.[0]||0)+" / "+(w.studyScore?.[1]||0)+" resolved")
 }
 if(p){
   out+='<div class="contract" data-motion="position'+w.i+'">'+row("Time to close",Math.max(0,Math.ceil(p.end-now()))+"s")+meter((p.end-now())/9)+row("Exit net",money(net),tone(net))+'</div>'
 }
 if(p||study)out+='<button class="cash" '+(valid?'onclick="requestExit('+w.i+')"':'disabled')+'>'+(valid?'Paper cash out · '+money(w.exit[0]-w.exit[1]):!p?'No open contract':'Exit quote unavailable')+'</button>';
 return out
}
async function requestExit(i){
 const w=D.wallets[i],p=w.position;
 if(!p||!priceValid(p)||!w.exit)return toast("Wait for a fresh bid");
 const floor=w.exit[0]-w.exit[1];
 if(!confirm("Request paper cash out for "+w.name+"? Minimum proceeds "+money(floor)+" after exit fee. Expires after one scan or 15 seconds."))return;
 try{
  const res=await fetch("/paper-exit",{method:"POST",headers:{"Content-Type":"application/json","X-Paper":D.token},body:JSON.stringify({i,decision:p.decision,ticker:p.ticker,floor})});
  toast(res.ok?"Requested · verify a SELL in the bot feed":"Quote changed or expired. Refresh the position.")
 }catch{toast("No confirmation. Check the bot feed.")}
}

function deskEvidence(i){
 const r=D.deskLog[i];
 modal(r.a+" · "+r.kind+" · "+stamp(r.ts)+" UTC",'<button onclick="market(\''+r.a+'\')">Open market</button><p>'+esc(r.text)+'</p>'+pretty(r.evidence))
}

function testCalls(){
 stopAudio();armed=true;
 speakCalls([{words:["DEMO","BTC","BUY","UP","REVERSAL","EXIT","DEMO"]}])
}

function testRoute13(){
 if(!armed){toast("Unmute voice first");return}
 beginSound()
 speech12.push({kind:"EXIT",words:["DEMO","BTC","EXIT","DOWN","LOSS"],ts:now()})
 drainSpeech()
}
