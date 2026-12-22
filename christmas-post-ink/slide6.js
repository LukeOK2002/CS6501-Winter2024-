// Slide 6: a child throws a torch; a straw Santa goes up; the others cheer, and one gets the marshmallows out.
const DUR = 11, G = EDGE, FX = 556, T_REL = 1.9, T_HIT = 2.75, T_HAT = 7.5;
const lit = t => ease(prog(t, T_HIT, 6.2));
// smoke: grows out of the fire and fills the sky
const HILL = x => 652 - 46 * cos((x - 150) / 127) - 14 * sin(x / 60), HILL2 = x => 790 - 40 * sin(x / 160 + 3.4);
const SMOKE = new Thicket(64, { gap: 16, keepOut: (x, y) => y > 700 - 0.55 * abs(x - FX) + 60 || (abs(x - FX) < 95 && y > 430) });
[[FX - 40, 440, -1.9, 700, 20], [FX + 30, 440, -1.25, 700, 20], [FX - 90, 520, -2.4, 620, 18], [FX + 96, 520, -0.75, 620, 18], [FX, 430, -1.55, 520, 18]].forEach(a => SMOKE.grow(...a));
SMOKE.fill(1400, 0, 0, 1080, 640); SMOKE.dots(10, 20, 20, 1060, 420, 20);
const STARS = Array.from({ length: 34 }, (_, i) => [20 + 1040 * hash(i, 1), 20 + 560 * hash(i, 2), 2.6 + 2.4 * hash(i, 3)]);

function straw(x, y, a, n, l, s) { for (let i = 0; i < n; i++) { const q = a + (i / (n - 1) - 0.5) * 1.1 + 0.2 * (hash(i, s) - 0.5), k = l * (0.7 + 0.5 * hash(i, s + 1)); line([[x, y], [x + k * 0.5 * cos(q) + 2, y + k * 0.5 * sin(q)], [x + k * cos(q), y + k * sin(q) + 4]], 4, { color: i % 3 ? INK : ORANGE, amp: 0.6 }); } }
function hatOn() {                                       // origin: middle of the brim
  key('hat'); shape([[-60, -4], [-44, -62], [0, -104], [52, -92], [92, -44], [104, 6], [88, 8], [66, -30], [58, -2]], { fill: ORANGE, line: 4.6, off: 3 });
  line([[18, -84], [44, -58], [58, -28]], 3.2); shape([[-68, -14], [0, -26], [68, -12], [66, 14], [0, 4], [-66, 14]], { fill: PAPER, line: 4.4 }); shape(oval(97, 18, 18, 16), { fill: PAPER, line: 4.4, step: 4 });
}
function effigy(t) {                                     // origin at the foot of the pole. sacking, straw and string, nothing more
  key('pole'); shape([[-9, 0], [-10, -560], [8, -562], [10, 0]], { corners: true }); shape([[-196, -408], [194, -416], [195, -398], [-195, -390]], { corners: true });
  key('straw'); straw(-196, -398, PI, 9, 46, 1); straw(196, -404, 0, 9, 46, 3); straw(-38, -168, 1.75, 9, 52, 5); straw(40, -168, 1.4, 9, 52, 7);
  key('arms'); for (const s of [-1, 1]) { limb([[s * 40, -404], [s * 110, -398], [s * 182, -402]], 58, { fill: INK, lw: 4, color: PAPER, taper: 0.1 }); shape([[s * 170, -436], [s * 194, -434], [s * 193, -370], [s * 169, -372]], { corners: true, fill: PAPER, line: 4.4 }); }
  for (const s of [-1, 1]) limb([[s * 34, -240], [s * 42, -200], [s * 39, -168]], 62, { fill: INK, lw: 4, color: PAPER, taper: 0.05 });
  key('coat'); shape([[-52, -440], [-84, -390], [-96, -310], [-88, -226], [0, -214], [92, -228], [98, -312], [82, -394], [50, -442]], { line: 4, color: PAPER });
  shape([[-94, -250], [0, -236], [96, -252], [94, -218], [0, -202], [-92, -218]], { fill: PAPER, line: 4.4 });
  shape([[-14, -430], [12, -430], [15, -236], [-13, -236]], { corners: true, fill: PAPER, line: 4 }); shape([[-97, -322], [98, -326], [98, -298], [-97, -294]], { corners: true, line: 3.4, color: PAPER }); shape([[-22, -334], [22, -335], [23, -288], [-21, -287]], { corners: true, fill: ORANGE, line: 4 });
  shape([[44, -386], [74, -382], [70, -352], [42, -356]], { corners: true, fill: PAPER, line: 3.4 }); for (const [a, b] of [[50, -392], [62, -390], [78, -372], [38, -368], [56, -348]]) rule([[a - 3, b - 4], [a + 3, b + 5]], 2.8);
  line([[-70, -300 + 84], [-60, -270], [-64, -340]], 3, { color: PAPER });
  key('neck'); straw(0, -432, 1.57, 11, 40, 9);
  key('sack'); shape([[-50, -468], [-60, -506], [-46, -552], [0, -566], [48, -552], [60, -506], [50, -466], [26, -440], [-24, -438]], { fill: PAPER, line: 4.8 });
  for (const x of [-24, 24]) { rule([[x - 11, -522], [x + 11, -502]], 5.4); rule([[x + 11, -523], [x - 10, -501]], 5.4); }                       // cross-stitch eyes
  shape([[-56, -496], [-66, -452], [-44, -404], [-14, -376], [4, -366], [24, -380], [50, -408], [68, -454], [57, -498], [30, -482], [0, -488], [-30, -482]], { fill: PAPER, line: 4.4 });   // beard of teased-out string
  for (const [x, l] of [[-48, 50], [-32, 78], [-16, 94], [2, 100], [18, 92], [34, 74], [50, 48]]) line([[x, -474], [x * 0.95 + 4, -474 + l * 0.5], [x * 0.7, -474 + l]], 2.6, { color: abs(x) === 16 || x === 34 ? ORANGE : INK, amp: 2 });
  line([[-24, -468], [-6, -461], [10, -462], [26, -470]], 4); for (const x of [-16, -4, 8, 19]) rule([[x, -474], [x + 1, -456]], 3); line([[2, -500], [6, -491], [-3, -489]], 3.4);
  for (const s of [0, 1]) straw(s ? 50 : -50, -452, s ? 0.7 : 2.4, 5, 30, 11 + s);
}
const HATFALL = (() => { const tr = []; let x = 0, y = -550, vx = 90, vy = -240, a = 0.06; for (let i = 0; i < 400; i++) { tr.push([x, y, a]); vy += 900 / 90; x += vx / 90; y += vy / 90; a += 2.2 / 90 * (y < -22 ? 1 : 0); if (y > -20) { y = -20; vy = abs(vy) > 90 ? -vy * 0.3 : 0; vx *= 0.7; } } return s => tr[clamp(floor(s * 90), 0, 399)]; })();

// ---------- children, from behind; origin at the feet, about 250 tall ----------
function torch(x, y, a, t) { put(x, y, a, 1, () => { key('torch'); shape([[-5, 24], [5, 24], [7, -62], [-7, -62]], { corners: true, line: 3, color: PAPER }); shape([[-11, -52], [11, -54], [12, -84], [-12, -82]], { line: 3.4, fill: PAPER }); blaze(0, -72, 48, 82, t, 'torchfire', { n: 2, lw: 3.6 }); }); }
function kid(name, { hat = ORANGE, coat = INK, scarf = PAPER, armL, armR, hop = 0, lean = 0, s = 1, plait = 0 }) {
  put(0, -hop, lean, s, () => {
    key(name); const c = coat === INK ? PAPER : INK;
    for (const k of [-1, 1]) { limb([[k * 20, -62], [k * 22, -34], [k * (22 + hop * 0.12), -12]], 28, { fill: PAPER, lw: 3.8 }); shapeBoot(k * 23, 0); }
    for (const [k, p] of [[-1, armL], [1, armR]]) { limb([[k * 38, -150], [lerp(k * 38, p[0], 0.5) + k * 9, lerp(-150, p[1], 0.5) + 10], p], 36, { fill: coat, lw: coat === INK ? 3 : 4, color: c, taper: 0.15 }); shape(oval(p[0], p[1], 17, 18), { fill: hat, line: 4, step: 4 }); }
    shape([[-38, -168], [-52, -130], [-64, -58], [0, -48], [64, -58], [52, -130], [38, -168], [0, -174]], { fill: coat, line: 4, color: c, off: coat === ORANGE ? 3 : 0 });
    line([[0, -150], [2, -100], [-1, -56]], 3, { color: c }); line([[-32, -98], [0, -94], [32, -98]], 3.4, { color: c });
    if (plait) for (const k of [-1, 1]) { limb([[k * 30, -196], [k * 40, -168], [k * 36, -132]], 16, { fill: INK, lw: 3, color: PAPER }); }
    shape([[-38, -238], [-44, -204], [-24, -178], [24, -178], [44, -204], [38, -238]], { line: 3, color: PAPER });                                              // hair
    shape([[-34, -188], [0, -180], [35, -188], [38, -164], [0, -154], [-37, -164]], { fill: scarf, line: 4, step: 4 }); shape([[12, -172], [32, -174], [40, -112], [20, -108]], { fill: scarf, line: 4, step: 4 }); for (const x of [24, 32]) line([[x, -112], [x + 2, -98]], 2.6);
    shape([[-48, -222], [-44, -262], [0, -290], [45, -262], [49, -222], [0, -212]], { fill: hat, line: 4.4, off: hat === ORANGE ? 2.5 : 0, step: 4 }); shape([[-52, -232], [0, -224], [52, -232], [51, -208], [0, -199], [-51, -208]], { fill: PAPER, line: 4, step: 4 });
    for (const x of [-34, -17, 0, 17, 34]) line([[x, -224 + abs(x) * -0.1], [x + 1, -205]], 2.6); line([[-26, -240], [-14, -272]], 2.8); line([[4, -236], [4, -278]], 2.8); line([[28, -240], [20, -268]], 2.8);
    shape(oval(0, -300, 18, 17), { fill: PAPER, line: 4, step: 4 }); for (const a of [0.4, 1.7, 2.9, 4.2, 5.4]) line([[5 * cos(a), -300 + 5 * sin(a)], [15 * cos(a), -300 + 14 * sin(a)]], 2.4);
  });
}
const shapeBoot = (x, y) => shape([[x - 17, y - 26], [x + 16, y - 26], [x + 21, y - 6], [x + 17, y + 1], [x - 18, y + 1], [x - 21, y - 6]], { step: 4, amp: 0.7, line: 2.6, color: PAPER });
const mix = (a, b, p) => [lerp(a[0], b[0], p), lerp(a[1], b[1], p)];
const POSES = [[0, [92, -196], -0.05], [0.9, [92, -196], -0.05], [1.55, [-8, -330], -0.16], [T_REL, [104, -258], 0.14], [2.3, [84, -130], 0.12], [3, [62, -84], 0]];
function pose(t) { const i = POSES.findIndex(p => p[0] > t); if (i <= 0) return i ? POSES[POSES.length - 1].slice(1) : POSES[0].slice(1); const a = POSES[i - 1], b = POSES[i], p = ease((t - a[0]) / (b[0] - a[0])); return [mix(a[1], b[1], p), lerp(a[2], b[2], p)]; }
const TX0 = 170, cheer = (t, t0, ph) => ease(prog(t, t0, t0 + 0.4)) * (0.5 + 0.5 * abs(sin((t - t0) * 6.2 + ph)));
const DIST = [[62, 5.2, 0.22], [250, 6.8, 0.17], [880, 6, 0.19], [1026, 7.8, 0.22]];

slide({ duration: DUR, cover: 9.6, draw(t) {
  still('stars', () => STARS.forEach(([x, y, r], i) => { SID = 100 + i * 5; dot(x, y, r); }));
  const g = 1150 * prog(t, T_HIT + 0.3, 8.6); if (g > 1149) still('smoke', () => SMOKE.draw()); else if (g > 0) SMOKE.draw({ grown: g });
  still('hills', () => {
    for (const [f, n] of [[HILL, 'h1'], [HILL2, 'h2']]) { key(n); const top = Array.from({ length: 14 }, (_, i) => [i * 86 - 10, f(i * 86)]); path([...curve(top), [W, G], [0, G]]); ctx.fillStyle = PAPER; ctx.fill(); line(top, 4); for (let i = 1; i < 7; i++) line(top.map(([x, y], k) => [x, y + i * (n === 'h1' ? 15 : 17) + 5 * noise(k * 0.8 + i, 7)]).slice(i % 3, 13 - i % 2 * 3), 2); }
  });
  DIST.forEach(([x, t0, s], i) => put(x, HILL(x) + 5, 0, s, () => {                  // more of them, on other hills
    key('far' + i); const b = back(prog(t, t0, t0 + 0.7)); if (b > 0) blaze(0, 20, 330, 700 * b, t + i, 'farfire' + i, { n: 3, lw: 14 });
    rule([[0, 10], [0, -520]], 26); rule([[-150, -350], [150, -356]], 26); shape([[-70, -400], [-90, -200], [90, -200], [70, -400]], { line: 12, color: PAPER }); shape(oval(0, -450, 52, 56), { fill: PAPER, line: 14 }); shape([[-60, -480], [0, -600], [90, -540], [60, -480]], { fill: ORANGE, line: 14 });
  }));
  // the bonfire
  const f = lit(t), start = back(prog(t, T_HIT, T_HIT + 0.5));
  put(FX, G, 0.012 * sin(t * 3) * f, 1, () => {
    if (f > 0.02) { blaze(0, 4, 150 + 270 * f, 120 + 690 * f, t, 'back', { n: 5 }); blaze(-6, 4, 70 + 200 * f, 430 * f ** 1.5, t * 1.15, 'pale', { n: 4, fill: PAPER, lw: 3 }); }
    halo(() => effigy(t), 3.5);
    if (t < T_HAT) put(0, -550, 0.06 + 0.02 * sin(t * 4), 1, hatOn);
    key('logs'); for (const [x0, y0, x1, y1] of [[-150, -12, 40, -52], [150, -12, -50, -56], [-110, -44, 30, -92], [120, -40, -20, -100], [-60, -14, 90, -26]]) { limb([[x0, y0], [x1, y1]], 30, { fill: INK, lw: 3.4, color: PAPER, taper: 0.1 }); shape(oval(x0, y0, 13, 16), { fill: PAPER, line: 3.4, step: 3 }); dot(x0, y0, 4); }
    if (start > 0.03) [[-120, 90, 110], [-46, 110, 175], [40, 104, 150], [112, 92, 120]].forEach(([x, w, h], i) => { const p = back(prog(t, T_HIT + [0.25, 0, 0.35, 0.6][i], T_HIT + 0.9 + 0.2 * i)); blaze(x, 4, w * (1 + 0.25 * f), h * p * (1 + 0.45 * f), t, 'front' + i, { n: 2, lw: 3.8 }); });
    if (f > 0.55) for (const s of [-1, 1]) blaze(s * 142, -398, 118, 215 * ease(prog(f, 0.55, 1)), t, 'sleeve' + s, { n: 3, lw: 3.6 });
    if (t >= T_HAT) { const [x, y, a] = HATFALL(t - T_HAT); put(x + 60 * ease(prog(t, T_HAT, T_HAT + 0.8)), y, a, 1, hatOn); }
    if (f > 0.2) for (let i = 0; i < 26; i++) { const q = (hash(i, 3) + t * (0.24 + 0.2 * hash(i, 2))) % 1; SID = 3000 + i; const sx = 520 * (hash(i, 1) - 0.5) + 40 * sin(q * 8 + i); if (abs(sx) < 125 && q < 0.7) continue; dot(sx, -250 - 620 * q, (3.4 + 3 * hash(i, 4)) * (1 - 0.6 * q), i % 2 ? INK : ORANGE); }
  });
  // children
  const [hand, lean] = pose(t), c1 = cheer(t, 3.1, 0), up = p => [[-lerp(58, 74, p), lerp(-84, -262, p)], [lerp(58, 74, p), lerp(-84, -262, p)]];
  const a0 = t < 3.1 ? hand : mix([62, -84], [74, -262], ease(prog(t, 3.1, 3.5)));
  put(TX0, G, 0, 1, () => halo(() => kid('thrower', { hat: ORANGE, scarf: PAPER, armL: mix([-60, -86], [-74, -258], ease(prog(t, 3.1, 3.5))), armR: a0, lean, hop: 26 * c1 }), 4));
  if (t < T_REL) { const c = cos(lean), s = sin(lean); torch(TX0 + hand[0] * c - hand[1] * s, G + hand[0] * s + hand[1] * c, lerp(0.1, t > 0.9 ? -0.7 + 1.5 * prog(t, 1.55, T_REL) : 0.1, ease(prog(t, 0.9, 1.3))), t); }
  else if (t < T_HIT) { const p = prog(t, T_REL, T_HIT), x = lerp(TX0 + 138, FX - 70, p), y = lerp(G - 240, G - 60, p) - 330 * p * (1 - p) * 1.6; torch(x, y, 0.8 + 6.6 * p, t); }
  const k2 = cheer(t, 3.3, 1.3), u2 = up(ease(prog(t, 3.3, 3.7))); put(318, G + 2, 0, 0.8, () => halo(() => kid('small', { hat: PAPER, coat: ORANGE, scarf: INK, armL: u2[0], armR: u2[1], hop: 34 * k2, plait: 1 }), 4));
  const k3 = cheer(t, 3.2, 2.2), u3 = up(ease(prog(t, 3.2, 3.6))); put(990, G + 1, 0, 0.88, () => halo(() => kid('third', { hat: ORANGE, scarf: PAPER, armL: u3[0], armR: u3[1], hop: 28 * k3 }), 4));
  const m = ease(prog(t, 4.9, 5.6)), sway = 0.03 * sin(t * 2.2) * m; put(842, G, 0, 0.98, () => {
    halo(() => kid('toaster', { hat: PAPER, coat: ORANGE, scarf: INK, armL: mix([-58, -86], [-92, -176], m), armR: [58, -84], plait: 0 }), 4);
    if (m > 0) { const h = [-92, -178], tip = [h[0] - 135 * m * cos(0.42 + sway), h[1] - 135 * m * sin(0.42 + sway)]; key('stick'); halo(() => { rule([[h[0] + 24, h[1] + 12], tip], 7); shape([[tip[0] - 20, tip[1] - 20], [tip[0] + 17, tip[1] - 21], [tip[0] + 19, tip[1] + 16], [tip[0] - 18, tip[1] + 18]], { fill: PAPER, line: 4.4, step: 4 }); shape(oval(h[0], h[1], 17, 18), { fill: PAPER, line: 4, step: 4 }); }, 3); }
  });
  block(['There have even been', 'reports of children burning', 'effigies of Santa.'], 46);
} });
