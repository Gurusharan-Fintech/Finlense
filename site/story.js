// One dollar as 100 coins. Scrolling sorts the same coins into groups at true scale.
const COIN = { silver:["#ffffff","#cdd2c8","#a9afa3","#70756a","#8b9185"], ink:["#3d4037","#0c0d0a","#5d6154","#c7ff3d","#000000"], lime:["#ecffb8","#b2ec1e","#8fc40f","#3f5a00","#7ba70c"] };
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), ease = t => t * t * (3 - 2 * t);

function coinFace([light, dark, rim, text]) {
  const c = document.createElement("canvas"), g = c.getContext("2d"); c.width = c.height = 160;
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

/* steps: [{ groups, blue }]. Returns { set(step, groups), stop() }. */
function startStory(root, steps, still) {
  const canvas = root.querySelector("canvas"), g = canvas.getContext("2d"), panels = [...root.querySelectorAll(".step")];
  const faces = {}; let W, H, top, plans, old = null, oldAt = 0, frame = 0, seen = true, mouse = null;
  const box = () => W >= 811 ? { x:W * .5, y:H * .14, w:W * .46, h:H * .74 } : { x:20, y:top, w:W - 40, h:Math.max(90, H - 150 - top) };
  const plan = () => { plans = steps.map(s => arrange(s.groups, box())); };
  const size = () => { const r = canvas.getBoundingClientRect(), d = Math.min(2, devicePixelRatio || 1); W = r.width; H = r.height; top = Math.max(H * .53, ...panels.map(p => p.offsetTop + p.offsetHeight + 12)); canvas.width = W * d; canvas.height = H * d; g.setTransform(d, 0, 0, d, 0, 0); plan(); ask(); };
  const spot = () => { const r = root.getBoundingClientRect(), at = clamp(-r.top / (r.height - innerHeight)) * (steps.length - 1), k = Math.min(steps.length - 2, Math.floor(at)), t = ease(clamp((at - k - .15) / .6)); return [k, still ? Math.round(t) : t]; };
  function paint(now) {
    frame = 0;
    const [k, t] = spot(), from = plans[k], to = plans[k + 1], b = box(), pick = old ? clamp((now - oldAt) / 900) : 1;
    if (pick === 1) old = null;
    const place = (step, i) => { const c = plans[step].coins[i]; if (!old || step !== old.step) return c; const o = old.plan.coins[i], m = ease(clamp(pick * 1.5 - i / 200)); return { x:o.x + (c.x - o.x) * m, y:o.y + (c.y - o.y) * m, r:o.r + (c.r - o.r) * m, tone:m < .5 ? o.tone : c.tone, turn:m }; };
    g.fillStyle = steps[k].blue ? "#2b4eff" : "#c7ff3d"; g.fillRect(0, 0, W, H);
    if (steps[k + 1].blue && t > 0) { g.fillStyle = "#2b4eff"; g.beginPath(); g.arc(b.x + b.w / 2, b.y + b.h / 2, t * Math.hypot(W, H), 0, 7); g.fill(); }
    for (let i = 99; i >= 0; i--) {
      const p = place(k, i), q = place(k + 1, i), m = ease(clamp(t * 1.5 - i / 200)), lift = Math.sin(Math.PI * m);
      let x = p.x + (q.x - p.x) * m, y = p.y + (q.y - p.y) * m - lift * 26; const r = (p.r + (q.r - p.r) * m) * (1 + lift * .18);
      let turn = Math.PI * (m + (p.turn && p.turn < 1 ? p.turn : 0) + (q.turn && q.turn < 1 ? q.turn : 0));
      if (!still) turn += Math.sin(now / 1400 + x / 130 + y / 190) * .42;
      if (mouse) { const dx = x - mouse.x, dy = y - mouse.y, d = Math.hypot(dx, dy) || 1, push = clamp(1 - d / 130); x += dx / d * push * 30; y += dy / d * push * 30; turn += push * 1.1; }
      const flat = Math.cos(turn), h = Math.max(.07, Math.abs(flat)), tone = m < .5 ? p.tone : q.tone, side = r * (.06 + .15 * Math.sqrt(1 - flat * flat));
      g.fillStyle = "rgb(0 0 0 / .17)"; g.beginPath(); g.ellipse(x + r * .1, y + r * .2 + side + lift * 20, r, r * h, 0, 0, 7); g.fill();
      g.fillStyle = COIN[tone][4]; g.beginPath(); g.ellipse(x, y + side, r, r * h, 0, 0, 7); g.fill();
      g.drawImage(faces[tone], x - r, y - r * h, r * 2, r * 2 * h);
    }
    g.font = `600 ${W < 811 ? 15 : 18}px "Public Sans",system-ui,sans-serif`; g.textAlign = "center";
    [[from, 1 - t * 4, steps[k]], [to, t * 4 - 3, steps[k + 1]]].forEach(([p, a, s]) => { if (a <= 0) return; g.globalAlpha = clamp(a); g.fillStyle = s.blue ? "#fff" : "#11120f"; p.labels.forEach(l => g.fillText(l.text, l.x, l.y)); g.globalAlpha = 1; });
    panels.forEach((el, i) => { const near = 1 - Math.abs(k + t - i) * 2.6; el.style.opacity = clamp(near); el.style.translate = still ? "" : `0 ${(i - k - t) * 70}px`; el.classList.toggle("off", near <= .05); });
    if (!still || old) ask();
  }
  const ask = () => { if (!frame && seen) frame = requestAnimationFrame(paint); };
  const move = e => { if (still || e.pointerType === "touch") return; const r = canvas.getBoundingClientRect(); mouse = e.clientY < r.bottom ? { x:e.clientX - r.left, y:e.clientY - r.top } : null; };
  // Tabbing to a control in another step scrolls that step into view
  const focus = e => { const i = panels.findIndex(p => p.contains(e.target)), [k, t] = spot(); if (i >= 0 && Math.round(k + t) !== i) scrollTo(0, root.offsetTop + (root.offsetHeight - innerHeight) * i / (steps.length - 1)); };
  const watch = new IntersectionObserver(([e]) => { seen = e.isIntersecting; ask(); }), fit = new ResizeObserver(size);
  const faced = () => { for (const t in COIN) faces[t] = coinFace(COIN[t]); };
  faced(); size(); document.fonts?.ready.then(() => { faced(); size(); });
  watch.observe(root); fit.observe(canvas); addEventListener("scroll", ask, { passive:true }); root.addEventListener("pointermove", move); root.addEventListener("pointerleave", () => mouse = null); root.addEventListener("focusin", focus);
  return {
    set(step, groups) { old = still ? null : { step, plan:plans[step] }; oldAt = performance.now(); steps[step].groups = groups; plan(); ask(); },
    stop() { seen = false; cancelAnimationFrame(frame); watch.disconnect(); fit.disconnect(); removeEventListener("scroll", ask); },
  };
}
