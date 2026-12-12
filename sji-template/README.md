# SJI slide template (1080 × 1440)

The visual identity of the LARPing carousel, rebuilt as HTML/CSS for 3:4 (1080 × 1440) posts.

## Identity

| Element | Spec |
|---|---|
| Background | `#FFFFFF`, no border |
| Body and headline text | Times New Roman, letter-spacing `-0.035em`, line-height 1.12–1.17 |
| Titles, bar and chart labels | Arial, letter-spacing `-0.03em` (display word `-0.065em`) |
| Emphasis | *italic* for a single word, **bold italic** for the punchline, underline (2px) for the key clause |
| Bars | 4.5px black outline, white fill; black fill + white text for the highlighted series |
| Accent fills | pink `#FEA9FB` · blue `#ABE7FF` · salmon `#FFA9AC` · mint `#AAFFBC` |
| Margins | 60px left and right (960px text measure); photos and charts share the 60px left edge and may bleed off the right |

The colours and letter-spacing were measured from the published slides.

## Files

- `next-post.html`: the Dior at Trinity carousel (17 slides; slides 6, 12, 14 and 15 animated)
- `slides.html`: layout kit (definition cover, ranked bars + photo, before/after rows, diverging chart, split bars)
- `style.css`: the identity (fonts, colours, boxes, chart pieces)
- `render.js`: renders every `<section class="slide">` to `out/<file>-NN-<id>.png`
- `render-video.js`: renders an animated slide to MP4 (1080 × 1440, 30 fps, H.264 + silent audio track),
  plus `-start.png` / `-end.png` stills. Animated slides register `window.SEEK[id](t)` and `window.DURATION[id]`.
- `out/`: rendered PNGs, exactly 1080 × 1440

## Render

```
node render.js next-post.html slides.html
node render-video.js next-post.html carpenter
```

Needs Playwright with Chromium and the **Times New Roman** and **Arial** fonts installed
(on Linux: the `ttf-mscorefonts-installer` package, or the core-fonts installers from
SourceForge extracted with `cabextract`). The fonts are not bundled here because of their licence.
Without them the CSS falls back to Liberation Serif/Sans, which keep the same metrics but look slightly different.

To make a new slide, copy a `<section class="slide">` block and change the text. Give text blocks the
`measure` class: lines run the full 960px and wrap naturally (`text-wrap: pretty` keeps a single word
from sitting on the last line by itself), so no manual `<br>` is needed.
The diverging chart is drawn from the `RENT` object at the bottom of `slides.html`.

The photos in `assets/photo-*.jpg` are low-resolution crops from screenshots, used only as layout
previews. Replace them with the originals before posting.
