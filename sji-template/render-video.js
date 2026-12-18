// Render an animated slide to MP4 (H.264, 30 fps, silent AAC track for upload compatibility).
// The slide registers window.SEEK[id](t) and window.DURATION[id] (seconds).
// If the page defines AUDIO[id] = { src, start, end, fadeIn, fadeOut }, that excerpt is the sound instead of
// silence (faded, and padded with silence if the slide runs longer).
// Usage: node render-video.js next-post.html carpenter [fps]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

(async () => {
  const [file, id, fpsArg] = process.argv.slice(2);
  if (!file || !id) { console.error('usage: node render-video.js <file.html> <slide-id> [fps]'); process.exit(1); }
  const fps = Number(fpsArg || 30);
  const outDir = path.join(__dirname, 'out');
  fs.mkdirSync(outDir, { recursive: true });
  const base = `${path.basename(file, '.html')}-${id}`;

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 1600 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.resolve(file));
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => (window.RELAYOUT || []).forEach(f => f()));
  await page.waitForLoadState('networkidle');
  const duration = await page.evaluate(i => window.DURATION[i], id);
  const audio = await page.evaluate(i => (typeof AUDIO !== 'undefined' && AUDIO[i]) || null, id);
  const el = page.locator('#' + id);
  await el.scrollIntoViewIfNeeded();

  const out = path.join(outDir, base + '.mp4');
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error',
    '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
    ...(audio
      ? ['-ss', String(audio.start || 0), '-to', String(audio.end), '-i', path.resolve(path.dirname(file), audio.src)]
      : ['-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100']),
    '-map', '0:v', '-map', '1:a', '-t', String(duration),
    // fade the excerpt in and out, then pad it with silence for any hold after it
    ...(audio ? ['-af', [
      audio.fadeIn ? `afade=t=in:d=${audio.fadeIn}` : null,
      audio.fadeOut ? `afade=t=out:st=${audio.end - (audio.start || 0) - audio.fadeOut}:d=${audio.fadeOut}` : null,
      'apad'].filter(Boolean).join(',')] : []),
    '-shortest', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
    '-profile:v', 'high', '-level', '4.0', '-pix_fmt', 'yuv420p', '-r', String(fps),
    '-c:a', 'aac', '-b:a', audio ? '192k' : '128k', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((res, rej) => ff.on('close', c => c ? rej(new Error('ffmpeg ' + c)) : res()));

  const frames = Math.round(duration * fps);
  for (let f = 0; f < frames; f++) {
    await page.evaluate(([i, t]) => window.SEEK[i](t), [id, f / fps]);
    const buf = await el.screenshot({ type: 'png' });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await done;

  // stills of the first and last states
  for (const [t, tag] of [[0, 'start'], [duration - 1 / fps, 'end']]) {
    await page.evaluate(([i, tt]) => window.SEEK[i](tt), [id, t]);
    await el.screenshot({ path: path.join(outDir, `${base}-${tag}.png`) });
  }
  await browser.close();
  console.log(`wrote out/${base}.mp4 (${frames} frames @ ${fps} fps) + start/end stills`);
})();
