// Five reusable scenes. Each one draws a relationship between real numbers.
// Backdrops run past the 360x640 frame so the whole scene fits any clip shape.
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt()};`);
const back = c => `<rect x="-500" y="-500" width="1360" height="1640" fill="${c}"/>`;
const car = c => `<path d="M-62 0v-22q2-12 18-14l20-22q4-5 11-5h32q8 0 12 5l16 22 20 4q9 2 9 12v20z" fill="${c}"/><path d="M-30-38l13-15h13v15zM4-38v-15h16l11 15z" fill="#111"/><circle cx="-34" cy="2" r="14" fill="#111" stroke="#fff" stroke-width="4"/><circle cx="42" cy="2" r="14" fill="#111" stroke="#fff" stroke-width="4"/>`;
const head = (a, b, ca, cb) => `<text x="24" y="110" fill="${ca}">${esc(a)}</text><text x="24" y="148" fill="${cb}">${esc(b)}</text>`;

const SCENES = {
  // A part of a whole stays inside the creature
  keep: ({ top, left, coin = "$1", share }) => { const h = 130 * share;
    return `${back("#2f8f6b")}${head(top, left, "#fff", "#ffd447")}
    <path d="M92 300l-26-76 70 42zM268 300l26-76-70 42z" fill="#ffd447"/><path d="M60 560q0-310 120-310t120 310z" fill="#ffd447"/><circle cx="145" cy="335" r="9"/><circle cx="215" cy="335" r="9"/><ellipse cx="180" cy="372" rx="24" ry="14"/>
    <rect x="115" y="410" width="130" height="130" rx="10" fill="#fff"/><rect class="grow" style="--d:1.2s" x="115" y="${540 - h}" width="130" height="${h}" fill="#111"/><text class="s" x="180" y="${share > .5 ? 530 : 440}" text-anchor="middle" fill="${share > .5 ? "#fff" : "#111"}">${Math.round(share * 100)} of 100</text>
    <g class="coin"><circle cx="80" cy="400" r="38" fill="#fff" stroke="#111" stroke-width="4"/><text class="s" x="80" y="407" text-anchor="middle">${esc(coin)}</text></g>`; },
  // Pay many to get one
  dots: ({ top, bottom, n }) => { const cols = n > 100 ? 24 : 10, step = n > 100 ? 13 : 31, size = step - 4, y = 130 + Math.ceil(n / cols) * step + 40;
    return `${back("#26303a")}<text x="24" y="110" fill="#fff">${esc(top)}</text>${Array.from({ length:n }, (_, i) => `<rect x="${24 + i % cols * step}" y="${130 + Math.floor(i / cols) * step}" width="${size}" height="${size}" fill="#c7ff3d"/>`).join("")}
    <text x="24" y="${y}" fill="#fff">${esc(bottom)}</text><rect class="grow" x="24" y="${y + 18}" width="${size}" height="${size}" fill="#c7ff3d"/><rect x="-500" y="570" width="1360" height="580" fill="#3b4854"/><g transform="translate(250 580)">${car("#ff5a36")}</g>`; },
  // Layers add up
  layers: ({ top, left, parts }) => { const total = parts.reduce((s, p) => s + p[1], 0); let y = 514;
    const colors = ["#a33e1c","#d9683c","#ee9a62","#ffc78f"];
    return `${back("#f4b6a6")}${head(top, left, "#111", "#111")}<rect x="110" y="196" width="50" height="44" fill="#111"/><rect x="58" y="240" width="154" height="290" rx="14" fill="#fff"/>
    ${parts.map(([label, v], i) => { const h = 256 * v / total; y -= h; return `<rect class="grow" style="--d:${i * .5}s" x="70" y="${y}" width="130" height="${h}" fill="${colors[i]}"/><text class="s" x="216" y="${y + h / 2 + 7}">${esc(label)}</text>`; }).join("")}`; },
  // Two things on one road, drawn at the true ratio
  bounce: ({ top, left, a, b }) => `${back("#26303a")}<rect x="-500" y="270" width="1360" height="100" fill="#3b4854"/><rect x="-500" y="490" width="1360" height="100" fill="#3b4854"/>${head(top, left, "#fff", "#c7ff3d")}
    <g transform="translate(200 330)"><g class="hopA">${car("#dfe5ea")}</g></g><text class="s" x="24" y="410" fill="#fff">${esc(a)}</text><g transform="translate(200 550)"><g class="hopB">${car("#c7ff3d")}</g></g><text class="s" x="24" y="622" fill="#fff">${esc(b)}</text>`,
  // What you say, what really happened
  panels: ({ one, two, bar, split, end }) => { const w = 312 * split[0] / (split[0] + split[1]);
    return `${back("#fff")}<rect x="-500" y="330" width="1360" height="5"/><text x="24" y="110">${esc(one[0])}</text><text class="s" x="24" y="156">${esc(one[1])}</text><rect x="24" y="190" width="312" height="90" fill="#2b4eff"/><text class="s" x="40" y="242" fill="#fff">${esc(bar)}</text>
    <text x="24" y="390">${esc(two)}</text><rect x="24" y="430" width="${w}" height="60" fill="#2b4eff"/><rect class="grow" x="${24 + w}" y="430" width="${312 - w}" height="60" fill="#ff5a36"/><text class="s" x="24" y="522">Blue: ${esc(split[2])}</text><text class="s" x="24" y="552">Orange: ${esc(split[3])}</text><text class="s" x="24" y="600">${esc(end)}</text>`; },
};
const NICHE = { cars:"Cars", perfume:"Perfume", monsters:"Pocket monsters", memes:"Memes" };
const SCENE_NICHE = { keep:"monsters", dots:"cars", bounce:"cars", layers:"perfume", panels:"memes" };

// Numbers below come from the worked examples in data/terms.json.
const CONCEPT_CLIPS = {
  "mkt-beta": ["bounce", "Same road. Bigger bounce.", { top:"Market moves 1%.", left:"This one moves 1.3%.", a:"The market", b:"Beta 1.3" }],
  "pf-50-30-20-rule": ["layers", "Your pay is a three-layer perfume.", { top:"Mix $3,000 of pay.", left:"Three layers, one bottle.", parts:[["Needs $1,500",50],["Wants $900",30],["Savings $600",20]] }],
  "pe-leveraged-buyout": ["panels", "\u201cI bought a $500M company.\u201d", { one:["What I told my friends","\u201cI bought a $500M company.\u201d"], bar:"My money", two:"What really happened", split:[150,350,"my $150M","$350M borrowed"], end:"The company pays it back." }],
  "pf-savings-rate": ["keep", "Feed it $3,000. It saves $450.", { top:"Feed it $3,000 of pay.", left:"$450 stays inside.", coin:"$3,000", share:.15 }],
  "cf-price-to-earnings": ["dots", "Pay $20 to get $1 a year.", { top:"Pay this many dollars", bottom:"to get $1 a year", n:20 }],
  "acct-ebitda": ["layers", "One bottle. Four layers. $320 million.", { top:"Add the layers back.", left:"It all becomes $320M.", parts:[["Profit $200M",200],["Interest $30M",30],["Tax $40M",40],["Wear $50M",50]] }],
  "mkt-short-selling": ["panels", "Sold first. Bought later.", { one:["I sold shares for $4,000","They were not mine."], bar:"$4,000 from borrowed shares", two:"Then the price fell", split:[1000,3000,"$1,000 left, before fees","$3,000 to buy them back"], end:"If it rises, losses have no limit." }],
  "acct-gross-margin": ["keep", "Sell $1. Keep 60 cents, for now.", { top:"Sell $1 of clothes.", left:"60 cents left after making it.", share:.6 }],
  "acct-free-cash-flow": ["panels", "$300M came in. Guess what stayed.", { one:["\u201cWe made $300M in cash!\u201d","Everyone claps."], bar:"Cash from running the business", two:"Then the bills arrive", split:[180,120,"$180M is really free","$120M for factories"], end:"Free cash flow is the blue part." }],
};
function companyClip(id, c) {
  const pe = Math.round(c.pe), canDots = pe >= 5 && pe <= 480, canKeep = c.margin >= .01 && c.margin <= 1;
  const cents = Math.round(c.margin * 100);
  if (canDots && (!canKeep || pe > 60 || id.charCodeAt(0) % 2)) return ["dots", `$${pe.toLocaleString("en-US")} for every $1 of profit.`, { top:"Pay this many dollars", bottom:"to get $1 a year", n:pe }, `Buyers pay about $${pe} in share price for each $1 ${c.name} earned in a year.`];
  if (canKeep) return ["keep", `Feed it $1. It keeps ${cents} cent${cents === 1 ? "" : "s"}.`, { top:"Feed it $1 of sales.", left:`${cents} cent${cents === 1 ? " stays" : "s stay"} inside.`, share:c.margin }, `Out of every $1 of sales, ${c.name} keeps about ${cents} cent${cents === 1 ? "" : "s"} as profit. The rest covers costs and tax.`];
  return null;
}
