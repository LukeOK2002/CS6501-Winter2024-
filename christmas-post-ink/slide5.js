// Slide 5: greediness as a black thicket that climbs past one threshold after another. Same numbers as the red version.
const rnd = (s => () => (s = s * 16807 % 2147483647) / 2147483647)(7);
const FINAL = 73, STEPS = 20;                           // STEPS = wiggles per year
const LEVELS = [[15, 'Going out on St. Stephen’s Day'], [30, 'Not sending Christmas cards'], [45, 'Not buying close friends gifts'],
  [60, 'Substance abuse on Christmas Day'], [75, 'Abandoning one’s family'], [90, '??? (not yet known)']];
// stays under each threshold until it is past that threshold's label
const ANCHORS = [[1990, 5], [1993, 7], [1996, 6.5], [2000, 9.5], [2003, 9], [2005, 7], [2008, 9.5], [2010, 10.5], [2011, 13], [2012, 21], [2013, 27],
  [2014, 34], [2015, 37], [2016, 41], [2017, 43], [2018, 49], [2019, 53], [2020, 57], [2021, 55], [2022, 62], [2023, 66], [2024, 64], [2025, 68], [2026, FINAL]];
const X = yr => 128 + (yr - 1990) / 36 * 872, Y = v => 862 - v * 7.35;

const DATA = [];
{
  let n = 0;
  for (let i = 0; i <= 35 * STEPS; i++) {
    const yr = 1990 + i / STEPS, k = ANCHORS.findIndex(a => a[0] > yr), [a, p] = ANCHORS[k - 1], [b, q] = ANCHORS[k];
    const base = p + (q - p) * (yr - a) / (b - a);
    n = 0.78 * n + (rnd() - 0.5) * 3.6;
    DATA.push([yr, clamp(base + n * min(1, (2025.1 - yr) * 2) * (0.5 + base / 110), 1, 71)]);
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
  const f = (yr - 1990) * STEPS, i = floor(f);
  return DATA[i][1] + (DATA[i + 1][1] - DATA[i][1]) * (f - i);
}
const TRIPS = LEVELS.map(([v]) => { const d = DATA.find(p => p[1] >= v); return d ? pace(d[0], 1, 0) : Infinity; });
const at = (yr, v) => [X(yr), Y(v)];
function mass(yr) {                                      // everything under the line so far, as one black shape
  const pts = DATA.filter(d => d[0] < min(yr, 2025)).map(d => at(...d)); pts.push(yr <= 2025 ? at(yr, valueAt(yr)) : at(2025, LAST[1])); if (yr > 2025) pts.push(at(yr, valueAt(yr)));
  return pts;
}

const under = (x, y) => y < Y(valueAt(clamp(1990 + (x - 128) / 872 * 36, 1990, 2026))) + 14 || x > 1010;
const INNER = new Thicket(71, { gap: 16, keepOut: under });
[[360, 870, -1.2, 200, 9], [480, 870, -1.1, 330, 12], [620, 870, -1.25, 460, 15], [740, 870, -1.35, 560, 16], [860, 870, -1.5, 640, 17], [960, 870, -1.65, 600, 16]].forEach(a => INNER.grow(...a));
INNER.fill(420, 200, 300, 1000, 860, 26);

slide({ duration: 12, cover: 11.8, draw(t) {
  const yr = pace(t, 0, 1), v = valueAt(yr), done = yr >= 2026, [px, py] = at(yr, v);
  type(['Greediness over time'], 80, 96, 40); type(['Greediness level, every Christmas'], 80, 134, 24);
  const say = (s, y, size, color = INK, x = 1000) => { ctx.font = `500 ${size}px "Space Grotesk"`; type([s], x - ctx.measureText(s).width, y, size, { color }); };
  say(done ? String(FINAL) : v.toFixed(1), 96, 40); say(yr > 2025 ? '2026 (projected)' : String(floor(yr)), 134, 24);
  const labels = c => LEVELS.forEach(([lv, s]) => type([s], 146, Y(lv) - 13, 27, { color: c }));
  labels(INK);
  const top = mass(yr), solid = top.filter(p => p[0] <= X(2025) + 0.01), poly = [...solid, [X(min(yr, 2025)), Y(0)], [X(1990), Y(0)]];
  if (solid.length > 1) {
    key('hill'); path(poly); ctx.fillStyle = INK; ctx.fill(); rule(solid, 5, { amp: 0.9 });
    ctx.save(); path(poly); ctx.clip(); still('inner', () => INNER.draw({ pen: 0, thin: 0.75 })); labels(PAPER); ctx.restore();
  }
  LEVELS.forEach(([lv], i) => {                           // a threshold is a thin pencil rule until the line trips it
    const s = t - TRIPS[i], hit = s >= 0, next = done && lv === 75, y = Y(lv); key('lv' + lv);
    rule([[X(1990), y], [1004, y + 1]], hit ? 5.5 + 9 * exp(-s * 5) : next ? 5 + 2.5 * cos((t - T_END) * 5) : 2.2, { color: hit || next ? ORANGE : INK, amp: 1.2, ends: 0.7 });
    shape(oval(92, y, 25, 23), { fill: hit ? ORANGE : PAPER, line: 3.4, off: hit ? 2 : 0, amp: 1, step: 4 });
    ctx.font = '500 24px "Space Grotesk"'; type([String(lv)], 92 - ctx.measureText(String(lv)).width / 2, y + 8.5, 24);
  });
  if (yr > 2025) { const a = at(2025, LAST[1]), n = 6; for (let i = 0; i < n; i++) { const p = (i + 0.1) / n, q = min((i + 0.66) / n, yr - 2025); if (q > p) rule([[lerp(a[0], X(2026), p), lerp(a[1], Y(FINAL), p)], [lerp(a[0], X(2026), q), lerp(a[1], Y(FINAL), q)]], 6, { amp: 0.4, ends: 0.8 }); } }
  key('ground'); rule([[X(1990) - 4, Y(0)], [1004, Y(0) + 1]], 4.5);
  for (const y of [1990, 2000, 2010, 2020, 2026]) { ctx.font = '500 24px "Space Grotesk"'; type([String(y)], X(y) - ctx.measureText(String(y)).width / (y === 2026 ? 1.3 : 2), 902, 24); }
  if (t > T_END + 0.1) {
    key('tag'); shape([[742, 446], [962, 440], [966, 530], [738, 534]], { corners: true, fill: PAPER, line: 4, amp: 1.6 });
    line([[930, 442], [972, 400], [X(2026) - 3, py + 22]], 4, { color: PAPER }); type(['This year: 73'], 758, 484, 30, { max: 200 }); type(['(projected)'], 758, 514, 24);
  }
  key('pen'); shape(oval(px, py, 10 + 1.5 * sin(t * 9)), { fill: ORANGE, line: 3.4, off: 1.5, amp: 0.6, step: 3 });
  block(['Conversely, greediness', 'levels have soared.'], 54);
} });
