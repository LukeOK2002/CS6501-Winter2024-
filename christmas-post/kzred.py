"""Set-up shared by the Kurzgesagt-style slides: the kz toolkit at 1080x1440 in the carousel's reds, plus rendering.

Needs skia-python and numpy, and KZ set to the kurzgesagt-reel skill's scripts folder.
  KZ=... python3 slide6.py                          -> out/<name>.mp4 + .png
  KZ=... STILLS=0,2.5,8 python3 slide6.py /tmp/dir  -> stills only
"""
import os, subprocess, sys
sys.path.insert(0, os.environ['KZ'])
import kz
kz.H = 1440                                             # the toolkit defaults to 1920 tall reels
kz.dark = lambda c, f=.2: kz.mix(c, (44, 6, 14), f)     # shade towards maroon, not purple
kz.INK = (50, 10, 16)
from kz import *
H = 1440
dark = kz.dark
BG, FILL, DIM, LINE = '#3a0f13', '#66201f', '#a53a37', '#ff5f57'
CREAM = '#ffdccd'


def title(cv, lines, size=84):
    """Same headline as the other slides, on a calm strip of background."""
    cv.drawRect(R(0, 0, W, 560), paint(shader=lin(0, 0, 0, 560, [(BG, 255), (BG, 215), (BG, 0)], [0, .72, 1])))
    f = font('bold', size)
    for i, s in enumerate(lines):
        assert f.measureText(s) <= 920, s
        cv.drawString(s, 80, 178 + i * size * 1.09, f, paint(LINE))


def frames(draw, times, sink):
    surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    cv = surf.getCanvas()
    for fi in times:
        draw(cv, fi / FPS, fi)
        grain(cv, fi, 14)
        sink(fi, surf.makeImageSnapshot())


def encode(name, dur, draw, part):
    """One quarter of the video, so four can render side by side."""
    n = int(dur * FPS)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-threads', '1', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', f'/tmp/{name}-{part}.mp4'], stdin=subprocess.PIPE)
    frames(draw, range(n * part // 4, n * (part + 1) // 4), lambda _, im: p.stdin.write(im.tobytes()))
    p.stdin.close()
    if p.wait():
        raise SystemExit('ffmpeg failed')


def main(name, dur, draw, cover):
    if os.environ.get('STILLS'):
        frames(draw, [round(float(s) * FPS) for s in os.environ['STILLS'].split(',')], lambda fi, im: im.save(f'{sys.argv[1]}/{name}-{fi:03d}.png'))
    elif len(sys.argv) > 1:
        encode(name, dur, draw, int(sys.argv[1]))
    else:
        jobs = [subprocess.Popen([sys.executable, sys.argv[0], str(i)]) for i in range(4)]
        if any([j.wait() for j in jobs]):
            raise SystemExit('render failed')
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', name)
        with open(f'/tmp/{name}.txt', 'w') as f:
            f.write(''.join(f"file '/tmp/{name}-{i}.mp4'\n" for i in range(4)))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'/tmp/{name}.txt', '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100',
                        '-shortest', '-c:v', 'copy', '-c:a', 'aac', '-movflags', '+faststart', out + '.mp4'], check=True)
        frames(draw, [round(cover * FPS)], lambda _, im: im.save(out + '.png'))
        print(out + '.mp4')
