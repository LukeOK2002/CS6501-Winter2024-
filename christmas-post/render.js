// node render.js slide1          -> out/<name>.mp4 (30 fps, silent audio track) + out/<name>.png; stills only get the PNG
// node render.js slide1 0 3.4 6  -> only stills of those seconds, to the folder in $STILLS
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs'), path = require('path');
const FPS = 30;
const NAMES = { slide0: 'christmas-00-cover', slide1: 'christmas-01-tree-fall', slide2: 'christmas-02-heat', slide3: 'christmas-03-declines', slide4: 'christmas-04-jolliness-chart', slide5: 'christmas-05-greediness-chart', slide7: 'christmas-07-collapse', slide8: 'christmas-08-pint', slide10: 'christmas-10-tshirt' };

(async () => {
  const SLIDE = process.argv[2] || 'slide1', NAME = NAMES[SLIDE];
  const times = process.argv.slice(3).map(Number);
  const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1440 } });
  page.on('pageerror', e => { console.error(e); process.exit(1); });
  await page.goto('file://' + path.join(__dirname, SLIDE + '.html'));
  await page.evaluate(() => window.READY);
  const grab = async (t, type) => Buffer.from((await page.evaluate(([t, type]) => {
    window.SEEK(t); return document.getElementById('c').toDataURL(type, 0.97);
  }, [t, type])).split(',')[1], 'base64');

  if (times.length) {
    for (const t of times) fs.writeFileSync(path.join(process.env.STILLS || '.', `${SLIDE}-t${t.toFixed(2)}.png`), await grab(t, 'image/png'));
  } else {
    const out = path.join(__dirname, 'out', NAME), frames = Math.round(await page.evaluate(() => window.DURATION || 0) * FPS);
    if (!frames) { fs.writeFileSync(out + '.png', await grab(0, 'image/png')); return browser.close(); }
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', FPS, '-i', '-',
      '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100', '-shortest',
      '-vf', 'scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-movflags', '+faststart', out + '.mp4'],
      { stdio: ['pipe', 'inherit', 'inherit'] });
    const done = new Promise((ok, bad) => ff.on('close', c => c ? bad(new Error('ffmpeg ' + c)) : ok()));
    for (let f = 0; f < frames; f++) {
      if (!ff.stdin.write(await grab(f / FPS, 'image/jpeg'))) await new Promise(r => ff.stdin.once('drain', r));
    }
    ff.stdin.end(); await done;
    fs.writeFileSync(out + '.png', await grab(await page.evaluate(() => window.COVER || 0), 'image/png'));
    console.log(`${out}.mp4, ${frames} frames`);
  }
  await browser.close();
})();
