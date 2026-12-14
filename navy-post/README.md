# Navy post template (1080 × 1440)

| Element | Value |
|---|---|
| Background | `#00073d` (navy) |
| Text | `#6357ff` (violet) |
| Font | Space Grotesk (variable, 300–700), bundled in `fonts/` (SIL OFL) |
| Size | 1080 × 1440 portrait, 80px margins |

## Files

- `style.css`: palette, font and type scale (`h1`, `h2`, `p`, `.small`)
- `post.html`: "The Vape Economy" carousel, slides 2–6 (every slide also renders to MP4: `real-economy`, `circular-economy`, `crisis`, `plan`, `projection`)
- `swatch.html`: palette and font check
- `render.js`: renders every slide to `out/<file>-NN-<id>.png`
- `render-video.js`: renders an animated slide (registers `window.SEEK[id](t)` and `window.DURATION[id]`) to MP4, 30 fps, H.264

## Marathon-style revamp

`marathon.html` + `marathon.css`: same five slides restyled (black / bone #ebebe4 / acid #d4ff00 / magenta #ff3ea5, Helvetica via Nimbus Sans in `fonts/nimbus`, AGPL with font exception). Glitch, wipe and scramble reveals.

## 80s TV version

`tv.html`: same five slides as flat 80s broadcast graphics (black, primaries, lined titles, rainbow bars, teletext typing). `crt.py` adds the CRT look (aperture grille, bloom, colour fringing, wobble, tracking band, channel-change static) to a rendered MP4 or PNG:

```
node render-video.js tv.html crisis && python3 crt.py out/tv-crisis.mp4 out/tv/tv-crisis.mp4
```

## Render

```
node render.js post.html swatch.html
node render-video.js post.html <slide-id>
```
Needs Playwright with Chromium, plus ffmpeg for video.
