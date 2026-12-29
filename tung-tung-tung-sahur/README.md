# Tung Tung Tung Sahur post (1080x1440, monochrome, Space Grotesk)

Same visual language as the scutter carousel (`slide.py` and fonts copied from `scutter_reel/`).

- `cover.py`: cover still, monument photo with the title set like the Dior post (Liberation Sans, not Space Grotesk, as asked).
- `slide.py`: shared helpers; `typed` types the text out (speed is `CPS`).
- `slide1.py`: opening slide, 7 s. `python3 slide1.py` writes `out/`; `STILLS=1,3.5 OUT=/tmp` for previews.
- `slide2.py`: An Tuncach manuscript, 7 s. The name is traced from the photo by `trace_name.py`.
- `slide3.py`: Tuncach monument in Kilkenny, 7 s.
- `slide4.py`: English chroniclers quote, still.
- `slide5.py`: he fades off the manuscript (`blank_page.py` makes the bare page) and returns as the Tunger, 8 s.
- `slide6.py`: Drake's voyage on a globe (`globe.json` from `build_globe.py`, Natural Earth), then Tunger beside pentungan, 14.5 s.
- `slide6b.py`: Javanese folklore quote, still, in the slide 4 layout.
- `slide6c.py`: luke's clip (`parasite.mov`) with typed text, a progress line and sound, 65.6 s.
- `slide7.py`: Noxa types the prompt into DALL·E and `noxa.jpeg` (his original image) is generated, 10 s.
- `slide8.py`: spice bag t-shirt, still.
- `trace.py`: turns a line drawing into strokes (`strokes.json`) that can be drawn on and bent.
- Needs skia-python, numpy, ffmpeg and libegl1; `trace.py` also needs scipy, scikit-image and pillow.
