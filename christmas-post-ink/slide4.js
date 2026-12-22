// Slide 4: jolliness as a black hillside that wears away. Same numbers as the red version.
const rnd = (s => () => (s = s * 16807 % 2147483647) / 2147483647)(7);
const LIMIT = 15, FINAL = 17, STEPS = 20;               // STEPS = wiggles per year
const ANCHORS = [[1990, 86], [1991, 90], [1992, 87], [1994, 79], [1996, 71], [1998, 64], [2000, 58.5], [2001, 57], [2002, 57.5], [2003, 57],
  [2004, 60], [2005, 65], [2006, 63], [2007, 61], [2008, 57], [2009, 45], [2010, 38], [2012, 33], [2014, 31], [2016, 27.5], [2018, 25],
  [2019, 22.5], [2020, 19], [2021, 22.5], [2022, 26], [2023, 27.5], [2024, 25.5], [2025, 21.5], [2026, FINAL]];
const X = yr => 128 + (yr - 1990) / 36 * 872, Y = fu => 862 - fu * 6.3;

const DATA = [];
{
  let n = 0;
  for (let i = 0; i <= 35 * STEPS; i++) {
    const yr = 1990 + i / STEPS, k = ANCHORS.findIndex(a => a[0] > yr), [a, p] = ANCHORS[k - 1], [b, q] = ANCHORS[k];
    const base = p + (q - p) * (yr - a) / (b - a);
    n = 0.78 * n + (rnd() - 0.5) * 3.6;
    const calm = min(1, abs(yr - 2020) / 0.5, (2025.1 - yr) * 2);   // settle on the 2020 low and the last reading
    DATA.push([yr, max(19, base + n * calm * (0.45 + base / 110))]);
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
  const f = (yr - 1990) * STEPS, i = floor(f);
  return DATA[i][1] + (DATA[i + 1][1] - DATA[i][1]) * (f - i);
}
const at = (yr, v) => [X(yr), Y(v)];
function mass(yr) {                                      // everything under the line so far, as one black shape
  const pts = DATA.filter(d => d[0] < min(yr, 2025)).map(d => at(...d)); pts.push(yr <= 2025 ? at(yr, valueAt(yr)) : at(2025, LAST[1])); if (yr > 2025) pts.push(at(yr, valueAt(yr)));
  return pts;
}

// winter branches: paper-coloured inside the black, outlined in the sky the line has left behind
const INNER = new Thicket(61, { gap: 17, keepOut: (x, y) => y < 215 || x < 134 || (y > Y(LIMIT) - 48 && x < 700) });
[[150, 760, -1.2, 520, 15], [260, 760, -1.75, 560, 15], [350, 750, -1.3, 460, 14], [460, 745, -1.6, 380, 13], [560, 745, -1.2, 260, 11], [640, 745, -1.75, 260, 11], [745, 860, -1.3, 240, 11], [860, 860, -1.7, 200, 10]].forEach(a => INNER.grow(...a));
INNER.fill(260, 140, 240, 760, 750, 26);
const clear4 = (x, y) => { const yr = clamp(1990 + (x - 128) / 872 * 36, 1990, 2026); return y > Y(valueAt(yr)) - 26 || y < 172 || (x > 700 && y > 548); };
const SKY = new Thicket(63, { gap: 16, keepOut: clear4 });
[[1100, 250, 2.9, 620, 18], [1100, 420, 3.3, 520, 17], [1100, 520, 3.2, 420, 15], [1100, 190, 3.05, 460, 14]].forEach(a => SKY.grow(...a));
SKY.fill(420, 380, 180, 1080, 560); SKY.dots(9, 500, 190, 1060, 540, 20);

slide({ duration: 11.5, cover: 11, draw(t) {
  const yr = penYear(t), fu = valueAt(yr), done = yr >= 2026, [px, py] = at(yr, fu);
  const grown = 1500 * ease(prog(t, 2.6, 7)); if (grown >= 1499) still('sky', () => SKY.draw()); else SKY.draw({ grown });
  type(['Jolliness over time'], 80, 96, 40); type(['Arbitrary festive units (FU), every Christmas'], 80, 134, 24);
  const say = (s, y, size) => { ctx.font = `500 ${size}px "Space Grotesk"`; type([s], 1000 - ctx.measureText(s).width, y, size); };
  say(`${done ? FINAL : fu.toFixed(1)} FU`, 96, 40); say(yr > 2025 ? '2026 (projected)' : String(floor(yr)), 134, 24);
  key('axis'); for (const v of [25, 50, 75, 100]) { rule([at(1990, v), [1000, Y(v)]], 1.6, { amp: 1 }); }
  const label = c => type(['Threshold: 15 FU'], 146, Y(LIMIT) - 14, 26, { color: c }), more = c => type(['Once the line goes below this level, it will cease', 'to feel like Christmas entirely.'], 146, Y(LIMIT) + 34, 26, { color: c, lead: 1.25 });
  label(INK);
  const top = mass(yr); if (top.length > 1) {
    key('hill'); const solid = top.filter(p => p[0] <= X(2025) + 0.01), poly = [...solid, [X(min(yr, 2025)), Y(0)], [X(1990), Y(0)]];
    path(poly); ctx.fillStyle = INK; ctx.fill(); rule(solid, 5, { amp: 0.9 });
    ctx.save(); path(poly); ctx.clip(); still('inner', () => INNER.draw({ pen: 0, thin: 0.75 })); label(PAPER); if (t > 5.6) more(PAPER); ctx.restore();
    if (yr > 2025) { const a = at(2025, LAST[1]), n = 6; for (let i = 0; i < n; i++) { const p = (i + 0.1) / n, q = min((i + 0.66) / n, yr - 2025); if (q > p) rule([[lerp(a[0], X(2026), p), lerp(a[1], Y(FINAL), p)], [lerp(a[0], X(2026), q), lerp(a[1], Y(FINAL), q)]], 6, { amp: 0.4, ends: 0.8 }); } }
  }
  key('limit'); rule([[X(1990), Y(LIMIT)], [1004, Y(LIMIT)]], done ? 6 + 2.5 * cos((t - 7.1) * 5) : 6, { color: ORANGE, ends: 0.7 });
  key('ground'); rule([[X(1990) - 4, Y(0)], [1004, Y(0) + 1]], 4.5);
  for (const v of [0, 25, 50, 75, 100]) { ctx.font = '500 24px "Space Grotesk"'; type([String(v)], 114 - ctx.measureText(String(v)).width, Y(v) + 8, 24); }
  for (const v of [1990, 2000, 2010, 2020, 2026]) { ctx.font = '500 24px "Space Grotesk"'; type([String(v)], X(v) - ctx.measureText(String(v)).width / (v === 2026 ? 1.3 : 2), 902, 24); }
  if (t > 7.2) { key('note'); line([[X(2026) - 4, 640], [X(2026) + 5, 690], [X(2026), py - 20]], 3.4); say('This year: 17 FU', 598, 32); say('(projected)', 630, 24); }
  key('pen'); shape(oval(px, py, 10 + 1.5 * sin(t * 9)), { fill: ORANGE, line: 3.4, off: 1.5, amp: 0.6, step: 3 });
  block(['As a result, researchers', 'have estimated that this is', 'the last Christmas that will', 'feel truly festive.'], 47, ['Source:', 'Claus Institute']);
} });
