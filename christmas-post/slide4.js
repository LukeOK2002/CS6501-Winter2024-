// Slide 4: "Jolliness over time" draws itself like a stock ticker, down to just above the threshold.
const TITLE = ['As a result, researchers', 'have estimated that this is', 'the last Christmas that will', 'feel truly festive.'];
const SOFT = '#e0605a', GRID = '#5a1e20';               // secondary text, gridlines
const LIMIT = 15, FINAL = 17, STEPS = 20;               // STEPS = wiggles per year
const ANCHORS = [[1990, 86], [1991, 90], [1992, 87], [1994, 79], [1996, 71], [1998, 64], [2000, 58.5], [2001, 57], [2002, 57.5], [2003, 57],
  [2004, 60], [2005, 65], [2006, 63], [2007, 61], [2008, 57], [2009, 45], [2010, 38], [2012, 33], [2014, 31], [2016, 27.5], [2018, 25],
  [2019, 22.5], [2020, 19], [2021, 22.5], [2022, 26], [2023, 27.5], [2024, 25.5], [2025, 21.5], [2026, FINAL]];
const X = yr => 146 + (yr - 1990) / 36 * 790, Y = fu => 1206 - fu * 6.45;

const DATA = [];
{
  let n = 0;
  for (let i = 0; i <= 35 * STEPS; i++) {
    const yr = 1990 + i / STEPS, k = ANCHORS.findIndex(a => a[0] > yr), [a, p] = ANCHORS[k - 1], [b, q] = ANCHORS[k];
    const base = p + (q - p) * (yr - a) / (b - a);
    n = 0.78 * n + (rnd() - 0.5) * 3.6;
    const calm = Math.min(1, Math.abs(yr - 2020) / 0.5, (2025.1 - yr) * 2);   // settle on the 2020 low and the last reading
    DATA.push([yr, Math.max(19, base + n * calm * (0.45 + base / 110))]);
  }
}
const LAST = DATA[DATA.length - 1];

// video time -> how far along the years the pen is
const PACE = [[0.4, 1990], [3.0, 2008], [5.0, 2020], [6.3, 2025], [7.1, 2026]];
function penYear(t) {
  if (t <= PACE[0][0]) return 1990;
  const k = PACE.findIndex(p => p[0] > t); if (k < 0) return 2026;
  const [a, x] = PACE[k - 1], [b, y] = PACE[k];
  return x + (y - x) * (t - a) / (b - a);
}
function valueAt(yr) {
  if (yr >= 2025) return LAST[1] + (FINAL - LAST[1]) * (yr - 2025);
  const f = (yr - 1990) * STEPS, i = Math.floor(f);
  return DATA[i][1] + (DATA[i + 1][1] - DATA[i][1]) * (f - i);
}
function text(s, x, y, size, { weight = 500, color = SOFT, align = 'left' } = {}) {
  ctx.font = `${weight} ${size}px "Space Grotesk"`; ctx.fillStyle = color; ctx.textAlign = align;
  const w = ctx.measureText(s).width, left = align === 'right' ? x - w : align === 'center' ? x - w / 2 : x;
  if (left < 60 || left + w > 1020) throw new Error('label outside the margins: ' + s);
  ctx.fillText(s, x, y);
}
const fade = (t, t0, d = 0.5) => clamp((t - t0) / d, 0, 1);

window.DURATION = 11.5; window.COVER = 11;
window.SEEK = t => {
  clear();
  const yr = penYear(t), fu = valueAt(yr), px = X(yr), py = Y(fu), done = yr >= 2026;
  headline(TITLE, 63, 142);

  text('Jolliness over time', 80, 456, 44, { weight: 700, color: C.line });
  text('Arbitrary festive units (FU), every Christmas', 80, 498, 27);
  text(`${done ? FINAL : fu.toFixed(1)} FU`, 1000, 456, 50, { weight: 700, color: C.line, align: 'right' });
  text(yr > 2025 ? '2026 (projected)' : String(Math.floor(yr)), 1000, 498, 27, { align: 'right' });

  for (const v of [0, 25, 50, 75, 100]) {
    strokeLine([[X(1990), Y(v)], [1000, Y(v)]], v ? GRID : C.dim, v ? 2 : 3);
    text(String(v), 128, Y(v) + 9, 26, { align: 'right' });
  }
  for (const v of [1990, 2000, 2010, 2020, 2026]) text(String(v), X(v), 1250, 26, { align: 'center' });

  // the line so far
  const pts = DATA.filter(d => d[0] < yr).map(([a, b]) => [X(a), Y(b)]);
  if (yr <= 2025) pts.push([px, py]);
  const g = ctx.createLinearGradient(0, Y(90), 0, Y(0));
  g.addColorStop(0, 'rgba(255,95,87,.34)'); g.addColorStop(1, 'rgba(255,95,87,.05)');
  trace([...pts, ...(yr > 2025 ? [[px, py]] : []), [px, Y(0)], [X(1990), Y(0)]], true); ctx.fillStyle = g; ctx.fill();
  glow(14); strokeLine(pts, C.line, 5);
  if (yr > 2025) { ctx.setLineDash([7, 9]); strokeLine([[X(2025), Y(LAST[1])], [px, py]], C.line, 5); ctx.setLineDash([]); }
  glow(0);

  // threshold
  const warn = done ? 0.55 + 0.45 * Math.cos((t - 7.1) * 5) : 1;
  ctx.globalAlpha = warn; ctx.setLineDash([16, 11]); strokeLine([[X(1990), Y(LIMIT)], [1000, Y(LIMIT)]], C.line, 3); ctx.setLineDash([]); ctx.globalAlpha = 1;
  text('Threshold: 15 FU', X(1990) + 14, Y(LIMIT) - 15, 27, { weight: 700, color: C.line });
  ctx.globalAlpha = fade(t, 5.6);
  text('Once the line goes below this level, it will cease', X(1990) + 14, Y(LIMIT) + 39, 29, { color: C.line });
  text('to feel like Christmas entirely.', X(1990) + 14, Y(LIMIT) + 75, 29, { color: C.line });

  // this year's label
  ctx.globalAlpha = fade(t, 7.2);
  strokeLine([[X(2026), Y(51.5)], [X(2026), py - 22]], C.line, 3);
  text('This year: 17 FU', 1000, Y(59), 34, { weight: 700, color: C.line, align: 'right' });
  text('(projected)', 1000, Y(53.5), 27, { align: 'right' });
  ctx.globalAlpha = 1;

  // pen
  const beat = (t * 1.4) % 1;
  ctx.globalAlpha = 1 - beat; ctx.beginPath(); ctx.arc(px, py, 9 + 26 * beat, 0, 7); ctx.strokeStyle = C.line; ctx.lineWidth = 3; ctx.stroke(); ctx.globalAlpha = 1;
  glow(22); disc(px, py, 9, C.line); glow(0);

  text('Source: Claus Institute', 80, 1322, 27);
};
start();
