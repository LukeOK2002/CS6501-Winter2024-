# Christmas post, hand-drawn version

An experiment: the nine slides of `../christmas-post` redrawn as pen, ink and paper cut-outs (flat off-white, black and orange), after the look of a book cover luke sent. The red version is untouched.

- `ink.js`: the drawing tools. Uneven pen strokes, wobbly shapes, branches that grow around each other, paper grain, the orange title block. Everything is redrawn slightly differently five times a second.
- `things.js`: fir tree, star, baubles, fire. `people.js`: the figures.
- `slide1.js` to `slide9.js`: one per slide. Open `slideN.html` in a browser to preview.
- `node render.js slide1` writes `out/ink-01-tree-fall.mp4` and `.png` (1080x1440, 30 fps). `STILLS=folder node render.js slide1 0 3.4` writes single frames.
