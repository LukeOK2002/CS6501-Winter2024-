"""Generate the French voiceover with Chatterbox Multilingual (MIT), voice-matched to a native French narrator
reference. Every line is generated N times; Whisper transcribes each take and the most faithful one is kept.
Usage: python make_takes.py script_fr.json ref.wav out_dir [takes] [only=key1,key2]"""
import sys, os, json, re, unicodedata, difflib
import numpy as np, torch, torchaudio, librosa, soundfile as sf
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
from faster_whisper import WhisperModel

script, ref, out = sys.argv[1], sys.argv[2], sys.argv[3]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 3
ONLY = set(sys.argv[5].split(',')) if len(sys.argv) > 5 else None
os.makedirs(out, exist_ok=True)
tts = ChatterboxMultilingualTTS.from_pretrained(device='cpu')
asr = WhisperModel('medium', device='cpu', compute_type='int8')


def norm(s):
    from num2words import num2words
    s = re.sub(r'(\d+)\s*%', lambda m: num2words(int(m.group(1)), lang='fr') + ' pour cent', s)
    s = re.sub(r'\d+', lambda m: num2words(int(m.group(0)), lang='fr'), s)
    s = unicodedata.normalize('NFKD', s.lower().replace('-', ' '))
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9 ]+', ' ', s.replace("'", ' ').replace('’', ' ')).split()


mpath = os.path.join(out, 'takes.json')
manifest = json.load(open(mpath)) if ONLY and os.path.exists(mpath) else {}
for slide in json.load(open(script))['slides']:
    for j, line in enumerate(slide['lines']):
        key = f"{slide['id']}_{j}"
        if ONLY and key not in ONLY:
            continue
        best = None
        for k in range(N):
            torch.manual_seed(1000 * k + 7)
            w = tts.generate(line['text'], language_id='fr', audio_prompt_path=ref, exaggeration=0.55, cfg_weight=0.4)
            a = w.squeeze(0).numpy()
            a16 = librosa.resample(a, orig_sr=tts.sr, target_sr=16000)
            segs, _ = asr.transcribe(a16, language='fr', beam_size=5)
            heard = ' '.join(s.text for s in segs).strip()
            score = difflib.SequenceMatcher(None, norm(line['text']), norm(heard)).ratio()
            print(key, k, round(score, 3), '|', heard, flush=True)
            if best is None or score >= best[0] - 1e-6:          # on a tie keep the later (fresher) take
                best = (score, a, heard)
            if score >= 0.999:
                break
        score, a, heard = best
        a, _ = librosa.effects.trim(a, top_db=38, frame_length=1024, hop_length=128)
        pad = np.zeros(int(.04 * tts.sr), dtype=a.dtype)
        a = np.concatenate([pad, a, pad])
        sf.write(os.path.join(out, key + '.wav'), a, tts.sr)
        manifest[key] = dict(text=line['text'], heard=heard, score=round(score, 3), dur=round(len(a) / tts.sr, 3))
        json.dump(manifest, open(os.path.join(out, 'takes.json'), 'w'), ensure_ascii=False, indent=1)
print('done')
