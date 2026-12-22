// Pen, ink and paper. Everything on the slides is drawn with these: no perfect lines, no gradients, three flat colours.
const PAPER = '#efece3', INK = '#262427', ORANGE = '#ff6a13';
const W = 1080, H = 1440, EDGE = 930;                    // EDGE = where the orange block starts; things stand on it
const ctx0 = document.getElementById('c').getContext('2d');
let ctx = ctx0;
const PI = Math.PI, { sin, cos, abs, min, max, hypot, floor, atan2, sqrt, exp } = Math;
const clamp = (x, a = 0, b = 1) => max(a, min(b, x)), lerp = (a, b, p) => a + (b - a) * p;
const prog = (t, a, b) => clamp((t - a) / (b - a)), ease = p => { p = clamp(p); return p * p * (3 - 2 * p); };
const outc = p => 1 - (1 - clamp(p)) ** 3, inc = p => clamp(p) ** 3, back = p => { p = clamp(p) - 1; return 1 + p * p * (2.6 * p + 1.6); };

// ---------- chance ----------
const hash = (i, s) => { let h = (i * 374761393 + s * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const noise = (x, s) => { const i = floor(x), f = x - i, u = f * f * (3 - 2 * f); return (hash(i, s) * (1 - u) + hash(i + 1, s) * u) * 2 - 1; };
const dice = s => { let i = 0; return () => hash(++i, s); };
let SID = 0, BOIL = 0;                                    // BOIL: which of three redrawings is on screen
const key = name => { let h = 7; for (const c of String(name)) h = (h * 31 + c.charCodeAt(0)) | 0; SID = abs(h) % 1e6; };

// ---------- lines ----------
function curve(pts, closed = false, step = 7) {          // a smooth line through hand-placed points
  const n = pts.length, at = i => closed ? pts[(i + n) % n] : pts[clamp(i, 0, n - 1)], out = [];
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)], k = max(1, Math.round(hypot(c[0] - b[0], c[1] - b[1]) / step));
    for (let j = 0; j < k; j++) {
      const t = j / k, f = q => 0.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t * t * t);
      out.push([f(0), f(1)]);
    }
  }
  if (!closed) out.push(pts[n - 1]);
  return out;
}
function straight(pts, closed = false, step = 9) {       // same, but corners stay corners
  const out = [], n = pts.length;
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const a = pts[i], b = pts[(i + 1) % n], k = max(1, Math.round(hypot(b[0] - a[0], b[1] - a[1]) / step));
    for (let j = 0; j < k; j++) out.push([lerp(a[0], b[0], j / k), lerp(a[1], b[1], j / k)]);
  }
  if (!closed) out.push(pts[n - 1]);
  return out;
}
function shaky(pts, amp = 2.4, closed = false) {         // slow drift of the wrist, a little tremor, and a slightly new line each redraw
  const s = ++SID, L = pts.length; let d = 0;
  return pts.map((p, i) => {
    if (i) d += hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]);
    const k = closed ? min(1, i / 6, (L - i) / 6) : 1, g = q => amp * (noise(d / 62, s * 3 + q) + 0.35 * noise(d / 15, s * 3 + q + 50)) + 0.75 * noise(d / 34, s * 3 + q + 900 * (BOIL + 1));
    return [p[0] + g(0) * k, p[1] + g(1) * k];
  });
}
function path(pts, close = true) { ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); if (close) ctx.closePath(); }
function ribbon(pts, width) {                            // outline of a line whose half-width at i is width(i, u)
  const l = [], r = [], n = pts.length;
  for (let i = 0; i < n; i++) {
    const a = pts[max(0, i - 1)], b = pts[min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], m = hypot(dx, dy) || 1, w = width(i, i / (n - 1 || 1));
    l.push([pts[i][0] - dy / m * w, pts[i][1] + dx / m * w]); r.push([pts[i][0] + dy / m * w, pts[i][1] - dx / m * w]);
  }
  return [...l, ...r.reverse()];
}
// a stroke of a dip pen: swells and thins, starts and lifts off
function pen(pts, w = 3.4, { color = INK, amp = 1.6, raw = false, ends = 0.3, lift = 26 } = {}) {
  if (pts.length < 2) return;
  const p = raw ? pts : shaky(pts, amp), s = ++SID; let L = 0; const D = p.map((q, i) => i ? L += hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]) : 0);
  const poly = ribbon(p, i => w / 2 * (0.86 + 0.42 * noise(D[i] / 58, s) + 0.14 * noise(D[i] / 8, s + 9)) * (ends + (1 - ends) * min(1, D[i] / lift, (L - D[i]) / lift)));
  path(poly); ctx.fillStyle = color; ctx.fill();
}
const line = (pts, w, o) => pen(curve(pts), w, o), rule = (pts, w, o) => pen(straight(pts), w, o);
// a filled shape. line = pen width round it; the pen never quite follows the colour underneath
function shape(pts, { fill = INK, line: lw = 0, corners = false, amp = 2.4, off = 0, color = INK, step = 7 } = {}) {
  const base = corners ? straight(pts, true) : curve(pts, true, step), p = shaky(base, amp, true);
  if (fill) { path(off ? p.map(q => [q[0] + off, q[1] + off * 0.7]) : p); ctx.fillStyle = fill; ctx.fill(); }
  if (lw) { const q = shaky(base, amp * 0.8, true); pen([...q, ...q.slice(0, 4)], lw, { raw: true, color }); }
  return p;
}
const oval = (x, y, rx, ry = rx, a = 0, n = 9) => {      // as drawn by hand: a bit lopsided
  const s = ++SID; return Array.from({ length: n }, (_, i) => { const q = i / n * 2 * PI, k = 1 + 0.075 * noise(i * 0.9, s); const u = rx * k * cos(q), v = ry * k * sin(q); return [x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a)]; });
};
const dot = (x, y, r, fill = INK) => shape(oval(x, y, r, r * 0.92, 0, 6), { fill, amp: 0.4, step: 1.6 });
const put = (x, y, a, s, f) => { ctx.save(); ctx.translate(x, y); ctx.rotate(a); if (Array.isArray(s)) ctx.scale(...s); else ctx.scale(s, s); f(); ctx.restore(); };
function halo(draw, e = 4.5) {                          // leaves a thin edge of bare paper round something, so black can sit on black
  const old = ctx, m = old.getTransform(), c = new OffscreenCanvas(W, H), b = new OffscreenCanvas(W, H), g = b.getContext('2d');
  ctx = c.getContext('2d'); ctx.setTransform(m); draw(); ctx = old;
  g.drawImage(c, 0, 0); g.globalCompositeOperation = 'source-in'; g.fillStyle = PAPER; g.fillRect(0, 0, W, H);
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); for (let i = 0; i < 10; i++) ctx.drawImage(b, e * cos(i * 0.6283), e * sin(i * 0.6283)); ctx.drawImage(c, 0, 0); ctx.restore();
}

// ---------- branches: grown one at a time, each keeping clear of the ones already there ----------
class Thicket {
  constructor(seed, { gap = 17, keepOut = () => false } = {}) { this.r = dice(seed); this.gap = gap; this.out = keepOut; this.limbs = []; this.cells = new Map(); }
  near(x, y, own, g = this.gap) {
    const c = 30, X = floor(x / c), Y = floor(y / c);
    for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const p of this.cells.get((X + i) * 9973 + Y + j) || []) if (!own.has(p[2]) && hypot(p[0] - x, p[1] - y) < g) return true;
    return false;
  }
  grow(x, y, ang, len, w, depth = 0, own = new Set(), born = 0) {
    const r = this.r, id = this.limbs.length, pts = [[x, y]], bend = (r() - 0.5) * 0.02, s = floor(r() * 1e5), mine = new Set([...own, id]), limb = { pts, w, depth, born, step: 9 };
    this.limbs.push(limb);
    const kids = []; let side = r() > 0.5 ? 1 : -1, next = 26 + 30 * r();
    for (let d = 9; d < len; d += 9) {
      ang += bend + 0.085 * noise(d / 45, s);
      const nx = x + 9 * cos(ang), ny = y + 9 * sin(ang);
      if ((d > 20 && this.near(nx, ny, mine)) || this.out(nx, ny)) break;
      x = nx; y = ny; pts.push([x, y]);
      if (d > next && len - d > 24) { kids.push([x, y, ang + side * (0.5 + 0.42 * r()), (len - d) * (0.45 + 0.4 * r()) + 22, d]); side *= r() > 0.18 ? -1 : 1; next = d + 30 + 34 * r(); }
    }
    pts.forEach(p => { const k = floor(p[0] / 30) * 9973 + floor(p[1] / 30); if (!this.cells.has(k)) this.cells.set(k, []); this.cells.get(k).push([p[0], p[1], id]); });
    if (depth < 4) for (const [a, b, c, l, d] of kids) if (pts.length * 9 > d) this.grow(a, b, c, l, w * lerp(0.82, 0.45, d / len), depth + 1, mine, born + d);
    return this;
  }
  // keep sending side shoots into whatever gaps are left
  fill(n, x0, y0, x1, y1, g = 30) {
    for (let i = 0; i < n; i++) {
      const x = lerp(x0, x1, this.r()), y = lerp(y0, y1, this.r()); if (this.out(x, y) || this.near(x, y, new Set(), g)) continue;
      let best = 150, from = null; this.limbs.forEach((l, k) => l.pts.forEach((p, j) => { const d = hypot(p[0] - x, p[1] - y); if (d < best) { best = d; from = [p, k, l, j]; } }));
      if (from) { const [p, k, l, j] = from; this.grow(p[0], p[1], atan2(y - p[1], x - p[0]), best + 50 + 60 * this.r(), max(6, l.w * 0.62), 2, new Set([k]), l.born + j * 9); }
    }
    return this;
  }
  dots(n, x0, y0, x1, y1, g = 26) {
    this.spots = this.spots || [];
    for (let i = 0; i < n * 30 && n > 0; i++) { const x = lerp(x0, x1, this.r()), y = lerp(y0, y1, this.r()); if (!this.out(x, y) && !this.near(x, y, new Set(), g)) { const k = 1 + floor(this.r() * 3); for (let j = 0; j < k; j++) this.spots.push([x + (this.r() - 0.5) * 34, y + (this.r() - 0.5) * 34, 3.4 + 2 * this.r()]); n--; } }
    return this;
  }
  // grown = how far along (px) the growth has got
  draw({ pen: lw = 2.1, paper = PAPER, ink = INK, grown = 1e9, thin = 1 } = {}) {
    const polys = this.limbs.map((l, i) => {
      const n = min(l.pts.length, floor((grown - l.born) / l.step)); if (n < 2) return null;
      SID = i * 17 + 5; const p = shaky(l.pts.slice(0, n), 1.3), tip = max(3, l.w * 0.26);
      const rad = u => lerp(l.w / 2, tip / 1.6, u ** 0.75) * thin;
      return { p, rad, i };
    }).filter(Boolean);
    const lay = (extra, color) => {
      ctx.fillStyle = color;
      for (const { p, rad, i } of polys) {
        const e = q => extra ? extra * (0.95 + 0.4 * noise(q / 6, i * 7 + (color === ink ? 1 : 2))) : 0, z = p.length - 1, r = rad(1) + e(z);
        path(ribbon(p, (q, u) => rad(u) + e(q))); ctx.fill();
        ctx.beginPath(); ctx.arc(p[z][0], p[z][1], r, 0, 7); ctx.fill();
      }
    };
    if (lw) lay(lw, ink); lay(0, paper);
    if (this.spots && grown > 1e6) this.spots.forEach((s, i) => { SID = 9000 + i * 5; dot(s[0], s[1], s[2], ink); });
  }
}

// ---------- paper, type, playback ----------
const sheet = (() => {                                   // tooth of the paper, laid over everything
  const c = new OffscreenCanvas(W, H), g = c.getContext('2d'), d = g.createImageData(W, H), r = dice(77), rows = Array.from({ length: H }, () => r()), cols = Array.from({ length: W }, () => r());
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = (y * W + x) * 4, v = 0.5 * r() + 0.3 * rows[y] + 0.2 * cols[x], k = (v - 0.5) * 2; d.data[i] = d.data[i + 1] = d.data[i + 2] = k > 0 ? 255 : 30; d.data[i + 3] = abs(k) * 22; }
  g.putImageData(d, 0, 0); return c;
})();
const layers = new Map();
function still(name, draw) {                             // something that doesn't move: drawn three times, then reused
  const k = name + BOIL;
  if (!layers.has(k)) { const c = new OffscreenCanvas(W, H), old = ctx; ctx = c.getContext('2d'); draw(); ctx = old; layers.set(k, c); }
  ctx.drawImage(layers.get(k), 0, 0);
}
function type(lines, x, y, size, { weight = 500, color = INK, max: m = W - 60 - x, lead = 1.16 } = {}) {
  ctx.font = `${weight} ${size}px "Space Grotesk"`; ctx.fillStyle = color; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  lines.forEach((l, i) => { const w = ctx.measureText(l).width; if (w > m) throw new Error(`text too wide (${Math.round(w)} > ${m}): ${l}`); ctx.fillText(l, x, y + i * size * lead); });
}
const TX = 396;                                          // the title hangs from this column
function block(lines, size = 66, small = null) {         // the orange block with the title, and small type in the left column
  ctx.fillStyle = ORANGE; ctx.fillRect(0, EDGE, W, H - EDGE);
  type(lines, TX, EDGE + 62 + size * 0.72, size, { weight: 500 });
  if (small) type(small, 80, EDGE + 62 + 26 * 0.8, 26, { max: 290, lead: 1.28 });
}
function slide({ duration = 0, cover = 0, draw }) {
  window.DURATION = duration; window.COVER = cover;
  window.SEEK = t => {
    t = floor(t * 15 + 1e-6) / 15; BOIL = floor(t * 5 + 1e-6) % 3;    // fifteen drawings a second; the line is redrawn five times a second
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.fillStyle = PAPER; ctx.fillRect(0, 0, W, H);
    draw(t);
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.drawImage(sheet, 0, 0);
  };
  window.READY = document.fonts.load('500 60px "Space Grotesk"').then(() => {
    window.SEEK(0);
    if (navigator.webdriver || !duration) return;
    const t0 = performance.now(); (function loop() { window.SEEK((performance.now() - t0) / 1000 % duration); requestAnimationFrame(loop); })();
  });
}
