// Slide 8: a mitten nearly takes the present, thinks better of it, then goes straight for a pint of stout.
const rnd = (s => () => (s = s * 16807 % 2147483647) / 2147483647)(7);
const DUR = 12, G = EDGE, D2R = PI / 180, UP = 1240 - EDGE;    // the choreography was worked out on a floor at 1240
const smooth = p => { p = clamp(p); return p * p * p * (p * (p * 6 - 15) + 10); };   // no jolt at either end
const keys = (t, list, e = smooth) => {
  if (t <= list[0][0]) return list[0][1];
  const k = list.findIndex(p => p[0] > t); if (k < 0) return list[list.length - 1][1];
  const [a, x] = list[k - 1], [b, y] = list[k]; return x + (y - x) * e((t - a) / (b - a));
};

// ---------- choreography ----------
const T_PAN = 3.75, T_STOP = 4.75, T_GRAB = 5.45, T_LIFT = 5.75;
const presentX = t => 735 - 1300 * ease(prog(t, T_PAN, T_PAN + 0.8));
const swirl = t => ease(prog(t, 6.7, 7.5)) * (1 - 0.72 * ease(prog(t, 9.6, 11)));
const GLASS = {
  x: t => 1500 - 900 * (1 - (1 - prog(t, T_PAN, T_STOP)) ** 2.2) - 25 * ease(prog(t, T_LIFT, 6.7)) + 34 * swirl(t) * sin(5.1 * (t - 6.7)),
  y: t => G - 5 - 150 * smooth(prog(t, T_LIFT, 6.75)) + 12 * swirl(t) * cos(5.1 * (t - 6.7)),
  a: t => (-5 * smooth(prog(t, T_LIFT, 6.7)) + 5 * smooth(prog(t, 6.7, 7.5)) + 8 * swirl(t) * sin(5.1 * (t - 6.7) + 0.5)) * D2R,
};

// ---------- the glass, origin at the middle of its base ----------
const GH = 590, RIM = -GH;
const wall = y => {                                     // half-width at height y (0 = base, negative = up)
  const p = clamp(-y / GH, 0, 1);
  return 92 + 40 * ease(p / 0.62) + 15 * exp(-(((p - 0.76) / 0.13) ** 2));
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
    const push = clamp(sin(a) - ax * cos(a) / GRAV + (t > T_GRAB && t < T_GRAB + 0.05 ? 1.1 : 0), -0.62, 0.62);
    for (let n = 1; n <= MODES; n++) {
      const w2 = GRAV * n * PI / L, rest = n % 2 ? -push * 4 * L / (n * n * PI ** 2) : n === 2 ? 0.003 * q[1] * q[1] : 0;
      v[n] += (-w2 * (q[n] - rest) - 2 * (0.085 + 0.012 * n) * sqrt(w2) * v[n]) * h;
      if (n === 1 && abs(q[1]) > 58) v[1] *= 0.985;  // the glass is only so big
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
          c = cos(a), k = sin(a);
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
    const k = n * PI / L, f = q[n] * exp(-k * max(0, depth)), p = k * (x + L / 2);
    X -= 0.75 * f * sin(p); Y -= f * cos(p);
  }
  return [X, Y];
}
const layer = (q, depth, wob = 0, t = 0) => Array.from({ length: 61 }, (_, i) => {
  const x = -L / 2 - 12 + (L + 24) * i / 60, p = carried(q, x, depth);
  return [p[0], p[1] + wob * sin(x * 0.045 + t * 2.2 + depth) ];
});

const BUBBLES = Array.from({ length: 46 }, () => ({ side: rnd() > 0.5 ? 1 : -1, off: rnd() ** 1.6 * 80, ph: rnd(), sp: 0.07 + 0.08 * rnd(), r: 2 + 2.4 * rnd() }));
const FROTH = Array.from({ length: 22 }, () => ({ x: (rnd() - 0.5) * 235, d: 12 + rnd() * 40, r: 2 + 3 * rnd() }));
// currents in the stout: branches in still liquid, carried about by it once it moves
const CURRENT = new Thicket(47, { gap: 17, keepOut: (x, y) => abs(x) > 128 || y < HEAD + 16 || y > 470 });
[[-70, 462, -1.75, 420, 13], [0, 466, -1.35, 420, 13], [70, 462, -1.6, 400, 12], [-30, 462, -1.3, 300, 10]].forEach(a => CURRENT.grow(...a)); CURRENT.fill(200, -125, 90, 125, 460, 26);

const BACK = new Thicket(88, { gap: 16 });
[[1100, 120, 2.8, 700, 19], [1100, 480, 3.3, 640, 19], [1100, 820, 3.6, 560, 18], [-20, 140, 0.35, 560, 18], [-20, 520, -0.4, 560, 18], [420, -20, 1.4, 520, 17], [760, -20, 1.8, 420, 16], [560, 940, -1.6, 420, 16], [240, 940, -1.3, 420, 15], [860, 940, -1.8, 380, 15]].forEach(a => BACK.grow(...a));
BACK.fill(1100, 0, 0, 1080, 930); BACK.dots(16, 20, 20, 1060, 900, 20);

function pint(t) {
  const q = waveAt(t), late = waveAt(t - 0.06).map((x, n) => x * (n > 4 ? 0.4 : 0.95));
  put(GLASS.x(t), GLASS.y(t), GLASS.a(t), 1, () => {
    key('glass'); shape(outline(0, 0, RIM), { corners: true, fill: PAPER, amp: 1.2 });
    ctx.save(); path(INSIDE); ctx.clip();
    const top = layer(q, 0), under = layer(late, HEAD, 3, t).map(([x, y], i) => [x, max(y, top[i][1] + 30)]);
    path([...shaky(under, 1.6), [220, 10], [-220, 10]]); ctx.fillStyle = INK; ctx.fill();
    CURRENT.limbs.forEach((l, i) => {
      const w = waveAt(t - 0.05 - 0.0003 * l.pts[0][1]), pts = l.pts.map(([x, y]) => { const p = carried(w, x, y); return [p[0] + 9 * swirl(t) * sin(y / 34 + t * 5), p[1]]; }); SID = 700 + i * 9; const s = shaky(pts, 1);
      if (s.length > 1) { path(ribbon(s, (j, u) => lerp(l.w / 2.4, 1.3, u ** 0.7))); ctx.fillStyle = PAPER; ctx.fill(); }
    });
    BUBBLES.forEach((b, i) => { const p = (b.ph + t * b.sp) % 1, d = HEAD + 14 + 370 * p, [x, y] = carried(late, b.side * (wall(LEVEL + d) - 18 - b.off), d); SID = 4000 + i * 5; dot(x, y, b.r * sin(PI * p) + 0.6, PAPER); });
    FROTH.forEach((f, i) => { const [x, y] = carried(q, f.x, f.d); SID = 5000 + i * 5; dot(x, y, f.r); });
    key('top'); pen(top.filter((_, i) => i % 2 === 0), 4, { amp: 1.4 }); ctx.restore();
    key('rim'); const o = shaky(straight(outline(0, 0, RIM), true), 1.3, true); pen([...o, ...o.slice(0, 3)], 7, { raw: true });
    shape(outline(6, -4, -28), { corners: true, fill: INK, amp: 1 });
    line([[wall(-540) - 30, -548], [wall(-450) - 26, -455], [wall(-330) - 28, -350]], 6, { color: PAPER }); line([[wall(-300) - 27, -318], [wall(-280) - 28, -290]], 5, { color: PAPER });
  });
}
function splashes(t) {
  drops.forEach((d, i) => {
    const s = t - d.t0; if (s < 0) return; SID = 6000 + i * 5;
    const land = (-d.vy + sqrt(d.vy * d.vy + 2 * 1900 * (G - 6 - d.y))) / 1900;
    if (s < land) { const vy = d.vy + 1900 * s, a = atan2(vy, d.vx); put(d.x + d.vx * s, d.y + d.vy * s + 950 * s * s, a, 1, () => shape([[-d.r * 2.1, 0], [0, -d.r * 0.9], [d.r, 0], [0, d.r * 0.9]], { amp: 0.4, step: 2 })); }
    else if (s < land + 2.6) shape(oval(d.x + d.vx * land, G - 4, d.r * 2.2 * (1 - (s - land) / 2.7), d.r * 0.6), { amp: 0.5, step: 3 });
  });
}
const WRAP = new Thicket(6, { gap: 16, keepOut: (x, y) => abs(x) > 158 || abs(x) < 34 || y < -256 || abs(y + 128) < 24 });
[[-140, -4, -1.3, 110, 9], [-80, -4, -1.7, 100, 8], [80, -4, -1.4, 110, 9], [136, -4, -1.8, 100, 8], [-130, -158, -1.1, 100, 8], [-70, -158, -1.6, 90, 7], [70, -158, -1.7, 100, 8], [120, -158, -1.4, 90, 7]].forEach(a => WRAP.grow(...a));
function present(t) {
  const x = presentX(t), sad = ease(prog(t, 3.1, 3.8)); if (x < -300) return;      // the bow wilts when the hand goes away
  put(x, G, 0, 1, () => {
    key('present'); shape([[-166, -262], [164, -266], [160, 0], [-162, 2]], { corners: true }); WRAP.draw({ pen: 0, thin: 0.8 });
    shape([[-26, -262], [28, -264], [24, 1], [-27, 1]], { corners: true, fill: ORANGE }); shape([[-165, -148], [163, -153], [162, -106], [-164, -104]], { corners: true, fill: ORANGE });
    shape([[-184, -326], [182, -332], [186, -262], [-182, -258]], { corners: true, line: 5, color: PAPER }); shape([[-27, -328], [28, -329], [27, -261], [-28, -260]], { corners: true, fill: ORANGE });
    for (const d of [-1, 1]) put(d * 6, -330, 0.62 * sad * d, [d, 1 - 0.25 * sad], () => { shape([[0, 0], [26, -74], [86, -112], [132, -84], [114, -30], [58, -4]], { fill: ORANGE, line: 5, off: 3 * d }); line([[18, -14], [56, -50], [94, -66]], 4); line([[26, -12], [60, -26]], 3.4); });
    shape(oval(0, -336, 25, 21), { fill: INK });
  });
}
// ---------- mitten: origin at the wrist, fingers towards +x ----------
const PALM = [[-8, -58], [44, -76], [120, -82], [186, -62], [226, -26], [232, 14], [206, 50], [150, 72], [60, 74], [-8, 60]];
const THUMB = [[8, -40], [48, -76], [78, -126], [112, -142], [136, -118], [130, -78], [96, -38], [50, -16]];
function sleeve(x, y, a) {
  const b = [x - 34 * cos(a), y - 34 * sin(a)], sx = min(-300, x - 460), sy = 1130 - UP; key('sleeve');
  const mid = shaky(curve([[sx, sy + 60], [(sx + b[0]) / 2 - 20, (sy + b[1]) / 2 + 46], [lerp(sx, b[0], 0.8), b[1] + 22], b]), 2), arm = ribbon(mid, (i, u) => 82 - 16 * u + 4 * sin(u * 13));
  path(arm); ctx.fillStyle = INK; ctx.fill();
  for (const [f, s] of [[0.93, 1], [0.8, -1], [0.7, 1]]) { const p = mid[floor(f * (mid.length - 1))]; line([[p[0] + 4, p[1] + s * 58], [p[0] + 14, p[1] + s * 26], [p[0] + 4, p[1] + s * 2]], 5, { color: PAPER, ends: 0.1 }); }   // creases
}
const mitt = (h, f) => put(h[0], h[1], h[2], 1, f), thumb = () => { key('thumb'); shape(THUMB, { fill: ORANGE, line: 5.4, off: 3 }); };
function palm() {
  key('palm'); shape(PALM, { fill: ORANGE, line: 5.4, off: 3 });
  line([[34, -46], [58, -34], [84, -40]], 4.4);
  for (let r = 0; r < 4; r++) for (let c = 0; c < 6; c++) { const x = 34 + c * 30 + (r % 2) * 13, y = -26 + r * 23; if (x < 204 - abs(y) * 0.5) { rule([[x - 7, y - 6], [x, y + 5], [x + 8, y - 7]], 3.6, { amp: 1.2, lift: 8 }); } }   // stitches
  shape([[-62, -74], [0, -72], [4, 70], [-60, 76]], { corners: true, fill: PAPER, line: 5.4 }); for (const y of [-50, -26, 0, 24, 50]) line([[-54, y - 1], [-28, y + 3], [-6, y]], 3.6);
}
function reach(t) {                                     // the first, half-hearted go at the present
  const x = keys(t, [[0, -60], [1.45, 288], [1.75, 280], [2.15, 306], [2.55, 290], [2.8, 296], [3.7, -420]]); if (x <= -400) return;
  const nerves = prog(t, 1.4, 1.7) * (1 - prog(t, 2.8, 3.1)), y = keys(t, [[0, 1100], [1.4, 1035], [2.8, 1030], [3.7, 1150]]) + 3.4 * nerves * sin(t * 47) - UP;
  const h = [x, y, keys(t, [[0, -0.12], [1.4, -0.03], [2.15, 0], [2.6, -0.13], [2.8, -0.1], [3.3, 0.3]]) + 0.016 * nerves * sin(t * 53)];
  sleeve(...h); mitt(h, () => { thumb(); palm(); });
  if (nerves > 0.5) { key('nerves'); for (const [a, r] of [[-1.2, 0], [-0.75, 1], [-0.3, 2]]) rule([[x + 232 + 34 * cos(a), y - 36 + 60 * sin(a)], [x + 232 + 58 * cos(a), y - 36 + 88 * sin(a)]], 5); }
}
function grip(t) {                                      // where the hand is while it goes for, then holds, the pint
  const a = GLASS.a(t), lx = -178, ly = -205, c = cos(a), s = sin(a), hold = [GLASS.x(t) + lx * c - ly * s, GLASS.y(t) + lx * s + ly * c], p = ease(prog(t, 4.95, T_GRAB)) ** 0.8;
  return p <= 0 ? null : [-420 + (hold[0] + 420) * p, 1130 - UP + (hold[1] - 1130 + UP) * p, a * 0.6 - 0.1 * (1 - p)];
}
slide({ duration: DUR, cover: 7.6, draw(t) {
  still('back', () => BACK.draw());
  present(t); reach(t);
  const h = grip(t); if (h) { sleeve(...h); mitt(h, thumb); }
  splashes(t); if (t > T_PAN) pint(t); if (h) mitt(h, palm);
  block(['People are increasingly', 'turning towards drinking', 'this Christmas, ignoring', 'present buying obligations.'], 46);
} });
