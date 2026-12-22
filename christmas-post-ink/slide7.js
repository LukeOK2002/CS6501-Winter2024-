// Slide 7: Ireland in black, a candy cane struck out, then cracks branch across the country and it comes apart.
const rnd = (s => () => (s = s * 16807 % 2147483647) / 2147483647)(7);
const K = 0.835, OX = 540 - 382 * K, OY = 46;           // map scale and position
const T_LAND = 0.9, T_CANE = 1.5, T_X = [2.9, 3.3], T_CRACK = 3.8, T_BREAK = 6.5, HUB = [548, 470];
const COAST = IRELAND.map(r => r.map(([x, y]) => [OX + x * K, OY + y * K]));

// ---------- crack pattern: jagged spokes from the cross, joined by jagged rungs; the gaps between them are the pieces ----------
function jag(a, b, rough) {                            // midpoint displacement
  let pts = [a, b];
  for (let k = 0; k < 4; k++, rough *= 0.55) pts = pts.flatMap((p, i) => {
    if (!i) return [p];
    const q = pts[i - 1], dx = p[0] - q[0], dy = p[1] - q[1], l = hypot(dx, dy) || 1, o = (rnd() - 0.5) * 2 * rough * l;
    return [[(p[0] + q[0]) / 2 - dy / l * o, (p[1] + q[1]) / 2 + dx / l * o], p];
  });
  return pts;
}
const SPOKES = 8, RINGS = [140, 275];
const SPOKE = Array.from({ length: SPOKES }, (_, i) => {
  const a = (i + 0.2 + (rnd() - 0.5) * 0.5) / SPOKES * 2 * PI, at = (r, w) => [HUB[0] + r * cos(a + w), HUB[1] + r * sin(a + w)];
  const nodes = [HUB, ...RINGS.map(r => at(r * (0.85 + 0.3 * rnd()), (rnd() - 0.5) * 0.2)), at(760, (rnd() - 0.5) * 0.1)];
  return { nodes, legs: nodes.slice(1).map((n, k) => jag(nodes[k], n, 0.2)) };
});
const RUNGS = SPOKE.map((s, i) => RINGS.map((_, k) => jag(s.nodes[k + 1], SPOKE[(i + 1) % SPOKES].nodes[k + 1], 0.16)));
const rev = a => a.slice().reverse();
const PIECES = SPOKE.flatMap((s, i) => {
  const n = SPOKE[(i + 1) % SPOKES], R = RUNGS[i];
  return [
    [...s.legs[0], ...R[0].slice(1), ...rev(n.legs[0]).slice(1)],
    [...s.legs[1], ...R[1].slice(1), ...rev(n.legs[1]).slice(1), ...rev(R[0]).slice(1)],
    [...s.legs[2], ...rev(n.legs[2]), ...rev(R[1]).slice(1)],
  ].map((pts, ring) => {
    const mid = [0, 1].map(k => (s.nodes[ring + 1][k] + n.nodes[ring + 1][k] + (ring ? s.nodes[ring][k] + n.nodes[ring][k] : 0)) / (ring ? 4 : 2));
    const dx = mid[0] - HUB[0], dy = mid[1] - HUB[1], l = hypot(dx, dy);
    return { pts, mid, dir: [dx / l, dy / l], far: 9 + 11 * ring + 9 * rnd(), sink: 18 * rnd(), turn: (rnd() - 0.5) * 0.11, ph: rnd() * 6 };
  });
});
const CRACKS = new Thicket(19, { gap: 24 });             // finer cracks, forking off the big ones
SPOKE.forEach(s => s.legs.slice(0, 2).forEach((leg, k) => [3, 7, 12].forEach(j => { const p = leg[j], q = leg[j + 2]; CRACKS.grow(p[0], p[1], atan2(q[1] - p[1], q[0] - p[0]) + (rnd() > 0.5 ? 1 : -1) * (0.55 + 0.4 * rnd()), 90 + 90 * rnd(), 8 - 2 * k, 2, new Set(), 150 * k + 9 * j); })));
const CHIPS = Array.from({ length: 40 }, () => { const s = SPOKE[floor(rnd() * SPOKES)], p = s.legs[floor(rnd() * 2)][floor(rnd() * 16)]; return { x: p[0], y: p[1], vx: (rnd() - 0.5) * 420, vy: -160 - 380 * rnd(), r: 5 + 9 * rnd(), a: rnd() * 6, w: (rnd() - 0.5) * 12 }; });

const land = () => { key('coast'); ctx.beginPath(); COAST.forEach(r => { shaky(r, r.length > 60 ? 1.3 : 0.6, true).forEach((p, i) => i ? ctx.lineTo(...p) : ctx.moveTo(...p)); ctx.closePath(); }); };
// the sea: the coast drawn again and again, further out each time, as on an old chart
function sea(reach) {
  ctx.lineJoin = 'round';
  for (let i = 11; i >= 1; i--) {
    const d = (i * 15 + i * i * 1.5) * 2; if (i / 11 > reach) continue;
    key('sea' + i); const pts = shaky(COAST[0].filter((_, k) => k % (i > 5 ? 3 : 2) === 0), 3 + i * 0.8, true);
    path(pts); ctx.strokeStyle = INK; ctx.lineWidth = d + 2.1; ctx.stroke(); ctx.strokeStyle = PAPER; ctx.lineWidth = d - 2.1; ctx.stroke();
  }
}
const CANE = [[40, 178], [38, 90], [41, 0], [37, -72], [16, -132], [-42, -160], [-98, -136], [-122, -80], [-120, -44]];
function cane(t) {
  if (t < T_CANE) return; const s = back(prog(t, T_CANE, T_CANE + 0.5)), out = prog(t, T_X[1], T_X[1] + 0.4);
  put(HUB[0] + 36, HUB[1] + 2, 0.17 + 0.05 * sin(t * 3) * (1 - out), max(0.01, s), () => {
    key('cane'); const c = shaky(curve(CANE), 1.6), body = ribbon(c, (i, u) => 33 + 3 * sin(u * 9) - (u < 0.03 || u > 0.97 ? 8 : 0));
    path(body); ctx.fillStyle = PAPER; ctx.fill();
    ctx.save(); path(body); ctx.clip(); ctx.fillStyle = ORANGE;
    for (let i = 3; i < c.length - 5; i += 10) { const a = c[i], b = c[min(c.length - 1, i + 5)], d = atan2(b[1] - a[1], b[0] - a[0]), nx = -sin(d) * 44, ny = cos(d) * 44, sx = cos(d) * 24, sy = sin(d) * 24; path([[a[0] + nx, a[1] + ny], [b[0] + nx, b[1] + ny], [b[0] - nx + sx, b[1] - ny + sy], [a[0] - nx + sx, a[1] - ny + sy]]); ctx.fill(); }
    ctx.restore(); pen([...body, ...body.slice(0, 3)], 4.6, { raw: true });
  });
}
function cross(t) {                                     // two strokes of a loaded brush
  [-1, 1].forEach((d, i) => {
    const p = ease(prog(t, T_X[i], T_X[i] + 0.2)); if (!p) return; key('stroke' + i);
    const a = [HUB[0] + d * 172, HUB[1] - 186 + 12 * i], pts = shaky(curve([a, [HUB[0] + d * 60 - 8, HUB[1] - 50], [HUB[0] - d * 70, HUB[1] + 78], [HUB[0] - d * 176, HUB[1] + 176 - 10 * i]]), 3), part = pts.slice(0, max(2, Math.round(pts.length * p)));
    const wide = e => (j, u) => (17 + 6 * noise(j / 9, 5 + i) - 7 * u + e) * min(1, 0.5 + j / 7);
    path(ribbon(part, wide(8))); ctx.fillStyle = INK; ctx.fill(); path(ribbon(part, wide(0))); ctx.fillStyle = ORANGE; ctx.fill();
    for (const o of [-6, 3, 8]) pen(part.slice(Math.round(part.length * (0.55 + o * 0.012))).map(q => [q[0] + o, q[1] + o * d]), 2.4, { amp: 0.6 });   // where the bristles ran dry
  });
}
function crack(pts, p, w) {
  const n = (pts.length - 1) * p; if (n <= 0) return;
  const k = floor(n), f = n - k, part = pts.slice(0, k + 1); if (f && pts[k + 1]) part.push([lerp(pts[k][0], pts[k + 1][0], f), lerp(pts[k][1], pts[k + 1][1], f)]);
  if (part.length > 1) { path(ribbon(part, (i, u) => w / 2 * (p < 1 ? 1 - 0.75 * u : 1))); ctx.fillStyle = PAPER; ctx.fill(); }
}
const country = t => { land(); ctx.fillStyle = INK; ctx.fill(); cane(t); cross(t); };
const kick = (t, t0, amp, decay = 8) => t < t0 ? 0 : amp * exp(-(t - t0) * decay) * sin((t - t0) * 60 + 1.5);

slide({ duration: 10, cover: 9.5, draw(t) {
  const reach = prog(t, 0.15, 1.5); if (reach >= 1) still('sea', () => sea(1)); else sea(reach);
  const rumble = 3.5 * ease(prog(t, T_CRACK, T_BREAK)) * (1 - prog(t, T_BREAK, T_BREAK + 1.2));
  ctx.save(); ctx.translate(kick(t, T_X[0], 6) + kick(t, T_X[1], 8) + kick(t, T_BREAK, 16, 5) + rumble * sin(t * 71), kick(t, T_X[1], 6) + kick(t, T_BREAK, 12, 6) + rumble * sin(t * 83));
  const grown = 420 * ease(prog(t, T_CRACK + 0.2, T_BREAK - 0.2));
  if (t < T_BREAK) {
    land(); ctx.fillStyle = PAPER; ctx.fill(); ctx.save(); key('tide'); const lv = OY - 40 + 960 * (1 - ease(prog(t, 0, T_LAND))); path([...shaky(curve(Array.from({ length: 12 }, (_, i) => [i * 98, lv + 34 * noise(i * 1.3 + t * 2, 8)])), 6), [W, H], [0, H]]); ctx.clip(); land(); ctx.fillStyle = INK; ctx.fill(); ctx.restore();   // ink rises through the paper
    cane(t); cross(t);
    ctx.save(); land(); ctx.clip(); if (grown > 20) CRACKS.draw({ pen: 0, grown, thin: 0.7 });
    RUNGS.forEach((r, i) => r.forEach((pts, k) => crack(pts, ease(prog(t, T_CRACK + 0.9 + 0.7 * k + 0.05 * i, T_CRACK + 1.7 + 0.7 * k + 0.05 * i)), 5)));
    SPOKE.forEach((s, i) => s.legs.forEach((pts, k) => crack(pts, prog(t, T_CRACK + 0.06 * i + 0.7 * k, T_CRACK + 0.06 * i + 0.7 * (k + 1)), 9 - 1.5 * k))); ctx.restore();
  } else {
    const s = t - T_BREAK, open = 0.5 + 0.75 * (1 - exp(-s * 1.6)) + 0.06 * s;
    land(); ctx.fillStyle = PAPER; ctx.fill();
    const c = new OffscreenCanvas(W, H), old = ctx; ctx = c.getContext('2d'); country(t); ctx.save(); land(); ctx.clip(); CRACKS.draw({ pen: 0, grown: 420, thin: 0.7 }); ctx.restore(); ctx = old;
    PIECES.forEach((p, i) => {
      ctx.save(); ctx.translate(p.mid[0] + p.dir[0] * p.far * open, p.mid[1] + p.dir[1] * p.far * open + p.sink * open + 1.6 * sin(t * 1.9 + p.ph)); ctx.rotate(p.turn * open); ctx.translate(-p.mid[0], -p.mid[1]);
      path(p.pts); ctx.clip(); ctx.drawImage(c, 0, 0); ctx.restore();
    });
    CHIPS.forEach((c, i) => { const y = c.y + c.vy * s + 700 * s * s; if (y > 960) return; key('chip' + i); shape([0, 2.2, 4.1].map(q => [c.x + c.vx * s + c.r * cos(c.a + c.w * s + q), y + c.r * sin(c.a + c.w * s + q)]), { corners: true, amp: 0.6, fill: i % 4 ? INK : ORANGE }); });
  }
  ctx.restore();
  block(['A collapse in', 'festiveness could have', 'disastrous effects.'], 56);
} });
