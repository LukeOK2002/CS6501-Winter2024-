// Slide 2: the sun swells, the tree sheds its boughs one by one and then goes up in flames.
const DUR = 10, G = EDGE, CX = 286, SX = 748, SY = 338, T_SWAP = 5, T_FIRE = 5.9;
const radius = t => 112 + 165 * ease(prog(t, 0.2, 9)) + 5 * sin(t * 2.1);
const RAYS = new Thicket(31, { gap: 15 });
for (let i = 0; i < 23; i++) { const a = i / 23 * 2 * PI + 0.11 * noise(i * 1.7, 4); RAYS.grow(SX + 95 * cos(a), SY + 95 * sin(a), a, 620 + 200 * hash(i, 8), 13 + 7 * hash(i, 9)); }
[[-20, 260, -0.2, 420, 16], [-20, 640, -0.7, 420, 16], [-20, 40, 0.5, 420, 15], [1100, 900, 3.9, 420, 16], [620, 940, -1.4, 420, 16]].forEach(a => RAYS.grow(...a)); RAYS.fill(1100, 0, 0, 1080, 930); RAYS.dots(18, 20, 20, 1060, 900, 20);

function sun(t) {
  const R = radius(t), n = 19, pts = [];
  for (let i = 0; i <= n; i++) {                          // tongues lean over and flick, each at its own pace
    const at = q => q / n * 2 * PI + 0.13 * noise((q % n) * 2.3, 5), j = i % n, a = at(i), lick = 0.5 + 0.5 * noise(t * 2.2 + j * 7.3, j + 3), lean = (hash(j, 21) > 0.45 ? 0.38 : -0.38) + 0.35 * noise(t * 1.6 + j * 3.1, j + 60);
    pts.push([SX + R * cos(a), SY + R * sin(a)]); if (i === n) break;
    const b = lerp(a, at(i + 1), 0.5 + lean), r = R * (1.12 + (0.1 + 0.42 * hash(j, 6) ** 1.5) * (0.55 + lick)); pts.push([SX + r * cos(b), SY + r * sin(b)]);
  }
  key('sun'); shape(licks(pts, 0.13), { corners: true, fill: ORANGE, line: 4, off: 3, amp: 1.8 });
  for (let i = 0; i < 40; i++) {                          // flicks of the pen running outwards
    const a = i * 2.399 + 0.05 * noise(t * 2 + i, 4), q = 0.34 + 0.5 * sqrt(hash(i, 14)), l = 0.09 + 0.1 * hash(i, 4);
    line([0, 0.5, 1].map(k => { const c = a + 0.05 * sin(k * 3 + i + t * 3), r = R * (q + l * k + 0.02 * sin(t * 4 + i)); return [SX + r * cos(c), SY + r * sin(c)]; }), 3.2, { amp: 0.8, lift: 14 });
  }
}
// ---------- boughs let go from the bottom up, not quite in order ----------
const ORDER = FIR.boughs.map((b, i) => ({ i, k: b.u + 150 * hash(i, 5) })).sort((a, b) => a.k - b.k).map(o => o.i);
const FALL = []; ORDER.forEach((i, n) => {
  const b = FIR.boughs[i], t0 = 1.3 + 3.7 * n / ORDER.length + 0.1 * hash(i, 2), h = b.u + 38 - 42 * hash(i, 11);
  FALL[i] = { t0, h, x: b.s * (20 + 95 * hash(i, 3)), a: b.s * (-0.24 - 0.12 * hash(i, 7)), sq: 0.42 + 0.35 * hash(i, 8), sway: 26 * noise(i * 3, 9), T: sqrt(2 * h / 1500) + 0.12 };
});
const BFALL = BAUBLE.map((b, i) => ({ t0: 1.5 + 0.48 * i, x: b[0] * 1.5 + 40 * noise(i * 3, 2), T: sqrt(2 * -b[1] / 1700) }));
function drop(b, i, t) {
  const f = FALL[i], s = t - f.t0; if (s < 0) { const q = s > -0.3 ? 0.03 * sin(s * 50) : 0; return put(0, 0, q, 1, () => bough(b, i)); }
  const p = clamp(s / f.T), land = s > f.T ? 5 * exp(-(s - f.T) * 7) * abs(sin((s - f.T) * 14)) : 0;
  put(f.x * ease(p) + f.sway * sin(p * PI), lerp(0, -b.u * 0 + f.h, p * p) - land, 0, 1, () => { ctx.translate(0, -b.u - 26); ctx.rotate(f.a * ease(p)); ctx.scale(1, lerp(1, f.sq, ease(p))); ctx.translate(0, b.u + 26); bough(b, i); });
}
// ---------- fire ----------
const SPARKS = Array.from({ length: 30 }, (_, i) => ({ x: 190 * (hash(i, 1) - 0.5), v: 150 + 190 * hash(i, 2), ph: hash(i, 3), r: 3 + 4 * hash(i, 4) }));

slide({ duration: DUR, cover: 9.4, draw(t) {
  still('rays', () => RAYS.draw()); sun(t);
  const lit = ease(prog(t, T_FIRE, T_FIRE + 1.6)), burn = prog(t, T_FIRE, T_FIRE + 2);
  put(CX, G, 0, 1, () => {
    blaze(0, 4, 100 + 300 * lit, 850 * lit ** 1.2, t, 'big', { n: 5 }); blaze(8, 4, 40 + 150 * lit, 560 * lit ** 1.4, t * 1.2, 'inner', { n: 3, fill: PAPER, lw: 3 });
    pot(); key('trunk'); shape([[-13, -90], [12, -90], [3, -668], [-3, -668]], { corners: true, amp: 1.5 });
    FIR.boughs.forEach((b, i) => { if (t > FALL[i].t0) { SID = 50 + i; rule([[0, -b.u - 30], [b.s * (17 + 26 * hash(i, 6)), -b.u - 36 - 9 * hash(i, 8)]], 8, { ends: 0.6 }); } });   // stubs left behind
    FIR.boughs.forEach((b, i) => { if (t < FALL[i].t0) drop(b, i, t); });
    FIR.boughs.forEach((b, i) => { if (t >= FALL[i].t0) drop(b, i, t); });
    BAUBLE.forEach((b, i) => { const f = BFALL[i], p = clamp((t - f.t0) / f.T), roll = outc((t - f.t0 - f.T) / 1.2); const x = lerp(b[0], f.x, max(0, p) * 0.4 + 0.6 * roll); bauble(x, lerp(b[1], -b[2], p > 0 ? p * p : 0), b[2], (x - b[0]) / b[2]); });
    star(0, -FIR.top - 18, 0.05 * sin(t * 9) * prog(t, 1, 5));
    [[-150, 90, 150], [-62, 120, 235], [44, 96, 150], [128, 118, 260], [196, 60, 100]].forEach(([x, wd, h], i) => blaze(x, 4, wd, h * back(prog(t, T_FIRE - 0.2 + 0.16 * i, T_FIRE + 0.5 + 0.16 * i)), t, 'low' + i, { n: 2, lw: 3.6 }));
    if (burn > 0.3) SPARKS.forEach((s, i) => { const q = (s.ph + t * s.v / 620) % 1; SID = 3000 + i; if (t - T_FIRE > q * 3) dot(s.x + 34 * sin(q * 9 + i), -250 - 620 * q, s.r * (1 - 0.6 * q), i % 3 ? INK : ORANGE); });
  });
  if (t < T_SWAP) block(['One of the main', 'reasons is an increase', 'in temperatures.'], 58);
  else block(['It’s hard to feel festive', 'when you need to open', 'a window to keep cool.'], 54);
} });
