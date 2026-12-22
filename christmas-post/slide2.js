// Slide 2: the sun swells, the tree sheds its branches and catches fire, and the headline changes.
const TEXT_A = ['One of the main', 'reasons is an', 'increase in', 'temperatures.'];
const TEXT_B = ['It’s hard to feel', 'festive when you need', 'to open a window', 'to keep cool.'];
const DUR = 10, CX = 290, T_FIRE = 3.9, T_TEXT = 5.0;
const ease = p => { p = clamp(p, 0, 1); return p * p * (3 - 2 * p); };
const at = ([u, v]) => [CX + v, G - 4 - u];

// ---------- sun ----------
function sun(t) {
  const x = 755, y = 835, R = 88 + 122 * ease(t / 4.6) + 6 * Math.sin(t * 3) + 8 * ease((t - 4.6) / 5);
  const g = ctx.createRadialGradient(x, y, R * 0.8, x, y, R * 2.1);
  g.addColorStop(0, 'rgba(255,95,87,.30)'); g.addColorStop(1, 'rgba(255,95,87,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 1080, 1440);
  const ring = (base, len, n, speed, ph) => Array.from({ length: 361 }, (_, i) => {
    const a = i * D2R, k = a * n / (2 * Math.PI) + 0.16 * Math.sin(3 * a + t * 2.1 + ph) + t * speed;
    const f = k - Math.floor(k), tongue = (1 - Math.abs(2 * f - 1)) ** 1.5;
    const L = len * (0.62 + 0.24 * Math.sin(2 * a - t * 4.3 + ph) + 0.18 * Math.sin(5 * a + t * 6.1));
    const r = R * (base + L * tongue), q = a + 0.09 * tongue * Math.sin(t * 5 + a * 4);
    return [x + r * Math.cos(q), y + r * Math.sin(q)];
  });
  shape(ring(1.13, 0.36, 15, 0.10, 0));
  shape(ring(0.93, 0.15, 12, -0.14, 2), C.line, C.line, 4);
}

// ---------- the tree comes apart: each tier is cut into its four boughs ----------
function cutAt(poly, v, keep) {                         // keep the part with keep*(p.v - v) >= 0
  const out = [];
  poly.forEach((a, i) => {
    const b = poly[(i + 1) % poly.length], da = keep * (a[1] - v), db = keep * (b[1] - v);
    if (da >= 0) out.push(a);
    if ((da >= 0) !== (db >= 0)) out.push([a[0] + (b[0] - a[0]) * da / (da - db), v]);
  });
  return out;
}
const ORDER = [[0, 0], [0, 3], [1, 3], [0, 1], [1, 0], [2, 0], [0, 2], [1, 2], [2, 3], [1, 1], [2, 2], [2, 1]];
const BOUGHS = ORDER.map(([tier, q], i) => {
  const w = TIERS[tier].w0, lo = -w + q * w / 2, hi = lo + w / 2;
  const poly = cutAt(cutAt(tierShapes[tier], lo, 1), hi, -1);
  const us = poly.map(p => p[0]), u = (Math.min(...us) + Math.max(...us)) / 2, v = (lo + hi) / 2;
  const dir = v < 0 ? -1 : 1, thick = (hi - lo) / 2, rel = ([a, b]) => [b - v, u - a];
  return {
    tier, poly: poly.map(rel), t0: 1.3 + i * 0.19, x: CX + v, y: G - 4 - u, dir,
    string: GARLANDS[tier].filter(p => p[1] >= lo && p[1] <= hi).map(rel),
    bulbs: BULBS.filter(b => GARLANDS[tier].includes(b) && b[1] >= lo && b[1] < hi).map(rel),
    dx: dir * (12 + 46 * rnd()), turn: dir * (78 + 22 * rnd()) * D2R, rest: G - 6 - thick * 0.62 - (i > 6 ? 16 : 0),
  };
});
function drawBough(b, t) {
  const s = Math.max(0, t - b.t0), T = Math.sqrt(2 * (b.rest - b.y) / 1500), p = Math.min(1, s / T);
  const dry = 1 - 0.32 * ease((s - T * 0.5) / 0.6);
  ctx.save();
  ctx.translate(b.x + b.dx * p + 16 * Math.sin(p * 7) * (1 - p), b.y + (b.rest - b.y) * p * p);
  ctx.rotate(b.turn * p ** 1.4); ctx.scale(dry, dry);
  shape(b.poly);
  if (b.string.length > 1) strokeLine(b.string, C.dim, 4);
  b.bulbs.forEach(([x, y], i) => disc(x, y, 8, s > 0 ? C.dim : (Math.floor(t * 2.5) + i) % 2 ? C.line : C.dim));
  ctx.restore();
}
const LIMBS = TIERS.flatMap(({ u0, w0 }) => [-1, 1].flatMap(d => [
  [[u0 + 74, 0], [u0 + 56, d * w0 * 0.42], [u0 + 26, d * w0 * 0.78]],
  [[u0 + 56, d * w0 * 0.42], [u0 + 28, d * w0 * 0.46]],
  [[u0 + 138, 0], [u0 + 108, d * w0 * 0.36]],
]));
function drawSkeleton() {
  LIMBS.forEach(l => strokeLine(l.map(at), C.line, 8));
  shape([[30, -15], [330, -9], [596, -3], [596, 3], [330, 9], [30, 15]].map(at));
  shape([[46, -46], [46, 46], [0, FOOT - 14], [0, 14 - FOOT]].map(at), C.line);
  strokeLine([[0, -FOOT], [0, FOOT]].map(at), C.line, 9);
}
const NEEDLES = Array.from({ length: 80 }, (_, i) => {
  const p = rnd(), side = rnd() * 2 - 1;
  return { t0: 0.5 + i * 0.042, x: CX + side * (30 + 120 * (1 - p)), y: G - 100 - 420 * p, ph: rnd() * 6, a: rnd() * 3, v: 260 + rnd() * 160 };
});
function drawNeedles(t) {
  for (const n of NEEDLES) if (t > n.t0) {
    const s = t - n.t0, y = n.y + n.v * s, down = y > G - 5;
    const fall = Math.min(s, (G - 5 - n.y) / n.v), x = n.x + 14 * Math.sin(fall * 5 + n.ph), a = down ? 0.1 : n.a + fall * 3;
    const c = Math.cos(a) * 8, d = Math.sin(a) * 8, Y = Math.min(y, G - 5);
    strokeLine([[x - c, Y - d], [x + c, Y + d]], C.line, 4);
  }
}

// ---------- fire ----------
function tongue(x, y, w, h, ph, t, sway) {
  h *= 1 + 0.13 * Math.sin(t * 11 + ph) + 0.08 * Math.sin(t * 17 + ph * 2);
  const L = [], R = [];
  for (let i = 0; i <= 18; i++) {
    const q = i / 18, half = w / 2 * (1 - q) ** 0.9 * (1 + 0.9 * q) * Math.min(1, 0.55 + q * 3);
    const mid = x + w * sway * q ** 1.3 * Math.sin(t * 7.5 + ph - q * 3.4);
    L.push([mid - half, y - h * q]); R.unshift([mid + half, y - h * q]);
  }
  return [...L, ...R];
}
// each flame: x, base height above the floor, width, height, ignition delay
const BACK = [[-150, 0, 110, 190, .5], [150, 0, 110, 200, .6], [-96, 0, 150, 300, .4], [98, 0, 150, 320, .45], [-58, 0, 170, 410, .5], [62, 0, 170, 390, .5], [0, 0, 230, 555, .4]];
const FRONT = [[-168, 0, 74, 100, .3], [-118, 0, 88, 150, .1], [-58, 0, 92, 128, .2], [0, 0, 104, 176, 0], [60, 0, 92, 132, .15], [116, 0, 90, 158, .25], [168, 0, 74, 104, .4],
  [-92, 118, 40, 84, .7], [92, 118, 40, 88, .8], [-70, 284, 34, 74, 1.0], [70, 284, 34, 70, 1.1]];
function fire(list, t, inner) {
  const tongues = k => list.map(([dx, u, w, h, d], i) => {
    const g = ease((t - T_FIRE - d) / 0.9);
    return g > 0.01 && tongue(CX + dx, G - 4 - u, w * k * (0.5 + 0.5 * g), h * k * g * (k < 1 ? 0.92 : 1), inner ? i * 2.3 : i * 0.9, t, inner ? 0.42 : 0.26);
  }).filter(Boolean);
  const all = tongues(1);
  // outline first, fill after: neighbouring flames merge into one silhouette
  ctx.strokeStyle = C.line; ctx.lineWidth = 11; glow(16); all.forEach(p => { trace(p, true); ctx.stroke(); }); glow(0);
  ctx.fillStyle = C.fill; all.forEach(p => { trace(p, true); ctx.fill(); });
  if (inner) { ctx.fillStyle = C.line; tongues(0.56).forEach(p => { trace(p, true); ctx.fill(); }); }
}
const EMBERS = Array.from({ length: 26 }, () => ({ ph: rnd() * 1.9, x: (rnd() - 0.5) * 300, r: 3 + rnd() * 4, k: rnd() * 6 }));
function embers(t) {
  for (const e of EMBERS) {
    const s = t - T_FIRE - 0.8 - e.ph; if (s < 0) continue;
    const p = (s % 1.9) / 1.9;
    disc(CX + e.x * (1 - p * 0.4) + 26 * Math.sin(p * 7 + e.k), G - 120 - p * 540, e.r * (1 - p), C.line);
  }
}

// ---------- headline: old lines slide up and out, new ones follow ----------
function swap(t) {
  const size = 84, lh = size * 1.09, y0 = 178;
  for (let i = 0; i < 4; i++) {
    const s = t - T_TEXT - i * 0.07, out = ease(s / 0.35), back = ease((s - 0.35) / 0.45), y = y0 + i * lh;
    ctx.save(); ctx.beginPath(); ctx.rect(0, y - size * 0.84, 1080, lh); ctx.clip();
    if (out < 1) headline([TEXT_A[i]], size, y - out * lh);
    else headline([TEXT_B[i]], size, y + (1 - back) * lh);
    ctx.restore();
  }
}

window.DURATION = DUR;
window.SEEK = t => {
  clear();
  sun(t);
  fire(BACK, t, false);
  strokeLine([[80, G], [1000, G]]);
  drawSkeleton();
  TIERS.forEach((_, k) => {
    const mine = BOUGHS.filter(b => b.tier === k), whole = mine.every(b => t < b.t0);
    if (whole) {
      shape(tierShapes[k].map(at)); strokeLine(GARLANDS[k].map(at), C.dim, 4);
      BULBS.filter(b => GARLANDS[k].includes(b)).forEach((b, i) => {
        const lit = (Math.floor(t * 2.5) + i) % 2, [x, y] = at(b);
        glow(lit ? 24 : 0); disc(x, y, 9 - 2 * !lit, lit ? C.line : C.dim); glow(0);
      });
    } else mine.filter(b => t < b.t0).forEach(b => drawBough(b, t));
  });
  const T_STAR = 5.5, s = clamp((t - T_STAR) / 0.8, 0, 1);  // the star gives up last
  const [sx, sy] = at([STAR_U, 0]);
  if (s < 1) drawStar(sx + 60 * s, sy + (G - 40 - sy) * s * s, s * 5);
  BOUGHS.filter(b => t >= b.t0).forEach(b => drawBough(b, t));
  drawNeedles(t);
  fire(FRONT, t, true);
  embers(t);
  swap(t);
};
start();
