// Slide 5: greediness climbs like a stock ticker, tripping one threshold after another.
const TITLE = ['Conversely, greediness', 'levels have soared.'];
const LEVELS = [[15, 'Going out on St. Stephen’s Day'], [30, 'Not sending Christmas cards'], [45, 'Not buying close friends gifts'],
  [60, 'Substance abuse on Christmas Day'], [75, 'Abandoning one’s family'], [90, '??? (not yet known)']];
const FINAL = 73, STEPS = 20;                           // STEPS = wiggles per year
// stays under each threshold until it is past that threshold's label
const ANCHORS = [[1990, 5], [1993, 7], [1996, 6.5], [2000, 9.5], [2003, 9], [2005, 7], [2008, 9.5], [2010, 10.5], [2011, 13], [2012, 21], [2013, 27],
  [2014, 34], [2015, 37], [2016, 41], [2017, 43], [2018, 49], [2019, 53], [2020, 57], [2021, 55], [2022, 62], [2023, 66], [2024, 64], [2025, 68], [2026, FINAL]];
const X = yr => 146 + (yr - 1990) / 36 * 790, Y = v => 1226 - v * 7.5;

const DATA = [];
{
  let n = 0;
  for (let i = 0; i <= 35 * STEPS; i++) {
    const yr = 1990 + i / STEPS, k = ANCHORS.findIndex(a => a[0] > yr), [a, p] = ANCHORS[k - 1], [b, q] = ANCHORS[k];
    const base = p + (q - p) * (yr - a) / (b - a);
    n = 0.78 * n + (rnd() - 0.5) * 3.6;
    DATA.push([yr, clamp(base + n * Math.min(1, (2025.1 - yr) * 2) * (0.5 + base / 110), 1, 71)]);
  }
}
const LAST = DATA[DATA.length - 1];

// video time -> how far along the years the pen is
const T_END = 7.6, PACE = [[0.4, 1990], [2.4, 2009], [6.4, 2025], [T_END, 2026]];
const pace = (v, from, to) => {
  const k = PACE.findIndex(p => p[from] > v);
  if (k < 0) return PACE[PACE.length - 1][to];
  if (!k) return PACE[0][to];
  const a = PACE[k - 1], b = PACE[k];
  return a[to] + (b[to] - a[to]) * (v - a[from]) / (b[from] - a[from]);
};
function valueAt(yr) {
  if (yr >= 2025) return LAST[1] + (FINAL - LAST[1]) * (yr - 2025);
  const f = (yr - 1990) * STEPS, i = Math.floor(f);
  return DATA[i][1] + (DATA[i + 1][1] - DATA[i][1]) * (f - i);
}
const TRIPS = LEVELS.map(([v]) => { const d = DATA.find(p => p[1] >= v); return d ? pace(d[0], 1, 0) : Infinity; });

window.DURATION = 12; window.COVER = 11.8;
window.SEEK = t => {
  clear();
  const yr = pace(t, 0, 1), v = valueAt(yr), px = X(yr), py = Y(v), done = yr >= 2026;
  headline(TITLE, 78, 156);

  text('Greediness over time', 80, 366, 44, { weight: 700, color: C.line });
  text('Greediness level, every Christmas', 80, 408, 27);
  text(done ? String(FINAL) : v.toFixed(1), 1000, 366, 50, { weight: 700, color: C.line, align: 'right' });
  text(yr > 2025 ? '2026 (projected)' : String(Math.floor(yr)), 1000, 408, 27, { align: 'right' });

  strokeLine([[X(1990), Y(0)], [1000, Y(0)]], C.dim, 3);
  text('0', 105, Y(0) + 9, 26, { align: 'center' });
  for (const y of [1990, 2000, 2010, 2020, 2026]) text(String(y), X(y), Y(0) + 44, 26, { align: 'center' });

  // the line so far
  const pts = DATA.filter(d => d[0] < yr).map(([a, b]) => [X(a), Y(b)]);
  if (yr <= 2025) pts.push([px, py]);
  const g = ctx.createLinearGradient(0, Y(75), 0, Y(0));
  g.addColorStop(0, 'rgba(255,95,87,.34)'); g.addColorStop(1, 'rgba(255,95,87,.05)');
  trace([...pts, ...(yr > 2025 ? [[px, py]] : []), [px, Y(0)], [X(1990), Y(0)]], true); ctx.fillStyle = g; ctx.fill();

  // thresholds: the number fills in once the line has crossed it; 75 pulses because it is next
  LEVELS.forEach(([lv, label], i) => {
    const s = t - TRIPS[i], hit = s >= 0, flash = hit ? Math.exp(-s * 4) : 0, y = Y(lv);
    const pulse = done && lv === 75 ? 0.5 - 0.5 * Math.cos((t - T_END) * 5) : 0, hot = hit || pulse > 0.5;
    ctx.setLineDash([16, 11]); strokeLine([[X(1990), y], [1000, y]], hot ? C.line : C.dim, 3 + 5 * flash); ctx.setLineDash([]);
    glow(40 * flash); ctx.beginPath(); ctx.roundRect(80, y - 21, 52, 42, 10);
    ctx.fillStyle = hit ? C.line : C.bg; ctx.fill(); glow(0);
    ctx.strokeStyle = hot ? C.line : C.dim; ctx.lineWidth = 3; ctx.stroke();
    text(String(lv), 106, y + 9, 26, { weight: 700, color: hit ? C.bg : C.line, align: 'center' });
    text(label, X(1990) + 14, y - 16, 29, { weight: 500, color: hot ? C.line : SOFT });
  });

  glow(14); strokeLine(pts, C.line, 5);
  if (yr > 2025) { ctx.setLineDash([7, 9]); strokeLine([[X(2025), Y(LAST[1])], [px, py]], C.line, 5); ctx.setLineDash([]); }
  glow(0);

  // this year's label
  ctx.globalAlpha = fade(t, T_END + 0.1);
  strokeLine([[X(2026), Y(42.5)], [X(2026), py + 22]], C.line, 3);
  text('This year: 73', 1000, Y(37.5), 34, { weight: 700, color: C.line, align: 'right' });
  text('(projected)', 1000, Y(33), 27, { align: 'right' });
  ctx.globalAlpha = 1;

  // pen
  const beat = (t * 1.4) % 1;
  ctx.globalAlpha = 1 - beat; ctx.beginPath(); ctx.arc(px, py, 9 + 26 * beat, 0, 7); ctx.strokeStyle = C.line; ctx.lineWidth = 3; ctx.stroke(); ctx.globalAlpha = 1;
  glow(22); disc(px, py, 9, C.line); glow(0);
};
start();
