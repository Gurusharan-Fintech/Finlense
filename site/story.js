// One dollar as 100 coins. Each scroll step plays a full, timed move, so it never stops halfway.
const COIN = { silver:["#ffffff","#cdd2c8","#a9afa3","#70756a","#8b9185"], ink:["#3d4037","#0c0d0a","#5d6154","#c7ff3d","#000000"], lime:["#ecffb8","#b2ec1e","#8fc40f","#3f5a00","#7ba70c"] };
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));

function coinFace([light, dark, rim, text]) {
  const c = document.createElement("canvas"), g = c.getContext("2d"); c.width = c.height = 96; g.scale(.6, .6);
  const shade = g.createLinearGradient(30, 10, 130, 150); shade.addColorStop(0, light); shade.addColorStop(1, dark);
  g.fillStyle = shade; g.beginPath(); g.arc(80, 80, 79, 0, 7); g.fill();
  g.strokeStyle = rim; g.lineWidth = 5; g.beginPath(); g.arc(80, 80, 66, 0, 7); g.stroke();
  g.fillStyle = text; g.font = '700 66px "Public Sans",system-ui,sans-serif'; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("1¢", 80, 85);
  return c;
}

// groups: [[count, coin, label], ...]. Every disc uses the same spacing, so areas can be compared.
function arrange(groups, box) {
  const gap = 1.6, label = groups.length > 1 ? 34 : 0, size = g => Math.sqrt(g[0]);
  const plans = groups.length > 2 ? [[groups], [groups.slice(0, 1), groups.slice(1)]] : [[groups]];
  const fits = plans.map(rows => ({ rows, s:Math.min(
    ...rows.map(r => box.w / (r.reduce((sum, g) => sum + 2 * size(g), 0) + gap * (r.length - 1))),
    (box.h - label * rows.length) / rows.reduce((sum, r) => sum + 2 * Math.max(...r.map(size)) + .4, 0)) }));
  const { rows, s } = fits.sort((a, b) => b.s - a.s)[0], coins = [], labels = [];
  let y = box.y + (box.h - rows.reduce((sum, r) => sum + (2 * Math.max(...r.map(size)) + .4) * s + label, 0)) / 2;
  for (const row of rows) {
    const tall = Math.max(...row.map(size)) * s;
    let x = box.x + (box.w - row.reduce((sum, g) => sum + 2 * size(g), 0) * s - gap * s * (row.length - 1)) / 2;
    for (const [n, tone, text] of row) {
      const big = Math.sqrt(n) * s, cx = x + big, cy = y + tall;
      for (let k = 0; k < n; k++) { const d = s * Math.sqrt(k + .5), a = k * 2.39996; coins.push({ x:cx + d * Math.cos(a), y:cy + d * Math.sin(a), r:s * .91, tone }); }
      if (text) labels.push({ x:cx, y:y + 2 * tall + 24, text });
      x += 2 * big + gap * s;
    }
    y += 2 * tall + .4 * s + label;
  }
  return { coins, labels };
}

/* steps: [groups, ...]. One click of a mouse wheel is about 100px, so two clicks reach the last step. */
const STEP_AT = [60, 180], MOVE = 600;
function startStory(root, steps, still) {
  const canvas = root.querySelector("canvas"), g = canvas.getContext("2d"), panels = [...root.querySelectorAll(".step")], faces = {};
  let W, H, plans, at = 0, from = null, now = [], began = 0, frame = 0, seen = true, mouse = null;
  const size = () => { const r = canvas.getBoundingClientRect(), d = Math.min(1.5, devicePixelRatio || 1); W = r.width; H = r.height; if (!W || !H) return; canvas.width = W * d; canvas.height = H * d; g.setTransform(d, 0, 0, d, 0, 0);
    plans = steps.map(s => arrange(s, { x:14, y:14, w:W - 28, h:H - 28 }));
    if (!from) { from = plans[at].coins.map(c => ({ ...c, y:c.y - H * 1.1 })); began = performance.now(); } ask(); };
  function paint(time) {
    frame = 0; if (!plans) return;
    const t = still ? 1 : clamp((time - began) / MOVE), to = plans[at];
    g.clearRect(0, 0, W, H);
    for (let i = 99; i >= 0; i--) {
      const p = from[i], q = to.coins[i], m = 1 - (1 - clamp(t * 1.5 - i / 200)) ** 3, lift = Math.sin(Math.PI * m);
      let x = p.x + (q.x - p.x) * m, y = p.y + (q.y - p.y) * m - lift * 18; const r = (p.r + (q.r - p.r) * m) * (1 + lift * .15), tone = m < .5 ? p.tone : q.tone;
      now[i] = { x, y, r, tone };
      let turn = Math.PI * m + Math.sin(x / 130 + y / 190) * .42;
      if (mouse) { const dx = x - mouse.x, dy = y - mouse.y, d = Math.hypot(dx, dy) || 1, push = clamp(1 - d / 130); x += dx / d * push * 30; y += dy / d * push * 30; turn += push * 1.1; }
      const flat = Math.cos(turn), h = Math.max(.07, Math.abs(flat)), side = r * (.06 + .15 * Math.sqrt(1 - flat * flat));
      g.fillStyle = COIN[tone][4]; g.beginPath(); g.ellipse(x, y + side, r, r * h, 0, 0, 7); g.fill();
      g.drawImage(faces[tone], x - r, y - r * h, r * 2, r * 2 * h);
    }
    g.font = `600 ${W < 480 ? 15 : 18}px "Public Sans",system-ui,sans-serif`; g.textAlign = "center"; g.globalAlpha = clamp(t * 3 - 1.4); g.fillStyle = at === 2 ? "#fff" : "#11120f";
    to.labels.forEach(l => g.fillText(l.text, l.x, l.y)); g.globalAlpha = 1;
    if (t < 1) ask(); // nothing is redrawn while the coins rest
  }
  const ask = () => { if (!frame && seen) frame = requestAnimationFrame(paint); };
  const scrolled = () => { const gone = -root.getBoundingClientRect().top, next = STEP_AT.filter(y => gone >= y).length; if (next === at || !plans) return;
    from = now.slice(); began = performance.now(); at = next; root.dataset.at = at; panels.forEach((el, i) => el.classList.toggle("on", i === at)); ask(); };
  const move = e => { if (still || e.pointerType === "touch") return; const r = canvas.getBoundingClientRect(); mouse = { x:e.clientX - r.left, y:e.clientY - r.top }; ask(); };
  const watch = new IntersectionObserver(([e]) => { seen = e.isIntersecting; document.body.classList.toggle("on-hero", seen); ask(); }), fit = new ResizeObserver(size);
  const faced = () => { for (const t in COIN) faces[t] = coinFace(COIN[t]); };
  faced(); size(); scrolled(); document.fonts?.ready.then(() => { faced(); ask(); });
  watch.observe(root); fit.observe(canvas); addEventListener("scroll", scrolled, { passive:true }); root.addEventListener("pointermove", move); root.addEventListener("pointerleave", () => { mouse = null; ask(); });
  return { stop() { seen = false; document.body.classList.remove("on-hero"); cancelAnimationFrame(frame); watch.disconnect(); fit.disconnect(); removeEventListener("scroll", scrolled); } };
}
