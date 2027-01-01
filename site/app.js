const DOOR = { companies:{ name:"Companies", one:"a company", tone:"lime", line:"See what a business sells, what it earns and how much it keeps." },
               concepts:{ name:"Concepts", one:"a concept", tone:"blue", line:"Money words in plain English, sorted by the job that uses them." } };
const FRESH_DAYS = 60;
const day = iso => new Date(iso + "T12:00").toLocaleDateString("en-GB", { day:"numeric", month:"long", year:"numeric" });
// How you would use a word. The first four never overlap, so every concept has exactly one of them
const KIND = { must:["Must know", "Learn these first."], everyday:["Everyday words", "You will meet these in the news, at the bank or in an app."], job:["On the job", "The words people use in daily work."], niche:["Deep cuts", "Specialist words, for later."],
               warning:["Warning signs", "Words that often mean trouble."], wild:["Wild names", "They sound made up. They are not."], formula:["Has a formula", "Bring a calculator."] };
const MAIN = ["must", "everyday", "job", "niche"];
let ITEMS = [], FEED = [], JOBS = [];
const byId = new Map();
function makeItems(companies, concepts, sorted) {
  JOBS = sorted.jobs;
  const jobsOf = t => [...new Set([sorted.home_job[t.category], ...JOBS.filter(j => j.terms.includes(t.id)).map(j => j.name)])];
  const kindsOf = t => [MAIN.find(k => sorted.kinds[k]?.includes(t.id)) || "job", ...["warning", "wild"].filter(k => sorted.kinds[k].includes(t.id)), ...(t.formula ? ["formula"] : [])];
  byId.clear();
  const withClip = (x, clip) => { if (clip) { [x.scene, x.hook, x.facts] = clip; x.niche = SCENE_NICHE[x.scene]; } return x; };
  const terms = Object.entries(concepts).map(([id, t]) => withClip({ id, door:"concepts", name:t.term, tag:jobsOf(t)[0], group:jobsOf(t)[0], jobs:jobsOf(t), kinds:kindsOf(t), level:t.difficulty, hook:t.one_liner, mean:t.one_liner, quiz:t.quiz, related:t.related || [], sources:t.sources || [],
    read:[["In plain English", t.explanation], ["An example", t.example], ["The formula", t.formula], ["The common mistake", t.common_mistake]].filter(r => r[1]) }, Object.hasOwn(CONCEPT_CLIPS, id) && CONCEPT_CLIPS[id]));
  const firms = Object.entries(companies).map(([id, c]) => { const clip = companyClip(id, c);
    return withClip({ id, door:"companies", name:c.name, tag:[id, c.sector].filter(Boolean).join(", "), group:c.sector, fresh:["10-K", "10-Q"].some(f => c.filings[f] && Date.now() - new Date(c.filings[f].filed) < FRESH_DAYS * 864e5), hook:c.about, mean:clip ? clip[3] : c.about, risk:c.risk, as_of:c.as_of, firm:c, related:[], sources:["SEC filings", ...(c.source ? ["Wikipedia"] : [])],
      read:[["What it does", c.about], ...c.cards.map(k => [`${k.label}: ${k.value}`, k.hint]), ["What could go wrong?", c.risk]].filter(r => r[1]) }, clip); });
  // One concept, then one company, for as long as both last
  const seen = new Set(), clips = [terms, firms].map(l => l.filter(x => x.scene && !seen.has(x.read[0][1]) && seen.add(x.read[0][1]))), mixed = []; // two share classes, one clip
  for (let i = 0; i < Math.max(...clips.map(l => l.length)); i++) clips.forEach(l => l[i] && mixed.push(l[i]));
  FEED = mixed;
  ITEMS = [...new Set([...mixed, ...terms, ...firms])];
  ITEMS.forEach(x => byId.set(x.id, x));
}

const ART = {
 cars:`<rect width="160" height="80" fill="#26303a"/><g transform="translate(78 54)">${car("#ff5a36")}</g>`,
 perfume:`<rect width="160" height="80" fill="#f4b6a6"/><rect x="58" y="26" width="44" height="46" rx="6" fill="#fff"/><rect x="58" y="46" width="44" height="26" rx="6" fill="#d9683c"/><rect x="71" y="10" width="18" height="14" fill="#111"/>`,
 monsters:`<rect width="160" height="80" fill="#2f8f6b"/><path d="M48 76q0-52 32-52t32 52z" fill="#ffd447"/><path d="M56 34l-8-22 20 14zM104 34l8-22-20 14z" fill="#ffd447"/><circle cx="70" cy="46" r="4"/><circle cx="90" cy="46" r="4"/>`,
 memes:`<rect width="160" height="80" fill="#fff"/><path d="M80 0v80" stroke="#111" stroke-width="3"/><circle cx="40" cy="38" r="20" fill="#ffd9b8"/><path d="M30 44q10 10 20 0" fill="none" stroke="#111" stroke-width="3"/><circle cx="120" cy="38" r="20" fill="#ffd9b8"/><path d="M110 50q10-10 20 0" fill="none" stroke="#111" stroke-width="3"/>` };
const $ = s => document.querySelector(s), app = $("#app"), find = id => byId.get(id);
let saved = []; try { saved = JSON.parse(localStorage.getItem("finlens-saved")) || []; } catch {}
if (!Array.isArray(saved)) saved = [];
const place = {}; // feed address -> clip last on screen
let io, story, picked = "AAPL", limit = 30;
const still = matchMedia("(prefers-reduced-motion:reduce)");
// Each filter: key, heading, choices as [id, label, test]. Choices in one filter widen the list; separate filters narrow it.
const between = (f, lo, hi) => x => f(x) != null && f(x) >= lo && f(x) < hi, keepsOf = x => x.firm.margin, salesOf = x => x.firm.sales || null, growthOf = x => x.firm.growth;
const mine = ["saved", "Saved by me", x => saved.includes(x.id)], clip = ["clip", "Has a clip", x => x.scene];
const FILTERS = {
  companies:[["size", "Sales in the last year", [["giant", "Over $100B", between(salesOf, 1e11, Infinity)], ["large", "$25B to $100B", between(salesOf, 25e9, 1e11)], ["mid", "$10B to $25B", between(salesOf, 1e10, 25e9)], ["small", "Under $10B", between(salesOf, -Infinity, 1e10)]]],
             ["keep", "Kept from every $1", [["loss", "Loses money", between(keepsOf, -Infinity, 0)], ["low", "Under 5\u00a2", between(keepsOf, 0, .05)], ["some", "5\u00a2 to 15\u00a2", between(keepsOf, .05, .15)], ["good", "15\u00a2 to 30\u00a2", between(keepsOf, .15, .3)], ["high", "30\u00a2 or more", between(keepsOf, .3, Infinity)]]],
             ["grow", "Sales growth", [["down", "Shrinking", between(growthOf, -Infinity, 0)], ["slow", "Up to 10%", between(growthOf, 0, .1)], ["fast", "10% or more", between(growthOf, .1, Infinity)]]],
             ["more", "Show only", [["fresh", `Report in the last ${FRESH_DAYS} days`, x => x.fresh], clip, mine]]],
  concepts:[["level", "How hard it is", ["Easy", "Intermediate", "Advanced"].map(l => [l, l, x => x.level === l])], ["more", "Show only", [clip, mine]]] };
const LEVELS = ["Easy", "Intermediate", "Advanced"], byName = (a, b) => a.name.localeCompare(b.name), high = f => (a, b) => (f(b) ?? -Infinity) - (f(a) ?? -Infinity);
const SORTS = { companies:{ big:["Biggest", high(salesOf)], keep:["Keeps the most", high(keepsOf)], grow:["Growing fastest", high(growthOf)], name:["A to Z", byName] },
                concepts:{ key:["Most important", (a, b) => MAIN.indexOf(a.kinds[0]) - MAIN.indexOf(b.kinds[0])], easy:["Easiest first", (a, b) => LEVELS.indexOf(a.level) - LEVELS.indexOf(b.level)], name:["A to Z", byName] } };
const fresh = { companies:() => ({ on:[], sort:"big" }), concepts:() => ({ on:[], sort:"key" }) }, filters = { companies:fresh.companies(), concepts:fresh.concepts() };
const draw = x => `<svg viewBox="0 0 360 640" aria-hidden="true">${SCENES[x.scene](x.facts)}</svg>`;
const stage = (x, now) => `<button class="stage" data-stage="${x.id}" aria-label="Pause or play: ${esc(x.hook)}">${now ? draw(x) : ""}</button>`;
const saveBtn = x => `<button class="btn" data-save="${x.id}" aria-pressed="${saved.includes(x.id)}">${saved.includes(x.id) ? "Saved" : "Save"}</button>`;
const note = x => x.risk ? `<p>Risk: ${esc(x.risk)} As of ${day(x.as_of)}.</p>` : "";
const quiz = (x, i) => { const q = x.quiz[i]; return `<h2>${esc(q.question)}</h2><div class="opts" data-quiz="${x.id}" data-n="${i}">${q.options.map((o, n) => `<button class="btn" data-ans="${n}">${esc(o)}</button>`).join("")}</div><p role="status"></p>`; };
const big = v => v == null ? "Not reported" : `${v < 0 ? "-" : ""}$${Math.abs(v) >= 1e9 ? (Math.abs(v) / 1e9).toFixed(1) + "B" : (Math.abs(v) / 1e6).toFixed(0) + "M"}`;
const table = (title, rows, cols, size) => rows.length ? `<section class="glass pad ${size}"><h2>${title}</h2><div class="scroll" tabindex="0" role="region" aria-label="${title}"><table><thead><tr><th scope="col">Period to</th>${cols.map(([h]) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${rows.slice().reverse().map(r => `<tr><th scope="row">${day(r.end)}</th>${cols.map(([, f]) => `<td>${big(f(r))}</td>`).join("")}</tr>`).join("")}</tbody></table></div></section>` : "";
const bars = rows => { const top = Math.max(...rows.map(r => r.revenue || 0)); return top ? `<div class="bars" aria-hidden="true">${rows.map(r => `<div title="${r.end.slice(0, 4)}: sales ${big(r.revenue)}, profit ${big(r.net_income)}"><span>${big(r.revenue)}</span><i style="height:${Math.max(0, r.revenue || 0) / top * 9}rem"><b style="height:${Math.min(100, Math.max(0, r.net_income / (r.revenue || top) * 100))}%"></b></i><span>${r.end.slice(0, 4)}</span></div>`).join("")}</div>` : ""; };
// Small bars from a zero line; losses hang below it in outline
const spark = (rows, f, show) => { const v = rows.map(f), known = v.filter(n => n != null); if (known.length < 2) return "";
  const hi = Math.max(0, ...known), lo = Math.min(0, ...known), span = hi - lo || 1, zero = 2 + hi / span * 36;
  return `<svg class="spark" viewBox="0 0 ${v.length * 22} 42" aria-hidden="true">${v.map((n, i) => n == null ? "" : `<g><title>${rows[i].end.slice(0, 4)}: ${show(n)}</title><rect x="${i * 22 + 2}" y="0" width="18" height="42" fill="transparent"/><rect class="b${n < 0 ? " loss" : ""}" x="${i * 22 + 2}" y="${n < 0 ? zero : zero - n / span * 36}" width="18" height="${Math.max(1.5, Math.abs(n) / span * 36)}" rx="2"/></g>`).join("")}</svg><small>${rows[0].end.slice(0, 4)} to ${rows.at(-1).end.slice(0, 4)}</small>`; };
const TREND = { "Sales":[r => r.revenue, big], "Profit":[r => r.net_income, big], "Profit margin":[r => r.revenue && r.net_income != null ? r.net_income / r.revenue : null, n => `${(n * 100).toFixed(1)}%`], "Free cash flow":[r => r.operating_cash != null && r.capex != null ? r.operating_cash - r.capex : null, big] };
const link = (url, text) => /^https?:\/\//.test(url || "") ? `<a class="btn" href="${esc(url)}" target="_blank" rel="noopener">${text}</a>` : "";
const dollar = x => { const m = x.firm.margin; if (m == null || m > 1) return ""; const n = Math.round(m * 100);
  return `<section class="glass pad third"><h2>Where $1 of sales goes</h2>${m < 0 ? `<p class="huge">It lost money.</p><p>Costs were bigger than sales over the last four quarters.</p>` : `<div class="waffle" aria-hidden="true">${Array.from({ length:100 }, (_, i) => `<i${i < n ? ' class="on"' : ""}></i>`).join("")}</div><p><strong>${n}\u00a2 kept</strong> as profit, ${100 - n}\u00a2 for costs and tax.</p>`}</section>`; };
const dashboard = x => { const c = x.firm, f = c.filings; return `<div class="dash">
  <section class="glass pad most"><h2>Stock price</h2><div class="chart" data-chart="${esc(c.chart)}"><p>Loading the price chart. If it stays empty, TradingView is blocked or offline.</p></div><p class="muted">Prices are about 15 minutes behind. Chart by TradingView, which can see that you opened it.</p></section>
  <div class="third stack">${dollar(x)}${c.risk ? `<section class="glass pad watch"><h2>What could go wrong?</h2><p>${esc(c.risk)}</p></section>` : ""}</div>
  ${c.missing_period ? `<p class="glass pad flag">The report for the period to ${day(c.missing_period)} is out, but the SEC's data service does not have its figures yet. Open the filing below for the newest numbers.</p>` : ""}
  <h2 class="full">Key numbers</h2><dl class="facts">${c.cards.map(k => `<div class="glass pad"><dt>${esc(k.label)}</dt><dd><strong>${esc(k.value)}</strong>${TREND[k.label] ? spark(c.annual, ...TREND[k.label]) : ""}<span>${esc(k.hint)}</span></dd></div>`).join("")}</dl>
  ${bars(c.annual) ? `<section class="glass pad full"><h2>Sales and profit by year</h2>${bars(c.annual)}<p class="muted">Blue is sales. The black part is what was left as profit. No black part means a loss, or profit too small to see.</p></section>` : ""}
  ${table("Year by year", c.annual, [["Sales", r => r.revenue], ["Operating profit", r => r.operating_income], ["Profit", r => r.net_income], ["Cash from business", r => r.operating_cash], ["Spent on equipment", r => r.capex]], "full")}
  ${table("Recent quarters", c.quarters, [["Sales", r => r.revenue], ["Profit", r => r.net_income]], "half")}
  ${table("What it owns and owes", [c.balance], [["Owns", r => r.assets], ["Cash", r => r.cash], ["Long-term debt", r => r.long_term_debt], ["Belongs to shareholders", r => r.equity]], "half")}
  <section class="glass pad full"><h2>Official sources</h2><div class="row">${link(c.investors, "Investor relations")}${link(c.website, "Company website")}${[["10-K", "Annual report"], ["10-Q", "Quarterly report"], ["8-K", "Latest company news"]].map(([k, t]) => f[k] ? link(f[k].url, `${t}, ${day(f[k].filed)}`) : "").join("")}</div>
  <p class="muted">Figures come from company reports filed with the SEC, newest balance sheet ${day(c.as_of)}. \u201cNot reported\u201d means the company does not give that figure in a standard form. For learning, not investment advice.</p></section></div>`; };
function drawChart() {
  const box = $("[data-chart]"); if (!box) return;
  import("https://widgets.tradingview-widget.com/w/en/tv-advanced-chart.js").then(() => { const el = document.createElement("tv-advanced-chart"); el.setAttribute("symbol", box.dataset.chart); el.setAttribute("interval", "1D"); box.replaceChildren(el); })
    .catch(() => { box.innerHTML = "<p>The price chart could not load. The company figures below still work.</p>"; });
}
const badges = x => `${x.fresh ? `<span class="badge new">New report</span>` : ""}${x.kinds ? `<span class="badge ${x.kinds[0]}">${KIND[x.kinds[0]][0]}</span>` : ""}${x.level ? `<span class="badge">${esc(x.level)}</span>` : ""}${x.scene ? `<span class="badge">Clip</span>` : ""}`;
const page = x => `#/t/${x.id}/${x.firm ? "dashboard" : "read"}`;
const card = x => `<li class="item glass"><div class="row meta">${x.firm ? `<span class="tile">${esc(x.id)}</span>` : ""}${badges(x)}</div><h3><a href="${page(x)}">${esc(x.name)}</a></h3>${x.firm ? `<p class="muted">${esc(x.group)}</p><div class="mini"><div><strong>${x.firm.margin >= 0 && x.firm.margin <= 1 ? `${Math.round(x.firm.margin * 100)}\u00a2` : x.firm.margin < 0 ? "Loss" : "\u2013"}</strong><small>kept from $1</small></div><div>${spark(x.firm.annual, ...TREND.Sales).replace("<small>", "<small>Sales, ")}</div></div>` : `<p>${esc(x.mean)}</p>`}<div class="row acts">${x.scene ? `<a class="btn" href="#/t/${x.id}/watch">Watch</a>` : ""}<a class="btn" href="#/t/${x.id}/deck">Slides</a>${saveBtn(x)}</div></li>`;
const grid = list => `<ul class="cards">${list.map(card).join("")}</ul>`;
const rows = list => !list.length ? `<p class="glass pad">${here === "saved" ? "Nothing saved yet. Tap Save on any card." : "Nothing matches. Clear a filter to see more."}</p>` : grid(list.slice(0, limit)) + (list.length > limit ? `<div class="more-row"><p>Showing ${limit} of ${list.length}.</p><button class="btn" data-more>Show 30 more</button></div>` : "");
const thumb = on => on ? '<i class="thumb"></i>' : "";
const seg = (label, items) => `<div class="seg" role="group" aria-label="${label}">${items.map(([href, text, on]) => `<a href="${href}" ${on ? 'aria-current="true"' : ""}>${thumb(on)}<span>${text}</span></a>`).join("")}</div>`;
const crumbs = (...trail) => `<nav class="crumbs" aria-label="Breadcrumb"><ol>${[["#/", "Home"], ...trail].map(([href, text], i, all) => `<li>${i === all.length - 1 ? `<span aria-current="page">${esc(text)}</span>` : `<a href="${href}">${esc(text)}</a>`}</li>`).join("")}</ol></nav>`;
const comboBox = (id, label, hint = "") => `<div class="combo" id="${id}"><label for="${id}-in">${label}</label><input id="${id}-in" type="text" role="combobox" autocomplete="off" aria-expanded="false" aria-autocomplete="list" aria-controls="${id}-list" placeholder="${hint}"><ul role="listbox" id="${id}-list" aria-label="${label}" hidden></ul></div>`;
const groups = k => k === "concepts" ? JOBS.map(j => j.name) : [...new Set(ITEMS.filter(x => x.door === k).map(x => x.group))].sort();
const groupLink = (k, g, kind) => `#/${k}/${encodeURIComponent(g || "all")}${kind ? `/${kind}` : ""}`;
const search = (text, list) => { const rank = x => x.id.toLowerCase() === text ? 0 : x.name.toLowerCase().startsWith(text) ? 1 : x.name.toLowerCase().includes(text) ? 2 : 3;
  return text ? list.filter(x => `${x.name} ${x.id} ${x.tag} ${x.hook}`.toLowerCase().includes(text)).sort((a, b) => rank(a) - rank(b)) : list; };
const choices = list => text => search(text, list).map(x => ({ name:x.name, note:x.firm ? x.id : x.group, value:x.id }));

/* A text box with suggestions: arrow keys move, Enter picks, Escape closes */
function combo(root, source, pick) {
  const input = root.querySelector("input"), list = root.querySelector("ul"); let hits = [], at = 0;
  const close = () => { list.hidden = true; input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant"); };
  const mark = () => { [...list.children].forEach((el, i) => el.setAttribute("aria-selected", i === at)); const el = list.children[at]; if (!hits.length) return; input.setAttribute("aria-activedescendant", el.id);
    if (el.offsetTop < list.scrollTop) list.scrollTop = el.offsetTop; else if (el.offsetTop + el.offsetHeight > list.scrollTop + list.clientHeight) list.scrollTop = el.offsetTop + el.offsetHeight - list.clientHeight; };
  const open = () => { hits = source(input.value.trim().toLowerCase()).slice(0, 12); at = 0; list.hidden = false; input.setAttribute("aria-expanded", "true");
    list.innerHTML = hits.map((h, i) => `<li role="option" id="${list.id}-${i}">${esc(h.name)}${h.note ? `<small>${esc(h.note)}</small>` : ""}</li>`).join("") || `<li role="option" aria-disabled="true">No match. Try a shorter word.</li>`; mark(); };
  const choose = i => { const h = hits[i]; if (!h) return; input.value = h.name; close(); pick(h.value); };
  input.oninput = open; input.onclick = () => { input.select(); open(); }; input.onblur = close;
  input.onkeydown = e => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (list.hidden) open(); else if (hits.length) { at = (at + (e.key === "ArrowDown" ? 1 : -1) + hits.length) % hits.length; mark(); } }
    else if (e.key === "Enter" && !list.hidden) { e.preventDefault(); choose(at); }
    else if (e.key === "Escape" && !list.hidden) { e.stopPropagation(); close(); } };
  list.onpointerdown = e => e.preventDefault(); // keep focus in the box while tapping
  list.onclick = e => choose([...list.children].indexOf(e.target.closest("li")));
  return open;
}

/* Home */
const cents = x => Math.round(x.firm.margin * 100);
const keeps = x => cents(x) < 1 ? "less than 1 cent" : `${cents(x)} cent${cents(x) === 1 ? "" : "s"}`;
const short = x => x.name.replace(/ \(.*\)|,? (Inc\.?|Company|Corporation|Corp\.?|plc)(?= |$)/g, "").trim();
const earners = () => ITEMS.filter(x => x.firm && x.firm.margin >= 0 && x.firm.margin <= 1);
const count = k => ITEMS.filter(x => x.door === k).length;
const proof = x => `<div class="glass pad wide"><h3>${esc(short(x))} keeps ${keeps(x)} of every $1</h3>${bars(x.firm.annual)}<p class="muted">Blue is sales. Black is what it kept.</p></div>${x.firm.cards.slice(0, 4).map(c => `<div class="glass pad"><p>${esc(c.label)}</p><strong class="huge">${esc(c.value)}</strong><p class="muted">${esc(c.hint)}</p></div>`).join("")}`;
const fan = x => [[x.name, x.hook], ...x.read.slice(1, 3)].map(([h, p], i) => `<section class="slide" style="--n:${i}"><h3>${esc(h)}</h3><p>${esc(p)}</p></section>`).join("");
const door = k => `<a class="door" href="#/${k}"><h2>${DOOR[k].name}</h2><p>${DOOR[k].line}</p><span class="btn">${k === "companies" ? "Explore S&amp;P 500 companies" : `Learn ${count(k)} money words`}</span></a>`;
const jobCard = (j, i = 0) => `<a class="glass job up" style="--i:${i % 4}" href="${groupLink("concepts", j.name)}"><h3>${esc(j.name)}</h3><p>${esc(j.line)}</p><p class="first">Start with ${j.terms.map(find).filter(x => x.kinds[0] === "must").slice(0, 2).map(x => esc(x.name)).join(" and ")}</p><span class="badge">${j.terms.length} words</span></a>`;
function home() {
  const firm = find(picked), apple = find("AAPL"), clips = ["mkt-beta", "AAPL", "pe-leveraged-buyout", "pf-50-30-20-rule", "MCD", "acct-free-cash-flow", "acct-gross-margin", "mkt-short-selling"].map(find).filter(x => x?.scene);
  return `<section class="story" data-at="0" aria-label="What FinLens does"><div class="pin"><div class="tell"><div class="steps">
    <div class="step on"><h1 tabindex="-1">Learn finance by scrolling.</h1><p>Short clips, plain English and ready-made slides. Start with a company or a concept.</p></div>
    <div class="step"><h2>Apple keeps ${keeps(apple)} of every $1.</h2><p>Every company page shows you where the money goes.</p></div>
    <div class="step"><h2>Split your pay 50, 30, 20.</h2><p>Every concept page turns a money word into something you can use.</p></div>
  </div><div class="coins" aria-hidden="true"><canvas></canvas></div></div><div class="doors">${door("companies")}${door("concepts")}</div></div></section>
 <section class="part" data-in><div><h2>One topic. Four ways in.</h2><div class="bento">
   <a class="glass up clip" style="--i:0" href="#/t/AAPL/watch">${draw(apple)}<h3>Watch</h3></a>
   <a class="glass pad up" style="--i:1" href="#/t/AAPL/read"><h3>Read</h3><p>${esc(apple.read[0][1])}</p></a>
   <a class="glass pad up" style="--i:2" href="#/t/AAPL/dashboard"><h3>Dashboard</h3><strong class="huge">${esc(apple.firm.cards[0].value)}</strong>${spark(apple.firm.annual, ...TREND.Sales).replace("<small>", "<small>Apple sales, ")}</a>
   <a class="glass pad up" style="--i:3" href="#/t/AAPL/deck"><h3>Slides</h3><div class="slide"><strong>Apple Inc.</strong><span>${esc(apple.hook)}</span></div><p>A PowerPoint to download and edit for class.</p></a></div></div></section>
 <section class="part ink" data-in><div><h2>One idea per swipe.</h2><div class="strip" tabindex="0" role="region" aria-label="Clips, scroll sideways">${clips.map((x, i) => `<a class="up" style="--i:${Math.min(i, 4)}" href="#/t/${x.id}/watch" aria-label="Watch: ${esc(x.name)}, ${esc(x.hook)}">${draw(x)}</a>`).join("")}</div><a class="btn" href="#/scroll/all/all">Scroll every clip</a></div></section>
 <section class="part" data-in><div><h2>Learn the words of your future job.</h2><div class="jobs">${JOBS.slice(0, 4).map(jobCard).join("")}</div><a class="btn main" href="#/concepts">See all ${JOBS.length} job areas</a></div></section>
 <section class="part lime" data-in><div><h2>Try a company you know.</h2>${comboBox("try", "Pick a company", "Nike, Netflix, Visa")}<div class="proof up" id="proof" aria-live="polite">${proof(firm)}</div><div class="row"><a class="btn main" id="more-on" href="${page(firm)}">Open the ${esc(short(firm))} dashboard</a><a class="btn" id="grab" href="decks/${firm.id}.pptx" download>Download the slides</a></div></div></section>
 <section class="part" data-in><div class="two"><div><h2>Class tomorrow? Take the slides.</h2></div><div class="fan" id="fan" aria-hidden="true">${fan(firm)}</div></div></section>
 <section class="part blue" data-in><div class="two"><h2>Now split your own pay.</h2><div class="read glass pad">${quiz(find("pf-50-30-20-rule"), 0)}</div></div></section>
 <footer class="part ink foot"><div><h2>Keep the ones you like.</h2><p class="lead">Tap Save on any card and it waits for you in Saved.</p><div class="row"><a class="btn" href="#/saved">Open Saved</a></div><p>Company figures come from SEC filings, descriptions from Wikipedia and price charts from TradingView. FinLens is for learning, not investment advice.</p></div></footer>`;
}
function startHome() {
  const kept = cents(find("AAPL"));
  story = startStory($(".story"), [[[100, "silver"]], [[kept, "ink", `Kept: ${kept}`], [100 - kept, "silver", `Costs and tax: ${100 - kept}`]], [[50, "silver", "Needs: 50"], [30, "lime", "Wants: 30"], [20, "ink", "Savings: 20"]]], still.matches);
  combo($("#try"), choices(earners()), id => { const x = find(picked = id); $("#proof").innerHTML = proof(x); $("#fan").innerHTML = fan(x); $("#more-on").href = page(x); $("#more-on").textContent = `Open the ${short(x)} dashboard`; $("#grab").href = `decks/${id}.pptx`; });
}
// Each section plays its entrance once, in full, as soon as it comes into view
const enter = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add("in"); enter.unobserve(e.target); } }), { rootMargin:"0px 0px -12% 0px" });

/* Door pages */
const passes = (k, x, skip) => FILTERS[k].every(([key,, opts]) => { const on = key === skip ? [] : opts.filter(([id]) => filters[k].on.includes(`${key}:${id}`)); return !on.length || (key === "more" ? on.every(o => o[2](x)) : on.some(o => o[2](x))); });
const inPlace = (k, g, kind) => ITEMS.filter(x => x.door === k && (!g || (x.jobs ? x.jobs.includes(g) : x.group === g)) && (!kind || x.kinds.includes(kind)));
const matches = (k, g, kind) => inPlace(k, g, kind).filter(x => passes(k, x)).sort(SORTS[k][filters[k].sort][1]);
const chips = (label, items) => `<nav class="chips" aria-label="${label}">${items.map(([href, text, n, on]) => `<a class="btn" href="${href}" ${on ? 'aria-current="true"' : ""}>${esc(text)} <small>${n}</small></a>`).join("")}</nav>`;
const plain = k => !filters[k].on.length && filters[k].sort === Object.keys(SORTS[k])[0];
const labelOf = (k, id) => FILTERS[k].flatMap(([key,, opts]) => opts.map(o => [`${key}:${o[0]}`, o[1]])).find(o => o[0] === id)[1];
const tally = (k, n) => `<div class="tally"><p role="status"><strong>${n}</strong> ${k === "companies" ? (n === 1 ? "company" : "companies") : (n === 1 ? "word" : "words")}</p>${filters[k].on.map(id => `<button class="btn" data-opt="${id}" aria-label="Remove filter: ${esc(labelOf(k, id))}">${esc(labelOf(k, id))} <span aria-hidden="true">\u00d7</span></button>`).join("")}${filters[k].on.length ? `<button class="btn main" data-clear>Clear all</button>` : ""}</div>`;
const listing = (k, g, kind) => { const list = matches(k, g, kind); return tally(k, list.length) + shelved(k, g, kind, list); };
function shelved(k, g, kind, list) {
  if (k === "companies" || kind || !g || !plain(k)) return rows(list);
  return MAIN.map(m => [m, list.filter(x => x.kinds[0] === m)]).filter(([, l]) => l.length).map(([m, l]) => `<section class="shelf"><h2>${KIND[m][0]}</h2><p>${KIND[m][1]}</p>${grid(l)}</section>`).join("");
}
function shelves(k, g, kind) {
  if (k === "companies") return chips("Sectors", [["#/companies", "All", count(k), !g], ...groups(k).map(n => [groupLink(k, n), n, ITEMS.filter(x => x.group === n).length, n === g])]);
  const all = ITEMS.filter(x => x.kinds && (!g || x.jobs.includes(g)));
  return `${g || kind || !plain(k) ? "" : `<section class="shelf"><h2>Pick a job</h2><p>Every word that job uses, in one place.</p><div class="jobs">${JOBS.map(jobCard).join("")}</div></section><h2>Or pick by how you will use it</h2>`}${chips("Kinds of word", [[g ? groupLink(k, g) : "#/concepts", "All", all.length, !kind], ...Object.entries(KIND).map(([id, [name]]) => [groupLink(k, g, id), name, all.filter(x => x.kinds.includes(id)).length, id === kind]).filter(c => c[2])])}`;
}
// The filter panel: every choice shows how many results it would leave
function panel(k, g, kind) {
  const places = groups(k).map(n => [groupLink(k, n, kind), n, inPlace(k, n, kind).filter(x => passes(k, x)).length, n === g]);
  const links = (title, items) => `<fieldset><legend>${title}</legend><div class="row">${items.map(([href, text, n, on]) => `<a class="btn opt" href="${href}" ${on ? 'aria-current="true"' : ""}>${esc(text)} <small>${n}</small></a>`).join("")}</div></fieldset>`;
  const base = inPlace(k, g, kind), all = inPlace(k, g, "").filter(x => passes(k, x));
  return `${links(k === "companies" ? "Sector" : "Job", [[kind ? groupLink(k, "", kind) : `#/${k}`, "All", inPlace(k, "", kind).filter(x => passes(k, x)).length, !g], ...places])}
  ${k === "concepts" ? links("Kind of word", [[g ? groupLink(k, g) : `#/${k}`, "All", all.length, !kind], ...Object.entries(KIND).map(([id, [name]]) => [groupLink(k, g, id), name, all.filter(x => x.kinds.includes(id)).length, id === kind])]) : ""}
  ${FILTERS[k].map(([key, title, opts]) => { const rest = base.filter(x => passes(k, x, key)); return `<fieldset><legend>${title}</legend><div class="row">${opts.map(([id, text, test]) => `<button class="btn opt" data-opt="${key}:${id}" aria-pressed="${filters[k].on.includes(`${key}:${id}`)}">${esc(text)} <small>${rest.filter(test).length}</small></button>`).join("")}</div></fieldset>`; }).join("")}
  <fieldset><legend>Order</legend><div class="row">${Object.entries(SORTS[k]).map(([id, [text]]) => `<button class="btn opt" data-sort="${id}" aria-pressed="${filters[k].sort === id}">${text}</button>`).join("")}</div></fieldset>`;
}
const active = (k, g, kind) => { const n = !!g + !!kind + filters[k].on.length; return n ? `<span class="badge count">${n}</span>` : ""; };

const VIEW = {
 home,
 door:(k, g, kind) => `<header class="top ${DOOR[k].tone}"><div>${crumbs([`#/${k}`, DOOR[k].name], ...(g ? [[groupLink(k, g), g]] : []), ...(kind ? [["", KIND[kind][0]]] : []))}<h1 tabindex="-1">${esc(g || (kind ? KIND[kind][0] : DOOR[k].name))}</h1><p>${esc(g ? JOBS.find(j => j.name === g)?.line || "Biggest by sales first." : kind ? KIND[kind][1] : DOOR[k].line)}</p>${comboBox("q", `Find ${k === "companies" ? "a company by name or ticker" : "a concept"}`)}<div class="row"><button class="btn" data-drawer aria-expanded="false" aria-controls="drawer">Filters<span id="active">${active(k, g, kind)}</span></button><a class="btn main" href="#/scroll/${k}/all">Scroll clips</a></div></div></header>
  <section class="drawer" id="drawer" aria-label="Filters"><div><div class="wrap" id="panel">${panel(k, g, kind)}</div></div></section>
  <div class="wrap in" data-in><div id="shelves">${shelves(k, g, kind)}</div><div id="list">${listing(k, g, kind)}</div></div>`,
 target:(x,tab) => { const tabs = [...(x.scene ? ["watch"] : []), "read", ...(x.firm ? ["dashboard"] : []), "deck"]; if (!tabs.includes(tab)) tab = tabs[0];
   return `<header class="top ${DOOR[x.door].tone}"><div>${crumbs([`#/${x.door}`, DOOR[x.door].name], [groupLink(x.door, x.group), x.group], ["", x.firm ? x.id : x.name])}<h1 tabindex="-1">${esc(x.name)}</h1><p>${esc(x.scene ? x.hook : x.tag)}</p><div class="row">${badges(x)}</div></div></header><div class="wrap"><div class="tabs">${seg("View", tabs.map(t => [`#/t/${x.id}/${t}`, t === "deck" ? "Slides" : t[0].toUpperCase() + t.slice(1), t === tab]))}</div>${
   tab === "dashboard" ? dashboard(x) :
   tab === "read" ? `<div class="read glass pad">${x.read.map(([h,p]) => `<section><h2>${esc(h)}</h2><p>${esc(p)}</p></section>`).join("")}${x.quiz ? `<section class="read">${quiz(x, 0)}</section>` : ""}${x.jobs ? `<section><h2>Jobs that use it</h2><div class="row">${x.jobs.map(j => `<a class="btn" href="${groupLink("concepts", j)}">${esc(j)}</a>`).join("")}</div></section>` : ""}${x.related.some(find) ? `<section><h2>Related</h2><div class="row">${x.related.filter(find).map(id => `<a class="btn" href="#/t/${id}/read">${esc(find(id).name)}</a>`).join("")}</div></section>` : ""}<div class="row">${saveBtn(x)}</div><p class="muted">${x.as_of ? `Figures as of ${day(x.as_of)}. ` : ""}Sources: ${esc(x.sources.join(", "))}. ${x.firm?.source ? `Description from <a href="${esc(x.firm.source)}" target="_blank" rel="noopener">Wikipedia</a>, shortened, <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>. ` : ""}For learning, not investment advice.</p></div>`
 : tab === "deck" ? `<div class="slides" tabindex="0" role="region" aria-label="Deck slides, scroll sideways">${[[x.name, x.scene ? x.hook : x.mean], ...x.read].map(([h,p],i) => `<section class="slide ${i ? "" : DOOR[x.door].tone}"><h2>${esc(h)}</h2><p>${esc(p)}</p></section>`).join("")}</div><div class="row"><a class="btn main" href="decks/${x.id}.pptx" download>Download PowerPoint</a></div><p class="muted" style="margin-top:1rem">The PowerPoint is laid out as a full pitch deck.${x.as_of ? ` Figures as of ${day(x.as_of)}.` : ""} For learning, not investment advice.</p>`
 : `<div class="spot">${stage(x, true)}<div class="read glass pad"><section><h2>What it means</h2><p>${esc(x.mean)}</p></section>${note(x)}<div class="row">${saveBtn(x)}<a class="btn" href="#/scroll/${x.door}/${x.niche}">More ${NICHE[x.niche].toLowerCase()}</a></div><p class="muted">For learning, not investment advice.</p></div></div>`}</div>`; },
 scroll:(d,n) => { const list = FEED.filter(x => (d === "all" || x.door === d) && (n === "all" || x.niche === n));
   const cards = list.flatMap(x => [`<article class="card">${stage(x)}<div class="info"><h2>${esc(x.name)}: ${esc(x.hook)}</h2><p class="more">${esc(x.mean)}</p>${note(x)}<div class="row"><a class="btn" href="#/t/${x.id}/read">Read it</a><a class="btn" href="#/t/${x.id}/deck">See slides</a>${saveBtn(x)}</div></div></article>`, ...(x.quiz ? [`<article class="card quiz">${quiz(x, 0)}</article>`] : [])]);
   if (!cards.length) cards.push(`<article class="card quiz"><h2>No ${NICHE[n].toLowerCase()} clips for ${DOOR[d].name.toLowerCase()} yet</h2><div class="row"><a class="btn" href="#/scroll/${d}/all">Show every niche</a></div></article>`);
   return `<div class="feed-bar">${seg("Show", [["all", "All"], ...Object.entries(DOOR).map(([k, v]) => [k, v.name])].map(([k, t]) => [`#/scroll/${k}/${n}`, t, d === k]))}<button class="btn" data-pick>${n === "all" ? "Niche" : NICHE[n]}</button></div><h1 tabindex="-1" style="position:absolute;clip-path:inset(50%)">Video feed</h1><div class="feed" tabindex="0" role="region" aria-label="Video feed">${cards.join("")}</div>`; },
 saved:() => `<header class="top"><div>${crumbs(["", "Saved"])}<h1 tabindex="-1">Saved</h1><p>Kept in this browser, on this device.</p></div></header><div class="wrap"><div id="list">${rows(ITEMS.filter(x => saved.includes(x.id)))}</div></div>` };

// Moving between views slides the marker to its new place where the browser supports it
const change = fn => { if (!document.startViewTransition || still.matches || document.hidden) return fn(); const t = document.startViewTransition(fn); t.ready.catch(() => {}); };
const go = () => change(() => route());
const spotNow = () => { const [a = "", b = "", c] = location.hash.replace(/^#\//, "").split("/"); let g = ""; try { g = decodeURIComponent(b); } catch {} return [a, b, c, g]; };
const dock = here => { $(".dock").innerHTML = [["", "Home"], ["companies", "Companies"], ["concepts", "Concepts"], ["saved", "Saved"]].map(([k, t]) => `<a href="#/${k}" ${k === here ? 'aria-current="page"' : ""}>${thumb(k === here)}<span>${t}</span>${k === "saved" && saved.length ? `<span class="badge count">${saved.length}</span>` : ""}</a>`).join(""); };
let here = "", last = "";
function route(first) {
  const [a, b, c, g] = spotNow(), has = Object.hasOwn, door = has(DOOR, b) ? b : "all", niche = has(NICHE, c) ? c : "all", group = has(DOOR, a) && groups(a).includes(g) ? g : "", kind = a === "concepts" && c && has(KIND, c) ? c : "";
  const stay = first !== true && has(DOOR, a) && last === `${a}/${b}`; last = `${a}/${b}`; const wasOpen = keepDrawer; keepDrawer = false;
  story?.stop(); story = null; limit = 30; openFind(false); openFab(false); if ($("#menu").open) $("#menu").close();
  document.body.classList.toggle("in-feed", a === "scroll"); document.body.classList.remove("tight");
  here = a === "t" && find(b) ? find(b).door : a === "scroll" ? door : has(DOOR, a) || a === "saved" ? a : "";
  app.innerHTML = has(DOOR, a) ? VIEW.door(a, group, kind) : a === "t" && find(b) ? VIEW.target(find(b), c) : a === "scroll" ? VIEW.scroll(door, niche) : a === "saved" ? VIEW.saved() : VIEW.home();
  dock(here);
  $(".here").textContent = a === "t" && find(b) ? find(b).name : a === "scroll" ? "Clips" : group || DOOR[here]?.name || (a === "saved" ? "Saved" : "Home");
  if (stay) $(".chips [aria-current]")?.focus({ preventScroll:true }); else if (first !== true) { scrollTo(0,0); $("h1[tabindex]")?.focus({ preventScroll:true }); }
  if ($(".story")) startHome();
  app.querySelectorAll("[data-in]").forEach(el => still.matches ? el.classList.add("in") : enter.observe(el));
  if (has(DOOR, a)) { combo($("#q"), choices(ITEMS.filter(x => x.door === a)), id => location.hash = page(find(id)));
    if (wasOpen) { openDrawer(true); if (stay) $("#panel fieldset:nth-of-type(2) [aria-current]")?.focus({ preventScroll:true }); } }
  moved();
  drawChart();
  io?.disconnect();
  const feed = $(".feed"), at = location.hash;
  if (feed) { feed.scrollTop = (place[at] || 0) * feed.clientHeight; 
    // Draw only the clip on screen and its neighbours; hundreds of drawn scenes would slow a phone
    const show = el => { const near = [el.previousElementSibling, el, el.nextElementSibling]; feed.querySelectorAll(".stage svg").forEach(v => near.includes(v.closest(".card")) || v.remove()); near.forEach(c => { const b = c?.querySelector(".stage:empty"); if (b) b.innerHTML = draw(find(b.dataset.stage)); }); };
    show(feed.children[place[at] || 0]);
    io = new IntersectionObserver(es => es.forEach(e => { e.target.classList.toggle("on", e.isIntersecting); if (e.isIntersecting) { place[at] = [...feed.children].indexOf(e.target); show(e.target); } }), { root:feed, threshold:.6 }); feed.querySelectorAll(".card").forEach(el => io.observe(el)); }
}
let keepDrawer = false;

/* Bar, menu, drawer, action button */
const openFind = on => { if (on) { closeTop(); $("#find > div").innerHTML = comboBox("all", "Find a company or a money word", "Try Tesla or inflation"); combo($("#all"), choices(ITEMS), id => location.hash = page(find(id)))(); } document.body.classList.toggle("searching", on); $("[data-search]").setAttribute("aria-expanded", on); $("[data-search]").textContent = on ? "Close" : "Search"; if (on) $("#all-in").focus(); };
const closeTop = () => document.body.classList.remove("tight");
const openFab = on => { $(".fab").classList.toggle("open", on); $("[data-fab]").setAttribute("aria-expanded", on); };
const openDrawer = on => { const d = $("#drawer"); d.classList.toggle("open", on); d.classList.remove("done"); $("[data-drawer]").setAttribute("aria-expanded", on); if (on) setTimeout(() => d.classList.add("done"), 520); }; // overflow opens up once it is down, so its lists can hang out
const openMenu = () => { const list = (k, n) => groups(k).slice(0, n).map(g => `<li><a href="${groupLink(k, g)}">${esc(g)}</a></li>`).join("");
  $("#menu").innerHTML = `<div class="menu-top"><a class="logo" href="#/">FinLens</a><form method="dialog"><button class="btn" autofocus>Close</button></form></div><div class="menu-body"><ul class="menu-big">${[["scroll/all/all", "Scroll clips"], ["companies", "Companies"], ["concepts", "Concepts"], ["saved", "Saved"]].map(([k, t]) => `<li><a href="#/${k}">${t}${k === "saved" && saved.length ? `<span class="badge count">${saved.length}</span>` : ""}</a></li>`).join("")}</ul><div class="menu-small"><section><h2>Sectors</h2><ul>${list("companies", 11)}</ul></section><section><h2>Job areas</h2><ul>${list("concepts", 14)}</ul></section></div></div>`;
  $("#menu").showModal(); };
const say = text => { $(".toast").textContent = text; clearTimeout(say.t); say.t = setTimeout(() => $(".toast").textContent = "", 3200); };
const filtered = () => { const [a,, c, s] = spotNow();
  if (a === "saved") { $("#list").innerHTML = rows(ITEMS.filter(x => saved.includes(x.id))); return; }
  const g = groups(a).includes(s) ? s : "", kind = a === "concepts" && Object.hasOwn(KIND, c || "") ? c : "";
  $("#shelves").innerHTML = shelves(a, g, kind); $("#panel").innerHTML = panel(a, g, kind); $("#active").innerHTML = active(a, g, kind); $("#list").innerHTML = listing(a, g, kind); };

/* Scrolling: shrink the bar on the way down */
let lastY = 0;
function moved() {
  const y = scrollY; if (Math.abs(y - lastY) > 6) { if (!document.body.classList.contains("searching")) document.body.classList.toggle("tight", y > lastY && y > 120); lastY = y; }
}
let waiting = false;
addEventListener("scroll", () => { if (!waiting) { waiting = true; requestAnimationFrame(() => { waiting = false; moved(); }); } }, { passive:true });

/* Pull down at the top of any page, or use the action button, to fetch the data again and reshuffle the clips */
const pull = $(".pull"); let pullFrom = null, pulled = 0;
const setPull = d => { pulled = d; pull.style.setProperty("--d", d); };
async function refresh() {
  pull.classList.add("back", "busy"); setPull(130);
  try { makeItems(...await Promise.all([load("companies", "reload"), load("concepts", "reload"), load("concept_groups", "reload")])); for (let i = FEED.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [FEED[i], FEED[j]] = [FEED[j], FEED[i]]; } for (const k in place) delete place[k]; go(); say("Refreshed. Clips are in a new order."); }
  catch { say("Could not refresh. Check your connection."); }
  pull.classList.remove("busy"); setPull(0);
}
addEventListener("touchstart", e => { const feed = $(".feed"); pullFrom = e.touches.length === 1 && scrollY <= 0 && !(feed?.scrollTop > 0) && !$("dialog[open]") && !e.target.closest(".scroll,.slides,.chart,.bar,[role=listbox]") ? e.touches[0].clientY : null; pull.classList.remove("back"); }, { passive:true });
addEventListener("touchmove", e => { if (pullFrom === null) return; const d = (e.touches[0].clientY - pullFrom) * .5; if (d < -4) { pullFrom = null; setPull(0); } else setPull(Math.min(130, Math.max(0, d))); }, { passive:true });
addEventListener("touchend", () => { if (pullFrom === null) return; pullFrom = null; pull.classList.add("back"); if (pulled > 95) refresh(); else setPull(0); });
addEventListener("touchcancel", () => { pullFrom = null; setPull(0); });

document.addEventListener("keydown", e => { if (e.key !== "Escape") return; if (document.body.classList.contains("searching")) { openFind(false); $("[data-search]").focus(); } else if ($(".fab.open")) { openFab(false); $("[data-fab]").focus(); } });
// A soft light follows the pointer across a card
document.addEventListener("pointermove", e => { const el = e.target.closest?.(".glass"); if (!el || e.pointerType === "touch") return; const r = el.getBoundingClientRect(); el.style.setProperty("--mx", `${e.clientX - r.left}px`); el.style.setProperty("--my", `${e.clientY - r.top}px`); }, { passive:true });
document.addEventListener("click", e => {
  if (document.body.classList.contains("searching") && !e.target.closest(".bar")) openFind(false);
  if ($(".fab.open") && !e.target.closest(".fab")) openFab(false);
  if (e.target.closest("#menu a")) $("#menu").close();
  if (e.target.closest("#panel a")) keepDrawer = true;
  const t = e.target.closest("button"); if (!t) return;
  if ("search" in t.dataset) return openFind(t.getAttribute("aria-expanded") === "false");
  if ("menu" in t.dataset) return openMenu();
  if ("fab" in t.dataset) return openFab(!$(".fab.open"));
  if ("drawer" in t.dataset) return openDrawer(!$("#drawer.open"));
  if ("more" in t.dataset) { const at = limit; limit += 30; filtered(); $("#list").querySelectorAll(".item a[href]:not(.btn)")[at]?.focus(); return; }
  if ("opt" in t.dataset || "sort" in t.dataset || "clear" in t.dataset) { const k = spotNow()[0], f = filters[k], { opt, sort } = t.dataset, inPanel = t.closest("#panel"); limit = 30;
    if (opt) f.on = f.on.includes(opt) ? f.on.filter(o => o !== opt) : [...f.on, opt]; else if (sort) f.sort = sort; else filters[k] = fresh[k]();
    filtered(); (inPanel ? $(`#panel [data-${opt ? "opt" : "sort"}="${opt || sort}"]`) : $("[data-drawer]")).focus({ preventScroll:true }); return; }
  if ("surprise" in t.dataset) { location.hash = `#/t/${FEED[Math.floor(Math.random() * FEED.length)].id}/watch`; return; }
  if ("refresh" in t.dataset) { openFab(false); return refresh(); }
  if ("stage" in t.dataset) t.classList.toggle("paused");
  else if (t.dataset.save) { const id = t.dataset.save, on = !saved.includes(id); saved = on ? [...saved, id] : saved.filter(x => x !== id); try { localStorage.setItem("finlens-saved", JSON.stringify(saved)); } catch {} t.setAttribute("aria-pressed", on); t.textContent = on ? "Saved" : "Save"; dock(here); }
  else if ("pick" in t.dataset) { const [v, w] = spotNow(), d = v === "scroll" && w ? w : here || "all"; openFab(false); $(".niches").innerHTML = Object.entries(NICHE).map(([k,v]) => `<button class="btn" data-niche="${k}" data-door="${d}"><svg viewBox="0 0 160 80" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${ART[k]}</svg>${v}</button>`).join("") + `<button class="btn" style="grid-column:1/-1" data-niche="all" data-door="${d}">Every niche</button>`; $("#pick").showModal(); }
  else if (t.dataset.niche) { $("#pick").close(); location.hash = `#/scroll/${t.dataset.door}/${t.dataset.niche}`; }
  else if (t.dataset.ans) { const box = t.parentElement, q = find(box.dataset.quiz).quiz[box.dataset.n], ok = +t.dataset.ans === q.answer; box.querySelectorAll("[data-ans]").forEach((b,i) => { b.disabled = true; if (i === q.answer) b.classList.add("right"); }); if (!ok) t.classList.add("wrong"); box.nextElementSibling.textContent = (ok ? "Right. " : "Not quite. ") + q.explanation; }
});
$("#fab-list").innerHTML = [`<a class="btn" href="#/scroll/all/all">Scroll clips</a>`, `<button class="btn" data-pick>Pick a niche</button>`, `<button class="btn" data-surprise>Surprise me</button>`, `<button class="btn" data-refresh>Refresh</button>`].map((b, i, all) => `<li style="--i:${all.length - i}">${b}</li>`).join("");
const load = (name, cache = "default") => fetch(`data/${name}.json`, { cache }).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
Promise.all([load("companies"), load("concepts"), load("concept_groups")]).then(data => { makeItems(...data); addEventListener("hashchange", go); route(true); })
  .catch(err => { console.error(err); app.innerHTML = `<div class="wrap"><h1>FinLens did not load</h1><p>Check your connection, then reload the page.</p></div>`; });
