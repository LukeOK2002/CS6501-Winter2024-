// Slide 1: the Christmas tree tilts, falls and crushes the presents.
// window.SEEK(t) draws any moment; window.DURATION is in seconds.
const HEADLINE = ['Christmas just', 'doesn’t feel the', 'same anymore.'];
const DUR = 7.5, CX = 245;
const LAST_BULB = 6;
const BAUBLES = [                                       // hang from tier corners; vx/vy once shaken loose
  { u: 76, v: -120, r: 17, vx: -210, vy: -260 }, { u: 76, v: 78, r: 17 },
  { u: 241, v: -84, r: 15, vx: -300, vy: -520 }, { u: 241, v: 58, r: 15 },
  { u: 397, v: -46, r: 13 },
];

// ---------- timing ----------
const T_TIP = 2.5, T_HIT = 3.4, T_GIVE = 3.72, T_SLAM = 4.0, END = 99;
const WOBBLE = [[0.85, 0], [1.2, -3.5], [1.6, 4.5], [1.95, -2], [2.3, 5.5], [T_TIP, 5]];
let HIT = 50;                                           // angle where the tree meets the first present, solved below
function angle(t) {
  if (t < WOBBLE[0][0]) return 0;
  if (t < T_TIP) {
    const i = WOBBLE.findIndex(([k]) => k > t) - 1, [a, x] = WOBBLE[i], [b, y] = WOBBLE[i + 1];
    return x + (y - x) * (0.5 - 0.5 * Math.cos(Math.PI * (t - a) / (b - a)));
  }
  if (t < T_HIT) return 5 + (HIT - 5) * ((t - T_TIP) / (T_HIT - T_TIP)) ** 2.5;
  if (t < T_GIVE) return HIT + 7 * (1 - (1 - (t - T_HIT) / (T_GIVE - T_HIT)) ** 2);
  if (t < T_SLAM) return HIT + 7 + (END - HIT - 7) * ((t - T_GIVE) / (T_SLAM - T_GIVE)) ** 2;
  let s = t - T_SLAM;
  for (const [d, h] of [[0.3, 5], [0.2, 2], [0.12, 0.7]]) {
    if (s < d) return END - h * 4 * (s / d) * (1 - s / d);
    s -= d;
  }
  return END;
}

// Rolls over the stand's foot first, then over the lowest branch once that reaches the floor.
const ROLL = Math.atan2(U1, W1 - FOOT) / D2R, REACH = Math.hypot(U1, W1 - FOOT);
function place(th, bend) {
  const a = th * D2R, c = Math.cos(a), s = Math.sin(a);
  const [pu, pv, px] = th < 0 ? [0, -FOOT, CX - FOOT] : th < ROLL ? [0, FOOT, CX + FOOT] : [U1, W1, CX + FOOT + REACH];
  return ([u, v]) => {
    const du = u - pu, dv = v + bend * TOP * (Math.max(u, 0) / TOP) ** 2 - pv;
    return [px + dv * c + du * s, Math.min(G - 4, G - 4 - du * c + dv * s)];
  };
}
// height of the clear space under the tree at x
function clearance(shapes, x) {
  let y = -1e4;
  for (const p of shapes) for (let i = 0; i < p.length; i++) {
    const a = p[i], b = p[(i + 1) % p.length];
    if ((a[0] <= x) !== (b[0] <= x)) y = Math.max(y, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]));
  }
  return y < 0 ? 1e4 : G - y;
}

// ---------- presents ----------
const GIFTS = [
  { x: 462, w: 98, h: 92, style: 'dots' },
  { x: 574, w: 122, h: 196, style: 'plain' },
  { x: 708, w: 132, h: 126, style: 'solid' },
  { x: 852, w: 104, h: 98, style: 'stripes' },
];
const N = 16;
for (HIT = 10; HIT < 90; HIT += 0.25) {
  const S = tierShapes.map(s => s.map(place(HIT, 0)));
  if (GIFTS.some(g => [0, 0.5, 1].some(p => clearance(S, g.x + g.w * p) < g.h))) break;
}

// ---------- simulate once, then every frame is a lookup ----------
const FPS = 120, SIM = [];
{
  let bend = 0, vb = 0;
  const tops = GIFTS.map(g => Array(N + 1).fill(g.h)), bows = GIFTS.map(() => 1);
  for (let f = 0; f <= DUR * FPS; f++) {
    const t = f / FPS, h = 1 / FPS;
    const acc = (angle(t + h) - 2 * angle(t) + angle(t - h)) * D2R / h / h;
    vb += (-420 * bend - 9 * vb - 0.10 * clamp(acc, -60, 60)) * h;
    bend = clamp(bend + vb * h, -0.09, 0.09);
    const S = tierShapes.map(s => s.map(place(angle(t), bend)));
    GIFTS.forEach((g, k) => {
      for (let i = 0; i <= N; i++) tops[k][i] = Math.max(15, Math.min(tops[k][i], clearance(S, g.x + g.w * i / N) - 4));
      const mid = clearance(S, g.x + g.w / 2) - tops[k][N / 2];
      bows[k] = Math.min(bows[k], clamp(mid / 44, 0.16, 1));
    });
    SIM.push({ bend, tops: tops.map(a => a.slice()), bows: bows.slice() });
  }
}
const simAt = t => SIM[clamp(Math.round(t * FPS), 0, SIM.length - 1)];

// loose things: star, baubles, scraps of wrapping paper
function fly(o) {
  const track = []; let { x, y, vx, vy, rest, spin = 0 } = o, a = o.a || 0;
  for (let f = 0; f <= (DUR - o.t0) * FPS + 1; f++) {
    track.push([x, y, a]);
    vy += 2500 / FPS; x = clamp(x + vx / FPS, 88, 992); y += vy / FPS;
    if (y > G - rest) {
      y = G - rest; vy = Math.abs(vy) < 130 ? 0 : -vy * o.bounce;
      vx *= vy ? 0.8 : o.drag; spin = o.scrap ? 0 : vx / rest;
      if (o.points && !vy) { const q = 72 * D2R, to = Math.round(a / q) * q; a += (to - a) * 0.1; }
    }
    a += spin / FPS;
  }
  return { ...o, at: t => track[clamp(Math.round((t - o.t0) * FPS), 0, track.length - 1)] };
}
const slam = place(angle(T_SLAM), simAt(T_SLAM).bend);
const [sx, sy] = slam([STAR_U, 0]);
const star = fly({ t0: T_SLAM, x: sx, y: sy, a: END * D2R, vx: -530, vy: -1330, spin: -9, rest: STAR_R * 0.84, bounce: 0.42, drag: 0.9, points: true });
const loose = BAUBLES.map(b => {
  if (!b.vx) return null;
  const [x, y] = slam([b.u, b.v]);
  return fly({ t0: T_SLAM, x, y, vx: b.vx, vy: b.vy, rest: b.r + 3, bounce: 0.5, drag: 0.965 });
});
const scraps = [];
const burst = (t0, g, n, power) => {
  for (let i = 0; i < n; i++) scraps.push(fly({
    t0: t0 + rnd() * 0.05, scrap: true, x: g.x + g.w * rnd(), y: G - 30 - rnd() * g.h * 0.5,
    vx: (rnd() - 0.5) * 620, vy: -power * (0.45 + rnd() * 0.65), spin: (rnd() - 0.5) * 26, a: rnd() * 6,
    rest: 5, bounce: 0.15, drag: 0.8, w: 10 + rnd() * 15, h: 6 + rnd() * 6, solid: rnd() > 0.45,
  }));
};
burst(T_HIT + 0.02, GIFTS[1], 8, 700);
GIFTS.forEach(g => burst(T_SLAM - 0.03, g, 9, 1050));

// ---------- drawing ----------
function drawTree(t) {
  const th = angle(t), at = place(th, simAt(t).bend), P = pts => pts.map(at);
  shape(P([[30, -17], [120, -15], [120, 15], [30, 17]]));
  shape(P([[46, -46], [46, 46], [0, FOOT - 14], [0, 14 - FOOT]]), C.line);
  strokeLine(P([[0, -FOOT], [0, FOOT]]), C.line, 9);
  tierShapes.forEach((s, k) => { shape(P(s)); strokeLine(P(GARLANDS[k]), C.dim, 4); });
  BULBS.forEach((b, i) => {
    let on = Math.floor(t * 2.5 + 0.001) % 2 === i % 2 ? 1 : 0.35;
    const s = t - T_SLAM;
    if (s > 0) on = s < 0.75 ? (Math.floor(s * 17 + i * 3) % 3 ? 0 : 1) : 0;
    if (s > 0.75 && i === LAST_BULB) on = Math.floor(s * 2.4) % 2 ? 1 : 0;
    const [x, y] = at(b);
    if (on === 1) { glow(26); disc(x, y, 9, C.line); disc(x, y, 9, C.line); glow(0); }
    else disc(x, y, 7, on ? C.dim : C.bg, on ? null : C.dim);
  });
  BAUBLES.forEach((b, i) => {
    if (loose[i] && t >= T_SLAM) return;
    const [x, y] = at([b.u, b.v]); drawBauble(x, y, b.r, 0);
  });
  if (t < T_SLAM) { const [x, y] = at([STAR_U, 0]); drawStar(x, y, th * D2R); }
}
function drawGift(g, top, bow) {
  const X = p => g.x + g.w * p, hL = top[0], hR = top[N];
  const cL = 1 - hL / g.h, cR = 1 - hR / g.h;            // how crushed each side is
  const side = (x, h, c, dir) => [0.8, 0.6, 0.4, 0.2].map((q, i) => [x + dir * c * (i % 2 ? 5 : 17), G - 4 - (h - 4) * q]);
  const roof = top.map((h, i) => [X(i / N), G - h]);
  const body = [...roof, ...side(X(1), hR, cR, 1), [X(1), G - 4], [X(0), G - 4], ...side(X(0), hL, cL, -1).reverse()];
  const solid = g.style === 'solid', ink = solid ? C.bg : C.line;
  shape(body, solid ? C.line : C.fill);
  ctx.save(); trace(body, true); ctx.clip();
  const H = p => top[Math.round(p * N)];
  if (g.style === 'dots') for (const p of [0.14, 0.3, 0.72, 0.88]) for (const q of [0.22, 0.52, 0.82]) disc(X(p), G - H(p) * q, 4.5, C.dim);
  if (g.style === 'stripes') for (let p = -0.6; p < 1.6; p += 0.2) strokeLine([[X(p), G], [X(p + 0.45), G - g.h]], C.dim, 4);
  trace([[X(0.42), G], [X(0.42), G - H(0.42)], [X(0.58), G - H(0.58)], [X(0.58), G]], true);
  ctx.fillStyle = ink; ctx.fill();
  if (g.style === 'plain') strokeLine(top.map((h, i) => [X(i / N), G - h * 0.55]), C.line, 14);
  ctx.restore();
  if (bow < 0.35) return;
  const bx = X(0.5), by = G - H(0.5) - 2;                // bow, flattened with the box
  ctx.save(); ctx.translate(bx, by); ctx.scale(1 + (1 - bow) * 0.35, bow);
  for (const d of [-1, 1]) {
    ctx.beginPath(); ctx.moveTo(0, 0);
    ctx.bezierCurveTo(d * 12, -44, d * 46, -44, d * 36, -14); ctx.bezierCurveTo(d * 32, -2, d * 14, 0, 0, 0);
    ctx.fillStyle = C.fill; ctx.fill(); ctx.strokeStyle = C.line; ctx.lineWidth = 5; ctx.stroke();
  }
  disc(0, -3, 7, C.line); ctx.restore();
}
function kick(t, t0, amp) { const s = t - t0; return s < 0 ? 0 : amp * Math.exp(-s * 9) * Math.cos(s * 48); }

window.DURATION = DUR;
window.SEEK = t => {
  clear();
  const shake = kick(t, T_SLAM, 16) + kick(t, T_HIT, 5);

  headline(HEADLINE, 116, 206, i => kick(t, T_SLAM + 0.03 * (2 - i), 12));

  ctx.translate(0, shake);
  strokeLine([[80, G], [1000, G]], C.line, 5.5);
  drawTree(t);
  const s = simAt(t);
  GIFTS.forEach((g, k) => drawGift(g, s.tops[k], s.bows[k]));
  for (const p of scraps) if (t >= p.t0) {
    const [x, y, a] = p.at(t);
    ctx.save(); ctx.translate(x, y); ctx.rotate(y >= G - 6 ? 0 : a);
    ctx.fillStyle = p.solid ? C.line : C.dim; ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h); ctx.restore();
  }
  if (t >= T_SLAM) {
    loose.forEach((b, i) => { if (b) { const [x, y, a] = b.at(t); drawBauble(x, y, BAUBLES[i].r, a); } });
    drawStar(...star.at(t));
  }
};
start();
