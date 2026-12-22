// Shared by every slide of the Christmas post: palette, headline, the tree's shape, drawing helpers.
const C = { bg: '#3a0f13', fill: '#66201f', dim: '#a53a37', line: '#ff5f57' };
const G = 1240, D2R = Math.PI / 180;              // G = floor line
const ctx = document.getElementById('c').getContext('2d');
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
let seed = 7;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;


// Left-aligned headline. Throws if a line would run past the 80px margins, so text can't get clipped.
function headline(lines, size, y, dy = () => 0) {
  ctx.font = `700 ${size}px "Space Grotesk"`; ctx.fillStyle = C.line; ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
  lines.forEach((l, i) => {
    const w = ctx.measureText(l).width;
    if (w > 920) throw new Error(`headline too wide (${Math.round(w)}px): ${l}`);
    ctx.fillText(l, 80, y + i * size * 1.09 + dy(i));
  });
}
const SOFT = '#e0605a', GRID = '#5a1e20';               // secondary text, gridlines
// Small label. Throws if it would leave the 60px safe margins.
function text(s, x, y, size, { weight = 500, color = SOFT, align = 'left' } = {}) {
  ctx.font = `${weight} ${size}px "Space Grotesk"`; ctx.fillStyle = color; ctx.textAlign = align;
  const w = ctx.measureText(s).width, left = align === 'right' ? x - w : align === 'center' ? x - w / 2 : x;
  if (left < 60 || left + w > 1020) throw new Error('label outside the margins: ' + s);
  ctx.fillText(s, x, y);
}
const fade = (t, t0, d = 0.5) => clamp((t - t0) / d, 0, 1);
function clear(bg = C.bg) {
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.lineJoin = ctx.lineCap = 'round';
  ctx.fillStyle = bg; ctx.fillRect(0, 0, 1080, 1440);
}
// Call last: loads the font, draws the first frame, and plays in a loop when opened in a normal browser.
function start() {
  window.READY = document.fonts.load('700 100px "Space Grotesk"').then(() => {
    window.SEEK(0);
    if (navigator.webdriver || !window.DURATION) return;
    const t0 = performance.now();
    (function loop() { window.SEEK((performance.now() - t0) / 1000 % window.DURATION); requestAnimationFrame(loop); })();
  });
}

// ---------- tree, in its own coordinates: u = up the trunk, v = to the right ----------
const FOOT = 62, U1 = 85, W1 = 165, TOP = 600;
const TIERS = [
  { u0: 85, w0: 165, u1: 315, w1: 34 },
  { u0: 250, w0: 118, u1: 462, w1: 22 },
  { u0: 405, w0: 72, u1: 600, w1: 0 },
];
function tierPath({ u0, w0, u1, w1 }) {
  const right = [], bottom = [];
  for (let i = 0; i <= 12; i++) {                       // slightly concave side, top to corner
    const p = i / 12;
    right.push([u1 + (u0 - u1) * p, w1 + (w0 - w1) * (p - 0.13 * Math.sin(Math.PI * p))]);
  }
  const n = 4;                                          // scalloped hem, right to left
  for (let s = 0; s < n; s++) for (let i = 1; i <= 8; i++) {
    const p = (s + i / 8) / n;
    bottom.push([u0 + 15 * Math.sin(Math.PI * i / 8), w0 - 2 * w0 * p]);
  }
  const left = right.slice(0, -1).reverse().map(([u, v]) => [u, -v]);
  return [...right, ...bottom, ...left];
}
const tierShapes = TIERS.map(tierPath);
const garland = (u, w, sag) => Array.from({ length: 21 }, (_, i) => {
  const p = i / 10 - 1;
  return [u - sag * (1 - p * p) + 14 * p, w * p];
});
const GARLANDS = [garland(178, 84, 30), garland(330, 56, 24), garland(490, 27, 14)];
const BULBS = GARLANDS.flatMap((g, k) => [[2, 6, 10, 14, 18], [3, 8, 13, 17], [5, 14]][k].map(i => g[i]));
const STAR_U = TOP + 20, STAR_R = 46;

// ---------- drawing helpers ----------
function trace(pts, close) {
  ctx.beginPath(); pts.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
  if (close) ctx.closePath();
}
function glow(n) { ctx.shadowColor = C.line; ctx.shadowBlur = n; }
function shape(pts, fill = C.fill, stroke = C.line, lw = 5.5) {
  trace(pts, true); glow(0); ctx.fillStyle = fill; ctx.fill();
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; glow(12); ctx.stroke(); glow(0); }
}
function strokeLine(pts, col = C.line, lw = 5.5) {
  trace(pts); ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.stroke();
}
function disc(x, y, r, fill, stroke) {
  ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = fill; ctx.fill();
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = 5; ctx.stroke(); }
}
function drawStar(x, y, a) {
  const p = Array.from({ length: 10 }, (_, i) => {
    const r = i % 2 ? STAR_R * 0.48 : STAR_R, q = a + i * Math.PI / 5;
    return [x + r * Math.sin(q), y - r * Math.cos(q)];
  });
  shape(p, C.line, C.line, 6);
}
function drawBauble(x, y, r, a) {
  disc(x, y, r, C.fill, C.line);
  ctx.beginPath(); ctx.arc(x, y, r * 0.5, a - 2.4, a - 1.2); ctx.lineWidth = 4; ctx.stroke();
}
