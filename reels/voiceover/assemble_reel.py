"""Assemble the French reel: slides (rendered with REEL_LANG=fr) padded to 1080x1920, voiceover lines placed at
their cues, slides held on their last frame where the voice needs longer, audio mastered for Instagram.
Usage: python3 assemble_reel.py script_fr.json takes_dir out.mp4"""
import sys, os, json, subprocess, tempfile, wave
import numpy as np

script, takes, out = sys.argv[1], sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
SLIDES = os.path.dirname(HERE)
SR = 48000
GAP = .18          # minimum breath between two lines
TAIL = .55         # time after the last line before the cut
STATIC_TAIL = .9


def sh(*a):
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def probe_dur(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                       capture_output=True, text=True, check=True)
    return float(r.stdout)


def load_wav(p):
    """Mono float32 at SR (resampled with ffmpeg)."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


tmp = tempfile.mkdtemp(prefix='reel_')
segs, track, cursor, cues = [], [], 0.0, []
for slide in json.load(open(script))['slides']:
    src = os.path.join(SLIDES, slide['src'])
    static = src.endswith('.png')
    base = 0.0 if static else probe_dur(src)
    end_prev, placed = -1.0, []
    for j, line in enumerate(slide['lines']):
        a = load_wav(os.path.join(takes, f"{slide['id']}_{j}.wav"))
        t0 = max(line['t'], end_prev + GAP)
        placed.append((t0, a))
        end_prev = t0 + len(a) / SR
        cues.append((round(cursor + t0, 2), round(len(a) / SR, 2), line['text']))
    length = max(base, end_prev + (STATIC_TAIL if static else TAIL))
    seg = os.path.join(tmp, f"{slide['id']}.mp4")
    vf = 'pad=1080:1920:0:240:white,format=yuv420p'
    if static:
        sh('ffmpeg', '-y', '-loop', '1', '-framerate', '30', '-i', src, '-vf', vf, '-t', f'{length:.3f}',
           '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-r', '30', seg)
    else:
        hold = max(0.0, length - base)
        sh('ffmpeg', '-y', '-i', src, '-vf', f'tpad=stop_mode=clone:stop_duration={hold:.3f},{vf}', '-t', f'{length:.3f}',
           '-an', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-r', '30', seg)
    real = probe_dur(seg)
    segs.append(seg)
    buf = np.zeros(int(round(real * SR)), dtype=np.float32)
    for t0, a in placed:
        i = int(t0 * SR)
        n = min(len(a), len(buf) - i)
        buf[i:i + n] += a[:n]
    track.append(buf)
    print(f"{slide['id']}: {real:5.2f}s (animation {base:4.1f}s, voice ends {end_prev:4.2f}s)")
    cursor += real

# voice track -> mastered audio
raw = os.path.join(tmp, 'vo.wav')
pcm = (np.clip(np.concatenate(track), -1, 1) * 32767).astype(np.int16)
with wave.open(raw, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
master = os.path.join(tmp, 'vo_master.wav')
sh('ffmpeg', '-y', '-i', raw, '-af',
   'highpass=f=75,equalizer=f=3500:t=q:w=1.2:g=2,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,'
   'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', str(SR), '-ac', '2', master)

lst = os.path.join(tmp, 'list.txt')
open(lst, 'w').write(''.join(f"file '{s}'\n" for s in segs))
video = os.path.join(tmp, 'video.mp4')
sh('ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', video)
sh('ffmpeg', '-y', '-i', video, '-i', master, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
   '-shortest', '-movflags', '+faststart', out)
json.dump(cues, open(os.path.splitext(out)[0] + '_cues.json', 'w'), ensure_ascii=False, indent=1)
print('total', round(probe_dur(out), 2), 's ->', out)
