#!/usr/bin/env python3
"""Build the Flipbook Maker tour: prepare clips, then write tour/index.html.

    python3 build.py [voice]      # voice: af_heart (default) or am_michael
"""
import json, subprocess, sys, html
from pathlib import Path

ROOT = Path(__file__).parent
FOOT = ROOT / 'footage'
TOUR = ROOT / 'tour'
VOICE = sys.argv[1] if len(sys.argv) > 1 else 'af_heart'
VO = ROOT / 'voice' / VOICE
W, H, FPS = 1920, 1080, 30
PAPER = '#f7f4ee'
PAD = 0.55  # breathing room after each scene's narration

def marks(name):
    return json.load(open(FOOT / f'{name}.marks.json'))

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"ffmpeg failed: {' '.join(cmd)}\n{r.stderr[-800:]}")

def clip(out, src, seg, dur, crop=None, speed=None, fit_card=False):
    """Cut seg=[a,b] (seconds after page load) from src, retime to dur, write mp4."""
    m = marks(src)
    lead = m['lead_trim_s']
    a, b = seg
    seglen = b - a
    sp = speed or max(0.75, min(2.6, seglen / dur))
    vf = []
    if crop:
        x, y, w, h = crop
        vf.append(f'crop={int(w)}:{int(h)}:{int(x)}:{int(y)}')
    if fit_card:  # cropped preview: scale up onto a paper card
        vf.append(f'scale=-2:900:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={PAPER}')
    vf += [f'setpts=PTS/{sp:.4f}', f'fps={FPS}', f'tpad=stop_mode=clone:stop_duration={dur + 1:.2f}',
           f'scale={W}:{H}', 'format=yuv420p']
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{lead + a:.3f}', '-t', f'{seglen:.3f}', '-i', str(FOOT / f'{src}.webm'),
         '-vf', ','.join(vf), '-t', f'{dur:.3f}', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19',
         '-movflags', '+faststart', str(TOUR / 'assets' / 'clips' / out)])
    # zoom/label marks re-timed into the clip
    out_marks = []
    for k in m['marks']:
        if k['kind'] == 'crop':
            continue
        s = (k['start'] - a) / sp
        e = (k['end'] - a) / sp
        if e <= 0.2 or s >= dur - 0.3:
            continue
        out_marks.append({**k, 'start': max(0, s), 'end': min(dur - 0.2, max(e, s + 1.2))})
    return out_marks

def still(out, src, t, blur=False):
    m = marks(src)
    vf = 'boxblur=18:2,eq=brightness=0.04' if blur else 'null'
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{m['lead_trim_s'] + t:.3f}", '-i', str(FOOT / f'{src}.webm'),
         '-frames:v', '1', '-vf', vf, str(TOUR / 'assets' / 'stills' / out)])

def crop_of(src):
    return next(k['box'] for k in marks(src)['marks'] if k['kind'] == 'crop')

# ---------------------------------------------------------------- scenes
durs = json.load(open(VO / 'durations.json'))
D = {k: round(v + PAD, 2) for k, v in durs.items()}
D['s13'] = max(D['s13'], 12.0)  # end card stays up for end-screen elements

scenes = []  # (id, kind, payload)
def add(sid, **kw):
    scenes.append({'id': sid, 'dur': D[sid], **kw})

add('s01', video=('s01-flip.mp4', None, None, {}),
    tag="Stand-in: Mark's real flipbook clip goes here")
add('s02', video=('s02.mp4', 's02-why', [0.3, 17.1], {}))
add('s03', video=('s03.mp4', 's03-ai', [0.3, 26.2], {}))
add('s04', video=('s04.mp4', 's04-drop', [0.2, 14.6], {}))
add('s05', video=('s05.mp4', 's05-preview', [5.2, 12.5], {}))
add('s06', card='comment')
add('s07', video=('s07.mp4', 's07-speed', [0.3, 40.3], {}), speedround=True)
add('s08', video=('s08.mp4', 's08-print', [3.0, 29.3], {}), note='Silhouette cutter? One checkbox.')
add('s09', video=('s09.mp4', 's09-split', [0.3, 26.0], {}))
add('s10', card='subscribe')
add('s11', montage=['m-seed', 'm-logo', 'm-question-card', 'm-flipbook-maker-maker'])
add('s12', video=('s12.mp4', 's12-ask', [0.3, 22.5], {}))
add('s13', card='end')

t = 0.0
for s in scenes:
    s['start'] = round(t, 2)
    t += s['dur']
TOTAL = round(t, 2)

for s in scenes:
    if 'video' in s:
        out, src, seg, kw = s['video']
        if src is None:  # prebuilt clip (the real-slip flip)
            s['marks'] = []
            if not (TOUR / 'assets' / 'clips' / out).exists():
                subprocess.run(['python3', 'make_flip.py', str(TOUR / 'assets' / 'clips' / out), '1920', '1080', str(s['dur'])], cwd=ROOT)
        else:
            s['marks'] = clip(out, src, seg, s['dur'], **kw)
    if 'montage' in s:
        # cut on the words that name each example
        words = json.load(open(VO / f"{s['id']}.words.json"))
        cues = ['seed', 'business', 'question', 'Or']
        def at(w):
            return next((x['start'] for x in words if x['w'].lower() == w.lower()), None)
        bounds = [0.0] + [max(0.0, at(w) - 0.15) for w in cues[1:]] + [s['dur']]
        s['parts'] = []
        for i, src in enumerate(s['montage']):
            a, b = round(bounds[i], 3), round(bounds[i + 1], 3)
            mk = next(k for k in marks(src)['marks'] if k['kind'] == 'crop')
            clip(f's11-{i}.mp4', src, [mk['start'], mk['start'] + (b - a)], b - a, crop=mk['box'], speed=1.0, fit_card=True)
            s['parts'].append((f's11-{i}.mp4', a, round(b - a, 3)))
still('s06.png', 's05-preview', 19.5, blur=True)
still('s10.png', 's09-split', 21.5, blur=True)
for s in scenes:
    subprocess.run(['cp', str(VO / f"{s['id']}.wav"), str(TOUR / 'assets' / 'vo' / f"{s['id']}.wav")])

# ---------------------------------------------------------------- captions
def phrases(words):
    out, cur = [], []
    for w in words:
        if w['w'] in '.,!?:;…' or w['w'] in ('...',):
            if cur:
                cur[-1] = {**cur[-1], 'w': cur[-1]['w'] + w['w'], 'end': w['end']}
            if w['w'] in '.!?:…' and cur:
                out.append(cur); cur = []
            continue
        cur.append(w)
        text = ' '.join(x['w'] for x in cur)
        if len(cur) >= 6 or len(text) > 34:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    merged = []
    for p in out:
        if merged:
            prev = merged[-1]
            plen = prev[-1]['end'] - prev[0]['start']
            text = ' '.join(x['w'] for x in prev + p)
            if plen < 1.6 and len(text) <= 44:
                merged[-1] = prev + p
                continue
        merged.append(p)
    out = merged
    res = []
    for i, p in enumerate(out):
        start = p[0]['start']
        end = out[i + 1][0]['start'] if i + 1 < len(out) else p[-1]['end'] + 0.35
        res.append((round(start, 2), round(max(end, start + 0.4), 2), ' '.join(x['w'] for x in p)))
    return res

caps = []
for s in scenes:
    words = json.load(open(VO / f"{s['id']}.words.json"))
    for a, b, txt in phrases(words):
        caps.append((round(s['start'] + a, 2), round(b - a, 2), txt))

# ---------------------------------------------------------------- html
E = html.escape
body, js = [], []
for s in scenes:
    sid, st, du = s['id'], s['start'], s['dur']
    if 'video' in s:
        body.append(f'''<div class="zw" id="zw-{sid}"><video class="clip full" id="vd-{sid}" src="assets/clips/{s['video'][0]}" muted playsinline data-start="{st}" data-duration="{du}" data-track-index="1"></video></div>''')
        last_zoom_end = -1
        for i, k in enumerate(s.get('marks', [])):
            ks, ke = st + k['start'], st + k['end']
            if k['kind'] == 'zoom' and k['box'] and ks > last_zoom_end + 0.1:
                x, y, w, h = k['box']
                cx, cy = x + w / 2, y + h / 2
                sc = max(1.35, min(1.9, 900 / max(w, 1), 520 / max(h, 1)))
                js.append(f"tl.to('#zw-{sid}',{{scale:{sc:.2f},transformOrigin:'{cx:.0f}px {cy:.0f}px',duration:0.6,ease:'power2.inOut'}},{ks:.2f});")
                zout = min(max(ks + 0.7, ke), st + du - 0.65)
                js.append(f"tl.to('#zw-{sid}',{{scale:1,duration:0.6,ease:'power2.inOut'}},{zout:.2f});")
                last_zoom_end = zout + 0.6
            if k['kind'] == 'label':
                lid = f'lb-{sid}-{i}'
                body.append(f'<div class="clip label" id="{lid}" data-start="{ks:.2f}" data-duration="{ke - ks:.2f}" data-track-index="3">{E(k["text"])}</div>')
                js.append(f"tl.from('#{lid}',{{y:30,opacity:0,duration:0.25,ease:'back.out(2)'}},{ks:.2f});")
        if s.get('speedround'):
            body.append(f'<div class="clip badge" id="bd-{sid}" data-start="{st}" data-duration="{du}" data-track-index="3">SPEED ROUND</div>')
            js.append(f"tl.from('#bd-{sid}',{{x:40,opacity:0,duration:0.3}},{st});")
        if s.get('note'):
            ns = st + du * 0.62
            body.append(f'<div class="clip label" id="nt-{sid}" data-start="{ns:.2f}" data-duration="{du * 0.36:.2f}" data-track-index="3">{E(s["note"])}</div>')
            js.append(f"tl.from('#nt-{sid}',{{y:30,opacity:0,duration:0.25}},{ns:.2f});")
        if s.get('tag'):
            body.append(f'<div class="clip tag" data-start="{st}" data-duration="{du}" data-track-index="4">{E(s["tag"])}</div>')
    if 'montage' in s:
        for j, (f, off, each) in enumerate(s['parts']):
            ps = round(st + off, 2)
            body.append(f'<div class="zw"><video class="clip full" id="mt-{j}" src="assets/clips/{f}" muted playsinline data-start="{ps}" data-duration="{each}" data-track-index="1"></video></div>')
    if s.get('card') == 'comment':
        body.append(f'''<div class="clip scene card" id="cd-{sid}" data-start="{st}" data-duration="{du}" data-track-index="2" style="background-image:url(assets/stills/s06.png)">
  <div class="panel" id="cp-{sid}"><div class="kicker">Comment below</div><div class="big">Your first flipbook,<br>in three words.</div><div class="sub">Mark's are in the pinned comment.</div></div>
</div>''')
        js.append(f"tl.from('#cp-{sid}',{{scale:0.85,opacity:0,duration:0.35,ease:'back.out(1.8)'}},{st + 0.1:.2f});")
    if s.get('card') == 'subscribe':
        body.append(f'''<div class="clip scene card" id="cd-{sid}" data-start="{st}" data-duration="{du}" data-track-index="2" style="background-image:url(assets/stills/s10.png)">
  <div class="panel" id="cp-{sid}"><div class="big">Every app Mark builds<br>gets a tour like this.</div><div class="btn" id="sb-{sid}">Subscribe</div></div>
</div>''')
        js.append(f"tl.from('#cp-{sid}',{{y:40,opacity:0,duration:0.35,ease:'back.out(1.6)'}},{st + 0.1:.2f});")
        js.append(f"tl.to('#sb-{sid}',{{scale:1.08,duration:0.25,yoyo:true,repeat:3,ease:'power1.inOut'}},{st + 1.6:.2f});")
    if s.get('card') == 'end':
        body.append(f'''<div class="clip scene endcard" id="cd-{sid}" data-start="{st}" data-duration="{du}" data-track-index="2">
  <div class="brand">Mark's Workshop</div>
  <div class="next" id="nx-{sid}"><div class="kicker">Next time</div><div class="big">A box maker for laser cutters<br>that's a little too proud of its hinges.</div></div>
  <div class="slots"><div class="slot">Watch next</div><div class="slot round">Subscribe</div></div>
</div>''')
        js.append(f"tl.from('#nx-{sid}',{{y:30,opacity:0,duration:0.4}},{st + 0.2:.2f});")
    body.append(f'<audio src="assets/vo/{sid}.wav" data-start="{st + 0.15:.2f}" data-duration="{durs[sid]:.2f}" data-volume="1" id="vo-{sid}" data-track-index="5"></audio>')

for i, (a, d, txt) in enumerate(caps):
    body.append(f'<div class="clip cap" id="cap-{i}" data-start="{a}" data-duration="{d}" data-track-index="6"><span>{E(txt)}</span></div>')

doc = f'''<!doctype html>
<html lang="en" data-resolution="landscape">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1920, height=1080" />
<script src="lib/gsap.min.js"></script>
<style>
:root {{ --paper:{PAPER}; --ink:#1f1d1a; --muted:#6b665d; --line:#d9d3c7; --accent:#b8452a; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1920px; height:1080px; overflow:hidden; background:var(--paper); font-family:Inter, 'Helvetica Neue', Arial, sans-serif; color:var(--ink); }}
#root {{ position:relative; width:1920px; height:1080px; overflow:hidden; }}
.clip {{ position:absolute; }}
.scene {{ inset:0; overflow:hidden; }}
.zw {{ position:absolute; inset:0; will-change:transform; }}
.full {{ position:absolute; inset:0; width:1920px; height:1080px; object-fit:cover; }}
.cap {{ left:0; right:0; bottom:58px; text-align:center; z-index:20; }}
.cap span {{ display:inline-block; background:var(--ink); color:#fff; font-size:46px; font-weight:600; line-height:1.25; padding:10px 26px; border-radius:14px; max-width:1500px; }}
.label {{ left:96px; bottom:200px; z-index:15; background:var(--accent); color:#fff; font-size:44px; font-weight:700; letter-spacing:0.02em; padding:14px 26px; border-radius:12px; }}
.badge {{ right:96px; top:72px; z-index:15; background:var(--ink); color:#fff; font-size:30px; font-weight:700; letter-spacing:0.12em; padding:12px 22px; border-radius:10px; }}
.tag {{ right:40px; top:36px; z-index:16; background:rgba(31,29,26,0.82); color:#fff; font-size:30px; font-weight:600; padding:10px 18px; border-radius:10px; }}
.card {{ background-size:cover; background-position:center; display:flex; align-items:center; justify-content:center; }}
.panel {{ background:var(--paper); border:2px solid var(--line); border-radius:28px; padding:56px 80px; text-align:center; }}
.kicker {{ color:var(--accent); font-size:30px; font-weight:700; letter-spacing:0.14em; text-transform:uppercase; margin-bottom:18px; }}
.big {{ font-size:76px; font-weight:700; line-height:1.12; letter-spacing:-0.02em; }}
.sub {{ margin-top:22px; color:var(--muted); font-size:34px; }}
.btn {{ display:inline-block; margin-top:36px; background:var(--accent); color:#fff; font-size:44px; font-weight:700; padding:18px 48px; border-radius:999px; }}
.endcard {{ background:var(--paper); }}
.endcard .brand {{ position:absolute; left:96px; top:80px; font-size:40px; font-weight:700; }}
.endcard .next {{ position:absolute; left:96px; top:220px; }}
.endcard .big {{ font-size:64px; }}
.slots {{ position:absolute; left:96px; right:96px; bottom:170px; display:flex; gap:80px; }}
.slot {{ width:680px; height:383px; border:3px dashed var(--line); border-radius:20px; display:flex; align-items:center; justify-content:center; color:var(--muted); font-size:30px; }}
.slot.round {{ width:300px; height:300px; border-radius:50%; align-self:center; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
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
(TOUR / 'index.html').write_text(doc)
json.dump({'voice': VOICE, 'total': TOTAL, 'scenes': [{k: v for k, v in s.items() if k in ('id', 'start', 'dur')} for s in scenes],
           'captions': caps}, open(ROOT / 'timeline.json', 'w'), indent=1)
print(f'built {len(scenes)} scenes, {len(caps)} captions, total {TOTAL}s ({int(TOTAL // 60)}:{TOTAL % 60:04.1f}) with {VOICE}')
