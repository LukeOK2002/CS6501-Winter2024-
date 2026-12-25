// Slide 2: the sun swells, the tree sheds its boughs one by one and catches fire, and the headline changes.
const TEXT_A = ['One of the main', 'reasons is an', 'increase in', 'temperatures.'];
const TEXT_B = ['It’s hard to feel', 'festive when you need', 'to open a window', 'to keep cool.'];
const DUR = 10, CX = 290, T_FIRE = 3.9, T_TEXT = 5.0;
const ease = p => { p = clamp(p, 0, 1); return p * p * (3 - 2 * p); };
const at = ([u, v]) => [CX + v, G - 4 - u];

// ---------- sun ----------
function sun(t) {
  const x = 732, y = 835, R = 88 + 106 * ease(t / 4.6) + 3 * Math.sin(t * 3) + 8 * ease((t - 4.6) / 5);
  const g = ctx.createRadialGradient(x, y, R * 0.8, x, y, R * 2.1);
  g.addColorStop(0, 'rgba(255,95,87,.30)'); g.addColorStop(1, 'rgba(255,95,87,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 1080, 1440);
  // twelve even rays, long and short in turn, all moving together
  glow(14); ctx.lineCap = 'round';
  for (let i = 0; i < 12; i++) {
    const a = i * Math.PI / 6 + t * 0.12, c = Math.cos(a), d = Math.sin(a);
    const r0 = R * 1.2, r1 = R * ((i % 2 ? 1.32 : 1.42) + 0.025 * Math.sin(t * 3));
    strokeLine([[x + r0 * c, y + r0 * d], [x + r1 * c, y + r1 * d]], C.line, R * 0.09);
  }
  disc(x, y, R, C.line); glow(0);
}

// ---------- the tree comes apart bough by bough: each one hangs from the trunk, snaps at its root and drops ----------
// a bough in its own frame: root at 0,0, stem running out along +x and drooping, needles hanging in points below it
const stemAt = (L, droop, q) => [L * q, droop * (1.25 * q - 0.25 * q * q)];
function boughShape(L, droop, thick, points) {
  const top = [], under = [];
  for (let i = 0; i <= 40; i++) {
    const q = i / 40, [x, y] = stemAt(L, droop, q);
    top.push([x, y - 0.24 * thick * Math.sin(Math.PI * q ** 0.6)]);
    under.unshift([x, y + 0.86 * thick * Math.min(1, q / 0.12) ** 0.6 * (1 - q) ** 0.62 * (1 - 0.34 * Math.abs(Math.sin(points * Math.PI * q)))]);
  }
  return [...top, ...under.slice(1, -1)];
}
// Each tier is four boughs, an upper and a lower on either side, parted along a scalloped line that runs out with the branches.
const sideAt = ({ u0, w0, u1, w1 }, u) => { const p = (u1 - u) / (u1 - u0); return w1 + (w0 - w1) * (p - 0.13 * Math.sin(Math.PI * p)); };
function onTree(tier, row) {                            // [u, v] outline of a right-hand bough while it is still part of the tree, from its root outwards
  const { u0, w0, u1 } = tier, h = u1 - u0, us = u0 + 0.27 * h, uc = u0 + 0.5 * h, vs = sideAt(tier, us);
  const side = (from, to) => Array.from({ length: 13 }, (_, i) => { const u = from + (to - from) * i / 12; return [u, sideAt(tier, u)]; });
  const parting = Array.from({ length: 25 }, (_, i) => { const q = i / 24; return [uc + (us - uc) * q ** 1.15 + 11 * Math.abs(Math.sin(3 * Math.PI * q)), vs * q]; });
  const hem = Array.from({ length: 17 }, (_, i) => [u0 + 15 * Math.abs(Math.sin(Math.PI * i / 8)), w0 * (1 - i / 16)]);
  return row ? [[u1, 0], ...side(u1, us), ...parting.reverse()] : [...parting, ...side(us, u0), ...hem];
}
function resample(pts, n = 240) {                        // n points evenly spaced round the outline
  const d = [0]; for (let i = 1; i <= pts.length; i++) { const p = pts[i % pts.length], q = pts[i - 1]; d.push(d[i - 1] + Math.hypot(p[0] - q[0], p[1] - q[1])); }
  return Array.from({ length: n }, (_, j) => {
    const at = d[pts.length] * j / n, i = Math.max(1, d.findIndex(x => x > at)), f = (at - d[i - 1]) / (d[i] - d[i - 1] || 1), q = pts[i - 1], p = pts[i % pts.length];
    return [q[0] + (p[0] - q[0]) * f, q[1] + (p[1] - q[1]) * f];
  });
}
const ORDER = [[0, 0, -1], [0, 0, 1], [0, 1, 1], [0, 1, -1], [1, 0, 1], [1, 0, -1], [1, 1, -1], [1, 1, 1], [2, 0, 1], [2, 0, -1], [2, 1, 1], [2, 1, -1]];   // from the bottom up
const DRY = 0.86, SNAP = 0.17;                          // how much a bough shrivels; how long it hangs by a thread
const lowest = (b, a, k) => Math.max(...b.free.map(([x, y]) => (x * Math.sin(a) + y * Math.cos(a)) * k));
const BOUGHS = ORDER.map(([k, row, side], i) => {
  const tier = TIERS[k], h = tier.u1 - tier.u0, tip = row ? sideAt(tier, tier.u0 + 0.27 * h) : tier.w0, droop = 0.3 * tip, L = tip + 4, u = tier.u0 + (row ? 0.27 : 0.05) * h + droop;
  const string = row ? [] : GARLANDS[k].filter(p => p[1] * side >= 0), root = { x: CX, y: G - 4 - u };
  const b = {
    ...root, tier: k, side, L, droop, string, bulbs: BULBS.filter(p => string.includes(p) && (p[1] || side > 0)), t0: 1.3 + i * 0.19,
    held: resample(onTree(tier, row).map(([a, v]) => [v, G - 4 - a - root.y])), free: resample(boughShape(L, droop, clamp(0.5 * tip, 32, 70), tip > 100 ? 4 : 3)),
    flat: -Math.atan2(droop, L) + (rnd() - 0.35) * 0.4, swing: 0.3 + 0.4 * rnd(), dx: [6, 34, 62, 12, 48][i % 5] + 16 * rnd(), stub: 17 + 12 * rnd(),
  };
  b.rest = G - 5 - lowest(b, b.flat, DRY) - 4 * i * rnd();
  return b;
});
const local = (b, [u, v]) => [(CX + v - b.x) * b.side, G - 4 - u - b.y];
function place(b, t) {                                  // x, y, angle, scale at time t
  const s = t - b.t0; if (s <= 0) return [b.x, b.y, 0, 1];
  const hinge = 0.42 * Math.min(1, s / SNAP) ** 2, p = clamp((s - SNAP) / Math.sqrt(2 * (b.rest - b.y) / 1500), 0, 1);
  const a = hinge + (b.flat - hinge) * ease(p) + b.swing * Math.sin(Math.PI * p), k = 1 - (1 - DRY) * ease((p - 0.5) * 2);
  return [b.x + b.side * b.dx * p, Math.min(b.y + (b.rest - b.y) * p * p, G - 5 - lowest(b, a, k)), a, k];   // never through the floor
}
function inPlace(b, t, draw) {
  const [x, y, a, k] = place(b, t);
  ctx.save(); ctx.translate(x, y); ctx.scale(b.side * k, k); ctx.rotate(a); draw(); ctx.restore();
}
function garlandBit(b, t, loose) {                      // loose: 0 = hung on the tree, 1 = lying along its own bough
  if (b.string.length < 2) return;
  const hang = p => { const [x, y] = local(b, p); return [x, y + (stemAt(b.L, b.droop, x / b.L)[1] + 0.1 * b.L * (1 - x / b.L) - y) * loose]; };
  strokeLine(b.string.map(hang), C.dim, 4);
  b.bulbs.forEach((p, i) => {
    const lit = !loose && (Math.floor(t * 2.5) + i) % 2, [x, y] = hang(p);
    glow(lit ? 24 : 0); disc(x, y, 9 - 2 * !lit, lit ? C.line : C.dim); glow(0);
  });
}
function drawLoose(b, t) {                              // a bough on its own: needles, stem, side twigs and the snapped end
  const open = ease((t - b.t0) / SNAP);
  inPlace(b, t, () => {
    shape(b.held.map(([x, y], i) => [x + (b.free[i][0] - x) * open, y + (b.free[i][1] - y) * open]));
    ctx.globalAlpha = open;
    const stem = q => stemAt(b.L, b.droop, q);
    strokeLine(Array.from({ length: 13 }, (_, i) => stem(i / 12 * 0.86)), C.dim, 5);
    for (const q of [0.24, 0.42, 0.6]) { const [x, y] = stem(q), l = 0.17 * b.L * (1 - 0.5 * q); strokeLine([[x + l * 0.8, y + l], [x, y]], C.dim, 4); }
    strokeLine([[-13, -2], stem(0.1)], C.line, 8);
    ctx.globalAlpha = 1; garlandBit(b, t, open);
  });
}
function drawAttached(k, t) {                           // boughs still on the tree merge into one outline, tier by tier
  const mine = BOUGHS.filter(b => b.tier === k && t < b.t0); if (!mine.length) return;
  ctx.strokeStyle = C.line; ctx.lineWidth = 11; glow(12);
  mine.forEach(b => inPlace(b, t, () => { trace(b.held, true); ctx.stroke(); })); glow(0);
  ctx.fillStyle = ctx.strokeStyle = C.fill; ctx.lineWidth = 2;          // the thin stroke closes the seams
  mine.forEach(b => inPlace(b, t, () => { trace(b.held, true); ctx.fill(); ctx.stroke(); }));
  mine.forEach(b => inPlace(b, t, () => garlandBit(b, t, 0)));
}
function drawSkeleton(t) {                              // bare trunk, with a stub wherever a bough has gone
  BOUGHS.filter(b => t > b.t0 + SNAP).forEach(b => strokeLine([[CX, b.y - 3], [CX + b.side * b.stub, b.y + 4]], C.line, 8));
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
  [-20, 150, 40, 84, .7], [20, 214, 40, 88, .8], [-16, 300, 34, 74, 1.0], [14, 376, 34, 70, 1.1]];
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
  drawSkeleton(t);
  const loose = BOUGHS.filter(b => t >= b.t0), hinged = b => t < b.t0 + SNAP;
  TIERS.forEach((_, k) => {                             // a bough that is only cracking stays tucked under the tier above
    drawAttached(k, t); loose.filter(b => b.tier === k && hinged(b)).forEach(b => drawLoose(b, t));
  });
  const T_STAR = 5.5, s = clamp((t - T_STAR) / 0.8, 0, 1);  // the star gives up last
  const [sx, sy] = at([STAR_U, 0]);
  if (s < 1) drawStar(sx + 60 * s, sy + (G - 40 - sy) * s * s, s * 5);
  loose.filter(b => !hinged(b)).forEach(b => drawLoose(b, t));
  drawNeedles(t);
  fire(FRONT, t, true);
  embers(t);
  swap(t);
};
start();
