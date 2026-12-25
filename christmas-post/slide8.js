// Slide 8: a mitten nearly takes the present, thinks better of it, then goes straight for a pint of stout.
const TITLE = ['People are increasingly', 'turning towards drinking', 'this Christmas, ignoring', 'present buying obligations.'];
const DUR = 12;
const ease = p => { p = clamp(p, 0, 1); return p * p * (3 - 2 * p); };
const smooth = p => { p = clamp(p, 0, 1); return p * p * p * (p * (p * 6 - 15) + 10); };   // no jolt at either end
const prog = (t, a, b) => clamp((t - a) / (b - a), 0, 1);
const keys = (t, list, e = smooth) => {
  if (t <= list[0][0]) return list[0][1];
  const k = list.findIndex(p => p[0] > t); if (k < 0) return list[list.length - 1][1];
  const [a, x] = list[k - 1], [b, y] = list[k]; return x + (y - x) * e((t - a) / (b - a));
};

// ---------- choreography ----------
const T_PAN = 3.75, T_STOP = 4.75, T_GRAB = 5.45, T_LIFT = 5.75, T_SWILL = 6.75;
const presentX = t => 735 - 1300 * ease(prog(t, T_PAN, T_PAN + 0.8));
const swirl = t => ease(prog(t, T_SWILL, 7.55)) * (1 - 0.72 * ease(prog(t, 9.6, 11)));
const GLASS = {
  x: t => 1500 - 900 * (1 - (1 - prog(t, T_PAN, T_STOP)) ** 2.2) - 25 * ease(prog(t, T_LIFT, 6.7)) + 34 * swirl(t) * Math.sin(5.1 * (t - T_SWILL)),
  y: t => G - 5 - 150 * smooth(prog(t, T_LIFT, 6.75)) + 12 * swirl(t) * Math.cos(5.1 * (t - T_SWILL)),
  a: t => 8 * swirl(t) * Math.sin(5.1 * (t - T_SWILL) + 0.5) * D2R,
};

// ---------- the glass, origin at the middle of its base ----------
const GH = 590, RIM = -GH;
const wall = y => {                                     // half-width at height y (0 = base, negative = up)
  const p = clamp(-y / GH, 0, 1);
  return 92 + 40 * ease(p / 0.62) + 15 * Math.exp(-(((p - 0.76) / 0.13) ** 2));
};
const outline = (inset, y0, y1) => {
  const l = [], r = [];
  for (let i = 0; i <= 40; i++) { const y = y0 + (y1 - y0) * i / 40, w = wall(y) - inset; l.push([-w, y]); r.unshift([w, y]); }
  return [...l, ...r];
};
const INSIDE = outline(11, -34, RIM);

// ---------- stout: sloshing modes of a liquid in a tank, driven by how the glass moves and tilts ----------
const L = 270, GRAV = 2300, LEVEL = -492, HEAD = 66, MODES = 9, HZ = 240;
const waves = [], drops = [];
{
  const q = Array(MODES + 1).fill(0), v = Array(MODES + 1).fill(0), h = 1 / HZ, d = 0.012;
  let cool = 0;
  for (let i = 0; i <= DUR * HZ; i++) {
    const t = i / HZ, a = GLASS.a(t), ax = (GLASS.x(t + d) - 2 * GLASS.x(t) + GLASS.x(t - d)) / d / d;
    const push = t < T_SWILL ? 0 : clamp(Math.sin(a) - ax * Math.cos(a) / GRAV, -0.62, 0.62);   // dead still until the glass is up
    for (let n = 1; n <= MODES; n++) {
      const w2 = GRAV * n * Math.PI / L, rest = n % 2 ? -push * 4 * L / (n * n * Math.PI ** 2) : n === 2 ? 0.003 * q[1] * q[1] : 0;
      v[n] += (-w2 * (q[n] - rest) - 2 * (0.085 + 0.012 * n) * Math.sqrt(w2) * v[n]) * h;
      if (n === 1 && Math.abs(q[1]) > 58) v[1] *= 0.985;  // the glass is only so big
      q[n] += v[n] * h;
    }
    waves.push(q.slice());
    // a crest running up the wall throws drops
    cool -= h;
    for (const s of [-1, 1]) {
      const up = q.reduce((m, x, n) => m + x * (s < 0 || n % 2 === 0 ? 1 : -1), 0), vy = v.reduce((m, x, n) => m + x * (s < 0 || n % 2 === 0 ? 1 : -1), 0);
      if (up > 50 && vy > 90 && cool <= 0) {
        cool = 0.045;
        const lx = s * (wall(RIM) + 4 * rnd()), ly = RIM - 6,   // over the rim, not through the glass
          c = Math.cos(a), k = Math.sin(a);
        drops.push({ t0: t, x: GLASS.x(t) + lx * c - ly * k, y: GLASS.y(t) + lx * k + ly * c, vx: s * (50 + 190 * rnd()), vy: -90 - 330 * rnd(), r: 4 + 8 * rnd() });
      }
    }
  }
}
const waveAt = t => waves[clamp(Math.round(t * HZ), 0, waves.length - 1)];
// where a bit of liquid that rests at (x, depth) has been carried to; motion fades with depth
function carried(q, x, depth) {
  let X = x, Y = LEVEL + depth;
  for (let n = 1; n <= MODES; n++) {
    const k = n * Math.PI / L, f = q[n] * Math.exp(-k * Math.max(0, depth)), p = k * (x + L / 2);
    X -= 0.75 * f * Math.sin(p); Y -= f * Math.cos(p);
  }
  return [X, Y];
}
const layer = (q, depth, wob = 0, t = 0) => Array.from({ length: 61 }, (_, i) => {
  const x = -L / 2 - 12 + (L + 24) * i / 60, p = carried(q, x, depth);
  return [p[0], p[1] + wob * Math.sin(x * 0.045 + t * 2.2 + depth) ];
});
const BUBBLES = Array.from({ length: 90 }, () => ({ side: rnd() > 0.5 ? 1 : -1, off: rnd() ** 1.6 * 85, ph: rnd(), sp: 0.09 + 0.1 * rnd(), r: 1.6 + 2.6 * rnd() }));
const FROTH = Array.from({ length: 26 }, () => ({ x: (rnd() - 0.5) * 235, d: 10 + rnd() * 44, r: 2.5 + 4 * rnd() }));

function pint(t) {
  const s = Math.max(0, t - T_SWILL), stir = ease(s / 0.8);   // everything in the glass runs on this clock
  const q = waveAt(t), late = waveAt(t - 0.06).map((x, n) => x * (n > 4 ? 0.4 : 0.95));
  ctx.save(); ctx.translate(GLASS.x(t), GLASS.y(t)); ctx.rotate(GLASS.a(t));
  trace(outline(0, 0, RIM), true); ctx.fillStyle = C.bg; ctx.fill(); ctx.fillStyle = 'rgba(255,95,87,.07)'; ctx.fill();
  ctx.save(); trace(INSIDE, true); ctx.clip();
  const floor = [[220, 10], [-220, 10]], top = layer(q, 0), under = layer(late, HEAD, 3 * stir, s).map(([x, y], i) => [x, Math.max(y, top[i][1] + 30)]);   // the head never tears
  // stout
  trace([...under, ...floor], true);
  const g = ctx.createLinearGradient(0, LEVEL, 0, 0); g.addColorStop(0, '#1d0608'); g.addColorStop(0.55, '#270a0d'); g.addColorStop(1, '#3f1012');
  ctx.fillStyle = g; ctx.fill();
  // currents: lines of liquid that lay flat at rest
  [20, 46, 78, 116, 162, 216, 280].forEach((d, i) => {
    ctx.globalAlpha = 1 - 0.09 * i; strokeLine(layer(waveAt(t - 0.03 * (i + 1)), HEAD + d, (5 + 2 * i) * stir, s), i % 2 ? '#7d2826' : '#c2433f', 5 - 0.3 * i);
  });
  ctx.globalAlpha = 1;
  // bubbles sink down the sides, as they do in a settling pint
  for (const b of BUBBLES) {
    const p = (b.ph + s * b.sp) % 1, d = HEAD + 14 + 370 * p, y = LEVEL + d;
    const [x, Y] = carried(late, b.side * (wall(y) - 18 - b.off), d);
    ctx.globalAlpha = Math.sin(Math.PI * p) * 0.9; disc(x, Y, b.r, C.line);
  }
  ctx.globalAlpha = 1;
  // creamy head
  trace([...top, ...under.slice().reverse()], true); ctx.fillStyle = C.line; glow(18); ctx.fill(); glow(0);
  for (const f of FROTH) { const [x, y] = carried(q, f.x, f.d); disc(x, y, f.r, '#e34f49'); }
  strokeLine(top.map(([x, y]) => [x, y + 7]), '#ff9d92', 6);
  ctx.restore();
  // glass
  glow(14); trace(outline(0, 0, RIM), true); ctx.strokeStyle = C.line; ctx.lineWidth = 6; ctx.stroke(); glow(0);
  trace(outline(4, -2, -30), true); ctx.fillStyle = C.dim; ctx.fill();
  strokeLine(Array.from({ length: 15 }, (_, i) => { const y = -545 + i * 18; return [wall(y) - 27, y]; }), 'rgba(255,200,190,.5)', 6);
  ctx.restore();
}
function splashes(t) {
  for (const d of drops) {
    const s = t - d.t0; if (s < 0) continue;
    const land = (-d.vy + Math.sqrt(d.vy * d.vy + 2 * 1900 * (G - 6 - d.y))) / 1900;
    if (s < land) disc(d.x + d.vx * s, d.y + d.vy * s + 950 * s * s, d.r, C.line);
    else { ctx.globalAlpha = Math.max(0, 1 - (s - land) / 2.5); ctx.beginPath(); ctx.ellipse(d.x + d.vx * land, G - 6, d.r * 2, d.r * 0.6, 0, 0, 7); ctx.fillStyle = C.line; ctx.fill(); ctx.globalAlpha = 1; }
  }
}

// ---------- present ----------
function present(t) {
  const x = presentX(t); if (x < -300) return;
  const w = 330, h = 262, sad = ease(prog(t, 3.1, 3.8));  // the bow wilts when the hand goes away
  ctx.save(); ctx.translate(x, G - 4);
  box(-w / 2, -h, w, h, 10); box(-w / 2 - 18, -h - 62, w + 36, 66, 10);
  ctx.fillStyle = C.line; ctx.fillRect(-27, -h - 62, 54, h + 62); ctx.fillRect(-w / 2, -h / 2 - 22, w, 44);
  ctx.translate(0, -h - 64);
  for (const d of [-1, 1]) {
    ctx.save(); ctx.scale(d, 1); ctx.rotate(0.62 * sad); ctx.scale(1, 1 - 0.25 * sad);
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.bezierCurveTo(28, -112, 130, -116, 104, -38); ctx.bezierCurveTo(92, -6, 40, 0, 0, 0);
    ctx.fillStyle = C.fill; ctx.fill(); ctx.strokeStyle = C.line; ctx.lineWidth = 6; glow(12); ctx.stroke(); glow(0); ctx.restore();
  }
  disc(0, -6, 19, C.line); ctx.restore();
}
function box(x, y, w, h, r) {
  ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fillStyle = C.fill; ctx.fill(); ctx.strokeStyle = C.line; ctx.lineWidth = 6; glow(12); ctx.stroke(); glow(0);
}

// ---------- mitten: origin at the wrist, fingers towards +x ----------
const PALM = new Path2D('M-6 -60 C50 -88 150 -84 200 -52 C240 -24 240 30 200 54 C150 84 50 82 -6 60 Z');
const THUMB = new Path2D('M34 -38 C66 -58 92 -84 112 -112');
function outlined(paths) {                             // outlines first, fills on top, so the parts merge
  glow(14); for (const [p, w] of paths) { ctx.strokeStyle = C.line; ctx.lineWidth = w ? w + 12 : 12; ctx.stroke(p); } glow(0);
  for (const [p, w] of paths) { if (w) { ctx.strokeStyle = C.fill; ctx.lineWidth = w; ctx.stroke(p); } else { ctx.fillStyle = C.fill; ctx.fill(p); } }
}
function at(x, y, a, draw) { ctx.save(); ctx.translate(x, y); ctx.rotate(a); ctx.lineCap = ctx.lineJoin = 'round'; draw(); ctx.restore(); }
function sleeve(x, y, a) {                             // from off screen to the cuff
  const bx = x - 40 * Math.cos(a), by = y - 40 * Math.sin(a), sx = Math.min(-260, x - 420), sy = 1130;
  const arm = new Path2D(); arm.moveTo(sx, sy); arm.quadraticCurveTo((sx + bx) / 2, by + (sy - by) * 0.35 + 30, bx, by);
  glow(14); ctx.strokeStyle = C.line; ctx.lineWidth = 142; ctx.stroke(arm); glow(0); ctx.strokeStyle = C.bg; ctx.lineWidth = 130; ctx.stroke(arm);
  ctx.strokeStyle = 'rgba(255,95,87,.13)'; ctx.stroke(arm);
}
function cuff() {
  ctx.beginPath(); ctx.roundRect(-66, -76, 66, 152, 20); ctx.fillStyle = C.line; glow(14); ctx.fill(); glow(0);
  for (const y of [-46, -16, 14, 44]) strokeLine([[-52, y], [-14, y]], C.fill, 5);
}
function pattern() {                                   // knitted snowflake
  for (let k = 0; k < 3; k++) {
    const a = k * Math.PI / 3, c = Math.cos(a), s = Math.sin(a), p = (r, o) => [108 + r * c - o * s, 2 + r * s + o * c];
    strokeLine([p(-36, 0), p(36, 0)], C.line, 5);
    for (const d of [-1, 1]) strokeLine([p(d * 32, -10), p(d * 20, 0), p(d * 32, 10)], C.line, 5);
  }
}
function reach(t) {                                    // the first, half-hearted go at the present
  const x = keys(t, [[0, -60], [1.45, 288], [1.75, 280], [2.15, 306], [2.55, 290], [2.8, 296], [3.7, -420]]);
  if (x <= -400) return;
  const nerves = prog(t, 1.4, 1.7) * (1 - prog(t, 2.8, 3.1));
  const y = keys(t, [[0, 1100], [1.4, 1035], [2.8, 1030], [3.7, 1150]]) + 2.2 * nerves * Math.sin(t * 47);
  const a = keys(t, [[0, -0.12], [1.4, -0.03], [2.15, 0], [2.6, -0.13], [2.8, -0.1], [3.3, 0.3]]) + 0.012 * nerves * Math.sin(t * 53);
  sleeve(x, y, a); at(x, y, a, () => { outlined([[THUMB, 62], [PALM]]); pattern(); cuff(); });
}
function grip(t) {                                     // where the hand is while it goes for, then holds, the pint
  const a = GLASS.a(t), lx = -178, ly = -205, c = Math.cos(a), s = Math.sin(a);
  const hold = [GLASS.x(t) + lx * c - ly * s, GLASS.y(t) + lx * s + ly * c], p = ease(prog(t, 4.95, T_GRAB)) ** 0.8;
  return p <= 0 ? null : [-420 + (hold[0] + 420) * p, 1130 + (hold[1] - 1130) * p, a * 0.6 - 0.1 * (1 - p)];
}

window.DURATION = DUR; window.COVER = 7.6;
window.SEEK = t => {
  clear();
  headline(TITLE, 63, 142);
  strokeLine([[80, G], [1000, G]], C.line, 5.5);
  present(t); reach(t);
  const h = grip(t);
  if (h) { sleeve(...h); at(...h, () => outlined([[THUMB, 62]])); }
  splashes(t);                                          // behind the glass
  if (t > T_PAN) pint(t);
  if (h) at(...h, () => { outlined([[PALM]]); pattern(); cuff(); });
};
start();
