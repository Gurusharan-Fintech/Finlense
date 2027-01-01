const DOOR = { companies:{ name:"Companies", one:"a company", tone:"lime", line:"See what a business sells, what it keeps and what could go wrong." },
               concepts:{ name:"Concepts", one:"a concept", tone:"blue", line:"Get money words in plain English, each with an example and a quiz." } };
const FRESH_DAYS = 60;
const day = iso => new Date(iso + "T12:00").toLocaleDateString("en-GB", { day:"numeric", month:"long", year:"numeric" });
let ITEMS = [], FEED = [];
const byId = new Map();
function makeItems(companies, concepts) {
  byId.clear();
  const withClip = (x, clip) => { if (clip) { [x.scene, x.hook, x.facts] = clip; x.niche = SCENE_NICHE[x.scene]; } return x; };
  const terms = Object.entries(concepts).map(([id, t]) => withClip({ id, door:"concepts", name:t.term, tag:t.category, group:t.category, level:t.difficulty, hook:t.one_liner, mean:t.one_liner, quiz:t.quiz, related:t.related || [], sources:t.sources || [],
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
const filters = { companies:{ clip:false, fresh:false }, concepts:{ clip:false, level:"All" } };
const draw = x => `<svg viewBox="0 0 360 640" aria-hidden="true">${SCENES[x.scene](x.facts)}</svg>`;
const stage = (x, now) => `<button class="stage" data-stage="${x.id}" aria-label="Pause or play: ${esc(x.hook)}">${now ? draw(x) : ""}</button>`;
const saveBtn = x => `<button class="btn" data-save="${x.id}" aria-pressed="${saved.includes(x.id)}">${saved.includes(x.id) ? "Saved" : "Save"}</button>`;
const note = x => x.risk ? `<p>Risk: ${esc(x.risk)} As of ${day(x.as_of)}.</p>` : "";
const quiz = (x, i) => { const q = x.quiz[i]; return `<h2>${esc(q.question)}</h2><div class="opts" data-quiz="${x.id}" data-n="${i}">${q.options.map((o, n) => `<button class="btn" data-ans="${n}">${esc(o)}</button>`).join("")}</div><p role="status"></p>`; };
const big = v => v == null ? "Not reported" : `${v < 0 ? "-" : ""}$${Math.abs(v) >= 1e9 ? (Math.abs(v) / 1e9).toFixed(1) + "B" : (Math.abs(v) / 1e6).toFixed(0) + "M"}`;
const table = (title, rows, cols) => rows.length ? `<section><h2>${title}</h2><div class="scroll" tabindex="0" role="region" aria-label="${title}"><table><thead><tr><th scope="col">Period to</th>${cols.map(([h]) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${rows.slice().reverse().map(r => `<tr><th scope="row">${day(r.end)}</th>${cols.map(([, f]) => `<td>${big(f(r))}</td>`).join("")}</tr>`).join("")}</tbody></table></div></section>` : "";
const bars = rows => { const top = Math.max(...rows.map(r => r.revenue || 0)); return top ? `<section><h2>Sales and profit by year</h2><div class="bars" aria-hidden="true">${rows.map(r => `<div><span>${big(r.revenue)}</span><i style="height:${Math.max(0, r.revenue || 0) / top * 9}rem"><b style="height:${Math.min(100, Math.max(0, r.net_income / (r.revenue || top) * 100))}%"></b></i><span>${r.end.slice(0, 4)}</span></div>`).join("")}</div><p class="muted">Blue is sales. The black part is what was left as profit. No black part means a loss, or profit too small to see.</p></section>` : ""; };
const link = (url, text) => /^https?:\/\//.test(url || "") ? `<a class="btn" href="${esc(url)}" target="_blank" rel="noopener">${text}</a>` : "";
const dashboard = x => { const c = x.firm, f = c.filings; return `<div class="dash">
  <section><h2>Stock price</h2><div class="chart" data-chart="${esc(c.chart)}"><p>Loading the price chart. If it stays empty, TradingView is blocked or offline.</p></div><p class="muted">Prices are about 15 minutes behind. Chart by TradingView, which can see that you opened it.</p></section>
  ${c.missing_period ? `<p class="flag">The report for the period to ${day(c.missing_period)} is out, but the SEC's data service does not have its figures yet. Open the filing below for the newest numbers.</p>` : ""}
  <section><h2>Key numbers</h2><dl class="facts">${c.cards.map(k => `<div><dt>${esc(k.label)}</dt><dd><strong>${esc(k.value)}</strong><span>${esc(k.hint)}</span></dd></div>`).join("")}</dl></section>
  ${bars(c.annual)}
  ${table("Year by year", c.annual, [["Sales", r => r.revenue], ["Operating profit", r => r.operating_income], ["Profit", r => r.net_income], ["Cash from business", r => r.operating_cash], ["Spent on equipment", r => r.capex]])}
  ${table("Recent quarters", c.quarters, [["Sales", r => r.revenue], ["Profit", r => r.net_income]])}
  ${table("What it owns and owes", [c.balance], [["Everything it owns", r => r.assets], ["Cash", r => r.cash], ["Long-term debt", r => r.long_term_debt], ["Belongs to shareholders", r => r.equity]])}
  <section><h2>Official sources</h2><div class="row">${link(c.investors, "Investor relations")}${link(c.website, "Company website")}${[["10-K", "Annual report"], ["10-Q", "Quarterly report"], ["8-K", "Latest company news"]].map(([k, t]) => f[k] ? link(f[k].url, `${t}, ${day(f[k].filed)}`) : "").join("")}</div></section>
  <p class="muted">Figures come from company reports filed with the SEC, newest balance sheet ${day(c.as_of)}. \u201cNot reported\u201d means the company does not give that figure in a standard form. For learning, not investment advice.</p></div>`; };
function drawChart() {
  const box = $("[data-chart]"); if (!box) return;
  import("https://widgets.tradingview-widget.com/w/en/tv-advanced-chart.js").then(() => { const el = document.createElement("tv-advanced-chart"); el.setAttribute("symbol", box.dataset.chart); el.setAttribute("interval", "1D"); box.replaceChildren(el); })
    .catch(() => { box.innerHTML = "<p>The price chart could not load. The company figures below still work.</p>"; });
}
const badges = x => `${x.fresh ? `<span class="badge new">New report</span>` : ""}${x.level ? `<span class="badge">${esc(x.level)}</span>` : ""}${x.scene ? `<span class="badge">Clip</span>` : ""}`;
const rows = list => (list.slice(0, limit).map(x => `<li><h2><a href="#/t/${x.id}/read">${esc(x.name)}</a></h2><div class="row meta"><span class="muted">${esc(x.tag)}</span>${badges(x)}</div><p>${esc(x.hook)}</p><div class="row acts">${x.scene ? `<a class="btn" href="#/t/${x.id}/watch">Watch</a>` : ""}${x.firm ? `<a class="btn" href="#/t/${x.id}/dashboard">Dashboard</a>` : `<a class="btn" href="#/t/${x.id}/read">Read</a>`}<a class="btn" href="#/t/${x.id}/deck">Slides</a></div></li>`).join("") || `<li><p>${here === "saved" ? "Nothing saved yet. Tap Save on any page." : "Nothing matches. Clear a filter to see more."}</p></li>`) + (list.length > limit ? `<li><p>Showing ${limit} of ${list.length}.</p><button class="btn" data-more>Show 30 more</button></li>` : "");
const thumb = on => on ? '<i class="thumb"></i>' : "";
const seg = (label, items) => `<div class="seg" role="group" aria-label="${label}">${items.map(([href, text, on]) => `<a href="${href}" ${on ? 'aria-current="true"' : ""}>${thumb(on)}<span>${text}</span></a>`).join("")}</div>`;
const crumbs = (...trail) => `<nav class="crumbs" aria-label="Breadcrumb"><ol>${[["#/", "Home"], ...trail].map(([href, text], i, all) => `<li>${i === all.length - 1 ? `<span aria-current="page">${esc(text)}</span>` : `<a href="${href}">${esc(text)}</a>`}</li>`).join("")}</ol></nav>`;
const comboBox = (id, label, hint = "") => `<div class="combo" id="${id}"><label for="${id}-in">${label}</label><input id="${id}-in" type="text" role="combobox" autocomplete="off" aria-expanded="false" aria-autocomplete="list" aria-controls="${id}-list" placeholder="${hint}"><ul role="listbox" id="${id}-list" aria-label="${label}" hidden></ul></div>`;
const groups = k => [...new Set(ITEMS.filter(x => x.door === k).map(x => x.group))].sort();
const groupLink = (k, g) => `#/${k}/${encodeURIComponent(g)}`;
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
const splits = x => [[cents(x), "ink", `Kept: ${cents(x)}`], [100 - cents(x), "silver", `Costs and tax: ${100 - cents(x)}`]].filter(g => g[0]);
const earners = () => ITEMS.filter(x => x.firm && x.firm.margin >= 0 && x.firm.margin <= 1);
const proof = x => `<h2>${esc(short(x))}, year by year.</h2><p class="lead">Blue is sales. Black is what it kept. These are the company's own reported figures.</p>${bars(x.firm.annual).replace(/^<section><h2>.*?<\/h2>|<p class="muted">.*?<\/p><\/section>$/g, "")}<dl class="nums">${x.firm.cards.slice(0, 4).map(c => `<div><dt>${esc(c.label)}</dt><dd><strong>${esc(c.value)}</strong><span class="muted">${esc(c.hint)}</span></dd></div>`).join("")}</dl><div class="row"><a class="btn main" href="#/t/${x.id}/dashboard">Open the full dashboard</a></div>`;
const fan = x => [[x.name, x.hook], ...x.read.slice(1, 3)].map(([h, p], i) => `<section class="slide" style="--n:${i}"><h2>${esc(h)}</h2><p>${esc(p)}</p></section>`).join("");
const gate = (k, ids) => `<section class="gate ${DOOR[k].tone}"><div><h2><a href="#/${k}">${DOOR[k].name}</a></h2><p>${DOOR[k].line}</p><div class="row"><a class="btn main" href="#/${k}">Find ${DOOR[k].one}</a><a class="btn" href="#/scroll/${k}/all">Scroll clips</a></div></div><ul>${ids.map(find).filter(Boolean).map(x => `<li><a href="#/t/${x.id}/read"><span>${esc(x.firm ? short(x) : x.name)}</span><span>${x.firm ? `keeps ${keeps(x)} of $1` : esc(x.level)}</span></a></li>`).join("")}</ul></section>`;
function home() {
  const shop = find("WMT"), firm = find(picked), clips = ["mkt-beta", "AAPL", "pe-leveraged-buyout", "pf-50-30-20-rule", "MCD", "acct-free-cash-flow", "acct-gross-margin", "mkt-short-selling"].map(find).filter(x => x?.scene);
  return `<section class="story" aria-label="Where one dollar goes"><div class="pin"><canvas aria-hidden="true"></canvas>
  <div class="step"><h1 tabindex="-1">See where the money goes.</h1><p>Short clips, plain English and ready-made slides on S&amp;P 500 companies and ${ITEMS.filter(x => x.door === "concepts").length} money words.</p><div class="row"><a class="btn main" href="#/companies">Explore companies</a><a class="btn" href="#/concepts">Learn a concept</a></div></div>
  <div class="step off"><h2>${esc(short(shop))} keeps ${keeps(shop)} of every $1.</h2><p>The rest pays for the goods, the staff, the shops and tax.</p></div>
  <div class="step off"><h2 id="kept" aria-live="polite">${esc(short(firm))} keeps ${keeps(firm)}.</h2><p>Same dollar, very different business. Try one you know.</p>${comboBox("try", "Pick a company", "Nike, Netflix, Visa")}</div>
  <div class="step off white blue" style="background:none"><h2>The same coins explain your pay.</h2><p>The 50/30/20 rule: 50 for needs, 30 for wants and 20 for savings and debt.</p><div class="row"><a class="btn main" href="#/t/pf-50-30-20-rule/read">Learn this rule</a></div></div>
 </div></section>
 <div class="gates" data-p>${gate("companies", ["AAPL", "NVDA", "NKE", "NFLX", "MCD"])}${gate("concepts", ["mkt-beta", "acct-ebitda", "mkt-short-selling", "cf-price-to-earnings", "pf-savings-rate"])}</div>
 <section class="reel" data-p="reel"><div class="hold"><h2>One idea per swipe.</h2><div class="rail">${clips.map(x => `<a href="#/t/${x.id}/watch" aria-label="Watch: ${esc(x.name)}, ${esc(x.hook)}">${draw(x)}</a>`).join("")}</div></div></section>
 <section class="part rise" data-p><div id="proof">${proof(firm)}</div></section>
 <section class="part lime" data-p><div><h2>Class tomorrow? Take the slides.</h2><p class="lead">Every company and concept has a PowerPoint you can download and edit.</p><div class="row"><a class="btn main" id="grab" href="decks/${firm.id}.pptx" download>Download the ${esc(short(firm))} deck</a></div><div class="fan" id="fan" aria-hidden="true">${fan(firm)}</div></div></section>
 <section class="part"><div class="ask"><h2>Now split your own pay.</h2><div class="read">${quiz(find("pf-50-30-20-rule"), 0)}</div></div></section>
 <footer class="part foot"><div><h2>Got five minutes?</h2><a class="btn" href="#/scroll/all/all">Scroll clips</a><p>Company figures come from SEC filings, descriptions from Wikipedia and price charts from TradingView. FinLens is for learning, not investment advice.</p></div></footer>`;
}
function startHome() {
  story = startStory($(".story"), [{ groups:[[100, "silver"]] }, { groups:splits(find("WMT")) }, { groups:splits(find(picked)) }, { groups:[[50, "silver", "Needs: 50"], [30, "lime", "Wants: 30"], [20, "ink", "Savings: 20"]], blue:true }], still.matches);
  combo($("#try"), choices(earners()), id => { const x = find(picked = id); story.set(2, splits(x)); $("#kept").textContent = `${short(x)} keeps ${keeps(x)}.`; $("#proof").innerHTML = proof(x); $("#fan").innerHTML = fan(x); $("#grab").href = `decks/${id}.pptx`; $("#grab").textContent = `Download the ${short(x)} deck`; });
}

/* Door pages */
const matches = (k, g) => ITEMS.filter(x => x.door === k && (!g || x.group === g) && (!filters[k].clip || x.scene) && (!filters[k].fresh || x.fresh) && (!filters[k].level || filters[k].level === "All" || x.level === filters[k].level));
const check = (key, text, on) => `<label class="check"><input type="checkbox" data-filter="${key}" ${on ? "checked" : ""}>${text}</label>`;
const levels = k => `<div class="seg" role="group" aria-label="Difficulty">${["All", "Easy", "Intermediate", "Advanced"].map(l => { const on = filters[k].level === l; return `<button data-level="${esc(l)}" ${on ? 'aria-current="true"' : ""}>${thumb(on)}<span>${esc(l)}</span></button>`; }).join("")}</div>`;
const active = (k, g) => { const f = filters[k], n = !!g + !!f.clip + !!f.fresh + (!!f.level && f.level !== "All"); return n ? `<span class="badge count">${n}</span>` : ""; };

const VIEW = {
 home,
 door:(k, g) => `<header class="top ${DOOR[k].tone}"><div>${crumbs([`#/${k}`, DOOR[k].name], ...(g ? [["", g]] : []))}<h1 tabindex="-1">${g ? esc(g) : DOOR[k].name}</h1>${comboBox("q", `Find ${k === "companies" ? "a company by name or ticker" : "a concept"}`)}<div class="row"><button class="btn" data-drawer aria-expanded="false" aria-controls="drawer">Filters<span id="active">${active(k, g)}</span></button><a class="btn main" href="#/scroll/${k}/all">Scroll clips</a></div></div></header>
  <section class="drawer" id="drawer" aria-label="Filters"><div><div class="wrap">${comboBox("group", k === "companies" ? "Sector" : "Topic", g || "All")}${k === "companies" ? check("fresh", `Report in the last ${FRESH_DAYS} days`, filters[k].fresh) : levels(k)}${check("clip", "Has a clip", filters[k].clip)}<button class="btn" data-clear>Clear filters</button></div></div></section>
  <div class="wrap"><ul class="list" id="list">${rows(matches(k, g))}</ul></div>`,
 target:(x,tab) => { const tabs = [...(x.scene ? ["watch"] : []), "read", ...(x.firm ? ["dashboard"] : []), "deck"]; if (!tabs.includes(tab)) tab = tabs[0];
   return `<header class="top ${DOOR[x.door].tone}"><div>${crumbs([`#/${x.door}`, DOOR[x.door].name], [groupLink(x.door, x.group), x.group], ["", x.firm ? x.id : x.name])}<h1 tabindex="-1">${esc(x.name)}</h1><p>${esc(x.scene ? x.hook : x.tag)}</p><div class="row">${badges(x)}</div></div></header><div class="wrap"><div class="tabs">${seg("View", tabs.map(t => [`#/t/${x.id}/${t}`, t === "deck" ? "Slides" : t[0].toUpperCase() + t.slice(1), t === tab]))}</div>${
   tab === "dashboard" ? dashboard(x) :
   tab === "read" ? `<div class="read">${x.read.map(([h,p]) => `<section><h2>${esc(h)}</h2><p>${esc(p)}</p></section>`).join("")}${x.quiz ? `<section class="read">${quiz(x, 0)}</section>` : ""}${x.related.some(find) ? `<section><h2>Related</h2><div class="row">${x.related.filter(find).map(id => `<a class="btn" href="#/t/${id}/read">${esc(find(id).name)}</a>`).join("")}</div></section>` : ""}<div class="row">${saveBtn(x)}</div><p class="muted">${x.as_of ? `Figures as of ${day(x.as_of)}. ` : ""}Sources: ${esc(x.sources.join(", "))}. ${x.firm?.source ? `Description from <a href="${esc(x.firm.source)}" target="_blank" rel="noopener">Wikipedia</a>, shortened, <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>. ` : ""}For learning, not investment advice.</p></div>`
 : tab === "deck" ? `<div class="slides" tabindex="0" role="region" aria-label="Deck slides, scroll sideways">${[[x.name, x.scene ? x.hook : x.mean], ...x.read].map(([h,p],i) => `<section class="slide ${i ? "" : DOOR[x.door].tone}"><h2>${esc(h)}</h2><p>${esc(p)}</p></section>`).join("")}</div><div class="row"><a class="btn main" href="decks/${x.id}.pptx" download>Download PowerPoint</a></div><p class="muted" style="margin-top:1rem">The PowerPoint is laid out as a full pitch deck.${x.as_of ? ` Figures as of ${day(x.as_of)}.` : ""} For learning, not investment advice.</p>`
 : `<div class="spot">${stage(x, true)}<div class="read"><section><h2>What it means</h2><p>${esc(x.mean)}</p></section>${note(x)}<div class="row">${saveBtn(x)}<a class="btn" href="#/scroll/${x.door}/${x.niche}">More ${NICHE[x.niche].toLowerCase()}</a></div><p class="muted">For learning, not investment advice.</p></div></div>`}</div>`; },
 scroll:(d,n) => { const list = FEED.filter(x => (d === "all" || x.door === d) && (n === "all" || x.niche === n));
   const cards = list.flatMap(x => [`<article class="card">${stage(x)}<div class="info"><h2>${esc(x.name)}: ${esc(x.hook)}</h2><p class="more">${esc(x.mean)}</p>${note(x)}<div class="row"><a class="btn" href="#/t/${x.id}/read">Read it</a><a class="btn" href="#/t/${x.id}/deck">See slides</a>${saveBtn(x)}</div></div></article>`, ...(x.quiz ? [`<article class="card quiz">${quiz(x, 0)}</article>`] : [])]);
   if (!cards.length) cards.push(`<article class="card quiz"><h2>No ${NICHE[n].toLowerCase()} clips for ${DOOR[d].name.toLowerCase()} yet</h2><div class="row"><a class="btn" href="#/scroll/${d}/all">Show every niche</a></div></article>`);
   return `<div class="feed-bar">${seg("Show", [["all", "All"], ...Object.entries(DOOR).map(([k, v]) => [k, v.name])].map(([k, t]) => [`#/scroll/${k}/${n}`, t, d === k]))}<button class="btn" data-pick>${n === "all" ? "Niche" : NICHE[n]}</button></div><h1 tabindex="-1" style="position:absolute;clip-path:inset(50%)">Video feed</h1><div class="feed" tabindex="0" role="region" aria-label="Video feed">${cards.join("")}</div>`; },
 saved:() => `<header class="top"><div>${crumbs(["", "Saved"])}<h1 tabindex="-1">Saved</h1></div></header><div class="wrap" style="padding-top:0"><ul class="list" id="list">${rows(ITEMS.filter(x => saved.includes(x.id)))}</ul></div>` };

// Moving between views slides the marker to its new place where the browser supports it
const change = fn => { if (!document.startViewTransition || still.matches || document.hidden) return fn(); const t = document.startViewTransition(fn); t.ready.catch(() => {}); };
const go = () => change(() => route());
const spotNow = () => { const [a = "", b = "", c] = location.hash.replace(/^#\//, "").split("/"); let g = ""; try { g = decodeURIComponent(b); } catch {} return [a, b, c, g]; };
const dock = here => { $(".dock").innerHTML = [["", "Home"], ["companies", "Companies"], ["concepts", "Concepts"], ["saved", "Saved"]].map(([k, t]) => `<a href="#/${k}" ${k === here ? 'aria-current="page"' : ""}>${thumb(k === here)}<span>${t}</span>${k === "saved" && saved.length ? `<span class="badge count">${saved.length}</span>` : ""}</a>`).join(""); };
let here = "";
function route(first) {
  const [a, b, c, g] = spotNow(), has = Object.hasOwn, door = has(DOOR, b) ? b : "all", niche = has(NICHE, c) ? c : "all", group = has(DOOR, a) && groups(a).includes(g) ? g : "";
  story?.stop(); story = null; limit = 30; openFind(false); openFab(false); if ($("#menu").open) $("#menu").close();
  document.body.classList.toggle("in-feed", a === "scroll"); document.body.classList.remove("tight");
  here = a === "t" && find(b) ? find(b).door : a === "scroll" ? door : has(DOOR, a) || a === "saved" ? a : "";
  app.innerHTML = has(DOOR, a) ? VIEW.door(a, group) : a === "t" && find(b) ? VIEW.target(find(b), c) : a === "scroll" ? VIEW.scroll(door, niche) : a === "saved" ? VIEW.saved() : VIEW.home();
  dock(here);
  $(".here").textContent = a === "t" && find(b) ? find(b).name : a === "scroll" ? "Clips" : group || DOOR[here]?.name || (a === "saved" ? "Saved" : "Home");
  if (first !== true) { scrollTo(0,0); $("h1[tabindex]")?.focus({ preventScroll:true }); }
  if ($(".story")) startHome();
  if (has(DOOR, a)) { combo($("#q"), choices(ITEMS.filter(x => x.door === a)), id => location.hash = `#/t/${id}/read`);
    combo($("#group"), t => ["All", ...groups(a)].filter(n => n.toLowerCase().includes(t)).map(n => ({ name:n, value:n })), n => { keepDrawer = true; location.hash = n === "All" ? `#/${a}` : groupLink(a, n); });
    if (keepDrawer) { keepDrawer = false; openDrawer(true); } }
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
const openFind = on => { if (on) { closeTop(); $("#find > div").innerHTML = comboBox("all", "Find a company or a money word", "Try Tesla or inflation"); combo($("#all"), choices(ITEMS), id => location.hash = `#/t/${id}/read`)(); } document.body.classList.toggle("searching", on); $("[data-search]").setAttribute("aria-expanded", on); $("[data-search]").textContent = on ? "Close" : "Search"; if (on) $("#all-in").focus(); };
const closeTop = () => document.body.classList.remove("tight");
const openFab = on => { $(".fab").classList.toggle("open", on); $("[data-fab]").setAttribute("aria-expanded", on); };
const openDrawer = on => { const d = $("#drawer"); d.classList.toggle("open", on); d.classList.remove("done"); $("[data-drawer]").setAttribute("aria-expanded", on); if (on) setTimeout(() => d.classList.add("done"), 520); }; // overflow opens up once it is down, so its lists can hang out
const openMenu = () => { const list = (k, n) => groups(k).slice(0, n).map(g => `<li><a href="${groupLink(k, g)}">${esc(g)}</a></li>`).join("");
  $("#menu").innerHTML = `<div class="menu-top"><a class="logo" href="#/">FinLens</a><form method="dialog"><button class="btn" autofocus>Close</button></form></div><div class="menu-body"><ul class="menu-big">${[["scroll/all/all", "Scroll clips"], ["companies", "Companies"], ["concepts", "Concepts"], ["saved", "Saved"]].map(([k, t]) => `<li><a href="#/${k}">${t}${k === "saved" && saved.length ? `<span class="badge count">${saved.length}</span>` : ""}</a></li>`).join("")}</ul><div class="menu-small"><section><h2>Sectors</h2><ul>${list("companies", 11)}</ul></section><section><h2>Topics</h2><ul>${list("concepts", 11)}</ul></section></div></div>`;
  $("#menu").showModal(); };
const say = text => { $(".toast").textContent = text; clearTimeout(say.t); say.t = setTimeout(() => $(".toast").textContent = "", 3200); };
const filtered = () => { const [a,,, g] = spotNow(); $("#list").innerHTML = rows(a === "saved" ? ITEMS.filter(x => saved.includes(x.id)) : matches(a, g)); if ($("#active")) $("#active").innerHTML = active(a, g); };

/* Scrolling: shrink the bar on the way down, and tell each section how far through the screen it is */
let lastY = 0;
function moved() {
  const y = scrollY; if (Math.abs(y - lastY) > 6) { if (!document.body.classList.contains("searching")) document.body.classList.toggle("tight", y > lastY && y > 120); lastY = y; }
  if (!still.matches) document.querySelectorAll("[data-p]").forEach(el => { const r = el.getBoundingClientRect(); if (r.bottom < -50 || r.top > innerHeight + 50) return;
    el.style.setProperty("--p", clamp((innerHeight - r.top) / Math.min(r.height, innerHeight * 1.6)).toFixed(4));
    if (el.dataset.p) { const rail = el.querySelector(".rail"); rail.style.translate = `${-clamp(-r.top / (r.height - innerHeight)) * Math.max(0, rail.scrollWidth - innerWidth)}px`; } });
}
let waiting = false;
addEventListener("scroll", () => { if (!waiting) { waiting = true; requestAnimationFrame(() => { waiting = false; moved(); }); } }, { passive:true });
addEventListener("resize", moved);

/* Pull down at the top of any page, or use the action button, to fetch the data again and reshuffle the clips */
const pull = $(".pull"); let pullFrom = null, pulled = 0;
const setPull = d => { pulled = d; pull.style.setProperty("--d", d); };
async function refresh() {
  pull.classList.add("back", "busy"); setPull(130);
  try { makeItems(...await Promise.all([load("companies", "reload"), load("concepts", "reload")])); for (let i = FEED.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [FEED[i], FEED[j]] = [FEED[j], FEED[i]]; } for (const k in place) delete place[k]; go(); say("Refreshed. Clips are in a new order."); }
  catch { say("Could not refresh. Check your connection."); }
  pull.classList.remove("busy"); setPull(0);
}
addEventListener("touchstart", e => { const feed = $(".feed"); pullFrom = e.touches.length === 1 && scrollY <= 0 && !(feed?.scrollTop > 0) && !$("dialog[open]") && !e.target.closest(".scroll,.slides,.chart,.bar,[role=listbox]") ? e.touches[0].clientY : null; pull.classList.remove("back"); }, { passive:true });
addEventListener("touchmove", e => { if (pullFrom === null) return; const d = (e.touches[0].clientY - pullFrom) * .5; if (d < -4) { pullFrom = null; setPull(0); } else setPull(Math.min(130, Math.max(0, d))); }, { passive:true });
addEventListener("touchend", () => { if (pullFrom === null) return; pullFrom = null; pull.classList.add("back"); if (pulled > 95) refresh(); else setPull(0); });
addEventListener("touchcancel", () => { pullFrom = null; setPull(0); });

document.addEventListener("keydown", e => { if (e.key !== "Escape") return; if (document.body.classList.contains("searching")) { openFind(false); $("[data-search]").focus(); } else if ($(".fab.open")) { openFab(false); $("[data-fab]").focus(); } });
document.addEventListener("change", e => { const key = e.target.dataset.filter; if (key) { filters[spotNow()[0]][key] = e.target.checked; limit = 30; filtered(); } });
document.addEventListener("click", e => {
  if (document.body.classList.contains("searching") && !e.target.closest(".bar")) openFind(false);
  if ($(".fab.open") && !e.target.closest(".fab")) openFab(false);
  if (e.target.closest("#menu a")) $("#menu").close();
  const t = e.target.closest("button"); if (!t) return;
  if ("search" in t.dataset) return openFind(t.getAttribute("aria-expanded") === "false");
  if ("menu" in t.dataset) return openMenu();
  if ("fab" in t.dataset) return openFab(!$(".fab.open"));
  if ("drawer" in t.dataset) return openDrawer(!$("#drawer.open"));
  if ("more" in t.dataset) { const at = limit; limit += 30; filtered(); $("#list").children[at]?.querySelector("a")?.focus(); return; }
  if ("level" in t.dataset) { const k = spotNow()[0]; return change(() => { filters[k].level = t.dataset.level; limit = 30; t.parentElement.outerHTML = levels(k); filtered(); $(".seg [aria-current]")?.focus(); }); }
  if ("clear" in t.dataset) { const [a,,, g] = spotNow(); filters[a] = a === "companies" ? { clip:false, fresh:false } : { clip:false, level:"All" }; keepDrawer = true; if (g) location.hash = `#/${a}`; else go(); return; }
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
Promise.all([load("companies"), load("concepts")]).then(data => { makeItems(...data); addEventListener("hashchange", go); route(true); })
  .catch(err => { console.error(err); app.innerHTML = `<div class="wrap"><h1>FinLens did not load</h1><p>Check your connection, then reload the page.</p></div>`; });
