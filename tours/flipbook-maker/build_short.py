#!/usr/bin/env python3
"""Short A ("This GIF... is now this"): vertical 1080x1920 HyperFrames project in short/."""
import json, subprocess, sys, html
from pathlib import Path

ROOT = Path(__file__).parent
FOOT = ROOT / 'footage'
OUT = ROOT / 'short'
VO = ROOT / 'voice' / 'short_af_heart'
BW, BH = 1080, 900          # footage band
PAPER = '#f7f4ee'
(OUT / 'assets').mkdir(parents=True, exist_ok=True)
(OUT / 'lib').mkdir(exist_ok=True)
subprocess.run(['cp', str(ROOT / 'tour' / 'lib' / 'gsap.min.js'), str(OUT / 'lib/')])

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-800:])

def marks(name):
    return json.load(open(FOOT / f'{name}.marks.json'))

def band(out, src, seg, dur, crop, card=False):
    lead = marks(src)['lead_trim_s']
    x, y, w, h = crop
    vf = [f'crop={w}:{h}:{x}:{y}']
    if card:
        vf.append(f'scale={BW - 80}:-2:flags=lanczos,pad={BW}:{BH}:(ow-iw)/2:(oh-ih)/2:color={PAPER}')
    else:
        vf.append(f'scale={BW}:{BH}:flags=lanczos')
    sp = max(0.8, min(2.0, (seg[1] - seg[0]) / dur))
    vf += [f'setpts=PTS/{sp:.3f}', 'fps=30', f'tpad=stop_mode=clone:stop_duration={dur + 1}', 'format=yuv420p']
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{lead + seg[0]:.3f}', '-t', f'{seg[1] - seg[0]:.3f}', '-i', str(FOOT / f'{src}.webm'),
         '-vf', ','.join(vf), '-t', f'{dur:.3f}', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', str(OUT / 'assets' / out)])

def gif_band(out, frames, dur):
    a, b = frames  # frame range of the 12 fps cake GIF
    run(['ffmpeg', '-v', 'error', '-y', '-i', str(ROOT / 'assets' / 'birthday-cake.gif'),
         '-vf', f"select='between(n\\,{a}\\,{b})',setpts=N/12/TB,scale={BW - 120}:-2:flags=lanczos,pad={BW}:{BH}:(ow-iw)/2:(oh-ih)/2:color=white,"
                f"fps=30,tpad=stop_mode=clone:stop_duration={dur + 1},format=yuv420p",
         '-t', f'{dur:.3f}', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', str(OUT / 'assets' / out)])

canvas = next(k['box'] for k in marks('s01-flip-closeup')['marks'] if k['kind'] == 'crop')
canvas = [int(v) for v in canvas]
SEG = [  # id, dur, hook text, kind, args, stand-in tag
    ('a1', 2.2, 'This GIF…', 'gif', ((0, 26),), None),
    ('a2', 3.4, '…is now this.', 'flip', (), "Stand-in: Mark's real flip"),
    ('a3', 3.3, 'Drop it in', 'band', ('s04-drop', [1.8, 5.4], [150, 0, 1296, 1080], False), None),
    ('a4', 3.3, 'Preview the flip', 'band', ('s05-preview', [5.6, 9.2], [820, 430, 900, 750], False), None),
    ('a5', 3.4, 'Print, cut, clip', 'band', ('s08-print', [4.0, 7.4], [560, 140, 1080, 900], False), "Stand-in: Mark's cutting clip"),
    ('a6', 3.8, 'Free. Nothing uploaded.', 'flip', (), None),
    ('a7', 5.6, 'What would YOU flip?', 'gif', ((40, 47),), None),
]
t, items = 0.0, []
for sid, dur, hook, kind, args, tag in SEG:
    if kind == 'gif':
        gif_band(f'{sid}.mp4', args[0], dur)
    elif kind == 'flip':
        subprocess.run(['python3', 'make_flip.py', str(OUT / 'assets' / f'{sid}.mp4'), str(BW), str(BH), str(dur)], cwd=ROOT, check=True)
    else:
        band(f'{sid}.mp4', args[0], args[1], dur, args[2], card=args[3])
    subprocess.run(['cp', str(VO / f'{sid}.wav'), str(OUT / 'assets' / f'{sid}.wav')])
    items.append((sid, round(t, 2), dur, hook, tag))
    t += dur
TOTAL = round(t, 2)
vo = json.load(open(VO / 'durations.json'))

E = html.escape
body, js = [], []
for sid, st, du, hook, tag in items:
    body.append(f'<video class="clip band" id="v-{sid}" src="assets/{sid}.mp4" muted playsinline data-start="{st}" data-duration="{du}" data-track-index="1"></video>')
    body.append(f'<div class="clip hook" id="h-{sid}" data-start="{st}" data-duration="{du}" data-track-index="2">{E(hook)}</div>')
    js.append(f"tl.from('#h-{sid}',{{y:-24,opacity:0,duration:0.22,ease:'back.out(2)'}},{st});")
    body.append(f'<audio id="a-{sid}" src="assets/{sid}.wav" data-start="{st + 0.1:.2f}" data-duration="{vo[sid]:.2f}" data-volume="1" data-track-index="4"></audio>')
    if tag:
        body.append(f'<div class="clip tag" id="t-{sid}" data-start="{st}" data-duration="{du}" data-track-index="3">{E(tag)}</div>')
# the comment prompt stays up through the end; the last frame (all candles lit) matches the first so it loops
a7 = items[-1]
body.append(f'<div class="clip ask" id="ask" data-start="{a7[1] + 1.2:.2f}" data-duration="{a7[2] - 1.2:.2f}" data-track-index="3">Comment below</div>')
js.append(f"tl.from('#ask',{{scale:0.8,opacity:0,duration:0.3,ease:'back.out(2)'}},{a7[1] + 1.2:.2f});")

doc = f'''<!doctype html>
<html lang="en" data-resolution="portrait">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="lib/gsap.min.js"></script>
<style>
:root {{ --paper:{PAPER}; --ink:#1f1d1a; --accent:#b8452a; --line:#d9d3c7; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; overflow:hidden; background:var(--paper); font-family:Inter, Arial, sans-serif; color:var(--ink); }}
#root {{ position:relative; width:1080px; height:1920px; overflow:hidden; }}
.clip {{ position:absolute; }}
.band {{ left:0; top:420px; width:1080px; height:900px; object-fit:cover; border-top:3px solid var(--line); border-bottom:3px solid var(--line); }}
.hook {{ left:60px; right:60px; top:170px; text-align:center; font-size:92px; font-weight:800; line-height:1.05; letter-spacing:-0.02em; }}
.tag {{ left:60px; top:1350px; background:rgba(31,29,26,0.85); color:#fff; font-size:30px; font-weight:600; padding:10px 18px; border-radius:10px; }}
.ask {{ left:0; right:0; top:1380px; margin:0 auto; width:520px; text-align:center; background:var(--accent); color:#fff; font-size:48px; font-weight:800; padding:20px 0; border-radius:999px; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1080" data-height="1920">
{chr(10).join(body)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
'''
(OUT / 'index.html').write_text(doc)
print(f'short: {len(items)} beats, {TOTAL}s')
