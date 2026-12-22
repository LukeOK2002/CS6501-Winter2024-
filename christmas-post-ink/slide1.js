// Slide 1: the tree tilts, goes over and flattens the presents.
const DUR = 7.5, G = EDGE, CX = 262, D = PI / 180, FOOT = 50, U1 = 76, W1 = 172, TOP = FIR.top;
const T_TIP = 2.5, T_HIT = 3.4, T_GIVE = 3.72, T_SLAM = 4.0, END = 98;
const CONE = (() => { const side = []; for (let i = 0; i <= 20; i++) { const u = lerp(U1, TOP, i / 20); side.push([FIR.reach(u) * (i ? 1 : 0.98) * 0.93, -u]); } return [...side, ...side.slice().reverse().map(([x, y]) => [-x, y])]; })();
const GIFTS = [                                          // hand-drawn boxes: lean, colour, wrapping
  { x: 486, w: 96, h: 84, fill: ORANGE, tie: INK, lean: 5 }, { x: 598, w: 128, h: 206, fill: INK, tie: PAPER, lean: -7, pat: 'dots' },
  { x: 744, w: 134, h: 118, fill: ORANGE, tie: INK, lean: 6, pat: 'hatch' }, { x: 894, w: 106, h: 142, fill: INK, tie: ORANGE, lean: 4, pat: 'twig' },
];
const WOB = [[0.85, 0], [1.2, -3.2], [1.6, 4.2], [1.95, -1.6], [2.3, 5.4], [T_TIP, 5]];
let HIT = 50;
function angle(t) {
  if (t < WOB[0][0]) return 0;
  if (t < T_TIP) { const i = WOB.findIndex(([k]) => k > t) - 1, [a, x] = WOB[i], [b, y] = WOB[i + 1]; return lerp(x, y, ease((t - a) / (b - a))); }
  if (t < T_HIT) return 5 + (HIT - 5) * prog(t, T_TIP, T_HIT) ** 2.5;
  if (t < T_GIVE) return HIT + 7 * (1 - (1 - prog(t, T_HIT, T_GIVE)) ** 2);
  if (t < T_SLAM) return HIT + 7 + (END - HIT - 7) * prog(t, T_GIVE, T_SLAM) ** 2;
  let s = t - T_SLAM; for (const [d, h] of [[0.3, 5], [0.2, 2]]) { if (s < d) return END - h * 4 * (s / d) * (1 - s / d); s -= d; }
  return END;
}
const ROLL = atan2(U1, W1 - FOOT) / D, REACH = hypot(U1, W1 - FOOT);
function pivot(th) { return th < 0 ? [-FOOT, 0, CX - FOOT] : th < ROLL ? [FOOT, 0, CX + FOOT] : [W1, -U1, CX + FOOT + REACH]; }
const place = th => { const [px, py, X] = pivot(th), c = cos(th * D), s = sin(th * D); return ([x, y]) => [X + (x - px) * c - (y - py) * s, min(G, G + (x - px) * s + (y - py) * c)]; };
function clearance(P, x) { let y = -1e4; P.forEach((a, i) => { const b = P[(i + 1) % P.length]; if ((a[0] <= x) !== (b[0] <= x)) y = max(y, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])); }); return y < 0 ? 1e4 : G - y; }
const N = 14; for (HIT = 12; HIT < 90; HIT += 0.25) { const S = CONE.map(place(HIT)); if (GIFTS.some(g => [0, 0.5, 1].some(p => clearance(S, g.x + g.w * p) < g.h))) break; }
const SIM = []; { const tops = GIFTS.map(g => Array(N + 1).fill(g.h)); for (let f = 0; f <= DUR * 60; f++) { const S = CONE.map(place(angle(f / 60))); GIFTS.forEach((g, k) => { for (let i = 0; i <= N; i++) tops[k][i] = max(13, min(tops[k][i], clearance(S, g.x + g.w * i / N) + 5)); }); SIM.push(tops.map(a => a.slice())); } }
const rnd = dice(12);
function fly({ x, y, vx, vy, a = 0, spin = 0, rest, bounce = 0.4, drag = 0.9, points }) {
  const tr = []; for (let f = 0; f < 480; f++) {
    tr.push([x, y, a]); vy += 2500 / 120; x = clamp(x + vx / 120, 40, 1040); y += vy / 120;
    if (y > G - rest) { y = G - rest; vy = abs(vy) < 130 ? 0 : -vy * bounce; vx *= vy ? 0.8 : drag; spin = points === 0 ? 0 : vx / rest; if (points && !vy) { const q = 72 * D, to = Math.round(a / q) * q; a += (to - a) * 0.1; } }
    a += spin / 120;
  }
  return s => tr[clamp(floor(s * 120), 0, 479)];
}
const at0 = place(angle(T_SLAM)), sp = at0([0, -TOP - 18]);
const STARFLY = fly({ x: sp[0], y: sp[1], a: END * D, vx: -560, vy: -1300, spin: -9, rest: 34, points: 5 });
const LOOSE = [0, 3].map((i, k) => { const p = at0(BAUBLE[i]); return fly({ x: p[0], y: p[1], vx: -190 - 90 * k, vy: -300 - 200 * k, rest: BAUBLE[i][2], bounce: 0.5, drag: 0.96 }); });
const SCRAPS = Array.from({ length: 34 }, (_, i) => { const g = GIFTS[i % 4], early = i < 7; return { t0: (early ? T_HIT : T_SLAM) + 0.04 * rnd(), l: 9 + 15 * rnd(), c: i % 3 ? INK : ORANGE, f: fly({ x: (early ? GIFTS[1].x : g.x) + g.w * rnd(), y: G - 40 - 50 * rnd(), vx: (rnd() - 0.5) * 640, vy: -300 - 800 * rnd(), a: rnd() * 6, spin: (rnd() - 0.5) * 20, rest: 4, bounce: 0.1, drag: 0.7, points: 0 }) }; });

function gift(g, top, k) {
  key('gift' + k); const X = p => g.x + g.w * p, crush = 1 - top[N / 2] / g.h, lean = g.lean * (1 - crush);
  const sideL = top[0], sideR = top[N], z = [0.75, 0.5, 0.25];
  const body = [...top.map((h, i) => [X(i / N) + lean * h / g.h, G - h - (i % 2) * 2 * crush]), ...z.map((q, i) => [X(1) + (1 - sideR / g.h) * [15, -3, 19][i] + lean * q * sideR / g.h, G - sideR * q]), [X(1), G], [X(0), G], ...z.slice().reverse().map((q, i) => [X(0) - (1 - sideL / g.h) * [13, -4, 17][i] + lean * q * sideL / g.h, G - sideL * q])];
  const p = shape(body, { corners: true, fill: g.fill, line: 4.4, off: g.fill === ORANGE ? 3 : 0, amp: 2 });
  ctx.save(); path(p); ctx.clip();
  const H = q => top[Math.round(q * N)];
  if (g.pat === 'dots') for (const a of [0.12, 0.3, 0.72, 0.9]) for (const b of [0.15, 0.36, 0.6, 0.84]) dot(X(a) + 5 * noise(a * 9 + b * 5, 3), G - H(a) * b, 4.6, PAPER);
  if (g.pat === 'hatch') for (let q = -0.7; q < 1.2; q += 0.15) rule([[X(q), G + 4], [X(q + 0.62), G - g.h - 6]], 3, { amp: 2 });
  if (g.pat === 'twig') for (const [a, s] of [[0.2, 1], [0.82, -1]]) { line([[X(a), G], [X(a) + 6 * s, G - H(a) * 0.5], [X(a) - 3 * s, G - H(a) * 0.92]], 3.2, { color: PAPER }); for (const b of [0.25, 0.45, 0.62]) line([[X(a) + 3 * s, G - H(a) * b], [X(a) + 17 * s, G - H(a) * (b + 0.17)]], 2.8, { color: PAPER, amp: 0.8 }); }
  line([[X(0.47), G + 6], [X(0.5) + lean * 0.5, G - H(0.5) / 2], [X(0.51) + lean, G - H(0.5) - 6]], 17, { color: g.tie, ends: 1 });
  if (g.h > 110) line([[X(-0.05), G - H(0) * 0.5], [X(0.5), G - H(0.5) * 0.55], [X(1.05), G - H(1) * 0.52]], 15, { color: g.tie, ends: 1 });
  ctx.restore();
  const flat = clamp(1 - crush * 2.6, 0.12, 1); if (flat < 0.3) return;
  put(X(0.51) + lean, G - H(0.5), 0, [1 + 0.4 * (1 - flat), flat], () => {           // bow: two loops and two tails, no two the same
    const c = g.tie === PAPER ? INK : g.tie, o = { fill: g.tie === PAPER ? PAPER : g.tie, line: 4, amp: 1.2, color: INK };
    shape([[0, 0], [-20, -34], [-52, -36], [-46, -8]], o); shape([[0, 0], [17, -40], [44, -46], [50, -15]], o);
    line([[0, -2], [-16, 14], [-34, 17]], 6, { color: g.tie === PAPER ? INK : c }); line([[1, -2], [15, 13], [24, 27]], 6, { color: g.tie === PAPER ? INK : c }); dot(0, -3, 8, INK);
  });
}
// bare winter branches, reaching in from the edges
const WOOD = new Thicket(5, { gap: 16, keepOut: (x, y) => y > 700 + 40 * sin(x / 90) && x > 330 && x < 1040 });
[[-20, 700, -0.9, 620, 20], [-20, 330, -0.35, 560, 17], [150, -20, 1.1, 420, 15], [520, -20, 1.9, 520, 19], [1100, 120, 2.75, 700, 20], [1100, 560, 3.5, 640, 19], [860, -20, 1.75, 420, 15], [1100, 860, 3.6, 420, 14], [-20, 900, -0.5, 330, 13], [330, -20, 1.45, 420, 14], [1100, 330, 3.05, 420, 14], [700, -20, 1.3, 380, 14], [420, 900, -1.2, 360, 14], [640, 700, -1.5, 300, 12], [240, 940, -1.3, 420, 13], [820, 700, -1.9, 260, 12]].forEach(a => WOOD.grow(...a));
WOOD.fill(900, 0, 0, 1080, 900); WOOD.dots(16, 20, 20, 1060, 900);
const kick = (t, t0, a) => t < t0 ? 0 : a * exp(-(t - t0) * 9) * cos((t - t0) * 48);

slide({ duration: DUR, cover: 0, draw(t) {
  still('wood', () => WOOD.draw());
  const th = angle(t), [px, py, X] = pivot(th), shake = kick(t, T_SLAM, 15) + kick(t, T_HIT, 5);
  ctx.save(); ctx.translate(0, shake);
  const tops = SIM[clamp(Math.round(t * 60), 0, SIM.length - 1)];
  put(X, G, th * D, 1, () => { ctx.translate(-px, -py); fir({ star: t < T_SLAM, baubles: BAUBLE.map((b, i) => t >= T_SLAM && (i === 0 || i === 3) ? null : b) }); });
  GIFTS.forEach((g, k) => gift(g, tops[k], k));
  SCRAPS.forEach((s, i) => { if (t < s.t0) return; const [x, y, a] = s.f(t - s.t0); key('scrap' + i); put(x, y, y > G - 5 ? 0.1 : a, 1, () => rule([[-s.l, 0], [s.l, 2]], 8, { color: s.c, amp: 1, lift: 5 })); });
  if (t >= T_SLAM) { LOOSE.forEach((f, k) => { const [x, y, a] = f(t - T_SLAM); bauble(x, y, BAUBLE[[0, 3][k]][2], a); }); star(...STARFLY(t - T_SLAM)); }
  ctx.restore();
  block(['Christmas just', 'doesn’t feel the', 'same anymore.'], 72);
} });
