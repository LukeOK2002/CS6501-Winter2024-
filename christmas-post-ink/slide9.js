// Slide 9: a man leaves his family on St. Stephen's Day, and ends up following another man into a pub cubicle.
const DUR = 8, G = EDGE, CUT = 4;
const HIM = { name: 'him', hair: 'short', sad: 0.55, bags: 1, stubble: 1, scarf: ORANGE, lids: 1, smile: -0.45 }, OTHER = { name: 'other', hair: 'grey', sad: 0.5, bags: 1, stubble: 1, lids: 1, smile: -0.35 };

// a door hung on its right side, opening away from us; open = 0..1
function door(x0, x1, y0, y1, open, draw) {
  const a = open * 1.32, w = x1 - x0, c = cos(a), d = sin(a) * w, k = 1 / (1 + d / 1500), hor = 560, fx = lerp(800, x1 - w * c, k) * 0 + x1 - w * c * k;
  const P = (u, v) => { const q = lerp(1, k, 1 - u), x = x1 - (1 - u) * w * c * q, y = lerp(y0, y1, v); return [x, hor + (y - hor) * q]; };
  draw(P, k);
}
const panel = (P, u0, v0, u1, v1, o) => shape([P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], { corners: true, ...o });

// ---------- home ----------
const D = { x0: 800, x1: 1006, y0: 330, y1: G };
const PAPERED = new Thicket(52, { gap: 16, keepOut: (x, y) => x > D.x0 - 50 && y > D.y0 - 46 });
[[60, 950, -1.45, 900, 17], [250, 950, -1.65, 940, 18], [470, 950, -1.5, 940, 18], [680, 950, -1.6, 940, 18], [900, 290, -1.5, 300, 14], [1100, 200, 3.4, 300, 14]].forEach(a => PAPERED.grow(...a));
PAPERED.fill(1000, 0, 0, 1080, 930); PAPERED.dots(14, 20, 20, 1060, 900, 20);
const SOFA = new Thicket(8, { gap: 16, keepOut: (x, y) => x < 34 || x > 516 || y < 560 || y > 880 }); [[60, 878, -1.4, 300, 11], [500, 878, -1.75, 300, 11], [180, 878, -1.5, 300, 10], [390, 878, -1.6, 300, 10]].forEach(a => SOFA.grow(...a));
const doorOpen = t => ease(prog(t, 1.95, 2.55));
function home(t) {
  still('papered', () => PAPERED.draw());
  // night outside, seen through the doorway
  key('frame'); shape([[D.x0 - 26, D.y0 - 28], [D.x1 + 26, D.y0 - 26], [D.x1 + 27, G + 4], [D.x0 - 27, G + 4]], { corners: true, fill: PAPER, line: 5 });
  const op = doorOpen(t); shape([[D.x0, D.y0], [D.x1, D.y0], [D.x1, G + 4], [D.x0, G + 4]], { corners: true, amp: 1 });
  ctx.save(); path([[D.x0, D.y0], [D.x1, D.y0], [D.x1, G], [D.x0, G]]); ctx.clip();
  if (op > 0) {
    for (let i = 0; i < 26; i++) { SID = 800 + i * 5; dot(D.x0 + (hash(i, 1) * 206 + 10 * sin(t * 2 + i)) , D.y0 + ((hash(i, 2) + t * 0.09) % 1) * 560, 2.6 + 2 * hash(i, 3), PAPER); }
    shape([[D.x0 - 4, 852], [D.x0 + 90, 846], [D.x1 + 4, 854], [D.x1 + 4, G + 6], [D.x0 - 4, G + 6]], { fill: PAPER, corners: true });       // snow on the path
  }
  const gone = prog(t, 2.55, 3.75);
  if (gone > 0) { const s = lerp(1, 0.66, ease(gone)); put(lerp(896, 884, gone), lerp(G - 2, 868, ease(gone)), 0, s, () => { key('back'); halo(() => manBack(HIM, gone * 2)); }); }
  door(D.x0, D.x1, D.y0, D.y1, op, P => {
    panel(P, 0, 0, 1, 1, { fill: ORANGE, line: 5 }); for (const [a, b] of [[0.06, 0.44], [0.52, 0.93]]) { panel(P, 0.14, a, 0.86, b, { fill: null, line: 3.4, amp: 1.4 }); }
    const w = P(0.5, 0.25); if (op < 0.4) { shape(oval(w[0], w[1], 50, 48), { fill: INK }); shape(oval(w[0], w[1], 27, 26), { fill: ORANGE, amp: 1 }); for (let i = 0; i < 13; i++) { const q = i / 13 * 6.28; line([[w[0] + 40 * cos(q), w[1] + 40 * sin(q)], [w[0] + 60 * cos(q + 0.22), w[1] + 58 * sin(q + 0.22)]], 6, { lift: 8 }); } dot(w[0] - 34, w[1] + 16, 6, PAPER); dot(w[0] + 32, w[1] + 20, 6, PAPER); dot(w[0] + 4, w[1] - 38, 6, PAPER); }
    const k = P(0.1, 0.52); dot(k[0], k[1], 8);
  });
  ctx.restore();
  // tree with presents, sofa with the family
  put(612, G, 0, 0.82, () => fir());
  key('gifts'); shape([[656, 872], [730, 876], [728, G], [653, G]], { corners: true, fill: ORANGE, line: 4.4, off: 3 }); line([[692, 874], [690, G]], 9); line([[654, 902], [730, 904]], 9); line([[692, 872], [672, 846], [660, 862], [692, 872], [712, 842], [724, 860], [693, 872]], 4.4);
  key('sofa'); shape([[28, 640], [46, 566], [120, 548], [270, 556], [420, 546], [508, 566], [524, 640], [520, 800], [30, 800]], {}); still('sofaT', () => SOFA.draw({ pen: 0, thin: 0.8 }));
  const alive = sin(t * 2.3) * 0.02, look = t > 1.4 ? 1 : 0.4, d = t > 2.7;
  put(148, 772, 0, 1, () => sitter({ name: 'wife', hair: 'long', crown: 1, smile: d ? -0.2 : 0.4, look, tilt: 0.03 + alive, knit: 1, sad: d ? 0.5 : 0 }, 126, 158, 44, PAPER, 150));
  put(284, 776, 0, 1, () => sitter({ name: 'son', hair: 'fringe', crown: 2, smile: d ? -0.2 : 0.2, look, tilt: -0.04 - alive, sad: d ? 0.4 : 0 }, 104, 124, 38, ORANGE, 140));
  put(406, 776, 0, 1, () => sitter({ name: 'girl', hair: 'bunches', crown: 1, smile: d ? -0.1 : 1, look, tilt: 0.05 + alive, knit: 1, sad: d ? 0.4 : 0 }, 92, 104, 36, PAPER, 118));
  key('arms'); for (const [x, s] of [[34, 1], [512, -1]]) shape([[x - 34, 700], [x, 668], [x + 34, 700], [x + 36, 880], [x - 36, 880]], { line: 4, color: PAPER });
  for (const x of [22, 500]) shape([[x, 876], [x + 26, 876], [x + 22, G], [x + 4, G]], { corners: true });
  key('gift2'); shape([[488, 852], [556, 856], [555, G], [486, G]], { corners: true, fill: PAPER, line: 4.4 }); line([[522, 854], [521, G]], 9); line([[522, 853], [502, 826], [490, 842], [522, 853], [540, 824], [554, 840], [523, 853]], 4.4);
  put(596, G, 0, 0.74, () => halo(() => dog(t), 4));
  // him
  if (t < 2.55) {
    const w = prog(t, 1.15, 2.2), x = lerp(716, 896, w); key('him');
    put(x, G, 0, 1, () => halo(() => { if (w <= 0) manFront({ ...HIM, look: t > 0.75 ? -1 : 0 }, 1.5 * sin(t * 2.4)); else if (w < 1) manSide(HIM, w * 1.5, min(1, w * 6, (1 - w) * 6)); else manBack(HIM, 0, 0); }));
  }
}
// ---------- the gents ----------
const S = { x0: 356, x1: 622, y0: 300, y1: 850 }, STALLS = [[44, 310], [356, 622]];
const DAMP = new Thicket(33, { gap: 17, keepOut: (x, y) => (y > 226 && x < 668) || (y > 330 && x > 668) }); [[-20, 60, 0.35, 460, 15], [1100, 30, 2.8, 520, 16], [420, -20, 1.4, 260, 13], [700, -20, 1.6, 420, 15], [1100, 260, 3.2, 420, 14]].forEach(a => DAMP.grow(...a)); DAMP.fill(500, 0, 0, 1080, 330); DAMP.dots(6, 20, 20, 1060, 320, 20);
const GRAIN = [];
function gents(t) {
  still('wall', () => {
    DAMP.draw();
    key('tiles'); for (let y = 330; y < G; y += 60) rule([[664, y], [W, y + 2]], 2); for (let r = 0; r < 10; r++) for (let x = 690 + (r % 2) * 36; x < W; x += 72) rule([[x, 331 + r * 60], [x + 1, 391 + r * 60]], 2);
    ctx.fillStyle = PAPER; ctx.fillRect(0, 262, 666, G - 262); 
    shape([[20, 246], [662, 242], [664, 274], [18, 277]], { corners: true });                                      // rail over the cubicles
    shape([[84, 96], [306, 92], [308, 176], [82, 180]], { corners: true, line: 0 }); type(['FIR'], 146, 156, 58, { color: PAPER });
    line([[120, 94], [118, 40], [122, -6]], 3.4); line([[272, 92], [274, 40], [270, -6]], 3.4);
    // basin, counter, mirror
    shape([[742, 372], [1022, 368], [1026, 610], [740, 614]], { corners: true, fill: PAPER, line: 7 }); for (const [a, b, c, d] of [[772, 520, 860, 398], [800, 552, 930, 392], [960, 560, 1000, 500]]) rule([[a, b], [c, d]], 3.4);
    shape([[694, 726], [W + 10, 722], [W + 10, 764], [692, 766]], { corners: true }); shape([[790, 764], [980, 764], [952, 838], [896, 854], [836, 846], [808, 820]], { fill: PAPER, line: 5 });
    line([[884, 850], [886, 884], [868, 904], [872, G]], 9); line([[884, 722], [884, 676], [904, 660], [926, 672], [926, 688]], 11);
  });
  // pints left by the basin
  for (const [x, h, l] of [[738, 104, 0.32], [1010, 108, 0.7]]) put(x, 724, 0, 1, () => {
    key('jar' + x); const w = y => 23 + 9 * ease(-y / h), o = [[-w(0), 0], [-w(-h * 0.5), -h * 0.5], [-w(-h), -h], [w(-h), -h], [w(-h * 0.5), -h * 0.5], [w(0), 0]];
    shape(o, { corners: true, fill: PAPER, line: 4.4 }); const y = -h * l; shape([[-w(0) + 5, -6], [-w(y) + 5, y], [w(y) - 5, y], [w(0) - 5, -6]], { corners: true, amp: 0.8 });
  });
  // inside the open cubicle
  key('inside'); ctx.fillStyle = PAPER; ctx.fillRect(S.x0, S.y0 - 22, S.x1 - S.x0, G - S.y0 + 22);
  const inA = prog(t, 4.95, 5.6), inB = prog(t, 5.85, 6.4), shut = ease(prog(t, 6.4, 6.85)), op = min(ease(prog(t, 4.35, 4.85)), 1 - shut);
  still('loo', () => {
    key('loo'); for (let y = 350; y < 850; y += 62) rule([[S.x0, y], [S.x1, y + 1]], 1.8); for (let x = S.x0 + 40; x < S.x1; x += 62) rule([[x, 290], [x + 1, 850]], 1.8);
    shape([[430, 560], [548, 558], [546, 700], [434, 702]], { corners: true, fill: PAPER, line: 4.6 }); shape([[424, 704], [554, 702], [548, 752], [520, 800], [518, 884], [460, 884], [458, 802], [430, 754]], { fill: PAPER, line: 4.6 }); rule([[S.x0, 852], [S.x1, 852]], 3);
  });
  const inside = (o, p, x0, x1, ph) => { const s = lerp(1, 0.9, ease(p)); put(lerp(x0, x1, ease(p)), lerp(G - 2, 902, ease(p)), 0, s, () => { key(o.name + 'in'); manBack(o, ph, p < 1 ? 1 : 0.15 * sin(t * 6 + x1) * (t > 7 ? 1 : 0)); }); };
  if (inA > 0) inside(OTHER, inA, 489, 524, inA * 1.5); if (inB > 0) inside(HIM, inB, 489, 432, inB * 1.5);
  door(S.x0, S.x1, S.y0, S.y1, op, P => {
    panel(P, 0, 0, 1, 1, { fill: ORANGE, line: 5 });
    for (const [u, w] of [[0.2, 5], [0.42, 9], [0.64, 7], [0.84, 4]]) line([0.03, 0.25, 0.5, 0.75, 0.97].map((v, i) => P(u + 0.012 * w * noise(i * 1.7 + u * 9, 3), v)), 2.8);
    const l = P(0.1, 0.5), on = t > 7; if (op < 0.5) { shape(oval(l[0] + 4, l[1], 25, 24), { fill: PAPER, line: 4.4, step: 4 }); if (on) shape(oval(l[0] + 4, l[1], 15, 14), { fill: INK, step: 3 }); else line([[l[0] - 8, l[1] + 1], [l[0] + 16, l[1] - 1]], 5);
      if (on && t < 7.6) for (const a of [-2.4, -1.57, -0.8, 0.1, 3.1]) rule([[l[0] + 4 + 36 * cos(a), l[1] + 36 * sin(a)], [l[0] + 4 + 54 * cos(a), l[1] + 54 * sin(a)]], 5); }
  });
  // the other cubicle, and the partitions
  still('stalls', () => {
    key('stall1'); shape([[44, 300], [310, 298], [312, 850], [42, 852]], { corners: true, fill: PAPER, line: 5 }); 
    for (let i = 0; i < 9; i++) { const x = 66 + i * 27; line([0, 1, 2, 3, 4, 5, 6].map(j => { const y = 312 + j * 88, d = hypot((x - 190) / 60, (y - 560) / 90), push = 26 * exp(-d * d) * (x < 190 ? -1 : 1); return [x + push + 5 * noise(j * 1.1 + i * 0.4, 5), y]; }), 2.6); }
    shape(oval(190, 562, 13, 24), { fill: INK }); shape(oval(80, 580, 24, 24), { fill: PAPER, line: 4.4, step: 4 }); line([[68, 581], [92, 579]], 5);
    for (const x of [16, 312, 624]) shape([[x, 262], [x + 40, 260], [x + 38, G + 3], [x + 3, G + 3]], { corners: true });
  });
  // the two of them arrive from the right
  const walk = (o, a, b, x0, x1, name) => { const w = prog(t, a, b), x = lerp(x0, x1, w); key(name); put(x, G, 0, [-1, 1], () => manSide(o, (x0 - x) / 260, min(1, (1 - w) * 7))); };
  if (t < 4.95) walk(OTHER, 4, 4.95, 800, 489, 'o');
  if (t < 5.85) walk(HIM, 4, 5.85, 1100, 489, 'h');
}
slide({ duration: DUR, cover: 0.9, draw(t) {
  if (t < CUT) home(t); else gents(t);
  block(['Going out on St. Stephen’s', 'Day is also becoming a', 'worrying trend.'], 47);
  if (t >= CUT + 0.3) {
    type(['This is not how you should be', 'spending your Christmas.'], TX, 1236, 34, { lead: 1.22 });
    ctx.font = '500 34px "Space Grotesk"'; const a = TX + ctx.measureText('This is ').width, w = ctx.measureText('not').width, p = ease(prog(t, 4.9, 5.2)); if (p > 0.05) { key('not'); line([[a - 3, 1248], [a + w * 0.5 * p, 1245], [a + (w + 5) * p, 1249]], 6, { ends: 0.5, lift: 10 }); }
  }
} });
