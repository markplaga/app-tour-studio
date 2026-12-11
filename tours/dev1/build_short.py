#!/usr/bin/env python3
"""Short A (vertical 1080x1920): short/index.html from the tour footage."""
import json, subprocess, sys, html
from pathlib import Path
ROOT = Path(__file__).parent
FOOT = ROOT / 'footage'
OUT = ROOT / 'short'
VO = ROOT / 'shortvo' / 'out'
BW, BH = 1080, 900
PAPER = '#f7f4ee'
(OUT / 'assets').mkdir(parents=True, exist_ok=True)

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-800:])
def marks(n): return json.load(open(FOOT / f'{n}.marks.json'))
def mk(n, k): return next(m for m in marks(n)['marks'] if m['name'] == k)

def band(out, src, seg, dur, crop, card=False, speed=None):
    lead = marks(src)['lead_trim_s']
    x, y, w, h = crop
    vf = [f'crop={w}:{h}:{x}:{y}']
    if card:
        vf.append(f'scale={BW - 80}:-2:flags=lanczos,pad={BW}:{BH}:(ow-iw)/2:(oh-ih)/2:color={PAPER}')
    else:
        vf.append(f'scale={BW}:{BH}:flags=lanczos')
    sp = speed or max(0.8, min(2.0, (seg[1] - seg[0]) / dur))
    vf += [f'setpts=PTS/{sp:.3f}', 'fps=30', f'tpad=stop_mode=clone:stop_duration={dur + 1}', 'format=yuv420p']
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{lead + seg[0]:.3f}', '-t', f'{seg[1] - seg[0]:.3f}', '-i', str(FOOT / f'{src}.webm'),
         '-vf', ','.join(vf), '-t', f'{dur:.3f}', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', str(OUT / 'assets' / out)])

STAGE_SHOW = [227, 192, 835, 696]      # c01: stage only, 1.2 : 1 (cat centred)
STAGE_UI = [225, 178, 840, 700]        # other scenes: stage beside the panel
s0 = mk('c01-show', 'stop')['start'] + 0.1
sh5 = mk('c05-timeline', 'show')['start']
tr = mk('c05-timeline', 'track')['end']
rec = mk('c10-record', 'rec')['start']
vo = json.load(open(VO / 'durations.json'))
MIN = {'a1': 3.2, 'a2': 3.4, 'a3': 3.4, 'a4': 3.4, 'a5': 3.2, 'a6': 4.6}
HOOK = {'a1': 'A free cartoon maker.', 'a2': 'Pick a star.', 'a3': 'Add a dance.', 'a4': 'Type a line.', 'a5': 'Hit record.', 'a6': 'Who stars in your first show?'}
SEG = [
    ('a1', 'c01-show', [s0, s0 + 3.2], STAGE_SHOW, False),
    ('a2', 'c03-cast', [mk('c03-cast', 'same-motion,-new-skeleton')['end'], mk('c03-cast', 'joints')['end'] + 1.5], STAGE_UI, False),
    ('a3', 'c05-timeline', [sh5 + 1.0, sh5 + 4.4], STAGE_UI, False),
    ('a4', 'c05-timeline', [tr + 2.0, tr + 7.0], STAGE_UI, False),
    ('a5', 'c10-record', [rec - 3.6, rec + 0.6], [0, 0, 1920, 1080], True),
    ('a6', 'c01-show', [s0, s0 + 4.6], STAGE_SHOW, False),
]
t, items = 0.0, []
for sid, src, seg, crop, card in SEG:
    dur = round(max(MIN[sid], vo[sid] + 0.5), 2)
    band(f'{sid}.mp4', src, seg, dur, crop, card=card, speed=1.0 if sid in ('a1', 'a6') else None)
    subprocess.run(['cp', str(VO / f'{sid}.wav'), str(OUT / 'assets' / f'{sid}.wav')])
    items.append((sid, round(t, 2), dur, HOOK[sid]))
    t += dur
TOTAL = round(t, 2)
E = html.escape
body, js = [], []
for sid, st, du, hook in items:
    body.append(f'<video class="clip band" id="v-{sid}" src="assets/{sid}.mp4" muted playsinline data-start="{st}" data-duration="{du}" data-track-index="1"></video>')
    body.append(f'<div class="clip hook" id="h-{sid}" data-start="{st}" data-duration="{du}" data-track-index="2">{E(hook)}</div>')
    js.append(f"tl.from('#h-{sid}',{{y:-24,opacity:0,duration:0.22,ease:'back.out(2)'}},{st});")
    body.append(f'<audio id="a-{sid}" src="assets/{sid}.wav" data-start="{st + 0.1:.2f}" data-duration="{vo[sid]:.2f}" data-volume="1" data-track-index="4"></audio>')
body.append(f'<div class="clip sub" id="sub1" data-start="0.3" data-duration="{items[0][2] - 0.3:.2f}" data-track-index="3">In your browser.</div>')
a6 = items[-1]
body.append(f'<div class="clip ask" id="ask" data-start="{a6[1] + 1.4:.2f}" data-duration="{a6[2] - 1.4:.2f}" data-track-index="3">Three words, below</div>')
js.append(f"tl.from('#ask',{{scale:0.8,opacity:0,duration:0.3,ease:'back.out(2)'}},{a6[1] + 1.4:.2f});")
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
.band {{ left:0; top:500px; width:1080px; height:900px; object-fit:cover; border-top:3px solid var(--line); border-bottom:3px solid var(--line); }}
.hook {{ left:60px; right:60px; top:250px; text-align:center; font-size:92px; font-weight:800; line-height:1.05; letter-spacing:-0.02em; }}
.sub {{ left:0; right:0; top:1440px; text-align:center; font-size:56px; font-weight:700; color:var(--accent); }}
.ask {{ left:0; right:0; top:1460px; margin:0 auto; width:640px; text-align:center; background:var(--accent); color:#fff; font-size:48px; font-weight:800; padding:20px 0; border-radius:999px; }}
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
