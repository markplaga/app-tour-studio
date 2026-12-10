import json, sys, numpy as np, soundfile as sf
from kokoro import KPipeline
voice = sys.argv[1]; outdir = sys.argv[2]
texts = json.load(open('narration.json'))
pipe = KPipeline(lang_code='a')
summary = {}
for sid, text in texts.items():
    audio_parts, words, t = [], [], 0.0
    for r in pipe(text, voice=voice, speed=float(sys.argv[3]) if len(sys.argv)>3 else 1.0):
        a = r.audio.numpy() if hasattr(r.audio, 'numpy') else np.asarray(r.audio)
        for tok in (r.tokens or []):
            if tok.start_ts is not None and tok.text.strip():
                words.append({'w': tok.text + (tok.whitespace and '' or ''), 'start': round(t + tok.start_ts, 3), 'end': round(t + (tok.end_ts or tok.start_ts), 3)})
        audio_parts.append(a); t += len(a) / 24000
        audio_parts.append(np.zeros(int(0.12 * 24000), dtype=a.dtype)); t += 0.12
    audio = np.concatenate(audio_parts[:-1])
    sf.write(f'{outdir}/{sid}.wav', audio, 24000)
    json.dump(words, open(f'{outdir}/{sid}.words.json', 'w'))
    summary[sid] = round(len(audio) / 24000, 2)
    print(sid, summary[sid], flush=True)
json.dump(summary, open(f'{outdir}/durations.json', 'w'), indent=1)
