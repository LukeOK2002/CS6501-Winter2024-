"""Slide 6b: the Tung in Javanese folklore. 1080x1440.

  0.0  the quote, laid out like slide 4
  7.5  it gives way to luke's clip (parasite.mov); two sentences type out above it in turn, and a white line
       grows along the bottom edge of the clip as it plays

The clip's black top edge and its closing TikTok card are left out; its own labels are kept.

Run: python3 slide6b.py      STILLS=0,20 OUT=/tmp python3 slide6b.py
"""
import os, subprocess
import numpy as np
import skia
from slide import *                                   # noqa
from slide2 import F, TR, L
from slide4 import quote_page

NAME = 'tung-06b-mythology'
TITLE = 'Indonesians expanded on Tunger mythology'
QUOTE = ['“The Tung (also Tunger) is a', 'little-known forest _jin_.', 'Thought to invade the host’s',
         'body, *building a home for*', '*himself within*. Recorded', 'in West Javanese folktales,', 'where he is sometimes',
         'depicted as a pentungan bat”']
SOURCE = '— A. G. Cooksworth, Javanese Folklore and Religion'
TEXT = [['This is thought to reflect fears of'], ['parasites, which were quite common'], ['during this period']]
TEXT2 = [['Some depictions of'], ['Tung Tung Tung Sahur reflect this']]
T_NEXT = 6.5                                           # into the clip: the first sentence makes way for the second

CLIP, CLIP_LEN = os.path.join(HERE, 'parasite.mov'), 65.6
T_OUT, T_CLIP = 7.5, 7.7
DUR = T_CLIP + CLIP_LEN
CW, CH = 608, 1066                                     # 576x1010 of the clip, scaled
CX, CY = (W - CW) // 2, 326
BAR = 15                                               # the clip's own black bottom edge, which the line runs along


class Frames:
    """Decodes the clip in order, starting again only when asked to jump."""
    p, i = None, -2

    def get(self, i):
        if i == self.i:
            return self.img
        if i != self.i + 1:
            if self.p:
                self.p.kill()
            self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(i / FPS), '-i', CLIP, '-an', '-vf',
                                       f'fps={FPS},crop=576:1010:0:14,scale={CW}:{CH}:flags=lanczos', '-f', 'rawvideo',
                                       '-pix_fmt', 'rgba', '-'], stdout=subprocess.PIPE)
        b = self.p.stdout.read(CW * CH * 4)
        assert len(b) == CW * CH * 4, f'no clip frame {i}'
        self.img = skia.Image.fromarray(np.frombuffer(b, np.uint8).reshape(CH, CW, 4).copy(),
                                        colorType=skia.kRGBA_8888_ColorType)
        self.i = i
        return self.img


FRAMES = Frames()


def draw(cv, t):
    out = ease(prog(t, T_OUT, T_CLIP))
    if out < 1:
        cv.saveLayerAlpha(None, int(255 * (1 - out)))
        quote_page(cv, TITLE, QUOTE, SOURCE, 36)
        cv.restore()
    c = t - T_CLIP
    if c < -1e-6:
        return
    gone = ease(prog(c, T_NEXT - .25, T_NEXT))
    if gone < 1:
        cv.saveLayerAlpha(None, int(255 * (1 - gone)))
        typed(cv, TEXT, c, 0, F, L, 140, 66, TR)
        cv.restore()
    typed(cv, TEXT2, c, T_NEXT, F, L, 140, 66, TR)
    cv.drawImage(FRAMES.get(int(round(c * FPS))), CX, CY, skia.SamplingOptions(), skia.Paint(Alphaf=ease(prog(c, 0, .3))))
    p = prog(c, 0, CLIP_LEN - 2 / FPS)
    cv.drawRect(skia.Rect.MakeLTRB(CX - 1, CY + CH - BAR, CX + CW * p, CY + CH + 1), paint(PAPER))


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        print(render(NAME, DUR, draw))
    else:
        out = os.environ.get('OUT', os.path.join(HERE, 'out'))
        silent = render(NAME + '-silent', DUR, draw, out_dir=out)
        final = os.path.join(out, NAME + '.mp4')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', silent, '-t', str(CLIP_LEN), '-i', CLIP, '-filter_complex',
                        f'[1:a]afade=t=out:st={CLIP_LEN - .3:.2f}:d=0.3,adelay={int(T_CLIP * 1000)}:all=1,apad[a]',
                        '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', f'{DUR:.3f}',
                        '-movflags', '+faststart', final], check=True)
        os.remove(silent)
        os.replace(render(NAME, DUR, draw, out_dir=out, stills='0')[0], os.path.join(out, NAME + '.png'))
        print(final)
