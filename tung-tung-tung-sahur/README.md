# Tung Tung Tung Sahur post (1080x1440, monochrome, Space Grotesk)

Same visual language as the scutter carousel (`slide.py` and fonts copied from `scutter_reel/`).

- `slide1.py`: opening slide, 7 s. `python3 slide1.py` writes `out/`; `STILLS=1,3.5 OUT=/tmp` for previews.
- `slide2.py`: An Tuncach manuscript, 10 s. Uses Bunchló GC if `fonts/bungc.otf` exists (gaelchlo.com, not redistributable), else an Uncial Antiqua stand-in.
- `trace.py`: turns a line drawing into strokes (`strokes.json`) that can be drawn on and bent.
- Needs skia-python, numpy, ffmpeg and libegl1; `trace.py` also needs scipy, scikit-image and pillow.
