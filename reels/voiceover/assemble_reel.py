"""Assemble the French reel from the slides (rendered with REEL_LANG=fr), padded to 1080x1920.

    python3 assemble_reel.py script_fr.json - out.mp4          # silent reel, paced for the script
    python3 assemble_reel.py script_fr.json voice_dir out.mp4  # with your own recorded lines

Voice files are named <slide id>_<line index> with any audio extension (s1_0.wav, s1_1.m4a, s2_0.mp3, ...).
Each line starts at its cue (or a short breath after the previous line, if that one runs long); a slide holds on
its last frame if its lines need longer than the animation. Voice is mastered to -14 LUFS for Instagram.
Also writes <out>.srt with every line at the time it is (or should be) spoken: import it into CapCut or
Instagram's editor as captions, or read it while recording."""
import sys, os, json, glob, subprocess, tempfile, wave
import numpy as np

script, takes, out = sys.argv[1], sys.argv[2], sys.argv[3]
VOICE = takes != '-'
HERE = os.path.dirname(os.path.abspath(__file__))
SLIDES = os.path.dirname(HERE)
SR = 48000
GAP = .18          # minimum breath between two lines
TAIL = .55         # time after the last line before the cut


def sh(*a):
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def probe_dur(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                       capture_output=True, text=True, check=True)
    return float(r.stdout)


def load_audio(p):
    """Mono float32 at SR (decoded and resampled with ffmpeg)."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


def voice_file(key):
    hits = [p for p in glob.glob(os.path.join(takes, key + '.*')) if not p.endswith('.json')]
    if not hits:
        sys.exit(f'missing voice file for {key} in {takes}')
    return hits[0]


def srt_time(s):
    ms = int(round(s * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


tmp = tempfile.mkdtemp(prefix='reel_')
segs, track, cursor, cues = [], [], 0.0, []
for slide in json.load(open(script))['slides']:
    src = os.path.join(SLIDES, slide['src'])
    base = probe_dur(src)
    end_prev, placed, mine = -1.0, [], []
    for j, line in enumerate(slide['lines']):
        if VOICE:
            a = load_audio(voice_file(f"{slide['id']}_{j}"))
            t0 = max(line['t'], end_prev + GAP)
            end_prev = t0 + len(a) / SR
            placed.append((t0, a))
        else:
            t0 = line['t']
        mine.append([cursor + t0, None, line['text']])
    length = max(base, end_prev + TAIL) if VOICE else base
    # caption end: the end of the recording, or (silent reel) just before the next line / the end of the slide
    for i, c in enumerate(mine):
        if VOICE:
            c[1] = c[0] + len(placed[i][1]) / SR
        else:
            c[1] = (mine[i + 1][0] if i + 1 < len(mine) else cursor + length) - .1
    cues += mine
    seg = os.path.join(tmp, f"{slide['id']}.mp4")
    hold = max(0.0, length - base)
    sh('ffmpeg', '-y', '-i', src, '-vf', f'tpad=stop_mode=clone:stop_duration={hold:.3f},'
       'pad=1080:1920:0:240:white,format=yuv420p', '-t', f'{length:.3f}',
       '-an', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-r', '30', seg)
    real = probe_dur(seg)
    segs.append(seg)
    buf = np.zeros(int(round(real * SR)), dtype=np.float32)
    for t0, a in placed:
        i = int(t0 * SR)
        n = min(len(a), len(buf) - i)
        buf[i:i + n] += a[:n]
    track.append(buf)
    print(f"{slide['id']}: {real:5.2f}s" + (f"  (animation {base:4.1f}s, voice ends {end_prev:4.2f}s)" if VOICE else ''))
    cursor += real

lst = os.path.join(tmp, 'list.txt')
open(lst, 'w').write(''.join(f"file '{s}'\n" for s in segs))
video = os.path.join(tmp, 'video.mp4')
sh('ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', video)

audio = os.path.join(tmp, 'audio.wav')
if VOICE:
    raw = os.path.join(tmp, 'vo.wav')
    pcm = (np.clip(np.concatenate(track), -1, 1) * 32767).astype(np.int16)
    with wave.open(raw, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    sh('ffmpeg', '-y', '-i', raw, '-af',
       'highpass=f=75,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I=-14:TP=-1.5:LRA=9',
       '-ar', str(SR), '-ac', '2', audio)
else:
    # a silent stereo track, so editors (CapCut, Instagram) treat it as an ordinary clip to put a voice on
    sh('ffmpeg', '-y', '-f', 'lavfi', '-i', f'anullsrc=r={SR}:cl=stereo', '-t', f'{cursor:.3f}', audio)
sh('ffmpeg', '-y', '-i', video, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
   '-shortest', '-movflags', '+faststart', out)

with open(os.path.splitext(out)[0] + '.srt', 'w') as f:
    for i, (a, b, s) in enumerate(cues, 1):
        f.write(f'{i}\n{srt_time(a)} --> {srt_time(b)}\n{s}\n\n')
print('total', round(probe_dur(out), 2), 's ->', out)
