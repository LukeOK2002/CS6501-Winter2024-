// People, drawn front, side and back. Origin at the feet; grown-ups are about 540 tall.
const sc = (pts, r) => pts.map(([x, y]) => [x * r, y * r]);
const limb = (pts, w, { fill = PAPER, lw = 4, taper = 0.2, color = INK } = {}) => {
  const p = shaky(curve(pts, false, 5), 1), o = ribbon(p, (i, u) => w / 2 * (1 - taper * u)); path(o); ctx.fillStyle = fill; ctx.fill(); if (lw) pen([...o, ...o.slice(0, 3)], lw, { raw: true, color });
};
// ---------- heads, r = half the height of the face ----------
function hairlines(list, r, color) { for (const l of list) line(sc(l, r), max(2, r * 0.055), { color, amp: 0.7, lift: 8 }); }
function headFront(r, { hair = 'short', sad = 0, bags = 0, crown = 0, look = 0, stubble = 0, smile = 0, lids = 0 } = {}) {
  if (hair === 'long') shape(sc([[-0.7, -0.9], [-1.08, -0.2], [-1.12, 0.7], [-0.95, 1.35], [-0.4, 1.2], [0.45, 1.22], [1, 1.3], [1.1, 0.6], [1.05, -0.2], [0.7, -0.95], [0, -1.2]], r), { step: 4 });
  for (const s of [-1, 1]) if (hair !== 'long') shape(sc([[s * 0.78, -0.18], [s * 0.98, -0.2], [s * 0.96, 0.14], [s * 0.78, 0.26]], r), { fill: PAPER, line: 3.2, step: 3, amp: 0.6 });
  shape(sc([[-0.76, -0.5], [-0.79, 0.1], [-0.66, 0.62], [-0.3, 0.98], [0.04, 1.04], [0.36, 0.96], [0.68, 0.6], [0.8, 0.1], [0.75, -0.5], [0, -1]], r), { fill: PAPER, line: 3.8, step: 4, amp: 1 });
  const G1 = hair === 'grey';
  if (G1) { shape(sc([[-0.84, 0.1], [-0.96, -0.5], [-0.62, -1.08], [0.05, -1.24], [0.68, -1.05], [0.95, -0.45], [0.84, 0.08], [0.7, -0.26], [0.5, -0.5], [0.34, -0.38], [0.1, -0.6], [-0.12, -0.4], [-0.4, -0.58], [-0.68, -0.24]], r), { fill: PAPER, line: 3.6, step: 4 }); hairlines([[[-0.55, -0.5], [-0.62, -0.75], [-0.45, -1.02]], [[-0.25, -0.62], [-0.28, -0.88], [-0.08, -1.12]], [[0.08, -0.66], [0.12, -0.9], [0.32, -1.08]], [[0.42, -0.62], [0.55, -0.8], [0.68, -0.92]], [[-0.8, -0.2], [-0.84, -0.45], [-0.76, -0.7]], [[0.78, -0.2], [0.86, -0.42], [0.8, -0.66]]], r); }
  if (hair === 'short') { shape(sc([[-0.82, 0.12], [-0.95, -0.42], [-0.72, -1.02], [-0.1, -1.26], [0.56, -1.14], [0.93, -0.6], [0.83, 0.1], [0.7, -0.32], [0.46, -0.58], [0.1, -0.5], [-0.32, -0.66], [-0.66, -0.4]], r), { step: 4 }); hairlines([[[-0.42, -0.72], [-0.38, -0.92], [-0.16, -1.08]], [[0.16, -0.62], [0.28, -0.84], [0.46, -0.94]]], r, PAPER); }
  if (hair === 'long' || hair === 'fringe') { shape(sc([[-0.8, 0], [-0.94, -0.5], [-0.6, -1.08], [0.05, -1.22], [0.66, -1.02], [0.94, -0.45], [0.8, 0], [0.66, -0.34], [0.2, -0.56], [-0.28, -0.42], [-0.66, -0.28]], r), { step: 4 }); hairlines([[[-0.2, -0.5], [-0.02, -0.8], [0.02, -1.1]], [[0.36, -0.52], [0.42, -0.76], [0.3, -1]]], r, PAPER); }
  if (hair === 'bunches') { for (const s of [-1, 1]) { shape(sc([[s * 0.8, -0.3], [s * 1.25, -0.42], [s * 1.52, 0.1], [s * 1.34, 0.66], [s * 1.08, 0.34], [s * 0.9, 0.02]], r), { step: 4 }); shape(oval(s * 0.88 * r, -0.2 * r, 0.13 * r, 0.12 * r), { fill: ORANGE, line: 3, step: 2, amp: 0.4 }); } shape(sc([[-0.8, 0], [-0.92, -0.5], [-0.55, -1.08], [0, -1.18], [0.6, -1.04], [0.92, -0.45], [0.8, 0], [0.6, -0.36], [0, -0.44], [-0.6, -0.34]], r), { step: 4 }); }
  for (const s of [-1, 1]) {
    dot((s * 0.32 + look * 0.09) * r, 0.03 * r, max(2.4, r * 0.075));
    if (lids) line(sc([[s * 0.18, -0.06], [s * 0.32, -0.1 + 0.03 * lids], [s * 0.48, -0.02]], r), max(2.2, r * 0.06), { amp: 0.4, lift: 6 });
    line(sc([[s * 0.15, -0.26 - 0.1 * sad], [s * 0.33, -0.3 - 0.01 * sad], [s * 0.52, -0.22 + 0.07 * sad]], r), max(3, r * 0.09), { amp: 0.4, lift: 6 });
    if (bags) line(sc([[s * 0.18, 0.16], [s * 0.33, 0.24], [s * 0.48, 0.15]], r), max(2, r * 0.05), { amp: 0.4, lift: 6 });
  }
  line(sc([[0.02 + look * 0.05, -0.04], [0.1 + look * 0.1, 0.3], [-0.05 + look * 0.05, 0.34]], r), max(2.4, r * 0.065), { amp: 0.5, lift: 6 });
  if (smile > 0.8) shape(sc([[-0.3, 0.52], [0, 0.58], [0.32, 0.5], [0.2, 0.74], [-0.02, 0.8], [-0.2, 0.72]], r), { step: 3, amp: 0.4 });
  else line(sc([[-0.24, 0.62 - 0.07 * smile], [0.02, 0.6 + 0.09 * smile], [0.27, 0.61 - 0.07 * smile]], r), max(2.6, r * 0.07), { amp: 0.5, lift: 6 });
  if (stubble) for (let i = 0; i < 16; i++) { const a = 0.25 + 2.65 * hash(i, 4), q = 0.72 + 0.2 * hash(i, 5); rule(sc([[q * 0.8 * cos(a), q * sin(a)], [q * 0.8 * cos(a) + 0.01, q * sin(a) + 0.06]], r), 1.8, { amp: 0.2, lift: 2 }); }
  if (crown) shape(sc([[-0.92, -0.52], [-1.02, -1.3], [-0.66, -1.06], [-0.42, -1.6], [-0.14, -1.1], [0.14, -1.66], [0.4, -1.08], [0.76, -1.5], [0.94, -0.56], [0.3, -0.72], [-0.36, -0.7]], r), { corners: true, fill: crown === 2 ? PAPER : ORANGE, line: 3.8, off: 2, step: 4, amp: 1 });
}
function headSide(r, { hair = 'short', sad = 0, bags = 0, stubble = 0 } = {}) {              // looking right
  shape(sc([[0.5, -0.62], [0.6, -0.3], [0.59, -0.12], [0.84, 0.16], [0.8, 0.26], [0.61, 0.28], [0.68, 0.42], [0.62, 0.5], [0.66, 0.6], [0.6, 0.84], [0.4, 0.98], [0.02, 0.84], [-0.3, 0.6], [-0.78, 0.2], [-0.86, -0.4], [-0.5, -0.96], [0.1, -1.04]], r), { fill: PAPER, line: 3.8, step: 3, amp: 0.7 });
  const H = sc([[0.52, -0.6], [0.3, -0.52], [0.08, -0.4], [0.06, -0.08], [-0.12, -0.1], [-0.2, 0.2], [-0.44, 0.56], [-0.78, 0.42], [-0.98, -0.1], [-0.92, -0.72], [-0.5, -1.14], [0.1, -1.24], [0.5, -1]], r);
  if (hair === 'grey') { shape(H, { fill: PAPER, line: 3.6, step: 3 }); hairlines([[[0.3, -0.66], [0, -0.84], [-0.3, -0.9]], [[0, -0.5], [-0.3, -0.6], [-0.6, -0.5]], [[-0.14, -0.3], [-0.45, -0.3], [-0.72, -0.1]], [[-0.3, 0], [-0.52, 0.06], [-0.66, 0.26]]], r); }
  else { shape(H, { step: 3 }); hairlines([[[0.24, -0.72], [-0.1, -0.86], [-0.42, -0.8]], [[-0.18, -0.4], [-0.46, -0.38], [-0.68, -0.14]]], r, PAPER); }
  shape(sc([[-0.1, -0.14], [0.08, -0.14], [0.06, 0.12], [-0.08, 0.2]], r), { fill: PAPER, line: 3, step: 2, amp: 0.4 });
  dot(0.42 * r, 0, max(2.4, r * 0.075)); line(sc([[0.3, -0.24 + 0.05 * sad], [0.45, -0.3], [0.58, -0.28 - 0.08 * sad]], r), max(3, r * 0.09), { amp: 0.3, lift: 5 });
  if (bags) line(sc([[0.3, 0.14], [0.42, 0.2], [0.54, 0.13]], r), max(2, r * 0.05), { amp: 0.3, lift: 5 });
  line(sc([[0.64, 0.5], [0.5, 0.49], [0.38, 0.49 + 0.07 * sad]], r), max(2.4, r * 0.065), { amp: 0.3, lift: 5 });
  if (stubble) for (let i = 0; i < 10; i++) rule(sc([[0.12 + 0.45 * hash(i, 1), 0.62 + 0.26 * hash(i, 2)], [0.12 + 0.45 * hash(i, 1), 0.68 + 0.26 * hash(i, 2)]], r), 1.8, { amp: 0.2, lift: 2 });
}
function headBack(r, { hair = 'short' } = {}) {
  for (const s of [-1, 1]) shape(sc([[s * 0.72, -0.18], [s * 0.96, -0.2], [s * 0.93, 0.14], [s * 0.74, 0.26]], r), { fill: PAPER, line: 3.2, step: 3, amp: 0.6 });
  shape(sc([[-0.5, 0.5], [-0.46, 1.1], [0.46, 1.1], [0.5, 0.5]], r), { fill: PAPER, line: 3.4, step: 4 });
  const H = sc([[-0.84, 0], [-0.9, -0.55], [-0.55, -1.1], [0.05, -1.22], [0.62, -1.06], [0.92, -0.5], [0.84, 0.04], [0.6, 0.6], [0.2, 0.74], [-0.2, 0.7], [-0.62, 0.62]], r), L = [[[-0.5, 0.4], [-0.62, -0.1], [-0.4, -0.7]], [[-0.16, 0.56], [-0.2, 0], [-0.06, -0.8]], [[0.2, 0.58], [0.26, 0], [0.18, -0.7]], [[0.54, 0.4], [0.62, -0.1], [0.46, -0.7]]];
  if (hair === 'grey') { shape(H, { fill: PAPER, line: 3.6, step: 4 }); hairlines(L, r); } else { shape(H, { step: 4 }); hairlines(L.slice(1, 3), r, PAPER); }
}
// ---------- men in winter coats ----------
const shoe = (x, y, s = 1) => shape([[x - 17 * s, y - 26], [x + 13 * s, y - 27], [x + 22 * s, y - 15], [x + 46 * s, y - 10], [x + 50 * s, y], [x - 18 * s, y + 1]], { step: 4, amp: 0.8 });
const shoeFront = (x, y) => shape([[x - 19, y - 26], [x + 18, y - 26], [x + 26, y - 6], [x + 20, y + 1], [x - 21, y + 1], [x - 26, y - 6]], { step: 4, amp: 0.8 });
function scarf(o) { if (o.scarf) shape([[-40, -452], [0, -440], [40, -454], [46, -428], [4, -414], [-46, -426]], { fill: o.scarf, line: 4, off: 2, step: 5 }); }
function manFront(o = {}, breathe = 0) {
  ctx.save(); ctx.scale(0.84, 1);
  for (const s of [-1, 1]) { limb([[s * 30, -200], [s * 33, -110], [s * 34, -20]], 46); shoeFront(s * 36, 0); }
  for (const s of [-1, 1]) line([[s * 34, -150], [s * 37, -90], [s * 35, -36]], 2.4);
  shape([[-60, 520 - 940], [-20, -436], [20, -436], [60, -420]], { fill: PAPER, line: 4 });
  for (const s of [-1, 1]) { shape(oval(s * 103, -206, 15, 20), { fill: PAPER, line: 3.6, step: 4 }); limb([[s * 66, -384], [s * 94, -318], [s * 103, -224]], 44, { fill: INK, lw: 0, taper: 0.12 }); }
  shape([[-52, -432 - breathe], [-86, -408 - breathe], [-90, -300], [-94, -160], [0, -152], [92, -160], [90, -300], [86, -408 - breathe], [54, -432 - breathe], [0, -424]], { amp: 2 });
  for (const s of [-1, 1]) line([[s * 79, -378], [s * 77, -300], [s * 81, -196]], 3.4, { color: PAPER });       // where the sleeve meets the coat
  line([[4, -412], [2, -290], [5, -158]], 3.6, { color: PAPER }); for (const y of [-372, -318, -264]) dot(-13, y, 5, PAPER);
  line([[-62, -262], [-34, -256]], 3.6, { color: PAPER }); line([[38, -256], [64, -262]], 3.6, { color: PAPER });
  line([[-28, -424], [-30, -392], [2, -372]], 3.6, { color: PAPER }); line([[30, -424], [34, -392], [6, -372]], 3.6, { color: PAPER });
  scarf(o); if (o.scarf) { shape([[8, -432], [32, -436], [40, -340], [16, -336]], { fill: o.scarf, line: 4, off: 2, step: 5 }); for (const x of [20, 28, 36]) line([[x, -340], [x + 2, -324]], 3); }
  ctx.restore(); put(0, -486 - breathe, 0, 1, () => headFront(46, o));
}
function manSide(o = {}, ph = 0, stride = 1) {            // walking right; ph runs 0..1 over two steps
  const bob = -5 * abs(cos(ph * 2 * PI)) * stride, leg = q => {
    const a = sin(q * 2 * PI) * 0.42 * stride, lift = max(0, cos(q * 2 * PI)) * 30 * stride, hip = [0, -215 + bob], foot = [230 * sin(a) * 0.95, -lift - 12], knee = [(hip[0] + foot[0]) / 2 + 14 + lift * 0.6, (hip[1] + foot[1]) / 2 - lift * 0.3];
    limb([hip, knee, foot], 46); put(foot[0], foot[1] + 12, lift / 90, 1, () => shoe(0, 0));
  };
  key(o.name + 'legB'); leg(ph + 0.5); key(o.name + 'legA'); leg(ph); key(o.name + 'body');
  ctx.save(); ctx.translate(0, bob); const sw = 0.3 * sin((ph + 0.5) * 2 * PI) * stride;
  shape([[-22, -434], [-52, -404], [-62, -300], [-68 - 12 * abs(sw), -158], [0, -150], [62 + 12 * abs(sw), -160], [54, -300], [46, -396], [26, -434]], { amp: 2 });
  line([[48, -372], [52, -270], [58, -168]], 3.4, { color: PAPER });
  if (!o.scarf) { shape([[-20, -470], [22, -462], [26, -424], [-24, -426]], { fill: PAPER, line: 3.6, step: 4 }); shape([[-34, -446], [-8, -440], [30, -428], [34, -404], [-10, -412], [-40, -416]], { step: 4, line: 3, color: PAPER }); }
  scarf(o); put(10, -486, 0.05, 1, () => headSide(46, o));
  put(-4, -396, -sw, 1, () => { shape(oval(16, 194, 15, 19), { fill: PAPER, line: 3.6, step: 4 }); limb([[0, 0], [-4, 90], [14, 180]], 46, { fill: INK, lw: 3.4, color: PAPER, taper: 0.12 }); });
  ctx.restore();
}
function manBack(o = {}, ph = 0, stride = 1) {            // walking away, arms by the sides
  const q = sin(ph * 2 * PI) * stride, rock = 4 * q; ctx.save(); ctx.scale(0.84, 1);
  for (const s of [-1, 1]) { const up = max(0, s * q) * 22; limb([[s * 30, -205], [s * 33, -112 - up * 0.6], [s * 33, -20 - up]], 46); shoeFront(s * 35, -up); }
  ctx.translate(rock, -2 * abs(q));
  for (const s of [-1, 1]) { shape(oval(s * 102, -206, 14, 19), { fill: PAPER, line: 3.6, step: 4 }); limb([[s * 64, -384], [s * 93, -318], [s * 102, -224]], 44, { fill: INK, lw: 0, taper: 0.12 }); }
  put(0, -486, 0, [1.19, 1], () => headBack(46, o));
  shape([[-50, -434], [-85, -408], [-90, -300], [-94, -160], [0, -152], [92, -160], [90, -300], [85, -408], [52, -434], [0, -426]], { amp: 2 });
  for (const s of [-1, 1]) line([[s * 78, -378], [s * 76, -300], [s * 80, -196]], 3.4, { color: PAPER });
  line([[2, -404], [0, -290], [3, -230]], 3.2, { color: PAPER }); line([[-1, -232], [3, -156]], 5, { color: PAPER }); line([[-46, -290], [0, -284], [46, -290]], 4, { color: PAPER });
  scarf(o); ctx.restore();
}
// ---------- family, sitting; origin at the seat ----------
function sitter(o, w, h, r, fill, legs) {
  key(o.name); const kid = r < 42, dark = fill === INK, sl = { fill, lw: 4 };
  for (const s of [-1, 1]) { limb([[s * w * 0.24, -16], [s * w * 0.27, 14], [s * w * 0.25, legs - 14]], w * 0.24, { fill: legs > 0 && dark ? PAPER : INK, lw: 4 }); shoeFront(s * w * 0.27, legs); }
  shape([[-w * 0.36, -h], [-w * 0.5, -h * 0.82], [-w * 0.52, -h * 0.3], [-w * 0.5, 8], [0, 14], [w * 0.5, 8], [w * 0.52, -h * 0.3], [w * 0.5, -h * 0.82], [w * 0.36, -h], [0, -h - 8]], { fill, line: 4.6, off: fill === ORANGE ? 3 : 0, color: dark ? PAPER : INK });
  const c = dark ? PAPER : INK;
  if (o.knit) for (let i = 0; i < 3; i++) line(Array.from({ length: 9 }, (_, j) => [-w * 0.44 + j * w * 0.11, -h * (0.74 - i * 0.16) + (j % 2 ? 5 : -5)]), 3.2, { color: c, amp: 1 });
  shape(oval(-6, -h * 0.2, 13, 11), { fill: PAPER, line: 3.4, step: 3 }); shape(oval(9, -h * 0.18, 13, 11), { fill: PAPER, line: 3.4, step: 3 });
  for (const s of [-1, 1]) limb([[s * w * 0.42, -h * 0.84], [s * w * 0.5, -h * 0.42], [s * 14, -h * 0.2]], w * 0.19, { ...sl, color: c, taper: 0.25 });
  put(0, -h - r * 0.84, o.tilt || 0, 1, () => headFront(r, o));
}
// ---------- dog, sitting, looking right ----------
function dog(t) {
  key('dog'); const wag = 0.25 * sin(t * 11);
  put(-52, -14, wag, 1, () => limb([[0, 0], [-36, 2], [-62, -20], [-70, -44]], 17, { fill: INK, lw: 0, taper: 0.5 }));
  shape([[-62, 0], [-70, -46], [-44, -98], [-6, -150], [22, -176], [44, -150], [46, -96], [44, -40], [66, -8], [60, 1], [24, 1], [14, -26], [-4, -12], [6, 1]], { amp: 1.6 });
  shape([[-2, -178], [-6, -214], [20, -240], [50, -236], [66, -218], [102, -208], [108, -194], [92, -180], [58, -174], [36, -158], [10, -160]], { amp: 1.2, step: 4 });
  shape([[10, -232], [-14, -222], [-24, -182], [-10, -160], [8, -176], [20, -206]], { step: 4, line: 3.4, color: PAPER });
  shape([[2, -164], [40, -158], [42, -142], [0, -148]], { corners: true, fill: ORANGE, line: 3.4, color: PAPER });
  dot(50, -212, 4.4, PAPER); line([[92, -186], [74, -184], [62, -190]], 2.6, { color: PAPER, lift: 5 }); line([[-46, -10], [-34, -46], [-8, -56]], 3.2, { color: PAPER });
}
