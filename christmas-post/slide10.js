// Slide 10 (still): the T-shirt. tshirt.png is the real product picture, cut out and otherwise untouched.
const TITLE = ['The best time to buy a', 'Christmas present was a', 'month ago, the next best', 'time is today.'];
const NOTE = ['Check out our hand designed', 'T-shirts, link in bio'];
const shirt = new Image(); shirt.crossOrigin = ''; shirt.src = 'tshirt.png';

window.SEEK = () => {
  clear();
  const w = 800, h = w * shirt.height / shirt.width, x = 540 - w / 2, y = 428, cx = 540, cy = y + h / 2;
  const g = ctx.createRadialGradient(cx, cy, 120, cx, cy, 600);
  g.addColorStop(0, 'rgba(255,95,87,.30)'); g.addColorStop(1, 'rgba(255,95,87,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 1080, 1440);

  // the shirt's own silhouette in the line colour, spread a few pixels, makes the glowing outline
  const flat = new OffscreenCanvas(1080, 1440), f = flat.getContext('2d'), rim = new OffscreenCanvas(1080, 1440), r = rim.getContext('2d');
  f.imageSmoothingQuality = ctx.imageSmoothingQuality = 'high';
  f.drawImage(shirt, x, y, w, h); f.globalCompositeOperation = 'source-in'; f.fillStyle = C.line; f.fillRect(0, 0, 1080, 1440);
  for (let i = 0; i < 48; i++) r.drawImage(flat, 5 * Math.cos(i / 48 * 2 * Math.PI), 5 * Math.sin(i / 48 * 2 * Math.PI));
  glow(20); ctx.drawImage(rim, 0, 0); glow(0);
  ctx.drawImage(shirt, x, y, w, h);

  headline(TITLE, 70, 148);
  NOTE.forEach((line, i) => text(line, 80, 1306 + i * 54, 46, { weight: 700, color: C.line }));
};
window.READY = shirt.decode().then(() => { start(); return window.READY; });
