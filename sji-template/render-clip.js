// Render a video slide: the page (title etc.) from the HTML, the clip composited into the
// slide's frame by ffmpeg (Chromium can't decode most camera/phone video), a white progress
// bar along the frame's bottom edge growing left to right over the clip, and the clip's audio.
// The bar sits flush on the bottom edge by default; --inset lifts it that many px into the footage.
// The HTML names the clip in CLIPS[id], either a path or { src, crop: [x, y, w, h], start, end }
// (crop in the clip's own pixels, e.g. to cut a screen recording down to the footage; start/end in
// seconds), and lays out a frame with id "<x>Frame" inside the slide;
// it reads window.CLIP_ASPECT[id] (set here) to size the frame and window.CLIP_MODE to leave it empty.
// With no clip named, renders a 10 s preview over the placeholder so the bar can be checked.
// Captions: if the page defines CAPTIONS[id] = [{ start, end, text }, ...] (seconds into the clip as
// trimmed) and window.SET_CAPTION[id](k) to show cue k (-1 for none) in an element with id "<x>Caption",
// each cue is screenshotted from the page, so it is set in the slide's own type, and ffmpeg shows it
// over its time range.
// Usage: node render-clip.js j-cole.html tribute [clip] [--bar 16] [--inset 0]
const { chromium } = require('playwright');
const { execFileSync, spawnSync } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');

const args = process.argv.slice(2);
const barIdx = args.indexOf('--bar');
const BAR = barIdx >= 0 ? Number(args.splice(barIdx, 2)[1]) : 16;   // bar height, px
const insetIdx = args.indexOf('--inset');
const INSET = insetIdx >= 0 ? Number(args.splice(insetIdx, 2)[1]) : 0;    // gap under the bar, px
const [file, id, clipArg] = args;
if (!file || !id) { console.error('usage: node render-clip.js <file.html> <slide-id> [clip] [--bar px] [--inset px]'); process.exit(1); }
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

  let spec = await page.evaluate(i => (typeof CLIPS !== 'undefined' && CLIPS[i]) || '', id);
  if (typeof spec === 'string') spec = { src: spec };
  if (clipArg) spec = { src: clipArg };                 // a clip on the command line is used whole
  const clip = spec.src && path.resolve(path.dirname(file), spec.src);
  const info = clip ? probe(clip) : null;
  const crop = info && spec.crop;
  const start = (info && spec.start) || 0, end = info ? Math.min(spec.end || info.duration, info.duration) : 0;
  if (crop) info.aspect = crop[2] / crop[3];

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
  const cues = await page.evaluate(i => (typeof CAPTIONS !== 'undefined' && CAPTIONS[i]) || [], id);
  if (cues.length) await page.evaluate(i => window.SET_CAPTION[i](-1), id);
  await slide.screenshot({ path: bg });                 // the page with no caption showing
  const caps = [];
  if (cues.length) {
    const capEl = page.locator(`#${id} [id$="Caption"]`);
    const cb = await page.evaluate(i => {
      const s = document.getElementById(i), c = s.querySelector('[id$="Caption"]');
      const a = s.getBoundingClientRect(), b = c.getBoundingClientRect();
      return { x: Math.round(b.left - a.left), y: Math.round(b.top - a.top) };
    }, id);
    for (let k = 0; k < cues.length; k++) {
      await page.evaluate(([i, kk]) => window.SET_CAPTION[i](kk), [id, k]);
      const png = path.join(tmp, `cap${k}.png`);
      await capEl.screenshot({ path: png });
      caps.push({ png, x: cb.x, y: cb.y, start: cues[k].start, end: cues[k].end });
    }
  }
  await browser.close();

  const D = info ? end - start : PREVIEW_SECONDS;
  const { x, y, w, h } = box;
  const out = path.join(outDir, base + '.mp4');
  const inputs = []; let nIn = 0;
  const input = (...a) => { inputs.push(...a); return nIn++; };
  const iBg = input('-loop', '1', '-framerate', String(FPS), '-i', bg);
  const iClip = info ? input('-ss', String(start), '-to', String(end), '-i', clip) : -1;
  const iSilence = info && info.audio ? -1
    : input('-f', 'lavfi', '-t', String(D), '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100');
  const iCaps = caps.map(c => input('-i', c.png));
  // the picture inside the frame: the clip (scaled to cover the frame, centred) or, as a preview, the placeholder itself
  let picture;
  if (info) {
    const cut = crop ? `crop=${crop[2]}:${crop[3]}:${crop[0]}:${crop[1]},` : '';
    picture = `[${iClip}:v]setpts=PTS-STARTPTS,fps=${FPS},${cut}scale=${w}:${h}:force_original_aspect_ratio=increase:flags=lanczos,crop=${w}:${h},setsar=1[pic]`;
  } else {
    picture = `[${iBg}:v]crop=${w}:${h}:${x}:${y},setsar=1[pic]`;
  }
  const graph = [
    picture,
    // the bar starts fully off the frame's left edge and slides in; the frame clips it
    `color=c=white:s=${w}x${BAR}:r=${FPS}[bar]`,
    `[pic][bar]overlay=x='-${w}+${w}*t/${D}':y=${h - BAR - INSET}:eval=frame:shortest=1[picbar]`,
    `[${iBg}:v][picbar]overlay=${x}:${y}:shortest=1[base0]`,
    // each caption over its time range
    ...caps.map((c, k) => `[base${k}][${iCaps[k]}:v]overlay=${c.x}:${c.y}:enable='gte(t,${c.start})*lt(t,${c.end})'[base${k + 1}]`),
    `[base${caps.length}]format=yuv420p[v]`,
  ].join(';');
  const ffArgs = ['-y', '-loglevel', 'error', ...inputs,
    '-filter_complex', graph, '-map', '[v]', '-map', info && info.audio ? `${iClip}:a:0` : `${iSilence}:a`,
    '-t', String(D), '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
    '-profile:v', 'high', '-level', '4.0', '-r', String(FPS),
    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out];
  const r = spawnSync('ffmpeg', ffArgs, { stdio: 'inherit' });
  fs.rmSync(tmp, { recursive: true, force: true });
  if (r.status) process.exit(r.status);
  // still of the opening frame, like render-video.js
  spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', out, '-frames:v', '1', path.join(outDir, base + '-start.png')], { stdio: 'inherit' });
  console.log(`wrote out/${base}.mp4 (${D.toFixed(2)} s, frame ${w}×${h} at ${x},${y}, ${caps.length} captions${info ? '' : ', placeholder preview'}) + start still`);
})();
