"""Dithered versions of the carousel videos: <name>_dither.mp4 next to each original.

Each frame is drawn twice: once as normal and once with every piece of type switched off
(draw_text, box_word and the leader lines). The type-free pass is dithered to 1-bit dots
(dither.py); wherever the two passes differ -- i.e. the type, its boxes and leaders -- the crisp
pixels of the normal pass go back on top. So the artwork is dithered and the text stays sharp,
and anything that covers the text in the original still covers it here.

Run: python3 dither_all.py [name ...]     (default: all of VIDEOS; STILLS=... for preview frames)
The pre-emptive slides have their own split of art and type: python3 preemptive_action.py <v> dither
"""
import os, sys, importlib
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import slide
from slide import W, H, PAPER, col, render
from dither import dither_surface

# name -> (duration, draw function, fps, dither tone range) taken from the slide's own module
VIDEOS = {
    'what_is_scutter': lambda m: (m.DUR / m.SPEED, m.draw_video, slide.FPS, {}),
    'recipe_overhaul': lambda m: (m.DUR, m.draw, m.FPS_R, {}),
    'scutter_map': lambda m: (m.DUR, m.draw, m.FPS_MAP, dict(lo=0.12, hi=0.97)),   # keep the choropleth's darks
    'scutter_extremists': lambda m: (m.DUR, m.draw, m.FPS_X, {}),
    'medieval_brew': lambda m: (m.DUR, m.draw, m.FPS_K, {}),
}
TYPE_FUNCS = ('draw_text', 'box_word', 'leader')


def _silent(name, orig):
    if name == 'draw_text':     # still measures (callers use the width), draws nothing
        def f(cv, s, x, y, fnt, c=slide.INK, a=1.0, track=0.0, anchor='l'):
            return orig(cv, s, x, y, fnt, c, 0.0, track, anchor)
        return f
    return lambda *a, **k: 0.0


class TypeOff:
    """Context manager: switch the type off in every slide module loaded from this folder."""
    def __enter__(self):
        self.saved = []
        for m in list(sys.modules.values()):
            if getattr(m, '__file__', None) and os.path.dirname(os.path.abspath(m.__file__)) == HERE:
                for n in TYPE_FUNCS:
                    if hasattr(m, n):
                        orig = getattr(m, n)
                        self.saved.append((m, n, orig))
                        setattr(m, n, _silent(n, getattr(slide, n)))
        return self

    def __exit__(self, *exc):
        for m, n, orig in self.saved:
            setattr(m, n, orig)


def dithered(draw, tone):
    full = skia.Surface(W, H)
    art = skia.Surface(W, H)

    def d(cv, t):
        full.getCanvas().clear(col(PAPER))
        draw(full.getCanvas(), t)
        art.getCanvas().clear(col(PAPER))
        with TypeOff():
            draw(art.getCanvas(), t)
        A = full.makeImageSnapshot().toarray()
        B = art.makeImageSnapshot().toarray()
        D = dither_surface(art, **tone).toarray()
        typ = (np.abs(A[..., :3].astype(np.int16) - B[..., :3]).max(-1) > 2)[..., None]
        out = np.ascontiguousarray(np.where(typ, A, D))
        out[..., 3] = 255
        cv.drawImage(skia.Image.fromarray(out, colorType=skia.kRGBA_8888_ColorType), 0, 0)
    return d


if __name__ == '__main__':
    for name in sys.argv[1:] or list(VIDEOS):
        m = importlib.import_module(name)
        dur, draw, fps, tone = VIDEOS[name](m)
        print(render(name + '_dither', dur, dithered(draw, tone), fps=fps))
