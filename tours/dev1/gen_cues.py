#!/usr/bin/env python3
"""Write the cue files for the Animation Studio (Dev1) tour into cues/."""
import json
from pathlib import Path
CUES = Path(__file__).parent / 'cues'
CUES.mkdir(exist_ok=True)
URL = 'http://localhost:8765/index.html'

PRELUDE = r"""
(() => {
 const sleep = ms => new Promise(r => setTimeout(r, ms));
 const $$ = (s, r=document) => [...r.querySelectorAll(s)];
 const H = window.H = {sleep};
 H.tab = n => $$('#tabs button').find(b => b.textContent.trim() === n).click();
 H.pbtn = t => $$('#panel button').find(b => b.textContent.trim() === t);
 H.click = async t => { const b = H.pbtn(t); if (!b) throw new Error('no button ' + t); b.click(); await sleep(160); };
 H.cast = async n => { H.tab('Cast'); await sleep(150); $$('#panel .cast button').find(b => b.querySelector('span').textContent === n).click(); await sleep(250); };
 H.scene = async n => { H.tab('Scene'); await sleep(150); await H.click(n); };
 H.addrow = async n => { H.tab('Timeline'); await sleep(150); const r = $$('#panel .arow').find(a => a.querySelector('.grow').textContent.trim() === n); $$('button', r).find(b => b.textContent.trim() === 'Add to timeline').click(); await sleep(220); };
 H.setv = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles:true})); e.dispatchEvent(new Event('change', {bubbles:true})); };
 H.bubble = async (text, frac) => { H.tab('Timeline'); await sleep(150); const s = document.getElementById('scrub'); s.value = frac * 1000; s.dispatchEvent(new Event('input', {bubbles:true})); await sleep(200); await H.click('Add speech bubble'); const t = document.getElementById('bubText'); t.value = text; t.dispatchEvent(new Event('input', {bubbles:true})); await sleep(250); };
 H.jazz = async () => {
   H.tab('Poses'); await sleep(200);
   H.setv('sl_arm_l_up', -60); H.setv('sl_arm_r_up', 60); await sleep(200); await H.click('Add first key pose');
   H.setv('sl_arm_l_up', -150); H.setv('sl_arm_r_up', 150); await sleep(200); await H.click('Add key pose');
   H.setv('sl_arm_l_up', 0); H.setv('sl_arm_r_up', 0); await sleep(200); await H.click('Add key pose');
   H.setv('kfName', 'Jazz hands'); await sleep(150);
   await H.click('Save as action');
 };
 H.base = async () => { await H.cast('Upright cat'); await H.scene('Theatre'); };
 H.three = async () => { await H.addrow('Bow'); await H.addrow('Wave hello'); await H.addrow('Little dance'); };
 H.full = async () => { await H.base(); await H.three(); await H.bubble('Thank you, thank you!', 0.23); await H.jazz(); await H.addrow('Jazz hands'); H.tab('Timeline'); await sleep(200); };
})();
"""

def ev(js, settle=150):  return {'type': 'eval', 'js': js, 'settle_ms': settle}
def go():                return {'type': 'mark', 'name': 'go', 'kind': 'crop', 'hold_ms': 60}
def stop():              return {'type': 'mark', 'name': 'stop', 'kind': 'crop', 'hold_ms': 60}
def click(sel, **kw):    return {'type': 'click', 'selector': sel, **kw}
def tab(n, **kw):        return click(f'#tabs button:text-is("{n}")', **kw)
def pb(t, **kw):         return click(f'#panel button:text-is("{t}")', **kw)
def wait(ms):            return {'type': 'wait', 'ms': ms}
def label(t, ms=1800):   return {'type': 'label', 'text': t, 'hold_ms': ms}
def zoom(sel, ms=2200, name=None): return {'type': 'mark', 'name': name or 'z', 'kind': 'zoom', 'selector': sel, 'hold_ms': ms}
def drag(sel, frac, ms=700, **kw): return {'type': 'drag', 'selector': sel, 'to_fraction': frac, 'ms': ms, **kw}
RESET="(()=>{document.getElementById('panel').scrollTop=0;const s=document.getElementById('scrub');s.value=0;s.dispatchEvent(new Event('input',{bubbles:true}))})()"
def row(name):  return f'.arow:has(.grow:text-is("{name}")) >> button:text-is("Add to timeline")'

def write(name, events, **kw):
    cue = {'name': name, 'url': URL, 'viewport': [1920, 1080], 'zoom': 1.5, 'lead_in_ms': 500, 'tail_ms': 600,
           'events': [ev(PRELUDE, 100)] + events}
    cue.update(kw)
    (CUES / f'{name}.json').write_text(json.dumps(cue, indent=1))

# s01: the finished show, full screen (cold open)
write('c01-show', [ev('H.full()', 400), ev("H.tab('Timeline'); document.getElementById('tlLoop').click()", 200),
                   ev("(()=>{const st=document.createElement('style');st.textContent='#top,#panel,#tabs,#transport,#rigTools{display:none!important} #app{grid-template-rows:0 minmax(0,1fr) 0 0 0!important} #stageWrap{padding:0!important}';document.head.appendChild(st);window.dispatchEvent(new Event('resize'))})()", 600),
                   ev('window.__cueCursor && window.__cueCursor.move(1800/1.5, 1030/1.5)', 100), go(), ev(RESET, 200), ev("document.getElementById('play').click()", 200), wait(300), stop(), wait(20000)])
# s02: the why
write('c02-why', [go(), wait(1800), zoom('#stageWrap', 2600, 'stage'), {'type': 'hover', 'selector': '#tabs', 'ms': 900},
                  zoom('#tabs', 2200, 'tabs'), wait(900), stop()])
# s03: cast
write('c03-cast', [go(), tab('Cast', move_ms=600), label('Same motion, new skeleton', 2600), wait(600),
                   click('#panel .cast button:has(span:text-is("Plush bear"))', settle_ms=1300),
                   click('#panel .cast button:has(span:text-is("Box robot"))', settle_ms=1300),
                   click('#panel .cast button:has(span:text-is("Wooden puppet"))', settle_ms=1500),
                   zoom('#panel .cast button[aria-pressed=true]', 2200, 'joints'),
                   click('#panel .cast button:has(span:text-is("Upright cat"))', settle_ms=1500), stop()])
# s04: stage
write('c04-stage', [ev("H.cast('Upright cat')", 400), go(), tab('Scene', move_ms=500),
                    pb('Meadow', settle_ms=900), pb('Night', settle_ms=900), pb('Studio', settle_ms=900), pb('Theatre', settle_ms=1000),
                    pb('iPhone', settle_ms=500), label('Fits a Reel or a feed post', 2800), wait(700), pb('Square', settle_ms=1300), pb('16:9', settle_ms=900),
                    {'type': 'hover', 'selector': '#panel >> text=Import a picture as the background', 'ms': 1500}, stop()])
# s05: timeline hero
write('c05-timeline', [ev('H.base()', 400), go(), tab('Timeline', move_ms=500),
                       click(row('Bow'), settle_ms=700), click(row('Wave hello'), settle_ms=700), click(row('Little dance'), settle_ms=900),
                       zoom('.tl', 1800, 'track'),
                       ev("(()=>{const s=document.getElementById('scrub');s.value=230;s.dispatchEvent(new Event('input',{bubbles:true}))})()", 300),
                       pb('Add speech bubble', settle_ms=500), {'type': 'type', 'selector': '#bubText', 'text': 'Thank you, thank you!', 'delay': 55},
                       wait(500), ev(RESET, 300),
                       click('#play', settle_ms=300), {'type': 'mark', 'name': 'show', 'kind': 'crop', 'hold_ms': 9000}, stop()])
# s07: speed round
write('c07-speed', [go(), tab('Direct', move_ms=400), label('Quick changes', 1800),
                    pb('Faster', settle_ms=900), pb('Slower', settle_ms=900), pb('Bigger', settle_ms=900), pb('Smaller', settle_ms=900), pb('Mirror', settle_ms=900), pb('Undo change', settle_ms=900),
                    tab('Timeline', move_ms=400), label('Sound channels', 2200),
                    {'type': 'upload', 'selector': '#panel input[type=file]', 'zone': '#panel >> text=Add a sound file', 'file': '../assets/chime.wav', 'settle_ms': 1200},
                    pb('Add a channel', settle_ms=600),
                    tab('Rig', move_ms=400), label('Move pieces and joints', 2200), pb('Move joints', settle_ms=1200),
                    tab('Cast', move_ms=400), label('Link side views', 1800), {'type': 'scroll', 'selector': '#panel >> text=Views of one character', 'ms': 1000},
                    tab('File', move_ms=400), label('One profile file', 1800), wait(700),
                    {'type': 'hover', 'selector': '#fullBtn', 'ms': 1200}, label('Full screen', 1500), stop()])
# s08: the trick
write('c08-trick', [ev('H.base(); H.three()', 700), ev("H.tab('Poses')", 300), go(), label('Make your own move', 2000),
                    drag('#sl_arm_l_up', 0.31, 800), drag('#sl_arm_r_up', 0.69, 800),
                    pb('Add first key pose', settle_ms=700),
                    drag('#sl_arm_l_up', 0.03, 900), drag('#sl_arm_r_up', 0.97, 900), drag('#sl_tail', 0.8, 500),
                    pb('Add key pose', settle_ms=700),
                    drag('#sl_arm_l_up', 0.5, 700), drag('#sl_arm_r_up', 0.5, 700), drag('#sl_tail', 0.5, 400),
                    pb('Add key pose', settle_ms=500),
                    pb('Play the tween', settle_ms=3000),
                    {'type': 'type', 'selector': '#kfName', 'text': 'Jazz hands', 'delay': 60},
                    pb('Save as action', settle_ms=900), label('Now it is on the list', 1800),
                    tab('Timeline', move_ms=450), click(row('Jazz hands'), settle_ms=800),
                    ev(RESET, 200), click('#play', settle_ms=300), {'type': 'mark', 'name': 'show', 'kind': 'crop', 'hold_ms': 13500}, stop()])
# s10: record
write('c10-record', [ev('H.full()', 400), ev("H.tab('Timeline')", 200), go(),
                     ev(RESET, 200), click('#play', settle_ms=1500),
                     tab('File', move_ms=450), {'type': 'scroll', 'selector': '#panel >> text=Record what is playing', 'ms': 900},
                     pb('Record what is playing', settle_ms=300), {'type': 'mark', 'name': 'rec', 'kind': 'crop', 'hold_ms': 4000}, stop(), wait(8000)])
# s11: the honest note
write('c11-note', [ev("H.tab('Direct')", 300), go(), wait(900), zoom('#top .pill:last-child', 2400, 'pill'), {'type': 'hover', 'selector': '#panel >> text=New action', 'ms': 1600}, wait(900), stop()])
print('wrote', len(list(CUES.glob('c*.json'))), 'cue files')
