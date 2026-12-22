// Slide 7: Ireland, a candy cane crossed out, then the whole country cracks and comes apart.
const TITLE = ['A collapse in', 'festiveness could have', 'disastrous effects.'];
const K = 0.88, OX = 540 - 382 * K, OY = 452;          // map scale and position
const T_FILL = 1.0, T_CANE = 1.5, T_X = [2.9, 3.25], T_CRACK = 3.8, T_BREAK = 6.5;
const ease = p => { p = clamp(p, 0, 1); return p * p * (3 - 2 * p); };
const pop = p => { p = clamp(p, 0, 1) - 1; return 1 + p * p * (2.7 * p + 1.7); };
const prog = (t, a, b) => clamp((t - a) / (b - a), 0, 1);

const COAST = IRELAND.map(r => r.map(([x, y]) => [OX + x * K, OY + y * K]));
const LAND = new Path2D();
COAST.forEach(r => { r.forEach(([x, y], i) => i ? LAND.lineTo(x, y) : LAND.moveTo(x, y)); LAND.closePath(); });
const COAST_LEN = COAST[0].reduce((s, p, i, a) => s + Math.hypot(p[0] - a[(i + 1) % a.length][0], p[1] - a[(i + 1) % a.length][1]), 0);
const HUB = [548, 905];

// ---------- crack pattern: jagged spokes from the cross, joined by jagged rungs; the gaps between them are the pieces ----------
function jag(a, b, rough) {                            // midpoint displacement
  let pts = [a, b];
  for (let k = 0; k < 4; k++, rough *= 0.55) pts = pts.flatMap((p, i) => {
    if (!i) return [p];
    const q = pts[i - 1], dx = p[0] - q[0], dy = p[1] - q[1], l = Math.hypot(dx, dy) || 1, o = (rnd() - 0.5) * 2 * rough * l;
    return [[(p[0] + q[0]) / 2 - dy / l * o, (p[1] + q[1]) / 2 + dx / l * o], p];
  });
  return pts;
}
const SPOKES = 8, RINGS = [150, 300];
const SPOKE = Array.from({ length: SPOKES }, (_, i) => {
  const a = (i + 0.2 + (rnd() - 0.5) * 0.5) / SPOKES * 2 * Math.PI, at = (r, w) => [HUB[0] + r * Math.cos(a + w), HUB[1] + r * Math.sin(a + w)];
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
    const dx = mid[0] - HUB[0], dy = mid[1] - HUB[1], l = Math.hypot(dx, dy);
    return { pts, mid, dir: [dx / l, dy / l], far: 9 + 11 * ring + 9 * rnd(), sink: 18 * rnd(), turn: (rnd() - 0.5) * 0.11, ph: rnd() * 6 };
  });
});
const TWIGS = SPOKE.flatMap(s => s.legs.slice(0, 2).flatMap((leg, k) => [5, 11].map(j => {
  const p = leg[j], a = Math.atan2(p[1] - HUB[1], p[0] - HUB[0]) + (rnd() > 0.5 ? 1 : -1) * (0.5 + 0.5 * rnd()), l = 34 + 46 * rnd();
  return { pts: jag(p, [p[0] + l * Math.cos(a), p[1] + l * Math.sin(a)], 0.25), t0: T_CRACK + 0.75 * k + 0.05 * j + 0.15 };
})));
const CHIPS = Array.from({ length: 46 }, () => {
  const s = SPOKE[Math.floor(rnd() * SPOKES)], p = s.legs[Math.floor(rnd() * 2)][Math.floor(rnd() * 16)];
  return { x: p[0], y: p[1], vx: (rnd() - 0.5) * 420, vy: -160 - 380 * rnd(), r: 5 + 9 * rnd(), a: rnd() * 6, w: (rnd() - 0.5) * 12 };
});

// ---------- drawing ----------
function crack(pts, p, w) {                            // tapering split with lit edges; p = how much has opened
  const n = (pts.length - 1) * p; if (n <= 0) return;
  const part = pts.slice(0, Math.floor(n) + 1), k = Math.floor(n), f = n - k;
  if (f && pts[k + 1]) part.push([pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f]);
  for (const [col, extra] of [[C.line, 6], [C.bg, 0]]) for (let i = 1; i < part.length; i++) {
    const taper = p < 1 ? 1 - 0.75 * i / part.length : 1;
    strokeLine([part[i - 1], part[i]], col, w * taper + extra);
  }
}
const CANE = new Path2D('M40 190 V-70 C40 -200 -130 -200 -130 -70 V-40');
function cane(t) {
  const s = pop(prog(t, T_CANE, T_CANE + 0.55)); if (t < T_CANE) return;
  const out = prog(t, T_X[1], T_X[1] + 0.4);
  ctx.save(); ctx.translate(HUB[0] + 38, HUB[1] - 5); ctx.rotate(0.16 + 0.05 * Math.sin(t * 3) * (1 - out)); ctx.scale(s, s);
  ctx.lineCap = 'round'; ctx.globalAlpha = 1 - 0.2 * out;
  glow(22 * (1 - out)); ctx.strokeStyle = C.line; ctx.lineWidth = 72; ctx.stroke(CANE); glow(0);
  ctx.strokeStyle = C.bg; ctx.lineWidth = 60; ctx.stroke(CANE);
  ctx.strokeStyle = C.line; ctx.lineWidth = 60; ctx.lineCap = 'butt'; ctx.setLineDash([34, 34]); ctx.lineDashOffset = -16; ctx.stroke(CANE); ctx.setLineDash([]);
  ctx.restore();
}
function cross(t) {
  [[-1, 1], [1, 1]].forEach(([d], i) => {
    const p = ease(prog(t, T_X[i], T_X[i] + 0.16)); if (!p) return;
    const a = [HUB[0] - d * 178, HUB[1] - 178], b = [a[0] + d * 356 * p, a[1] + 356 * p];
    strokeLine([a, b], C.bg, 58);
  });
  [[-1, 1], [1, 1]].forEach(([d], i) => {
    const p = ease(prog(t, T_X[i], T_X[i] + 0.16)); if (!p) return;
    const a = [HUB[0] - d * 178, HUB[1] - 178], b = [a[0] + d * 356 * p, a[1] + 356 * p];
    glow(24); strokeLine([a, b], C.line, 34); glow(0);
  });
}
function country(t) {                                  // map, cane and cross; drawn whole, or once inside each piece
  ctx.globalAlpha = ease(prog(t, T_FILL - 0.6, T_FILL + 0.4)); ctx.fillStyle = C.fill; ctx.fill(LAND); ctx.globalAlpha = 1;
  ctx.strokeStyle = C.dim; ctx.lineWidth = 4; ctx.stroke(LAND);
  const p = ease(prog(t, 0.1, 1.5));
  if (p) {
    ctx.save(); if (p < 1) ctx.setLineDash([COAST_LEN * p, COAST_LEN]);
    ctx.strokeStyle = C.line; ctx.lineWidth = 5; glow(14); ctx.stroke(LAND); glow(0); ctx.restore();
  }
  cane(t); cross(t);
}
const kick = (t, t0, amp, decay = 8) => t < t0 ? 0 : amp * Math.exp(-(t - t0) * decay) * Math.sin((t - t0) * 60 + 1.5);

window.DURATION = 10; window.COVER = 9.5;
window.SEEK = t => {
  clear();
  headline(TITLE, 82, 176);
  const rumble = 3.5 * ease(prog(t, T_CRACK, T_BREAK)) * (1 - prog(t, T_BREAK, T_BREAK + 1.2));
  ctx.translate(kick(t, T_X[0], 7) + kick(t, T_X[1], 9) + kick(t, T_BREAK, 18, 5) + rumble * Math.sin(t * 71), kick(t, T_X[1], 6) + kick(t, T_BREAK, 12, 6) + rumble * Math.sin(t * 83));

  if (t < T_BREAK) {
    country(t);
    ctx.save(); ctx.clip(LAND);
    TWIGS.forEach(w => crack(w.pts, prog(t, w.t0, w.t0 + 0.35), 3));
    RUNGS.forEach((r, i) => r.forEach((pts, k) => crack(pts, ease(prog(t, T_CRACK + 0.9 + 0.7 * k + 0.05 * i, T_CRACK + 1.7 + 0.7 * k + 0.05 * i)), 5)));
    SPOKE.forEach((s, i) => s.legs.forEach((pts, k) => crack(pts, prog(t, T_CRACK + 0.06 * i + 0.7 * k, T_CRACK + 0.06 * i + 0.7 * (k + 1)), 8 - 1.5 * k)));
    ctx.restore();
  } else {
    const s = t - T_BREAK, open = 0.45 + 0.55 * (1 - Math.exp(-s * 1.6)) + 0.05 * s;
    for (const p of PIECES) {
      ctx.save();
      ctx.translate(p.mid[0] + p.dir[0] * p.far * open, p.mid[1] + p.dir[1] * p.far * open + p.sink * open + 1.6 * Math.sin(t * 1.9 + p.ph));
      ctx.rotate(p.turn * open); ctx.translate(-p.mid[0], -p.mid[1]);
      ctx.save(); trace(p.pts, true); ctx.clip(); country(t); ctx.restore();
      ctx.save(); ctx.clip(LAND); trace(p.pts, true); ctx.strokeStyle = C.line; ctx.lineWidth = 7; ctx.stroke(); ctx.restore();
      ctx.restore();
    }
    for (const c of CHIPS) {
      const y = c.y + c.vy * s + 700 * s * s; if (y > 1480) continue;
      const pts = [0, 2.2, 4.1].map(q => [c.x + c.vx * s + c.r * Math.cos(c.a + c.w * s + q), y + c.r * Math.sin(c.a + c.w * s + q)]);
      trace(pts, true); ctx.fillStyle = C.line; ctx.fill();
    }
  }
};
start();
