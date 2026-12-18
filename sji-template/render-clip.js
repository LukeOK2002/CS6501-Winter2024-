// Render a video slide: the page (title etc.) from the HTML, the clip composited into the
// slide's frame by ffmpeg (Chromium can't decode most camera/phone video), a white progress
// bar along the frame's bottom edge growing left to right over the clip, and the clip's audio.
// The HTML names the clip in CLIPS[id] and lays out a frame with id "<x>Frame" inside the slide;
// it reads window.CLIP_ASPECT[id] (set here) to size the frame and window.CLIP_MODE to leave it empty.
// With no clip named, renders a 10 s preview over the placeholder so the bar can be checked.
// Usage: node render-clip.js j-cole.html tribute [clip] [--bar 10]
const { chromium } = require('playwright');
const { execFileSync, spawnSync } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');

const args = process.argv.slice(2);
const barIdx = args.indexOf('--bar');
const BAR = barIdx >= 0 ? Number(args.splice(barIdx, 2)[1]) : 10;   // bar height, px
const [file, id, clipArg] = args;
if (!file || !id) { console.error('usage: node render-clip.js <file.html> <slide-id> [clip] [--bar px]'); process.exit(1); }
const FPS = 30, PREVIEW_SECONDS = 10;

function probe(clip) {
  const j = JSON.parse(execFileSync('ffprobe', ['-v', 'error', '-print_format', 'json',
    '-show_streams', '-show_format', clip]).toString());
  const v = j.streams.find(s => s.codec_type === 'video');
  if (!v) throw new Error('no video stream in ' + clip);
  // phone clips are often stored sideways with a rotation flag; ffmpeg applies it when decoding
  const rot = Math.abs(Number((v.tags && v.tags.rotate) ||
    ((v.side_data_list || []).find(d => d.rotation !== undefined) || {}).rotation || 0)) % 180;
  const [w, h] = rot === 90 ? [v.height, v.width] : [v.width, v.height];
  const sar = v.sample_aspect_ratio && v.sample_aspect_ratio !== '0:1' && v.sample_aspect_ratio !== 'N/A'
    ? v.sample_aspect_ratio.split(':').map(Number) : [1, 1];
  return {
    aspect: (w * sar[0] / sar[1]) / h,
    duration: Number(j.format.duration || v.duration),
    audio: j.streams.some(s => s.codec_type === 'audio'),
  };
}

(async () => {
  const outDir = path.join(__dirname, 'out');
  fs.mkdirSync(outDir, { recursive: true });
  const base = `${path.basename(file, '.html')}-${id}`;

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 1600 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.resolve(file));
  await page.evaluate(() => document.fonts.ready);

  const named = await page.evaluate(i => (window.CLIPS || {})[i] || '', id);
  const clip = clipArg || (named && path.resolve(path.dirname(file), named));
  const info = clip ? probe(clip) : null;

  await page.evaluate(([i, aspect, real]) => {
    window.CLIP_ASPECT = { [i]: aspect };
    window.CLIP_MODE = real;
    (window.RELAYOUT || []).forEach(f => f());
  }, [id, info ? info.aspect : 0, !!info]);
  await page.waitForLoadState('networkidle');

  const slide = page.locator('#' + id);
  await slide.scrollIntoViewIfNeeded();
  const box = await page.evaluate(i => {
    const s = document.getElementById(i), f = s.querySelector('[id$="Frame"]');
    const a = s.getBoundingClientRect(), b = f.getBoundingClientRect();
    return { x: Math.round(b.left - a.left), y: Math.round(b.top - a.top), w: Math.round(b.width), h: Math.round(b.height) };
  }, id);
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'clip-'));
  const bg = path.join(tmp, 'bg.png');
  await slide.screenshot({ path: bg });
  await browser.close();

  const D = info ? info.duration : PREVIEW_SECONDS;
  const { x, y, w, h } = box;
  const out = path.join(outDir, base + '.mp4');
  const inputs = ['-loop', '1', '-framerate', String(FPS), '-i', bg];
  // the picture inside the frame: the clip (scaled to cover the frame, centred) or, as a preview, the placeholder itself
  let picture;
  if (info) {
    inputs.push('-i', clip);
    picture = `[1:v]setpts=PTS-STARTPTS,fps=${FPS},scale=${w}:${h}:force_original_aspect_ratio=increase,crop=${w}:${h},setsar=1[pic]`;
  } else {
    picture = `[0:v]crop=${w}:${h}:${x}:${y},setsar=1[pic]`;
  }
  const graph = [
    picture,
    // the bar starts fully off the frame's left edge and slides in; the frame clips it
    `color=c=white:s=${w}x${BAR}:r=${FPS}[bar]`,
    `[pic][bar]overlay=x='-${w}+${w}*t/${D}':y=${h - BAR}:eval=frame:shortest=1[picbar]`,
    `[0:v][picbar]overlay=${x}:${y}:shortest=1,format=yuv420p[v]`,
  ].join(';');
  const audio = info && info.audio
    ? ['-map', '1:a:0']
    : ['-f', 'lavfi', '-t', String(D), '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100', '-map', `${info ? 2 : 1}:a`];
  const ffArgs = ['-y', '-loglevel', 'error', ...inputs,
    ...(audio[0] === '-f' ? audio.slice(0, 6) : []),
    '-filter_complex', graph, '-map', '[v]', ...(audio[0] === '-f' ? audio.slice(6) : audio),
    '-t', String(D), '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
    '-profile:v', 'high', '-level', '4.0', '-r', String(FPS),
    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out];
  const r = spawnSync('ffmpeg', ffArgs, { stdio: 'inherit' });
  fs.rmSync(tmp, { recursive: true, force: true });
  if (r.status) process.exit(r.status);
  console.log(`wrote out/${base}.mp4 (${D.toFixed(2)} s, frame ${w}×${h} at ${x},${y}${info ? '' : ', placeholder preview'})`);
})();
