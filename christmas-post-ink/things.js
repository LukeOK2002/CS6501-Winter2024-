// Things that turn up on more than one slide.
// ---------- fir tree: origin at the foot of the trunk, up is -y ----------
const FIR = (() => {
  const r = dice(41), top = 640, boughs = [];
  const reach = u => 176 * (1 - (u - 80) / 590) ** 0.86 + 8;             // how wide the tree is at height u
  for (let u = 92, k = 0; u < 610; u += 30 + 9 * r() - u * 0.012, k++) for (const s of [-1, 1]) {
    const len = reach(u) * (0.8 + 0.32 * r()), y0 = -u - 26 - 14 * r(), drop = 34 + 26 * r() - u * 0.03, w = lerp(27, 12, u / 640);
    boughs.push({ s, k, w, len, u, pts: [[-s * 6, y0 - 8], [s * len * 0.34, y0 - 7 + 8 * r()], [s * len * 0.7, y0 + drop * 0.45], [s * len, y0 + drop]] });
  }
  const needles = boughs.map(b => { const c = curve(b.pts, false, 8), out = []; c.forEach((p, i) => { if (i < 2) return; const u = i / c.length; for (const d of [1, -1]) if (r() < (d > 0 ? 0.95 : 0.5)) out.push([p, b.s * (0.45 + 0.35 * r()), d * (d > 0 ? 1 : 0.7), (d > 0 ? 22 : 13) * (0.7 + 0.6 * r()) * (1 - 0.3 * u)]); }); return out; });
  return { boughs, needles, top, reach };
})();
function bough(b, i, { color = INK } = {}) {
  SID = 100 + i * 200;
  const p = shaky(curve(b.pts, false, 8), 2.2); path(ribbon(p, (q, u) => b.w * (1 - u) ** 0.6 * min(1, 0.25 + q / 6) + 2.4)); ctx.fillStyle = color; ctx.fill();
  ctx.beginPath();
  FIR.needles[i].forEach(([q, dx, d, l], j) => {          // needles: quick flicks off the bough
    const j1 = 1.4 * noise(j * 3.1, 60 + BOIL), ex = q[0] + dx * l * 0.9 + j1, ey = q[1] + d * l + (d > 0 ? 7 : 0), k = 3.3;
    ctx.moveTo(q[0] - k, q[1]); ctx.quadraticCurveTo((q[0] + ex) / 2 - 1, (q[1] + ey) / 2, ex, ey); ctx.quadraticCurveTo((q[0] + ex) / 2 + k, (q[1] + ey) / 2, q[0] + k, q[1]);
  });
  ctx.fill();
}
const STAR = [[0, -44], [11, -13], [44, -15], [17, 7], [29, 40], [-1, 19], [-25, 37], [-16, 6], [-42, -11], [-12, -14]];
const star = (x, y, a, s = 1, fill = ORANGE) => put(x, y, a, s, () => { key('star'); shape(STAR, { corners: true, fill, line: 4, off: 2.5, amp: 1.4 }); });
// frost: branches left in paper colour, growing up through the black
const FROST = new Thicket(23, { gap: 19, keepOut: (x, y) => abs(x) > FIR.reach(-y) * 0.8 || y > -100 || y < -585 });
[[-30, -108, -1.9, 330, 11], [40, -112, -1.2, 380, 11], [8, -250, -1.75, 300, 9], [-104, -120, -1.7, 150, 8], [112, -128, -1.75, 170, 8], [-20, -400, -1.4, 190, 7], [30, -330, -1.45, 200, 7]].forEach(a => FROST.grow(...a));
function pot(color = INK) {
  key('pot'); shape([[-13, -100], [13, -100], [15, 2], [-14, 2]], { corners: true, fill: color, amp: 1.5 });
  shape([[-47, -58], [45, -55], [36, 0], [-35, 1]], { corners: true, fill: ORANGE, line: 4.4, off: 2 });
  rule([[-54, -57], [52, -54]], 8, { amp: 1.4 });
}
const BAUBLE = [[-128, -76, 15], [88, -128, 14], [-34, -210, 13], [-92, -262, 13], [70, -300, 12], [-14, -392, 12], [46, -446, 10]];
function bauble(x, y, r, a = 0) { put(x, y, a, 1, () => { key('b' + r); shape(oval(0, 0, r), { fill: ORANGE, line: 3.2, off: 1.5, amp: 0.8 }); line([[-r * 0.45, -r * 0.1], [-r * 0.2, -r * 0.5]], 2.4, { amp: 0.2, lift: 4 }); }); }
function fir({ star: st = true, baubles = BAUBLE } = {}) {
  pot(); key('trunk'); shape([[-13, -90], [12, -90], [2, -668], [-2, -668]], { corners: true, amp: 1.5 });
  FIR.boughs.forEach((b, i) => bough(b, i));
  FROST.draw({ pen: 0, thin: 0.8 });
  baubles.forEach(b => b && bauble(...b));
  if (st) star(0, -FIR.top - 18, 0);
}
// ---------- fire ----------
// tongues = [valley, tip, valley, tip, ... valley]; sides bow, tips stay sharp
function licks(pts, bow = 0.2) {
  const out = [];
  for (let i = 0; i + 1 < pts.length; i++) {
    const [a, b] = [pts[i], pts[i + 1]], dx = b[0] - a[0], dy = b[1] - a[1], s = (i % 2 ? -0.55 : 1) * bow, c = [(a[0] + b[0]) / 2 + dy * s, (a[1] + b[1]) / 2 - dx * s], n = max(3, Math.round(hypot(dx, dy) / 8));
    for (let j = 0; j < n; j++) { const t = j / n; out.push([(1 - t) ** 2 * a[0] + 2 * t * (1 - t) * c[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * c[1] + t * t * b[1]]); }
  }
  return out;
}
// one ragged flame standing on (x, y): each side is a stack of tongues, all licking upwards
function blaze(x, y, w, h, t, name, { fill = ORANGE, n = 4, lw = 4, color = INK } = {}) {
  if (h < 8) return; key(name); const s0 = SID % 9973, sway = u => 0.2 * w * u * noise(t * 1.4 - u * 1.6, s0 + 1);
  const wide = u => w * (0.5 * (1 - clamp(u)) ** 0.8 + 0.02), side = S => {
    const P = []; for (let i = 0; i < n; i++) {
      const u = (i + (i ? 0.45 * noise(i * 3 + t * 0.8, s0 + S * 5) : 0)) / (n + 0.6), k = noise(t * 2.3 + i * 4, s0 + i + S * 30 + 40), v = min(0.97, u + (1.25 + 0.4 * k) / (n + 0.6));
      P.push([x + S * wide(u) * (i ? 0.72 : 0.86) + sway(u), y - h * u], [x + S * (wide(u) * (0.98 + 0.1 * k)) + sway(v) * 1.3, y - h * v]);
    }
    P.push([x + S * wide(0.8) * 0.5 + sway(0.75), y - h * 0.74]); return P;
  };
  const top = [x + sway(1) * 1.5, y - h * (1.04 + 0.07 * noise(t * 3, s0 + 9))], L = side(-1), R = side(1);
  shape([...licks([...L, top], 0.2), top, ...licks([...R, top], -0.2).reverse()], { corners: true, fill, line: lw, off: 3, amp: 1.4, color });
}
