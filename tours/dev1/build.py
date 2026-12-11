#!/usr/bin/env python3
"""Build the Animation Studio tour: prepare clips, then write tour/index.html.   python3 build.py"""
import json, subprocess, sys, html
from pathlib import Path

ROOT = Path(__file__).parent
FOOT = ROOT / 'footage'
TOUR = ROOT / 'tour'
VO = ROOT / 'voice' / 'af_heart'
W, H, FPS = 1920, 1080, 30
PAPER = '#f7f4ee'
PAD = 0.55
for d in ('clips', 'stills', 'vo'):
    (TOUR / 'assets' / d).mkdir(parents=True, exist_ok=True)

def marks(name):
    return json.load(open(FOOT / f'{name}.marks.json'))

def mk(src, name):
    return next(k for k in marks(src)['marks'] if k['name'] == name)

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"ffmpeg failed: {' '.join(cmd)}\n{r.stderr[-800:]}")

def clip(out, src, seg, dur, speed=None, crop=None):
    """Cut seg=[a,b] (seconds after page load) from src, retime to dur, write mp4; return label/zoom marks re-timed to the clip."""
    m = marks(src)
    lead = m['lead_trim_s']
    a, b = seg
    seglen = b - a
    sp = speed or max(0.75, min(2.6, seglen / dur))
    vf = []
    if crop:
        x, y, w, h = crop
        vf.append(f'crop={int(w)}:{int(h)}:{int(x)}:{int(y)}')
    vf += [f'setpts=PTS/{sp:.4f}', f'fps={FPS}', f'tpad=stop_mode=clone:stop_duration={dur + 1:.2f}', f'scale={W}:{H}:flags=lanczos', 'format=yuv420p']
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{lead + a:.3f}', '-t', f'{seglen:.3f}', '-i', str(FOOT / f'{src}.webm'),
         '-vf', ','.join(vf), '-t', f'{dur:.3f}', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19',
         '-movflags', '+faststart', str(TOUR / 'assets' / 'clips' / out)])
    res = []
    for k in m['marks']:
        if k['kind'] == 'crop':
            continue
        s, e = (k['start'] - a) / sp, (k['end'] - a) / sp
        if e <= 0.2 or s >= dur - 0.3:
            continue
        if k['kind'] == 'label':
            floor = 0.5 + 0.3 * len((k.get('text') or '').split())
            e2 = min(dur - 0.05, max(e, s + floor))
            if e2 - max(0, s) < 1.0:
                continue
            res.append({**k, 'start': max(0, s), 'end': e2})
        else:
            res.append({**k, 'start': max(0, s), 'end': min(dur - 0.2, max(e, s + 1.2))})
    return res

def still(out, src, t, blur=True):
    m = marks(src)
    vf = 'boxblur=18:2,eq=brightness=0.04' if blur else 'null'
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{m['lead_trim_s'] + t:.3f}", '-i', str(FOOT / f'{src}.webm'),
         '-frames:v', '1', '-vf', vf, str(TOUR / 'assets' / 'stills' / out)])

# ---------------------------------------------------------------- scenes
durs = json.load(open(VO / 'durations.json'))
D = {k: round(v + PAD, 2) for k, v in durs.items()}
END_AT = 6.5                       # the honest note, then the end card
D['s11'] = max(D['s11'], END_AT + 14.0)   # end card stays up for end-screen elements

# each part: (clip file, source, [a, b], seconds or None for 'the rest', speed or None)
def go_stop(src):  return [mk(src, 'go')['start'], mk(src, 'stop')['start']]
def after(src, n, a): return [mk(src, n)['start'], mk(src, n)['start'] + a]

SHOW1 = 5.5   # seconds of the finished show at normal speed after the timeline build
SHOW2 = 6.0
scenes = [
    {'id': 's01', 'parts': [('s01a.mp4', 'c01-show', [mk('c01-show', 'stop')['start'] + 0.1, mk('c01-show', 'stop')['start'] + 12.6], 12.6, 1.0, [26, 192, 1238, 696]),
                            ('s01b.mp4', 'c05-timeline', after('c05-timeline', 'show', 5.6), None, 1.0)],
     'label': None},
    {'id': 's02', 'parts': [('s02.mp4', 'c02-why', go_stop('c02-why'), None, None)]},
    {'id': 's03', 'parts': [('s03.mp4', 'c03-cast', go_stop('c03-cast'), None, None)]},
    {'id': 's04', 'parts': [('s04.mp4', 'c04-stage', go_stop('c04-stage'), None, None)]},
    {'id': 's05', 'parts': [('s05a.mp4', 'c05-timeline', [mk('c05-timeline', 'go')['start'], mk('c05-timeline', 'show')['start']], None, None),
                            ('s05b.mp4', 'c05-timeline', after('c05-timeline', 'show', SHOW1), SHOW1, 1.0)]},
    {'id': 's06', 'card': 'comment'},
    {'id': 's07', 'parts': [('s07.mp4', 'c07-speed', go_stop('c07-speed'), None, None)], 'speedround': True},
    {'id': 's08', 'parts': [('s08a.mp4', 'c08-trick', [mk('c08-trick', 'go')['start'], mk('c08-trick', 'show')['start']], None, None),
                            ('s08b.mp4', 'c08-trick', after('c08-trick', 'show', SHOW2), SHOW2, 1.0)]},
    {'id': 's09', 'card': 'subscribe'},
    {'id': 's10', 'parts': [('s10.mp4', 'c10-record', [mk('c10-record', 'go')['start'], mk('c10-record', 'stop')['start']], None, None)]},
    {'id': 's11', 'parts': [('s11.mp4', 'c11-note', go_stop('c11-note'), END_AT, None)], 'card': 'end'},
]
t = 0.0
for s in scenes:
    s['dur'] = D[s['id']]
    s['start'] = round(t, 2)
    t += s['dur']
TOTAL = round(t, 2)

for s in scenes:
    s['marks_by_part'] = []
    off = 0.0
    fixed = sum(p[3] for p in s.get('parts', []) if p[3])
    for p in s.get('parts', []):
        out, src, seg, dur, sp = p[:5]
        crop = p[5] if len(p) > 5 else None
        d = dur or round(s['dur'] - fixed, 2)
        ms = clip(out, src, seg, d, speed=sp, crop=crop)
        s['marks_by_part'].append((out, off, d, ms))
        off += d
still('s06.png', 'c05-timeline', mk('c05-timeline', 'show')['start'] + 4.0)
still('s09.png', 'c08-trick', mk('c08-trick', 'show')['start'] + 5.0)
for s in scenes:
    subprocess.run(['cp', str(VO / f"{s['id']}.wav"), str(TOUR / 'assets' / 'vo' / f"{s['id']}.wav")])
for n in ('chime', 'beat'):
    pass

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
    res = []
    for i, p in enumerate(merged):
        start = p[0]['start']
        end = merged[i + 1][0]['start'] if i + 1 < len(merged) else p[-1]['end'] + 0.35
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
    for j, (out, off, d, ms) in enumerate(s['marks_by_part']):
        ps = round(st + off, 2)
        zid = f'zw-{sid}-{j}'
        body.append(f'<div class="zw" id="{zid}"><video class="clip full" id="vd-{sid}-{j}" src="assets/clips/{out}" muted playsinline data-start="{ps}" data-duration="{d}" data-track-index="1"></video></div>')
        last_end = -1
        for i, k in enumerate(ms):
            ks, ke = ps + k['start'], ps + k['end']
            if k['kind'] == 'zoom' and k['box'] and ks > last_end + 0.1:
                x, y, w, h = k['box']
                cx, cy = x + w / 2, y + h / 2
                sc = max(1.35, min(1.9, 900 / max(w, 1), 520 / max(h, 1)))
                js.append(f"tl.to('#{zid}',{{scale:{sc:.2f},transformOrigin:'{cx:.0f}px {cy:.0f}px',duration:0.6,ease:'power2.inOut'}},{ks:.2f});")
                zout = min(max(ks + 0.7, ke), ps + d - 0.65)
                js.append(f"tl.to('#{zid}',{{scale:1,duration:0.6,ease:'power2.inOut'}},{zout:.2f});")
                last_end = zout + 0.6
            if k['kind'] == 'label':
                lid = f'lb-{sid}-{j}-{i}'
                body.append(f'<div class="clip label" id="{lid}" data-start="{ks:.2f}" data-duration="{ke - ks:.2f}" data-track-index="3">{E(k["text"])}</div>')
                js.append(f"tl.from('#{lid}',{{y:30,opacity:0,duration:0.25,ease:'back.out(2)'}},{ks:.2f});")
    if s.get('speedround'):
        body.append(f'<div class="clip badge" id="bd-{sid}" data-start="{st}" data-duration="{du}" data-track-index="3">SPEED ROUND</div>')
        js.append(f"tl.from('#bd-{sid}',{{x:40,opacity:0,duration:0.3}},{st});")
    if sid == 's01':
        body.append(f'<div class="clip label" id="lb-s01" data-start="{st + 1.0:.2f}" data-duration="2.6" data-track-index="3">Free. In a browser.</div>')
        js.append(f"tl.from('#lb-s01',{{y:30,opacity:0,duration:0.25,ease:'back.out(2)'}},{st + 1.0:.2f});")
    if s.get('card') == 'comment':
        body.append(f'''<div class="clip scene card" id="cd-{sid}" data-start="{st}" data-duration="{du}" data-track-index="2" style="background-image:url(assets/stills/s06.png)">
  <div class="panel" id="cp-{sid}"><div class="kicker">Comment below</div><div class="big">Who stars in<br>YOUR first show?</div><div class="sub">Three words. Mark's answer is pinned.</div></div>
</div>''')
        js.append(f"tl.from('#cp-{sid}',{{scale:0.85,opacity:0,duration:0.35,ease:'back.out(1.8)'}},{st + 0.1:.2f});")
    if s.get('card') == 'subscribe':
        body.append(f'''<div class="clip scene card" id="cd-{sid}" data-start="{st}" data-duration="{du}" data-track-index="2" style="background-image:url(assets/stills/s09.png)">
  <div class="panel" id="cp-{sid}"><div class="big">More little tools like this,<br>from Mark's Workshop.</div><div class="btn" id="sb-{sid}">Subscribe</div></div>
</div>''')
        js.append(f"tl.from('#cp-{sid}',{{y:40,opacity:0,duration:0.35,ease:'back.out(1.6)'}},{st + 0.1:.2f});")
        js.append(f"tl.to('#sb-{sid}',{{scale:1.08,duration:0.25,yoyo:true,repeat:3,ease:'power1.inOut'}},{st + 1.4:.2f});")
    if s.get('card') == 'end':
        es = round(st + END_AT, 2)
        body.append(f'''<div class="clip scene endcard" id="cd-{sid}" data-start="{es}" data-duration="{round(du - END_AT, 2)}" data-track-index="2">
  <div class="brand">Mark's Workshop</div>
  <div class="next" id="nx-{sid}"><div class="kicker">Your turn</div><div class="big">Make a little show,<br>then show Mark.</div><div class="sub">Show and tell and Suggest a change links are below.</div></div>
  <div class="slots"><div class="slot">Watch next</div><div class="slot round">Subscribe</div></div>
</div>''')
        js.append(f"tl.from('#nx-{sid}',{{y:30,opacity:0,duration:0.4}},{es + 0.2:.2f});")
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
.card {{ background-size:cover; background-position:center; display:flex; align-items:center; justify-content:center; z-index:10; }}
.panel {{ background:var(--paper); border:2px solid var(--line); border-radius:28px; padding:56px 80px; text-align:center; }}
.kicker {{ color:var(--accent); font-size:30px; font-weight:700; letter-spacing:0.14em; text-transform:uppercase; margin-bottom:18px; }}
.big {{ font-size:76px; font-weight:700; line-height:1.12; letter-spacing:-0.02em; }}
.sub {{ margin-top:22px; color:var(--muted); font-size:34px; }}
.btn {{ display:inline-block; margin-top:36px; background:var(--accent); color:#fff; font-size:44px; font-weight:700; padding:18px 48px; border-radius:999px; }}
.endcard {{ background:var(--paper); z-index:12; }}
.endcard .brand {{ position:absolute; left:96px; top:80px; font-size:40px; font-weight:700; }}
.endcard .next {{ position:absolute; left:96px; top:200px; }}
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
json.dump({'total': TOTAL, 'scenes': [{k: v for k, v in s.items() if k in ('id', 'start', 'dur')} for s in scenes], 'captions': caps},
          open(ROOT / 'timeline.json', 'w'), indent=1)
print(f'built {len(scenes)} scenes, {len(caps)} captions, total {TOTAL}s ({int(TOTAL // 60)}:{TOTAL % 60:04.1f})')
