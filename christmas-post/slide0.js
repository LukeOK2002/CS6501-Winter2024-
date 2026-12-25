// Slide 0 (still): the cover. luke's photo with the title set like the Dior post: Arial-style type, tight, bottom left.
const TITLE = ['How come it doesn’t feel', 'like Christmas anymore?'];
const SIZE = 88, LEAD = 94, LEFT = 40, LAST = 1378;     // measured from the Dior post, scaled to 1080 wide
const photo = new Image(); photo.crossOrigin = ''; photo.src = 'cover-photo.jpg';

window.SEEK = () => {
  clear();
  const k = Math.max(1080 / photo.width, 1440 / photo.height);
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(photo, (1080 - photo.width * k) / 2, (1440 - photo.height * k) / 2, photo.width * k, photo.height * k);
  const g = ctx.createLinearGradient(0, 960, 0, 1440);
  [[0, 0], [0.35, 0.16], [0.65, 0.42], [1, 0.66]].forEach(([p, a]) => g.addColorStop(p, `rgba(0,0,0,${a})`));
  ctx.fillStyle = g; ctx.fillRect(0, 960, 1080, 480);

  ctx.font = `400 ${SIZE}px "Liberation Sans"`; ctx.letterSpacing = `${-0.055 * SIZE}px`;
  ctx.fillStyle = ctx.strokeStyle = '#fff'; ctx.lineWidth = 0.9; ctx.textAlign = 'left';
  TITLE.forEach((line, i) => {
    if (LEFT + ctx.measureText(line).width > 1040) throw new Error('title too wide: ' + line);
    const y = LAST - (TITLE.length - 1 - i) * LEAD;
    ctx.fillText(line, LEFT, y); ctx.strokeText(line, LEFT, y);
  });
};
window.READY = Promise.all([photo.decode(), document.fonts.load(`${SIZE}px "Liberation Sans"`)]).then(() => window.SEEK());
