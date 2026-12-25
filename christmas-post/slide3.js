// Slide 3 (still): four areas in decline, as icon cards.
const TITLE = ['Researchers determined', 'declines in these key areas', 'have led to Christmas', 'feeling less Christmassy.'];
const pathOf = (d, fill, stroke = C.line, lw = 7) => {
  const p = new Path2D(d);
  if (fill) { ctx.fillStyle = fill; ctx.fill(p); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke(p); }
};
const box = (x, y, w, h, r, fill, stroke = C.line, lw = 7) => {
  ctx.beginPath(); ctx.roundRect(x, y, w, h, r);
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke(); }
};
// every icon is drawn around 0,0 inside about 260 x 240
const ICONS = {
  gift() {
    pathOf('M0 -62 C-22 -128 -92 -128 -80 -84 C-74 -64 -34 -62 0 -62 C34 -62 74 -64 80 -84 C92 -128 22 -128 0 -62 Z', C.fill);
    box(-96, -14, 192, 128, 10, C.fill);
    box(-114, -62, 228, 50, 10, C.fill);
    box(-18, -62, 36, 176, 0, C.line, null);
  },
  santa() {
    pathOf('M-84 -14 C-104 60 -62 118 0 120 C62 118 104 60 84 -14 Z', C.line);                         // beard
    pathOf('M-62 -20 L62 -20 C66 26 40 50 0 50 C-40 50 -66 26 -62 -20 Z', C.fill, null);                // face
    pathOf('M0 34 C-16 16 -50 22 -62 44 C-40 56 -14 54 0 40 C14 54 40 56 62 44 C50 22 16 16 0 34 Z', C.line, C.fill, 5); // moustache
    pathOf('M-20 62 Q0 82 20 62', null, C.bg, 7);
    pathOf('M-38 2 q10 -14 20 0 M18 2 q10 -14 20 0', null, C.line, 6);
    disc(0, 18, 10, C.line);
    pathOf('M-80 -40 C-74 -100 -24 -126 26 -118 C78 -110 108 -76 106 -30 L80 -40 Z', C.fill);
    box(-96, -52, 192, 34, 17, C.line, C.bg, 6);
    disc(106, -26, 19, C.line, C.bg);
  },
  laugh() {
    disc(0, 0, 108, C.fill); ctx.strokeStyle = C.line; ctx.lineWidth = 7; ctx.stroke();
    pathOf('M-66 -18 L-34 -34 M-66 -50 L-34 -34 M66 -18 L34 -34 M66 -50 L34 -34', null);
    pathOf('M-62 14 H62 C60 58 34 80 0 80 C-34 80 -60 58 -62 14 Z', C.line);
    pathOf('M-34 64 C-20 46 20 46 34 64 C14 80 -14 80 -34 64 Z', C.fill, null);
    for (const d of [-1, 1]) pathOf(`M${d * 92} -14 C${d * 98} 8 ${d * 132} 14 ${d * 130} 36 C${d * 126} 56 ${d * 98} 52 ${d * 94} 32 Z`, C.line, C.bg, 6);
  },
  goodwill() {
    pathOf('M0 14 C-70 -30 -82 -66 -66 -94 C-50 -120 -14 -118 0 -88 C14 -118 50 -120 66 -94 C82 -66 70 -30 0 14 Z', C.line);
    pathOf('M-74 50 C-50 28 -20 30 0 44 H42 C62 44 62 70 42 70 H8 H50 L98 42 C116 34 130 52 116 66 L62 108 C52 116 42 118 28 118 H-74 Z', C.fill);
    pathOf('M2 70 H42', null);
    box(-122, 38, 48, 88, 8, C.line);
  },
};
const downArrow = () => pathOf('M-15 -82 H15 V18 H44 L0 82 L-44 18 H-15 Z', C.line, C.line, 8);
const CARDS = [['gift', 'Gift giving'], ['santa', 'Jolliness'], ['laugh', 'Mirth'], ['goodwill', 'Goodwill']];

window.SEEK = () => {
  clear();
  headline(TITLE, 63, 142);
  CARDS.forEach(([icon, label], i) => {
    const x = 80 + (i % 2) * 480, y = 424 + (i >> 1) * 482, w = 440, h = 450;
    box(x, y, w, h, 28, null, C.dim, 2.5);
    ctx.save(); ctx.translate(x + w / 2 - 59, y + 194); ctx.lineJoin = ctx.lineCap = 'round';   // icon and arrow sit side by side
    ICONS[icon](); ctx.translate(193, 0); ctx.scale(0.88, 0.88); downArrow(); ctx.restore();
    ctx.font = '700 40px "Space Grotesk"'; ctx.fillStyle = C.line; ctx.textAlign = 'center'; ctx.fillText(label, x + w / 2, y + h - 48);
  });
};
start();
