# Navy post template (1080 × 1440)

| Element | Value |
|---|---|
| Background | `#00073d` (navy) |
| Text | `#6357ff` (violet) |
| Font | Space Grotesk (variable, 300–700), bundled in `fonts/` (SIL OFL) |
| Size | 1080 × 1440 portrait, 80px margins |

## Files

- `style.css`: palette, font and type scale (`h1`, `h2`, `p`, `.small`)
- `post.html`: "The Vape Economy" carousel, slides 2–6 (slide 4, `crisis`, is animated)
- `swatch.html`: palette and font check
- `render.js`: renders every slide to `out/<file>-NN-<id>.png`
- `render-video.js`: renders an animated slide (registers `window.SEEK[id](t)` and `window.DURATION[id]`) to MP4, 30 fps, H.264

## Render

```
node render.js post.html swatch.html
node render-video.js post.html <slide-id>
```
Needs Playwright with Chromium, plus ffmpeg for video.
